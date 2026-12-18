"""End-to-end smoke test for the CiteFlow AI backend API (TestClient)."""
import json
from fastapi.testclient import TestClient
from app.main import create_app

app = create_app()
client = TestClient(app)

content = b"""
# Project Alpha
Project Alpha is a Q4 2026 initiative to modernize the knowledge base.
Owner: Engineering. Deadline: December 18, 2026.

# Security Policy
All internal documents must be encrypted at rest. Access is role-based.
"""
files = {"file": ("alpha.txt", content, "text/plain")}
r = client.post("/documents/upload", files=files)
assert r.status_code == 200, r.status_code
doc_id = None
for line in r.text.splitlines():
    if line.startswith("data: "):
        d = json.loads(line[6:])
        if isinstance(d, dict) and d.get("stage") == "indexed":
            doc_id = d.get("doc_id")
assert doc_id, "no indexed doc found"
print("doc_id:", doc_id)

r = client.get("/documents")
assert r.status_code == 200
assert len(r.json()) == 1, r.json()
print("LIST OK: 1 document")

r = client.post(
    "/chat",
    json={"message": "What is Project Alpha and who owns it?", "include_debug": True},
)
assert r.status_code == 200
done = None
for line in r.text.splitlines():
    if line.startswith("data: ") and '"response"' in line:
        done = json.loads(line[6:])["response"]
assert done, "no done event"
print("ANSWER:", done["answer"])
print("CITATIONS:", [(c["index"], c["filename"], c["page_number"]) for c in done["citations"]])
tr = done.get("trace")
print("TRACE keys:", list(tr.keys()) if tr else None)
print("trace total_ms:", tr["total_latency_ms"] if tr else None)
assert done["citations"], "expected at least one citation"
assert tr and tr["total_latency_ms"] > 0
print("SMOKE TEST PASSED")
