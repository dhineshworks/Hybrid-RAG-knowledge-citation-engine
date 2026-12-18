"""Live end-to-end test against the running CiteFlow AI backend."""
import json
import httpx

BASE = "http://127.0.0.1:8000"
client = httpx.Client(base_url=BASE, timeout=30.0)

content = b"""
# Project Alpha
Project Alpha is a Q4 2026 initiative to modernize the knowledge base.
Owner: Engineering. Deadline: December 18, 2026.

# Security Policy
All internal documents must be encrypted at rest. Access is role-based.
"""

# Upload
files = {"file": ("alpha.txt", content, "text/plain")}
r = client.post("/documents/upload", files=files)
print("UPLOAD", r.status_code)
doc_id = None
for line in r.text.splitlines():
    if line.startswith("data: "):
        d = json.loads(line[6:])
        if isinstance(d, dict) and d.get("stage") == "indexed":
            doc_id = d.get("doc_id")
assert doc_id, "no doc indexed"
print("doc_id:", doc_id)

# List
r = client.get("/documents")
assert r.status_code == 200 and len(r.json()) == 1
print("LIST OK: 1 document")

# Chat (streaming)
r = client.post("/chat", json={"message": "What is Project Alpha and who owns it?", "include_debug": True})
assert r.status_code == 200
events = []
cur_event = None
cur_data = []
for line in r.text.splitlines():
    if line.startswith("event: "):
        cur_event = line[7:]
    elif line.startswith("data: "):
        cur_data.append(line[6:])
    elif line == "" and cur_event and cur_data:
        events.append((cur_event, "\n".join(cur_data)))
        cur_event = None
        cur_data = []
done = None
for ev, data in events:
    if ev == "done":
        done = json.loads(data)["response"]
assert done, "no done event"
print("ANSWER:", done["answer"])
print("CITATIONS:", [(c["index"], c["filename"], c["page_number"]) for c in done["citations"]])
tr = done.get("trace")
print("TRACE:", {k: tr[k] for k in ["dense_results", "keyword_results", "fused_results", "final_results", "total_latency_ms"]} if tr else None)
assert done["citations"], "expected citations"
assert tr and tr["final_results"] > 0
print("\nLIVE E2E TEST PASSED")
