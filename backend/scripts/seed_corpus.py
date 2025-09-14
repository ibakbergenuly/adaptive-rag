#!/usr/bin/env python3
import os, re, json, random, math
from pathlib import Path
from dataclasses import dataclass
import cohere


random.seed(42)


DATA_DIR = Path("./data/raw")
DATA_DIR.mkdir(parents=True, exist_ok=True)


MSA_TEMPLATES = [
{
"title": "Master Services Agreement v{v}",
"clauses": {
"Indemnity": "Supplier shall indemnify Customer against third-party claims arising from IP infringement, except for {carveout}.",
"Limitation of Liability": "Liability is capped at {cap}x fees paid in the preceding {window} months; no exclusion for {exclusion}.",
"Termination": "Either party may terminate for cause with {notice} days notice after cure period.",
}
}
]


CARVEOUTS = ["customer misuse", "regulatory changes", "gross negligence by Customer", "beta features"]
CAPS = [1, 2, 3, 5]
WINDOWS = [6, 12, 18]
EXCLUSIONS = ["data breach", "consequential damages", "lost profits"]
NOTICES = [10, 15, 30]


HANDBOOK_SECTIONS = {
"Security": "All employees must use MFA and rotate secrets every 90 days. Access to production requires JIT approval.",
"Support": "Tier-1 handles FAQs; Tier-2 manages escalations; Sev1 requires response in 15 minutes, update cadence 30 minutes.",
"Release": "We follow trunk-based development; releases weekly; feature flags for risky changes; rollback within 10 minutes.",
}


API_DOC = {
"title": "Widget API Reference v2.4",
"endpoints": [
{"path": "/auth/login", "method": "POST", "desc": "Authenticate via SSO with OAuth2. Use `sso_provider` param."},
{"path": "/users/{id}", "method": "GET", "desc": "Fetch user by ID. Requires scope `users:read`."},
{"path": "/sessions/reset", "method": "POST", "desc": "Invalidate sessions after password reset."},
]
}



@dataclass
class Doc:
    doc_id: str
    title: str
    source: str
    text: str
    persona_tags: list




def synthesize_msas(n=12):
    docs = []
    for i in range(n):
        v = f"{2+i//3}.{i%3}"
        tmpl = random.choice(MSA_TEMPLATES)
        text = [f"# {tmpl['title'].format(v=v)}\n"]
        for name, clause in tmpl["clauses"].items():
            filled = clause.format(
                carveout=random.choice(CARVEOUTS),
                cap=random.choice(CAPS),
                window=random.choice(WINDOWS),
                exclusion=random.choice(EXCLUSIONS),
                notice=random.choice(NOTICES),
            )
            text.append(f"## {name}\n{filled}\n")
        docs.append(Doc(
        doc_id=f"msa-{i}",
        title=f"MSA #{i}",
        source="contracts",
        text="\n".join(text),
        persona_tags=["Legal"],
        ))
    return docs




def synthesize_handbook():
    txt = [f"# Company Handbook\n"]
    for k,v in HANDBOOK_SECTIONS.items():
        txt.append(f"## {k}\n{v}\n")
    return [Doc("handbook-1", "Company Handbook", "handbook", "\n".join(txt), ["Support","Exec"])]




def synthesize_api():
    lines = [f"# {API_DOC['title']}\n"]
    for ep in API_DOC["endpoints"]:
        lines.append(f"## {ep['method']} {ep['path']}\n{ep['desc']}\n")
    return [Doc("api-1", API_DOC["title"], "api", "\n".join(lines), ["Support","Exec"])]




def write_docs(docs):
    for d in docs:
        p = DATA_DIR / f"{d.doc_id}.md"
        p.write_text(d.text)


if __name__ == "__main__":
    docs = synthesize_msas(15) + synthesize_handbook() + synthesize_api()
    write_docs(docs)
    print(f"Wrote {len(docs)} docs to {DATA_DIR}")