# Implementation Plan: CiteFlow AI

Source spec: User request (Hybrid-RAG Knowledge & Citation Engine "CiteFlow AI")

## Overview
Production-grade, recruiter-ready Hybrid-RAG system with inline citations, hybrid retrieval (dense vector + BM25 keyword), Reciprocal Rank Fusion, cross-encoder reranking, SSE-streamed verifiable answers, an interactive Source Inspector, a debug/traceability drawer, and an LLM-as-a-Judge RAG evaluation dashboard at `/eval`. Frontend: Next.js App Router + Tailwind + shadcn-style operator UI. Backend: FastAPI modular Python pipeline.

## Architecture Decisions
- **PostgreSQL + pgvector** as canonical store (docker-compose), with an **in-memory fallback store** so the app runs/tests pass without Docker or Postgres installed locally.
- **Provider-abstraction** for embeddings (OpenAI `text-embedding-3-small` primary; sentence-transformers optional; deterministic fallback) and LLM (OpenAI `gpt-4o-mini` primary; mock fallback), keys configurable via `.env`, never exposed to client.
- **Local cross-encoder reranker** (`cross-encoder/ms-marco-MiniLM-L-6-v2`) primary; Cohere optional; identity fallback.
- **RRF** merges dense top-20 + keyword top-20; reranker reduces to top-5.
- **SSE streaming** from FastAPI to Next.js; citations `[1]..[N]` map to reranked chunks; Source Inspector highlights/scrolls to source chunk + page.
- High-density operator UI: slate/neutral palette, clean borders, no neon/purple/glow.

## Task List

### Phase 1: Foundation
- [ ] Task 1: Scaffold repo structure, docker-compose.yml, .env.example, backend config/providers/store abstractions
- [ ] Task 2: Backend models, errors, structured logging, middleware (request ID, rate limiting), FastAPI app wiring
- [ ] Task 3: Backend unit tests (chunking, RRF, in-memory store) + pytest config

### Checkpoint: Foundation
- [ ] Backend tests pass; `uvicorn` starts without external services

### Phase 2: Core RAG Pipeline
- [ ] Task 4: Ingestion pipeline (PDF/md/txt parser, recursive chunker, dual dense+keyword indexing, status events)
- [ ] Task 5: Retrieval pipeline (query rewrite, parallel dense+keyword, RRF, reranker, debug trace)
- [ ] Task 6: Generation pipeline (grounded system prompt, SSE stream, inline citations `[1..N]`) + chat API
- [ ] Task 6b: Ingestion + chat API routes + document management

### Checkpoint: Core RAG
- [ ] Ingest a document, ask a question, get streamed cited answer; debug trace populated

### Phase 3: Evaluation & Frontend
- [ ] Task 7: Evaluation runner (LLM-as-judge faithfulness/relevance/precision) + batch JSON dataset + /eval API
- [ ] Task 8: Frontend scaffolding (Next.js, Tailwind, UI primitives, API client, validations)
- [ ] Task 9: Frontend chat page (streaming, citations, Source Inspector, debug drawer, ingestion status)
- [ ] Task 10: Frontend /eval dashboard (dataset upload, batch run, scores, per-question breakdown, latency)

### Checkpoint: Frontend
- [ ] `npm run dev` builds; chat + eval flows work against backend

### Phase 4: Polish & Verification
- [ ] Task 11: README with Mermaid architecture diagram, engineering decisions, setup instructions, screenshot placeholders
- [ ] Task 12: Full verification (backend tests, frontend typecheck/build, local end-to-end run)

### Checkpoint: Complete
- [ ] All tests pass; app runs cleanly locally; README recruiter-grade

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| Python 3.14 lacks wheels for torch/sentence-transformers | High | Providers are swappable; deterministic + OpenAI fallbacks always work; sentence-transformers optional |
| No Docker/Postgres locally | High | In-memory store default; docker-compose provided for production path |
| shadcn CLI interactive in non-interactive shell | Med | Hand-write shadcn-style UI primitives with Tailwind |
| OpenAI API key not available | Med | Mock LLM + deterministic embedding fallback for local demo |

## Open Questions
- None; fallback paths cover missing external services/keys.