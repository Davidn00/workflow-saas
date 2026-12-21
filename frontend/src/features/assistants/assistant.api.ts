
import { api, getActiveOrganizationId } from "@/lib/api/client";
import { tokenStore } from "@/lib/auth/token-store";

import type {
  ActionProposal,
  AssistantFeedbackValue,
  AssistantStreamEvent,
  Conversation,
} from "./assistant.types";

const API_URL = import.meta.env.VITE_API_URL;

export async function createConversation(
  assistantType: Conversation["assistant_type"],
  locale: "es" | "en",
): Promise<Conversation> {
  const response = await api.post(
    "/assistants/conversations",
    {
      assistant_type: assistantType,
      locale,
    },
  );

  return response.data;
}

export async function listConversations(): Promise<Conversation[]> {
  const response = await api.get(
    "/assistants/conversations",
  );

  return response.data.items;
}

export async function streamAssistantMessage(
  conversationId: string,
  message: string,
  signal: AbortSignal,
  onEvent: (event: AssistantStreamEvent) => void,
): Promise<void> {
  const token = tokenStore.getAccessToken();
  const organizationId = getActiveOrganizationId();

  if (!token || !organizationId) {
    throw new Error("assistant.authentication_required");
  }

  const response = await fetch(
    `${API_URL}/assistants/conversations/${conversationId}/messages/stream`,
    {
      method: "POST",
      signal,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
        "X-Organization-ID": organizationId,
        "Accept-Language": "es",
        Accept: "text/event-stream",
      },
      body: JSON.stringify({
        content: message,
      }),
    },
  );

  if (!response.ok || !response.body) {
    throw new Error("assistant.stream_failed");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();

      if (done) {
        break;
      }

      buffer += decoder.decode(
        value,
        { stream: true },
      );

      const blocks = buffer.split("\n\n");

      buffer = blocks.pop() ?? "";

      for (const block of blocks) {
        const dataLine = block
          .split("\n")
          .find((line) => line.startsWith("data:"));

        if (!dataLine) {
          continue;
        }

        const raw = dataLine.slice(5).trim();

        const event = JSON.parse(
          raw,
        ) as AssistantStreamEvent;

        onEvent(event);

        if (event.type === "error") {
          throw new Error(event.code);
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

export async function confirmProposal(
  proposalId: string,
): Promise<ActionProposal> {
  const response = await api.post(
    `/assistants/proposals/${proposalId}/confirm`,
  );

  return response.data;
}

export async function rejectProposal(
  proposalId: string,
): Promise<void> {
  await api.post(
    `/assistants/proposals/${proposalId}/reject`,
  );
}

export async function sendAssistantFeedback(
  messageId: string,
  feedback: AssistantFeedbackValue,
): Promise<void> {
  await api.post(
    `/assistants/messages/${messageId}/feedback`,
    {
      feedback,
    },
  );
}
