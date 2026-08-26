"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api } from "@/lib/api-client";

interface AiAskPanelProps {
  projectId: string;
  twinObjectId?: string;
}

export function AiAskPanel({ projectId, twinObjectId }: AiAskPanelProps) {
  const [question, setQuestion] = useState("");
  const askMutation = useMutation({
    mutationFn: (q: string) => api.askAi(projectId, q, twinObjectId),
  });

  return (
    <div className="flex flex-col gap-3">
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault();
          if (question.trim()) askMutation.mutate(question.trim());
        }}
      >
        <Input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about this twin — e.g. why is battery temperature spiking?"
        />
        <Button type="submit" disabled={askMutation.isPending}>
          <Sparkles className="h-4 w-4" />
          Ask
        </Button>
      </form>

      {askMutation.data && (
        <div className="rounded-[6px] border border-panel-border bg-background p-3 text-sm">
          <div className="mb-1.5 flex items-center gap-2">
            <Badge variant="info">{askMutation.data.mode}</Badge>
          </div>
          <p className="whitespace-pre-wrap text-foreground">{askMutation.data.answer}</p>
        </div>
      )}
      {askMutation.isError && <p className="text-sm text-danger">Failed to reach the AI adapter.</p>}
    </div>
  );
}
