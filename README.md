# CiteFlow AI

**Hybrid-RAG Knowledge & Citation Engine** — a verifiable, observable, hybrid-retrieval system with inline citations, Reciprocal Rank Fusion, cross-encoder reranking, and an automated RAG evaluation suite.

> Not a "Chat with PDF" wrapper. CiteFlow AI is a production-grade retrieval pipeline: every answer is grounded in retrieved chunks, cited inline (`[1]`, `[2]…`), and fully traceable through a debug drawer showing vector score, BM25 score, RRF rank, rerank score, and per-stage latency.

## Screenshots (placeholders)

| Chat view with inline citations + Source Inspector | Debug drawer (RRF + rerank trace) | /eval dashboard |
|---|---|---|
| `![chat](./docs/screenshots/chat.png)` | `![debug](./docs/screenshots/debug.png)` | `![eval](./docs/screenshots/eval.png)` |

> Add screenshots to `docs/screenshots/` and reference them above.

## Architecture

```mermaid
flowchart TD
    subgraph Ingestion ["A. Smart Document Ingestion"]
      U[User uploads PDF / MD / TXT] --> P[Parse]
      P --> C[Recursive chunker]
      C --> M[Metadata: doc_id, filename, page, section, chunk_index]
      M --> E[Embed]
      E --> I1[(Dense index<br/>vector)]
      E --> I2[(Sparse index<br/>BM25/tsvector)]
      I1 & I2 --> S[Store: PostgreSQL + pgvector<br/>(or in-memory fallback)]
      C --> Status[Real-time status<br/>Parsing → Chunking → Embedding → Indexed]
    end

    subgraph Retrieval ["B. Hybrid Retrieval + Reranking"]
      Q[User question] --> RQ[Query rewrite<br/>standalone search query]
      RQ --> D[Dense vector search<br/>top-20]
      RQ --> K[Keyword / BM25 search<br/>top-20]
      D & K --> RRF[Reciprocal Rank Fusion<br/>merge + deduplicate]
      RRF --> RC[Cross-encoder reranker<br/>→ top-5]
      RC --> Trace[Debug trace<br/>latency per stage]
    end

    subgraph Generation ["C. Verifiable streaming answers"]
      RC --> G[Grounded LLM<br/>gpt-4o-mini]
      G --> SSE[SSE stream]
      SSE --> Ans[Answer with inline [n] citations]
      Ans --> CI[Click [n] → Source Inspector<br/>highlight + scroll to chunk & page]
    end

    subgraph Evaluation ["D. RAG Evaluation & Observability (/eval")]
      DS[JSON dataset<br/>question + ground_truth] --> ER[Batch runner]
      ER --> J[LLM-as-a-Judge<br/>faithfulness / relevance / precision]
      J --> Dash[Dashboard: avg scores,<br/>per-question breakdown, latency]
    end

    style Ingestion fill:#e8f5e9,stroke:#2e7d32
    style Retrieval fill:#e3f2fd,stroke:#1565c0
    style Generation fill:#f3e5f5,stroke:#6a1b9a
    style Evaluation fill:#fff3e0,stroke:#ef6c00
```

## Key engineering decisions

| Decision | Rationale |
|---|---|
| **Hybrid search (dense + keyword)** | Naive vector search fails on exact terms (IDs, codes, acronyms). Keyword/BM25 catches them; dense catches semantic meaning. |
| **Reciprocal Rank Fusion (RRF)** | Merges dense + keyword rankings without score normalization; robust, parameter-light, and proven in production RAG systems. |
| **Cross-encoder reranking** | RRF brings up ~40 candidates; a cross-encoder (`ms-marco-MiniLM-L-6-v2`) re-orders them to the top-5 most relevant for the LLM context window. |
| **Provider abstraction** | Embeddings, LLM, and reranker live behind interfaces. OpenAI (`text-embedding-3-small` / `gpt-4o-mini`) is the production default; deterministic/mock fallbacks let the app run with zero API keys. |
| **PostgreSQL + pgvector** | One store for both dense vectors (HNSW cosine) and sparse keyword (tsvector), keeping operational simplicity. In-memory store is the zero-dependency dev/test default. |
| **SSE streaming** | Answers stream token-by-token to the frontend; citations are resolved server-side after generation and delivered as a separate SSE event. |
| **Strict grounding prompt** | System prompt forces inline `[n]` citations and the exact fallback `"I cannot find this in the provided documents."` when context is insufficient — no hallucination. |

## Features

