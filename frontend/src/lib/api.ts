import { z } from "zod";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const apiFetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  const res = await fetch(`${API_URL}${String(input).startsWith("http") ? "" : ""}${input}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    let detail = text;
    try {
      const json = JSON.parse(text);
      detail = json?.message || detail;
    } catch {
      // ignore
    }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) return null;
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) return res.json();
  return res.text();
};

export const api = {
  get: (path: string) => apiFetch(path, { method: "GET" }),
  postJson: (path: string, body: unknown) =>
    apiFetch(path, { method: "POST", body: JSON.stringify(body) }),
  postForm: (path: string, formData: FormData) =>
    apiFetch(path, { method: "POST", body: formData }),
  delete: (path: string) => apiFetch(path, { method: "DELETE" }),
};

// ---------------------------------------------------------------------------
// Zod validation schemas (shared shapes, mirror FastAPI/Pydantic models)
// ---------------------------------------------------------------------------

export const UploadFileSchema = z.object({
  filename: z.string().min(1),
  size: z.number().positive(),
  content_type: z.string(),
});

export const ChatRequestSchema = z.object({
  message: z.string().min(1),
  conversation_id: z.string().uuid().optional(),
  top_k: z.number().int().min(1).max(20).optional().default(5),
  include_debug: z.boolean().optional().default(false),
});

export const EvalCaseSchema = z.object({
  id: z.string().optional(),
  question: z.string().min(1),
  ground_truth: z.string().optional(),
});

export const EvalDatasetSchema = z.array(EvalCaseSchema);

export type ChatRequest = z.infer<typeof ChatRequestSchema>;
export type EvalCase = z.infer<typeof EvalCaseSchema>;

export interface Citation {
  index: number;
  chunk_id: string;
  doc_id: string;
  filename: string;
  page_number: number | null;
  section_header: string | null;
  chunk_index: number;
  text: string;
  score: number | null;
}
