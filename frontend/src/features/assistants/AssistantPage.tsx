import { useEffect, useState } from "react";
import { Bot, Plus } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";

import {
  createConversation,
  listConversations,
} from "./assistant.api";

import { AssistantChat } from "./AssistantChat";

import type {
  Conversation,
} from "./assistant.types";

import { usePreferences } from "@/providers/PreferencesProvider";

export function AssistantPage() {
  // CAMBIO: dos namespaces. El primero ("assistant") es el predeterminado,
  // así que t("title") resuelve en él. "loading" está en "common" y se
  // pide con prefijo: t("common:loading").
  const { t } = useTranslation("assistant");
  const { locale } = usePreferences();

  const [conversations, setConversations] =
    useState<Conversation[]>([]);

  const [activeConversation, setActiveConversation] =
    useState<Conversation | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  async function loadConversations() {
    setLoading(true);
    setError(false);

    try {
      const items = await listConversations();

      setConversations(items);

      setActiveConversation((current) => {
        if (
          current &&
          items.some((item) => item.id === current.id)
        ) {
          return current;
        }

        return items[0] ?? null;
      });
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  async function handleCreateConversation() {
    try {
      const conversation = await createConversation(
        "GENERAL",
        locale,
      );

      setConversations((current) => [
        conversation,
        ...current,
      ]);

      setActiveConversation(conversation);
    } catch {
      setError(true);
    }
  }

  useEffect(() => {
    void loadConversations();
  }, []);

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <Bot className="size-8 text-primary" />

          <div>
            <h1 className="text-2xl font-semibold">
              {t("title")}
            </h1>

            <p className="text-sm text-muted-foreground">
              {t("description")}
            </p>
          </div>
        </div>

        <Button
          onClick={() => void handleCreateConversation()}
        >
          <Plus className="mr-2 size-4" />
          {t("newConversation")}
        </Button>
      </header>

      {error && (
        <p className="text-sm text-destructive" role="alert">
          {t("loadError")}
        </p>
      )}

      {loading ? (
        <div className="rounded-lg border p-6">
          {t("loading")}
        </div>
      ) : (
        <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
          <aside className="space-y-2 rounded-lg border p-3">
            <h2 className="mb-3 text-sm font-semibold">
              {t("history")}
            </h2>

            {conversations.map((conversation) => (
              <button
                key={conversation.id}
                type="button"
                onClick={() =>
                  setActiveConversation(conversation)
                }
                className={[
                  "w-full rounded-md px-3 py-2 text-left text-sm",
                  "hover:bg-accent",
                  activeConversation?.id === conversation.id
                    ? "bg-accent font-medium"
                    : "",
                ].join(" ")}
              >
                {conversation.title}
              </button>
            ))}

            {conversations.length === 0 && (
              <p className="text-sm text-muted-foreground">
                {t("noConversations")}
              </p>
            )}
          </aside>

          <div className="min-h-[500px]">
            {activeConversation ? (
              <AssistantChat
                key={activeConversation.id}
                conversationId={activeConversation.id}
              />
            ) : (
              <div className="flex h-full items-center justify-center rounded-lg border p-6 text-center">
                <p className="text-sm text-muted-foreground">
                  {t("startConversation")}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}