- **Ingestion:** PDF, Markdown, `.txt` uploads; file validation (type, size, sanitized filename); recursive chunking with metadata; dual dense+keyword indexing; real-time status stream.
- **Retrieval:** query rewriting → parallel dense (top-20) + keyword (top-20) → RRF fusion → cross-encoder rerank (top-5).
- **Generation:** SSE-streamed grounded answers with inline `[n]` citations; interactive Source Inspector (click `[n]` to highlight/scroll to source chunk + page); debug drawer with full retrieval trace and per-stage latency.
- **Evaluation (`/eval`):** LLM-as-a-Judge (faithfulness, answer relevance, context precision); batch JSON dataset upload; average + per-question scores; latency metrics.
- **Reliability:** structured error handling, rate limiting, request IDs, Pydantic (backend) + Zod (frontend) validation.

## Tech stack

- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, shadcn/ui-style components (slate/neutral operator UI — no neon/purple).
- **Backend:** FastAPI (Python), modular pipeline.
- **Store:** PostgreSQL + pgvector (production) / in-memory hybrid store (dev, zero-dependency).
- **AI:** OpenAI `gpt-4o-mini` + `text-embedding-3-small`; local cross-encoder reranker; Cohere optional. All behind swappable provider interfaces.
- **Tests:** `pytest` (backend), `vitest` + `playwright` (frontend).
- **Deploy:** `docker-compose.yml` (Postgres + pgvector, backend, frontend).

## Repository layout

```
citeflow-ai/
├── README.md
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, middleware, routers
│   │   ├── config.py            # pydantic settings (.env driven)
│   │   ├── providers/           # embedding / LLM / reranker abstractions + fallbacks
│   │   ├── store/               # VectorStore: in-memory + pgvector
│   │   ├── ingestion/           # parser, recursive chunker, pipeline + status events
│   │   ├── retrieval/           # query rewrite, dense, keyword, RRF, reranker, pipeline
│   │   ├── generation/          # grounded prompt, citation parsing, SSE streaming
│   │   ├── eval/                # LLM-as-a-judge (faithfulness/relevance/precision), batch runner
│   │   ├── api/                 # documents, chat, eval, debug routes
│   │   ├── middleware/          # request ID, rate limiting, access logging
│   │   ├── models.py, errors.py
│   │   └── __init__.py
│   ├── tests/                   # pytest: chunking, RRF, in-memory store
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/                 # Next.js App Router: page (chat), eval
│   │   ├── components/          # chat panel, source inspector, debug drawer, citations, ui primitives
│   │   ├── hooks/               # useChat (SSE), useIngestion (SSE upload)
│   │   └── lib/                 # api client, zod validations, cn helper
│   │   ├── chat-panel.tsx
│   │   ├── source-inspector.tsx
│   │   ├── debug-drawer.tsx
│   │   └── ...
│   ├── package.json
│   ├── tailwind.config.ts
│   └── next.config.mjs
├── tasks/                       # plan.md, todo.md
└── docs/
```

## Setup

### Option 1: Docker (one command)

```bash
# 1. Configure environment
cp .env.example .env
# edit .env and set OPENAI_API_KEY (optional; local mock used if absent)

# 2. Start everything
docker compose up --build

# Frontend: http://localhost:3000
# Backend API:  http://localhost:8000
# API docs:     http://localhost:8000/docs
```

### Option 2: Manual (no Docker)

**Backend**
```bash
cd backend
cp .env.example .env   # fill in OPENAI_API_KEY if you have one
pip install -r requirements.txt
# (USE_IN_MEMORY_STORE=true by default — runs with zero external services)
uvicorn app.main:app --reload
```

**Frontend**
```bash
cd frontend
npm install
npm run dev      # http://localhost:3000
```

## Verification

```bash
# Backend tests (pytest)
cd backend
pip install -r requirements.txt
pytest

# Frontend build / typecheck
cd frontend
npm install
npm run build
```

## API reference (backend)

| Endpoint | Description |
|---|---|
| `GET /health` | Service health + store/provider in use |
| `POST /documents/upload` | SSE stream of ingestion status (Parsing → Indexed) |
| `GET /documents` | List indexed documents |
| `GET /documents/{id}/chunks` | Chunks for a document |
| `DELETE /documents/{id}` | Delete a document |
| `POST /chat` | SSE stream: `delta` → `citations` → `trace`(debug) → `done` |
| `POST /eval/run` | Upload JSON dataset, run batch LLM-as-Judge evaluation |
| `GET /eval/summary` | Last evaluation summary |
| `GET /debug/trace` | Last retrieval trace |

## Future work

- Cohere Rerank API integration (already wired behind the reranker interface)
- Sentence-transformers local embeddings for fully-offline dense search
- Conversation memory (multi-turn history persisted)
- Playwright E2E suite for critical UI flows
- Auth / multi-tenant document isolation

## License

MIT