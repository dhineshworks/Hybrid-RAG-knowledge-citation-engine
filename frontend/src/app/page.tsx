"use client";

import { useEffect, useState } from "react";
import { useIngestion } from "@/hooks/use-ingestion";
import { FileUploadButton, IngestionStatus, IngestionLoader } from "@/components/ingestion-status";
import { ChatPanel } from "@/components/chat-panel";
import { SourceInspector } from "@/components/source-inspector";
import { DebugDrawer } from "@/components/debug-drawer";
import { Badge } from "@/components/ui/badge";

export default function Page() {
  const {
    documents,
    upload,
    uploading,
    loadDocuments,
    error,
  } = useIngestion();
  const [activeCitationIndex, setActiveCitationIndex] = useState<number | null>(
    null,
  );
  const [debugOpen, setDebugOpen] = useState(false);
  const [lastTrace, setLastTrace] = useState<any>(null);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  // Listen for citation clicks dispatched from the chat panel.
  useEffect(() => {
    const handler = (e: CustomEvent) => {
      setActiveCitationIndex(e.detail.index);
      setDebugOpen(false);
    };
    window.addEventListener("citeflow:cite", handler as EventListener);
    return () =>
      window.removeEventListener("citeflow:cite", handler as EventListener);
  }, []);

  // Capture trace from the latest assistant message via a global hook.
  useEffect(() => {
    const handler = (e: CustomEvent) => {
      if (e.detail?.trace) setLastTrace(e.detail.trace);
    };
    window.addEventListener("citeflow:trace", handler as EventListener);
    return () =>
      window.removeEventListener("citeflow:trace", handler as EventListener);
  }, []);

  const citations = lastTrace?.candidates
    ? lastTrace.candidates.map((c: any, i: number) => ({
        index: i + 1,
        chunk_id: c.chunk?.id,
        doc_id: c.chunk?.doc_id,
        filename: c.chunk?.filename,
        page_number: c.chunk?.page_number,
        section_header: c.chunk?.section_header,
        chunk_index: c.chunk?.chunk_index,
        text: c.chunk?.text,
        score: c.rerank_score,
      }))
    : [];

  return (
    <div className="flex flex-col h-screen overflow-hidden">
      <main className="flex-1 flex overflow-hidden">
        {/* Left: Ingestion / documents */}
        <aside className="w-80 shrink-0 border-r border-border flex flex-col bg-background">
          <div className="p-4 border-b flex items-center gap-2">
            <div className="flex h-6 w-6 items-center justify-center rounded bg-secondary text-secondary-foreground">
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>
            </div>
            <h2 className="text-sm font-semibold">Documents</h2>
          </div>
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            <FileUploadButton onUpload={upload} />
            {uploading && <IngestionLoader />}
            {error && <div className="p-2 rounded border border-destructive bg-destructive/50 text-[11px] text-destructive">{error}</div>}
            <div className="mt-4 space-y-2">
              {documents.length === 0 ? (
                <p className="text-xs text-muted-foreground text-center py-4">No documents indexed yet.</p>
              ) : (
                documents.map((d) => (
                  <div key={d.id} className="rounded border border-border p-3 text-xs flex flex-col gap-1">
                    <div className="flex items-center justify-between">
                      <span className="font-medium truncate pr-2">{d.filename}</span>
                      <Badge
                        variant={
                          d.status === "indexed" ? "success" : d.status === "failed" ? "destructive" : "outline"
                        }
                        size="sm"
                      >
                        {d.status}
                      </Badge>
                    </div>
                    <div className="text-[10px] text-muted-foreground flex gap-1">
                      {d.chunk_count != null && <span>{d.chunk_count} chunks</span>}
                      {d.page_count != null && <span>• {d.page_count} pages</span>}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </aside>

        {/* Center: chat */}
        <div className="flex-1 min-w-0 flex flex-col">
          <ChatPanel />
        </div>

        {/* Right: Source Inspector */}
        <aside className="w-96 shrink-0 border-l border-border flex flex-col bg-muted/30">
          <SourceInspector
            citations={citations}
            activeCitationIndex={activeCitationIndex}
            onSelectCitation={setActiveCitationIndex}
          />
        </aside>
      </main>

      {/* Bottom: Debug drawer */}
      <DebugDrawer
        trace={lastTrace}
        open={debugOpen}
        onClose={() => setDebugOpen(false)}
      />
    </div>
  );
}
