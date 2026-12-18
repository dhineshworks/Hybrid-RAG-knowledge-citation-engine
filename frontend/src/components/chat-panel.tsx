"use client";

import { useState } from "react";
import { MessageCircle, Send, Square, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { useChat } from "@/hooks/use-chat";
import { renderCitations } from "@/components/citation";

export interface ChatPanelProps {
  initialDocuments?: any[];
  onNewConversation?: () => void;
}

export function ChatPanel({ initialDocuments, onNewConversation }: ChatPanelProps) {
  const { messages, conversationId, streaming, error, send, stop, clear } = useChat();
  const [lastTrace, setLastTrace] = useState<any>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const target = e.target as HTMLFormElement;
    const input = target.elements.namedItem("message") as HTMLInputElement | null;
    const text = input?.value.trim();
    if (!text || streaming) return;
    input?.focus();
    send(text, {
      includeDebug: true,
      onTrace: (t) => {
        setLastTrace(t);
        const ev = new CustomEvent("citeflow:trace", { detail: { trace: t } });
        window.dispatchEvent(ev);
      },
    });
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex shrink-0 items-center justify-between gap-3 px-4 py-3 border-b border-border bg-background/50">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <MessageCircle className="h-5 w-5" />
          </div>
          <div>
            <h1 className="text-sm font-semibold leading-tight">CiteFlow AI</h1>
            <p className="text-xs text-muted-foreground">
              Hybrid-RAG • inline citations • verifiable answers
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {conversationId && (
            <Badge variant="outline" size="sm" className="text-[10px]">
              {conversationId.slice(0, 8)}
            </Badge>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              clear();
              onNewConversation?.();
            }}
          >
            <X className="h-4 w-4 mr-1" /> New chat
          </Button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4" id="citeflow-messages">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center text-muted-foreground">
            <MessageCircle className="h-10 w-10 mx-auto mb-2 opacity-40" />
            <p>No conversation yet. Upload a document and ask a question.</p>
          </div>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col gap-1.5 ${
              m.role === "user" ? "items-end" : "items-start"
            }`}
          >
            <div
              className={`max-w-[80%] rounded-xl border px-4 py-2.5 text-sm leading-relaxed shadow-sm ${
                m.role === "user"
                  ? "bg-primary text-primary-foreground border-primary text-right"
                  : "bg-background text-foreground border-border"
              }`}
            >
              {m.role === "user" ? (
                m.content
              ) : (
                <>
                  {m.loading && <span className="animate-pulse">…</span>}
                  {!m.loading && (
                    <>
                      {renderCitations(m.content, (i) => {
                        const ev = new CustomEvent("citeflow:cite", {
                          detail: { index: i },
                        });
                        window.dispatchEvent(ev);
                      })}
                      {m.citations && m.citations.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          {m.citations.map((c: any) => (
                            <Badge
                              key={c.index}
                              variant="outline"
                              size="sm"
                              className="cursor-pointer hover:bg-primary/5"
                              onClick={() => {
                                const ev = new CustomEvent("citeflow:cite", {
                                  detail: { index: c.index },
                                });
                                window.dispatchEvent(ev);
                              }}
                            >
                              [{c.index}]
                            </Badge>
                          ))}
                        </div>
                      )}
                      {m.trace && (
                        <div className="mt-2 flex items-center gap-1 text-[10px] text-muted-foreground">
                          <Badge variant="secondary">
                            {m.trace.final_results} sources
                          </Badge>
                          <span>
                            • {m.trace.total_latency_ms?.toFixed(0)} ms
                          </span>
                        </div>
                      )}
                    </>
                  )}
                  {m.role === "assistant" && streaming && (
                    <button
                      onClick={stop}
                      className="mt-2 text-[10px] text-muted-foreground hover:text-destructive underline flex items-center gap-1"
                    >
                      <Square className="h-3 w-3" /> Stop
                    </button>
                  )}
                </>
              )}
            </div>
          </div>
        ))}
        {error && (
          <Card className="border-destructive bg-destructive/10 text-destructive text-sm p-3">
            {error}
          </Card>
        )}
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} className="shrink-0 p-4 border-t border-border bg-background">
        <div className="flex gap-2">
          <Input
            name="message"
            placeholder="Ask a question about your documents…"
            disabled={streaming}
            autoFocus
            className="flex-1"
          />
          <Button type="submit" disabled={streaming} className="shrink-0">
            {streaming ? <Square className="h-4 w-4" /> : <Send className="h-4 w-4" />}
          </Button>
        </div>
      </form>
    </div>
  );
}
