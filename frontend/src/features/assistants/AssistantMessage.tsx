import { Bot, User } from "lucide-react";

import { CitationList } from "./CitationList";

import type {
  AssistantMessage as AssistantMessageType,
} from "./assistant.types";

type Props = {
  message: AssistantMessageType;
};

export function AssistantMessage({
  message,
}: Props) {
  const isAssistant = message.role === "ASSISTANT";

  return (
    <article
      className={`flex gap-3 ${
        isAssistant ? "justify-start" : "justify-end"
      }`}
    >
      {isAssistant && (
        <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted">
          <Bot className="size-5" />
        </div>
      )}

      <div className="max-w-[85%] space-y-2">
        <div
          className={`rounded-xl border p-4 ${
            isAssistant
              ? "bg-card"
              : "bg-primary text-primary-foreground"
          }`}
        >
          <p className="whitespace-pre-wrap break-words text-sm">
            {message.content}
          </p>
        </div>

        {isAssistant && (
          <CitationList
            citations={message.citations}
          />
        )}
      </div>

      {!isAssistant && (
        <div className="flex size-9 shrink-0 items-center justify-center rounded-full bg-muted">
          <User className="size-5" />
        </div>
      )}
    </article>
  );
}