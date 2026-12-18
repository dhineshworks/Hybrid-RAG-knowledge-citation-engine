# CiteFlow AI — Task List (COMPLETE)

## Phase 1: Foundation
- [x] Task 1: Scaffold repo structure, docker-compose.yml, .env.example, backend config/providers/store abstractions
- [x] Task 2: Backend models, errors, structured logging, middleware (request ID, rate limiting), FastAPI app wiring
- [x] Task 3: Backend unit tests (chunking, RRF, in-memory store) + pytest config

### Checkpoint: Foundation
- [x] Backend tests pass (11/11); uvicorn starts without external services

## Phase 2: Core RAG Pipeline
- [x] Task 4: Ingestion pipeline (PDF/md/txt parser, recursive chunker, dual dense+keyword indexing, status events)
- [x] Task 5: Retrieval pipeline (query rewrite, parallel dense+keyword, RRF, reranker, debug trace)
- [x] Task 6: Generation pipeline (grounded system prompt, SSE stream, inline citations [1..N]) + chat API
- [x] Task 6b: Ingestion + chat API routes + document management

### Checkpoint: Core RAG
- [x] Live E2E: ingest → cited streaming answer → debug trace, all over HTTP

## Phase 3: Evaluation & Frontend
- [x] Task 7: Evaluation runner (LLM-as-judge faithfulness/relevance/precision) + batch JSON dataset + /eval API
- [x] Task 8: Frontend scaffolding (Next.js, Tailwind, UI primitives, API client, validations)
- [x] Task 9: Frontend chat page (streaming, citations, Source Inspector, debug drawer, ingestion status)
- [x] Task 10: Frontend /eval dashboard (dataset upload, batch run, scores, per-question breakdown, latency)

### Checkpoint: Frontend
- [x] `npm run build` passes (types + compile); / and /eval routes render

## Phase 4: Polish & Verification
- [x] Task 11: README with Mermaid architecture diagram, engineering decisions, setup instructions, screenshot placeholders
- [x] Task 12: Full verification (backend tests, frontend build, live end-to-end run)

### Checkpoint: Complete
- [x] All tests pass; app runs cleanly locally; README recruiter-grade