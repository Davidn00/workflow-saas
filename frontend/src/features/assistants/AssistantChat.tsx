import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Bot, LoaderCircle, Send, Square } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

import { streamAssistantMessage } from "./assistant.api";
import { AssistantMessage } from "./AssistantMessage";

import type {
  AssistantMessage as Message,
  AssistantStreamEvent,
} from "./assistant.types";

type Props = {
  conversationId: string;
};

export function AssistantChat({
  conversationId,
}: Props) {
  // CAMBIO: namespace "assistant". Las claves ya no llevan prefijo.
  const { t } = useTranslation("assistant");

  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);

  // Guarda una clave de traducción del namespace "assistant"
  // ("cancelled", "generationError") o el código de error del backend.
  const [error, setError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);

  async function sendMessage() {
    const question = input.trim();

    if (!question || isStreaming) {
      return;
    }

    setInput("");
    setError(null);

    const controller = new AbortController();
    abortRef.current = controller;

    setIsStreaming(true);

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "USER",
      content: question,
      citations: [],
      created_at: new Date().toISOString(),
    };

    const assistantId = crypto.randomUUID();

    setMessages((current) => [
      ...current,
      userMessage,
      {
        id: assistantId,
        role: "ASSISTANT",
        content: "",
        citations: [],
        created_at: new Date().toISOString(),
      },
    ]);

    try {
      await streamAssistantMessage(
        conversationId,
        question,
        controller.signal,
        (event: AssistantStreamEvent) => {
          setMessages((current) =>
            current.map((message) => {
              if (message.id !== assistantId) {
                return message;
              }

              if (event.type === "token") {
                return {
                  ...message,
                  content:
                    message.content + event.content,
                };
              }

              if (event.type === "citations") {
                return {
                  ...message,
                  citations: event.citations,
                };
              }

              return message;
            }),
          );

          if (event.type === "error") {
            setError(event.code);
          }
        },
      );
    } catch (err) {
      if (
        err instanceof DOMException &&
        err.name === "AbortError"
      ) {
        // CAMBIO: antes "assistant.cancelled". Existe en resources.ts.
        setError("cancelled");
      } else {
        // CAMBIO: antes "assistant.generationError".
        setError("generationError");
      }
    } finally {
      abortRef.current = null;
      setIsStreaming(false);
    }
  }

  function cancelGeneration() {
    abortRef.current?.abort();
  }

  return (
    <section className="flex h-full min-h-[500px] flex-col gap-4">
      <div
        className="flex-1 space-y-4 overflow-y-auto rounded-lg border p-4"
        aria-live="polite"
        aria-label={t("messages")}
      >
        {messages.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-center">
            <Bot className="size-10 text-muted-foreground" />

            <h3 className="font-semibold">
              {t("welcome")}
            </h3>

            <p className="max-w-md text-sm text-muted-foreground">
              {t("description")}
            </p>
          </div>
        )}

        {messages.map((message) => (
          <AssistantMessage
            key={message.id}
            message={message}
          />
        ))}
      </div>

      {error && (
        <p
          className="text-sm text-destructive"
          role="alert"
        >
          {/* Si "error" es una clave conocida se traduce; si es un código
              del backend sin traducción, se muestra el mensaje genérico. */}
          {t(error, {
            defaultValue: t("generationError"),
          })}
        </p>
      )}

      <div className="flex items-end gap-2">
        <Textarea
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder={t("inputPlaceholder")}
          disabled={isStreaming}
          rows={2}
          className="resize-none"
          onKeyDown={(event) => {
            if (
              event.key === "Enter" &&
              !event.shiftKey
            ) {
              event.preventDefault();
              void sendMessage();
            }
          }}
        />

        {isStreaming ? (
          <Button
            type="button"
            variant="destructive"
            onClick={cancelGeneration}
            aria-label={t("cancel")}
          >
            <Square className="size-4" />
          </Button>
        ) : (
          <Button
            type="button"
            onClick={() => void sendMessage()}
            disabled={!input.trim()}
            aria-label={t("send")}
          >
            <Send className="size-4" />
          </Button>
        )}
      </div>

      {isStreaming && (
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <LoaderCircle className="size-3 animate-spin" />
          {t("generating")}
        </div>
      )}
    </section>
  );
}