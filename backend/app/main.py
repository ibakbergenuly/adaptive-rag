import os, time, math, json, sqlite3
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import numpy as np
import faiss
import cohere


APP = FastAPI()
APP.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("ALLOWED_ORIGINS", "*")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Globals (demo)
DB = sqlite3.connect("./rag.db", check_same_thread=False)
INDEX = faiss.read_index("./faiss.index")
CO = cohere.Client(os.environ["COHERE_API_KEY"])
EMBED_MODEL = os.getenv("EMBED_MODEL", "embed-english-v3.0")
RERANK_MODEL = os.getenv("RERANK_MODEL", "rerank-english-v3.0")



def complexity_score(q: str) -> int:
    ql = len(q.split())
    score = 0
    if ql > 16: score += 1
    if any(w in q.lower() for w in ["compare","vs","risk","exception","carve-out","since","change"]):
    score += 1
    if q.count("?") > 1: score += 1
    return min(score, 2) # 0/1/2


PERSONA_RISK = {"Exec":0, "Support":1, "Legal":2}


PRESETS = [
{"k":12, "threshold":0.78, "ctx":2000, "lambda":0.8},
{"k":20, "threshold":0.72, "ctx":3000, "lambda":0.75},
{"k":40, "threshold":0.65, "ctx":6000, "lambda":0.7},
]



def allocate_budget(query: str, persona: str) -> Dict[str, Any]:
    cpx = complexity_score(query)
    risk = PERSONA_RISK.get(persona, 1)
    preset = PRESETS[max(cpx, risk)]
    return {**preset, "diversify": True, "redundancy": risk==2}




def embed_query(text: str) -> np.ndarray:
    e = CO.embed(texts=[text], model=EMBED_MODEL).embeddings[0]
    v = np.array(e, dtype="float32")[None, :]
    faiss.normalize_L2(v)
    return v

def recall(v: np.ndarray, k: int):
    D, I = INDEX.search(v, k)
    ids = [i for i in I[0] if i != -1]
    if not ids: return []
    cur = DB.execute("SELECT chunk_id, text, tokens FROM chunks LIMIT -1 OFFSET 0")
    # Fast path: load all rows once (hackathon). For prod, map FAISS ids → chunk rows.
    rows = cur.fetchall()
    # rows indexed in insertion order; ensure consistency with index build batching.
    cands = []
    for idx in ids:
    chunk_id, text, tokens = rows[idx]
    cands.append({"id": chunk_id, "text": text, "tokens": tokens})
    return cands



def rerank(query: str, cands: List[Dict[str,Any]], top_n: int):
    docs = [{"text": c["text"], "id": c["id"]} for c in cands]
    rr = CO.rerank(model=RERANK_MODEL, query=query, documents=docs, top_n=min(len(docs), top_n))
    out = []
    for item in rr.results:
    out.append({
    "id": docs[item.index]["id"],
    "text": docs[item.index]["text"],
    "score": item.relevance_score,
    })
    out.sort(key=lambda x: x["score"], reverse=True)
    return out


def mmr_select(query_vec: np.ndarray, cands: List[Dict[str,Any]], lambd: float, max_ctx: int):
    # For demo, use stored vectors table for cosine; if missing, approximate by rerank order only
    used=0; S=[];
    return cands # keep simple; MMR can be inserted if time allows




def compose(threshold: float, max_ctx: int, cands: List[Dict[str,Any]]):
    included, excluded = [], []
    used = 0
    for c in cands:
    if c["score"] < threshold:
    excluded.append({**c, "reason": f"below threshold {threshold}"})
    continue
    if used + c["tokens"] > max_ctx:
    excluded.append({**c, "reason": f"token budget {max_ctx} reached"})
    continue
    included.append(c)
    used += c["tokens"]
    return included, excluded, used




def answer_llm(query: str, included: List[Dict[str,Any]]):
    # Simple concatenation prompt; swap LLM as needed
    context = "\n\n".join([f"[SOURCE {i}]\n" + c["text"] for i,c in enumerate(included, start=1)])
    prompt = f"""
    You are an enterprise assistant. Answer the user's question using ONLY the sources provided. Cite sources like [SOURCE 1], [SOURCE 2]. If missing info, say so.


    Question: {query}


    Sources:\n{context}
    """
    # For hackathon speed, use Cohere Chat/Generate if allowed. Otherwise, return stub.
    # Replace with actual LLM call.
    return "[DEMO] This is where the grounded answer would appear, citing [SOURCE 1], [SOURCE 2]."


@APP.post('/answer')
async def answer(payload: Dict[str,Any]):
    t0=time.time()
    query = payload.get('query','').strip()
    persona = payload.get('persona','Support')
    if not query:
    raise HTTPException(400, 'query required')


    budget = allocate_budget(query, persona)
    qv = embed_query(query)
    cands = recall(qv, budget['k'])
    ranked = rerank(query, cands, top_n=budget['k'])
    included, excluded, used_tokens = compose(budget['threshold'], budget['ctx'], ranked)
    ans = answer_llm(query, included)


    resp = {
    "persona": persona,
    "budget": budget,
    "metrics": {
    "latency_ms": int((time.time()-t0)*1000),
    "retrieved": len(cands),
    "included": len(included),
    "context_tokens": used_tokens,
    },
    "included": included,
    "excluded": excluded[:10],
    "answer": ans,
    }
    return resp


@APP.get('/health')
async def health():
    return {"ok": True}