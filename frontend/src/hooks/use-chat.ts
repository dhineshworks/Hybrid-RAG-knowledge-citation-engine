"use client";

import { useCallback, useRef, useState } from "react";
import { v4 as uuidv4 } from "uuid";
import { api } from "@/lib/api";
import type { ChatRequest, Citation as CitationDto } from "@/lib/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: CitationDto[];
  trace?: any;
  loading?: boolean;
}

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  const clear = useCallback(() => {
    setMessages([]);
    setConversationId(null);
    setError(null);
  }, []);

  const stop = useCallback(() => {
    controllerRef.current?.abort();
    setStreaming(false);
  }, []);

  const send = useCallback(
    async (
      text: string,
      opts?: { includeDebug?: boolean; topK?: number; onTrace?: (t: any) => void },
    ) => {
      if (streaming) return;
      const convId = conversationId || uuidv4();
      if (!conversationId) setConversationId(convId);

      const userMsg: ChatMessage = { id: uuidv4(), role: "user", content: text };
      setMessages((prev) => [...prev, userMsg]);
      setError(null);

      const assistantId = uuidv4();
      setMessages((prev) => [
        ...prev,
        { id: assistantId, role: "assistant", content: "", loading: true },
      ]);
      setStreaming(true);

      controllerRef.current = new AbortController();

      try {
        const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: text,
            conversation_id: convId,
            top_k: opts?.topK,
            include_debug: opts?.includeDebug,
          } as ChatRequest),
          signal: controllerRef.current.signal,
        });

        if (!res.ok || !res.body) {
          const txt = await res.text().catch(() => "");
          throw new Error(txt || `Chat failed (${res.status})`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let answer = "";
        let citations: CitationDto[] = [];
        let trace: any = null;

        // Read SSE stream
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value);
          const lines = chunk.split("\n");
          let event = "";
          let data = "";
          for (const line of lines) {
            if (line.startsWith("event: ")) event = line.slice(7);
            else if (line.startsWith("data: ")) data += line.slice(6);
            else if (line === "" && event && data) {
              const parsed = JSON.parse(data);
              if (event === "delta") {
                answer += parsed.text || "";
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? { ...m, content: answer, loading: false }
                      : m,
                  ),
                );
              } else if (event === "citations") {
                citations = parsed.citations || [];
              } else if (event === "trace") {
                trace = parsed.trace;
              } else if (event === "done") {
                const doneResp = parsed.response;
                setMessages((prev) =>
                  prev.map((m) =>
                    m.id === assistantId
                      ? {
                          ...m,
                          ...doneResp,
                          citations: doneResp.citations || citations,
                          trace: doneResp.trace || trace,
                          loading: false,
                        }
                      : m,
                  ),
                );
                opts?.onTrace?.(doneResp.trace || trace);
              } else if (event === "error") {
                throw new Error(parsed.message || "Stream error");
              }
              event = "";
              data = "";
            }
          }
        }
      } catch (err: any) {
        setError(err?.message || "Streaming failed");
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, loading: false } : m,
          ),
        );
      } finally {
        setStreaming(false);
        controllerRef.current = null;
      }
    },
    [conversationId, streaming],
  );

  return {
    messages,
    conversationId,
    streaming,
    error,
    send,
    stop,
    clear,
  };
}
