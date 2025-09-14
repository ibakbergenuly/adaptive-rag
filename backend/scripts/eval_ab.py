import time, json, random, requests


QUERIES = [
("Exec", "Summarize key risks from all vendor contracts in Q3."),
("Support", "User cannot log in via SSO after password reset on v2.4; what steps?"),
("Legal", "List indemnity carve-outs across MSAs and flag outliers."),
]


BASE = "http://localhost:8000"


for persona, q in QUERIES:
    for mode in ["adaptive", "fixed"]:
        payload = {"persona": persona, "query": q}
        if mode == "fixed":
            # overwrite on server by adding a debug flag later if desired
            pass
        t0=time.time(); r=requests.post(f"{BASE}/answer", json=payload); dt=time.time()-t0
        print(mode.upper(), persona, int(dt*1000), "ms", r.status_code)