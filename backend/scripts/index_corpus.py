#!/usr/bin/env python3
import os, sqlite3, json, hashlib
from pathlib import Path
import tiktoken
import faiss
import numpy as np
import cohere

DB_PATH = "./rag.db"
RAW_DIR = Path("./data/raw")
CHUNK_TOKENS = 420
CHUNK_OVERLAP = 50
EMBED_MODEL = "embed-english-v3.0"

co = cohere.Client(os.environ["COHERE_API_KEY"])
enc = tiktoken.get_encoding("cl100k_base")

# SQLite schema
schema = """
CREATE TABLE IF NOT EXISTS chunks (
  doc_id TEXT,
  chunk_id TEXT PRIMARY KEY,
  text TEXT,
  tokens INT,
  section TEXT,
  source TEXT,
  persona_tags TEXT
);
CREATE TABLE IF NOT EXISTS vectors (
  chunk_id TEXT PRIMARY KEY,
  dim INT,
  vec BLOB
);
"""


def tokenize(text):
    return len(enc.encode(text))


def chunk_md(text):
    tokens = enc.encode(text)
    out = []
    i = 0
    while i < len(tokens):
        window = tokens[i:i+CHUNK_TOKENS]
        out.append(enc.decode(window))
        i += CHUNK_TOKENS - CHUNK_OVERLAP
    return out


def upsert(conn, doc_id, chunk_text, idx, source):
    chunk_id = f"{doc_id}-{idx}"
    tokens = tokenize(chunk_text)
    conn.execute(
        "INSERT OR REPLACE INTO chunks(doc_id,chunk_id,text,tokens,section,source,persona_tags) VALUES(?,?,?,?,?,?,?)",
        (doc_id, chunk_id, chunk_text, tokens, "", source, "")
    )
    return chunk_id


def embed_texts(texts):
    resp = co.embed(texts=texts, model=EMBED_MODEL)
    return np.array(resp.embeddings, dtype="float32")


def main():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(schema)

    files = list(RAW_DIR.glob("*.md"))
    all_chunks = []
    meta = []
    for f in files:
        doc_id = f.stem
        text = f.read_text()
        chunks = chunk_md(text)
        for i, c in enumerate(chunks):
            cid = upsert(conn, doc_id, c, i, source=f.parent.name)
            all_chunks.append(c)
            meta.append(cid)
    conn.commit()

    # Embed in batches
    B = 64
    vecs = []
    for i in range(0, len(all_chunks), B):
        batch = all_chunks[i:i+B]
        v = embed_texts(batch)
        vecs.append(v)
    V = np.vstack(vecs)

    # Build FAISS index
    dim = V.shape[1]
    index = faiss.IndexFlatIP(dim)
    # Normalize for cosine similarity
    faiss.normalize_L2(V)
    index.add(V)
    faiss.write_index(index, "./faiss.index")

    # Persist raw vectors for potential pgvector move
    conn.executemany(
        "INSERT OR REPLACE INTO vectors(chunk_id, dim, vec) VALUES(?,?,?)",
        [(meta[i], dim, V[i].tobytes()) for i in range(len(meta))]
    )
    conn.commit()
    conn.close()
    print(f"Indexed {len(meta)} chunks; dim={dim}")

if __name__ == "__main__":
    main()