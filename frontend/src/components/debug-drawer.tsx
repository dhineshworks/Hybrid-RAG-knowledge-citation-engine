"use client";

import { Activity, ChevronDown, ExternalLink } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export interface DebugDrawerProps {
  trace: any;
  open: boolean;
  onClose: () => void;
}

export function DebugDrawer({ trace, open, onClose }: DebugDrawerProps) {
  if (!open) return null;

  const stages = [
    { label: "Rewrite", value: trace?.rewrite_latency_ms ?? 0 },
    { label: "Dense", value: trace?.dense_latency_ms ?? 0 },
    { label: "Keyword", value: trace?.keyword_latency_ms ?? 0 },
    { label: "RRF", value: trace?.rrf_latency_ms ?? 0 },
    { label: "Rerank", value: trace?.rerank_latency_ms ?? 0 },
  ];
  const total = trace?.total_latency_ms ?? 0;

  return (
    <div className="fixed inset-x-0 bottom-0 z-50 border-t border-border bg-background shadow-lg">
      <div className="flex items-center justify-between px-4 py-2 border-b cursor-pointer" onClick={onClose}>
        <h2 className="text-sm font-semibold">Retrieval Trace</h2>
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <Activity className="h-3 w-3" /> Total {total.toFixed(1)} ms
          <ChevronDown className="h-3 w-3" />
        </div>
      </div>
      <div className="p-4 space-y-4">
        <div className="grid grid-cols-2 gap-2 text-xs">
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground">Dense results</span>
            <span className="font-mono">{trace?.dense_results ?? "-"}</span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground">Keyword results</span>
            <span className="font-mono">{trace?.keyword_results ?? "-"}</span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground">Fused (RRF)</span>
            <span className="font-mono">{trace?.fused_results ?? "-"}</span>
          </div>
          <div className="flex flex-col gap-1">
            <span className="text-muted-foreground">Final (reranked)</span>
            <span className="font-mono">{trace?.final_results ?? "-"}</span>
          </div>
        </div>

        <Separator />

        <Tabs defaultValue="latency">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="latency">Latency (ms)</TabsTrigger>
            <TabsTrigger value="candidates">Candidates</TabsTrigger>
          </TabsList>

          <TabsContent value="latency" className="pt-2">
            <div className="space-y-2">
              {stages.map((s) => (
                <div key={s.label} className="flex items-center justify-between text-sm">
                  <span className="text-muted-foreground">{s.label}</span>
                  <span className="font-mono text-right w-16">{s.value.toFixed(2)} ms</span>
                </div>
              ))}
              <div className="border-t pt-2 flex items-center justify-between font-medium">
                <span>Total</span>
                <span className="font-mono text-right w-16">{total.toFixed(2)} ms</span>
              </div>
            </div>
          </TabsContent>

          <TabsContent value="candidates" className="pt-2 overflow-y-auto max-h-48">
            <div className="space-y-2 text-xs">
              {(trace?.candidates || []).map((c: any, i: number) => (
                <div
                  key={c.chunk?.id || i}
                  className="border rounded p-2 bg-muted/50"
                >
                  <div className="flex justify-between items-start gap-2">
                    <div>
                      <span className="font-mono text-xs text-muted-foreground">
                        rank {c.rank}
                      </span>
                      <span className="ml-2 text-sm">{c.chunk?.filename}</span>{" "}
                      {c.chunk?.page_number != null && (
                        <span className="text-xs text-muted-foreground">
                          • p.{c.chunk.page_number}
                        </span>
                      )}
                    </div>
                    <div className="flex gap-1">
                      <Badge variant="outline" size="sm">
                        RRF {c.rrf_score?.toFixed(3)}
                      </Badge>
                      {c.rerank_score != null && (
                        <Badge variant="secondary" size="sm">
                          Rerank {c.rerank_score.toFixed(3)}
                        </Badge>
                      )}
                      {c.sources?.join(", ")}
                    </div>
                  </div>
                  <div className="mt-1 text-[10px] text-muted-foreground truncate">
                    {c.chunk?.text}
                  </div>
                </div>
              ))}
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}