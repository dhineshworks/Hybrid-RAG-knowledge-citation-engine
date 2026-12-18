"use client";

import { useState } from "react";
import { Play, FileText, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Separator } from "@/components/ui/separator";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import type { EvalCase } from "@/lib/api";

interface EvalSummary {
  total_cases: number;
  avg_faithfulness: number | null;
  avg_answer_relevance: number | null;
  avg_context_precision: number | null;
  avg_latency_ms: number;
  results: any[];
}

const pct = (v: number | null) =>
  v == null ? "—" : (v * 100).toFixed(1) + "%";

export default function EvalPage() {
  const [dataset, setDataset] = useState<EvalCase[]>([
    { id: "1", question: "What is Project Alpha and who owns it?" },
  ]);
  const [rawJson, setRawJson] = useState(
    JSON.stringify(
      [
        { id: "1", question: "What is Project Alpha and who owns it?" },
        { id: "2", question: "What is the security policy?", ground_truth: "Encrypted at rest, role-based access" },
      ],
      null,
      2,
    ),
  );
  const [running, setRunning] = useState(false);
  const [summary, setSummary] = useState<EvalSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRun = async () => {
    setError(null);
    setSummary(null);
    let cases: EvalCase[];
    try {
      cases = JSON.parse(rawJson);
      if (!Array.isArray(cases)) throw new Error("Expected a JSON array");
    } catch {
      setError("Invalid JSON dataset");
      return;
    }
    setRunning(true);
    try {
      const formData = new FormData();
      const blob = new Blob([JSON.stringify(cases)], { type: "application/json" });
      formData.append("file", blob, "dataset.json");
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/eval/run`,
        { method: "POST", body: formData },
      );
      if (!res.ok) {
        const txt = await res.text().catch(() => "");
        throw new Error(txt || `Eval failed (${res.status})`);
      }
      const data = (await res.json()) as EvalSummary;
      setSummary(data);
    } catch (err: any) {
      setError(err?.message || "Evaluation failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="flex flex-col h-full overflow-hidden">
      <div className="shrink-0 border-b border-border p-4 bg-background/50">
        <h1 className="text-sm font-semibold">RAG Evaluation</h1>
        <p className="text-xs text-muted-foreground">
          LLM-as-a-Judge batch evaluation (faithfulness, answer relevance,
          context precision).
        </p>
      </div>
      <div className="flex-1 overflow-hidden flex flex-col">
        <Tabs defaultValue="dataset">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="dataset">Dataset</TabsTrigger>
            <TabsTrigger value="results">Results</TabsTrigger>
          </TabsList>

          <TabsContent value="dataset" className="p-4 overflow-y-auto">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <Card className="col-span-2">
                <CardHeader>
                  <CardTitle>Evaluation dataset (JSON)</CardTitle>
                  <CardDescription>
                    Paste a JSON array of case objects:
                    <code className="block text-xs text-muted-foreground mt-1">
                      {`[{ "id": "1", "question": "...", "ground_truth": "..." }]`}
                    </code>
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Textarea
                    value={rawJson}
                    onChange={(e) => setRawJson(e.target.value)}
                    className="font-mono text-xs h-full"
                    rows={16}
                    placeholder="Paste JSON here…"
                  />
                </CardContent>
              </Card>
              <Card>
                <CardHeader>
                  <CardTitle>Run evaluation</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-xs text-muted-foreground">
                    Sends each question through the retrieval + generation
                    pipeline and scores the answer with an LLM judge.
                  </p>
                  <Button
                    onClick={handleRun}
                    disabled={running}
                    className="w-full"
                  >
                    {running ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2" /> Running…
                      </>
                    ) : (
                      <>
                        <Play className="h-4 w-4 mr-2" /> Run evaluation
                      </>
                    )}
                  </Button>
                  {error && (
                    <div className="rounded border border-destructive bg-destructive/50 p-3 text-[11px] text-destructive">
                      {error}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="results" className="p-4 overflow-y-auto">
            {!summary ? (
              <div className="text-center py-10 text-sm text-muted-foreground">
                <FileText className="h-8 w-8 mx-auto mb-2 opacity-40" />
                <p>No evaluation results yet. Run a batch from the Dataset tab.</p>
              </div>
            ) : (
              <div className="space-y-4">
                <Card>
                  <CardHeader>
                    <CardTitle>Summary</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-4 gap-4 text-xs">
                      <div className="border rounded p-3">
                        <div className="text-muted-foreground text-[10px] uppercase tracking-wider">
                          Faithfulness
                        </div>
                        <div className="text-lg font-mono font-bold">
                          {pct(summary.avg_faithfulness)}
                        </div>
                      </div>
                      <div className="border rounded p-3">
                        <div className="text-muted-foreground text-[10px] uppercase tracking-wider">
                          Answer Relevance
                        </div>
                        <div className="text-lg font-mono font-bold">
                          {pct(summary.avg_answer_relevance)}
                        </div>
                      </div>
                      <div className="border rounded p-3">
                        <div className="text-muted-foreground text-[10px] uppercase tracking-wider">
                          Context Precision
                        </div>
                        <div className="text-lg font-mono font-bold">
                          {pct(summary.avg_context_precision)}
                        </div>
                      </div>
                      <div className="border rounded p-3">
                        <div className="text-muted-foreground text-[10px] uppercase tracking-wider">
                          Avg Latency
                        </div>
                        <div className="text-lg font-mono font-bold">
                          {summary.avg_latency_ms.toFixed(0)} ms
                        </div>
                      </div>
                    </div>
                    <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
                      <span>{summary.total_cases} cases</span>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle>Per-question breakdown</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm text-left border-collapse">
                        <thead>
                          <tr className="border-b text-muted-foreground">
                            <th className="pb-2">#</th>
                            <th className="pb-2">Question</th>
                            <th className="pb-2 text-center">Faithfulness</th>
                            <th className="pb-2 text-center">Relevance</th>
                            <th className="pb-2 text-center">Ctx. Precision</th>
                            <th className="pb-2 text-center">Latency</th>
                            <th className="pb-2 text-center">Chunks</th>
                          </tr>
                        </thead>
                        <tbody>
                          {summary.results.map((r: any, i: number) => (
                            <tr key={i} className="border-b">
                              <td className="py-2 text-muted-foreground">{i + 1}</td>
                              <td className="py-2 truncate max-w-[300px]">
                                {r.question}
                              </td>
                              <td className="py-2 text-center font-mono">
                                {pct(r.faithfulness)}
                              </td>
                              <td className="py-2 text-center font-mono">
                                {pct(r.answer_relevance)}
                              </td>
                              <td className="py-2 text-center font-mono">
                                {pct(r.context_precision)}
                              </td>
                              <td className="py-2 text-center font-mono">
                                {r.latency_ms.toFixed(0)} ms
                              </td>
                              <td className="py-2 text-center font-mono">
                                {r.retrieved_count}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </CardContent>
                </Card>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
