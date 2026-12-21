import { useState } from "react";
import { Check, Clock, X } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";

import {
  confirmProposal,
  rejectProposal,
} from "./assistant.api";

import type {
  ActionProposal,
} from "./assistant.types";

type Props = {
  proposal: ActionProposal;
  onUpdated: () => void;
};

export function ActionProposalCard({
  proposal,
  onUpdated,
}: Props) {
  // CAMBIO: las claves viven en el namespace "assistant" de resources.ts,
  // no en "common". Por eso ya no llevan el prefijo "assistant.".
  const { t } = useTranslation("assistant");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);

  const expired =
    new Date(proposal.expires_at).getTime() <= Date.now();

  const canConfirm =
    proposal.status === "PENDING" && !expired;

  async function handleConfirm() {
    if (!canConfirm || loading) {
      return;
    }

    setLoading(true);
    setError(false);

    try {
      await confirmProposal(proposal.id);
      onUpdated();
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  async function handleReject() {
    if (!canConfirm || loading) {
      return;
    }

    setLoading(true);
    setError(false);

    try {
      await rejectProposal(proposal.id);
      onUpdated();
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Clock className="size-4" />

          <span className="text-sm font-semibold">
            {t("proposal.title")}
          </span>
        </div>
      </CardHeader>

      <CardContent className="space-y-3">
        {/* CAMBIO: clave dinámica sin prefijo. defaultValue evita mostrar
            la clave cruda si el backend añade un tipo de acción nuevo
            que aún no tiene traducción. */}
        <p className="text-sm font-medium">
          {t(`actions.${proposal.action_type}`, {
            defaultValue: proposal.action_type,
          })}
        </p>

        {/* Render a bounded preview, not executable model instructions. */}
        <pre className="overflow-x-auto rounded-md bg-muted p-3 text-xs">
          {JSON.stringify(
            proposal.payload,
            null,
            2,
          )}
        </pre>

        {error && (
          <p
            className="text-sm text-destructive"
            role="alert"
          >
            {t("proposal.error")}
          </p>
        )}

        {canConfirm ? (
          <div className="flex flex-wrap gap-2">
            <Button
              disabled={loading}
              onClick={handleConfirm}
            >
              <Check className="mr-2 size-4" />
              {t("proposal.confirm")}
            </Button>

            <Button
              variant="outline"
              disabled={loading}
              onClick={handleReject}
            >
              <X className="mr-2 size-4" />
              {t("proposal.reject")}
            </Button>
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">
            {t("proposal.unavailable")}
          </p>
        )}
      </CardContent>
    </Card>
  );
}