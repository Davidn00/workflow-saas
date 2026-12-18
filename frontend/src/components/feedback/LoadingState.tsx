import { LoaderCircle } from "lucide-react";

import { useTranslation } from "react-i18next";

export function LoadingState() {
  const { t } = useTranslation("common");

  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-48 items-center justify-center gap-3"
    >
      <LoaderCircle className="h-5 w-5 animate-spin text-primary" />

      <span className="text-sm text-muted-foreground">
        {t("loading")}
      </span>
    </div>
  );
}