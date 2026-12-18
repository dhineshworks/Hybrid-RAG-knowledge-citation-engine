"use client";

import { Clock, FileUp, CheckCircle2, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

const STAGE_LABELS: Record<string, string> = {
  uploading: "Uploading",
  parsing: "Parsing",
  chunking: "Chunking",
  embedding: "Embedding",
  indexed: "Indexed",
  failed: "Failed",
};

const STAGE_ICONS: Record<string, any> = {
  uploading: FileUp,
  parsing: FileUp,
  chunking: FileUp,
  embedding: Clock,
  indexed: CheckCircle2,
  failed: FileUp,
};

export function IngestionStatus({ events }: { events: any[] }) {
  if (!events || events.length === 0) return null;

  return (
    <Card className="mt-4">
      <div className="p-3 border-b flex items-center gap-2">
        <Clock className="h-4 w-4 text-muted-foreground" />
        <h3 className="text-sm font-semibold">Ingestion Status</h3>
      </div>
      <div className="p-3 space-y-2">
        {events.map((ev, i) => {
          const Icon = STAGE_ICONS[ev.stage] || FileUp;
          const complete = i < events.length - 1;
          const last = i === events.length - 1;
          return (
            <div
              key={i}
              className="flex items-start gap-2 animate-in fade-in slide-in-from-left-1 duration-300"
            >
              <div className="relative shrink-0 mt-0.5">
                <Icon className="h-4 w-4" style={{ color: complete ? "#94a3b8" : "#3b82f6" }} />
                {last && !ev.stage.includes("failed") && (
                  <div className="absolute -top-1 -left-1 flex h-2 w-2 items-center justify-center">
                    <CheckCircle2 className="h-2 w-2 fill-green-500 text-green-500" />
                  </div>
                )}
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2 text-sm">
                  <span className="font-medium">{STAGE_LABELS[ev.stage] || ev.stage}</span>
                  <Badge variant="secondary" size="sm">
                    {(ev.progress * 100).toFixed(0)}%
                  </Badge>
                </div>
                <p className="text-[11px] text-muted-foreground">{ev.message}</p>
              </div>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

export function FileUploadButton({ onUpload }: { onUpload: (f: File) => void }) {
  return (
    <>
      <Button
        onClick={() => document.getElementById("citeflow-file-input")?.click()}
        className="w-full"
      >
        <FileUp className="h-4 w-4 mr-2" /> Upload document
      </Button>
      <input
        id="citeflow-file-input"
        type="file"
        className="hidden"
        accept=".pdf,.md,.markdown,.txt"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) onUpload(f);
        }}
      />
    </>
  );
}

export function IngestionLoader() {
  return (
    <div className="flex items-center gap-2 text-xs text-muted-foreground animate-pulse">
      <Loader2 className="h-3 w-3" /> Indexing document…
    </div>
  );
}
