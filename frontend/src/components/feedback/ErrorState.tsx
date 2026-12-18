import { AlertCircle, RefreshCw } from "lucide-react";

import { Button } from "@/components/ui/button";

import { useTranslation } from "react-i18next";

interface ErrorStateProps {
  message: string;
  onRetry?: () => void;
}

export function ErrorState({
  message,
  onRetry,
}: ErrorStateProps) {
  const { t } = useTranslation("common");

  return (
    <div
      role="alert"
      className="flex min-h-48 flex-col items-center justify-center gap-4 rounded-lg border border-destructive/30 p-6 text-center"
    >
      <AlertCircle className="h-8 w-8 text-destructive" />

      <p className="text-sm">{message}</p>

      {onRetry && (
        <Button variant="outline" onClick={onRetry}>
          <RefreshCw className="mr-2 h-4 w-4" />
          {t("retry")}
        </Button>
      )}
    </div>
  );
}