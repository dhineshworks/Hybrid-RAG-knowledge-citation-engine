"use client";

import { FileText, Link } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface CitationLinkProps {
  index: number;
  onClick: () => void;
  className?: string;
  children?: React.ReactNode;
}

export function CitationLink({ index, onClick, className }: CitationLinkProps) {
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={onClick}
      className={cn(
        "border-primary text-primary bg-primary/5 hover:bg-primary/10 px-1.5 min-w-[auto]",
        className,
      )}
    >
      [{index}]
    </Button>
  );
}

export function renderCitations(
  content: string,
  onClick: (index: number) => void,
): React.ReactNode {
  const parts = content.split(/(\[\d+\])/g);
  return parts.map((part, i) => {
    const m = part.match(/^\[(\d+)\]$/);
    if (m) {
      const index = parseInt(m[1], 10);
      return (
        <CitationLink key={i} index={index} onClick={() => onClick(index)}>
          [{index}]
        </CitationLink>
      );
    }
    return <span key={i}>{part}</span>;
  });
}

export function SourceList({ citations }: { citations: any[] }) {
  if (!citations || citations.length === 0) return null;
  return (
    <div className="mt-4 border-t pt-4">
      <div className="flex items-center gap-2 mb-2">
        <FileText className="h-4 w-4 text-muted-foreground" />
        <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Sources
        </h3>
      </div>
      <div className="space-y-2">
        {citations.map((c) => (
          <div
            key={c.chunk_id || c.index}
            className="flex items-start gap-2 rounded border border-border bg-background p-2 text-xs"
          >
            <Badge variant="outline" className="shrink-0">
              [{c.index}]
            </Badge>
            <div className="flex-1 leading-relaxed">
              <span className="font-medium text-foreground">{c.filename}</span>{" "}
              {c.page_number != null && (
                <span className="text-muted-foreground"> • p.{c.page_number}</span>
              )}
              {c.section_header && (
                <span className="text-muted-foreground"> • {c.section_header}</span>
              )}
              <div className="mt-0.5 truncate max-w-[200px] text-muted-foreground">
                {c.text}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
