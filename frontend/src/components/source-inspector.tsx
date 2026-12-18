"use client";

import { BookOpen, FileText, ChevronRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";

export interface SourceInspectorProps {
  citations: any[];
  activeCitationIndex: number | null;
  onSelectCitation: (index: number) => void;
}

export function SourceInspector({
  citations,
  activeCitationIndex,
  onSelectCitation,
}: SourceInspectorProps) {
  return (
    <div className="flex flex-col h-full border-l bg-muted/50">
      <div className="p-4 border-b flex items-center gap-2">
        <BookOpen className="h-5 w-5 text-muted-foreground" />
        <h2 className="text-sm font-semibold">Source Inspector</h2>
        <span className="ml-auto text-xs text-muted-foreground">
          {citations.length} source(s)
        </span>
      </div>
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {citations.length === 0 ? (
          <div className="text-center py-6 text-sm text-muted-foreground">
            No sources yet. Ask a question to see cited sources here.
          </div>
        ) : (
          citations.map((c, i) => {
            const active = activeCitationIndex === i;
            return (
              <Card
                key={c.chunk_id || i}
                className={cn(
                  "cursor-pointer hover:border-primary/50 transition-border border",
                  active ? "border-primary bg-primary/5" : "border-border",
                )}
                onClick={() => onSelectCitation(i)}
              >
                <CardHeader className="p-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <FileText className="h-4 w-4 text-muted-foreground shrink-0" />
                      <span className="text-xs font-medium">{c.filename}</span>
                    </div>
                    <Badge variant="default" size="sm">
                      [{c.index}]
                    </Badge>
                  </div>
                  <div className="flex items-center gap-1 text-[10px] text-muted-foreground mt-1">
                    {c.page_number != null && (
                      <>
                        <ChevronRight className="h-3 w-3 shrink-0" />
                        Page {c.page_number}
                      </>
                    )}
                    {c.section_header && <span>• {c.section_header}</span>}
                    {c.chunk_index != null && <span>• chunk {c.chunk_index}</span>}
                  </div>
                </CardHeader>
                <CardContent className="p-3">
                  <div className="text-xs text-muted-foreground leading-relaxed">
                    {c.text}
                  </div>
                </CardContent>
              </Card>
            );
          })
        )}
      </div>
    </div>
  );
}