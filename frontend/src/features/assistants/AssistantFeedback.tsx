import { useState } from "react";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";

import { sendAssistantFeedback } from "./assistant.api";

import type {
  AssistantFeedbackValue,
} from "./assistant.types";

type Props = {
  messageId: string;
};

export function AssistantFeedback({
  messageId,
}: Props) {
  const { t } = useTranslation("assistant");

  const [selected, setSelected] =
    useState<AssistantFeedbackValue | null>(null);

  const [loading, setLoading] = useState(false);

  async function submit(
    feedback: AssistantFeedbackValue,
  ) {
    if (loading || selected) {
      return;
    }

    setLoading(true);

    try {
      await sendAssistantFeedback(
        messageId,
        feedback,
      );

      setSelected(feedback);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex items-center gap-2">
      <Button
        variant={selected === "HELPFUL" ? "secondary" : "ghost"}
        size="icon"
        disabled={loading || selected !== null}
        aria-label={t("feedbackHelpful")}
        onClick={() => void submit("HELPFUL")}
      >
        <ThumbsUp className="size-4" />
      </Button>

      <Button
        variant={selected === "NOT_HELPFUL" ? "secondary" : "ghost"}
        size="icon"
        disabled={loading || selected !== null}
        aria-label={t("feedbackNotHelpful")}
        onClick={() => void submit("NOT_HELPFUL")}
      >
        <ThumbsDown className="size-4" />
      </Button>
    </div>
  );
}