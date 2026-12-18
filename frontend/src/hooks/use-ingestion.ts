"use client";

import { useState, useCallback } from "react";
import { api } from "@/lib/api";
import { validateFile } from "@/lib/validations";

export interface Document {
  id: string;
  filename: string;
  content_type: string;
  size_bytes: number;
  status: string;
  page_count?: number;
  chunk_count: number;
  error_message?: string;
}

export interface IngestionEvent {
  doc_id: string;
  stage: string;
  message: string;
  progress: number;
  timestamp: string;
}

export function useIngestion() {
  const [documents, setDocuments] = useState<Document[]>([]);
  const [events, setEvents] = useState<Record<string, IngestionEvent[]>>({});
  const [activeDocId, setActiveDocId] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDocuments = useCallback(async () => {
    try {
      const docs = (await api.get("/documents")) as Document[];
      setDocuments(docs);
    } catch (err: any) {
      setError(err?.message || "Failed to load documents");
    }
  }, []);

  const upload = useCallback(
    async (file: File) => {
      const validation = validateFile(file);
      if (!validation.ok) {
        setError(validation.error ?? null);
        return;
      }
      setError(null);
      setUploading(true);

      const formData = new FormData();
      formData.append("file", file);

      try {
        const res = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/documents/upload`,
          { method: "POST", body: formData },
        );
        if (!res.ok || !res.body) {
          const txt = await res.text().catch(() => "");
          throw new Error(txt || `Upload failed (${res.status})`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let docId: string | null = null;
        const docEvents: IngestionEvent[] = [];

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value);
          const lines = chunk.split("\n");
          let data = "";
          for (const line of lines) {
            if (line.startsWith("data: ")) {
              data += line.slice(6);
            } else if (line === "" && data) {
              try {
                const ev = JSON.parse(data);
                docEvents.push(ev);
                if (ev.stage === "indexed") docId = ev.doc_id;
              } catch {
                // ignore malformed
              }
              data = "";
            }
          }
        }

        setActiveDocId(docId);
        setEvents((prev) => ({ ...prev, [docId || ""]: docEvents }));
        await loadDocuments();
      } catch (err: any) {
        setError(err?.message || "Upload failed");
      } finally {
        setUploading(false);
      }
    },
    [loadDocuments],
  );

  const remove = useCallback(async (id: string) => {
    try {
      await api.delete(`/documents/${id}`);
      await loadDocuments();
    } catch (err: any) {
      setError(err?.message || "Delete failed");
    }
  }, [loadDocuments]);

  return {
    documents,
    events,
    activeDocId,
    uploading,
    error,
    upload,
    loadDocuments,
    remove,
  };
}
