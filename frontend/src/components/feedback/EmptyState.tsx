import { Inbox } from "lucide-react";

import { useTranslation } from "react-i18next";

interface EmptyStateProps {
  title?: string;
  description?: string;
}

export function EmptyState({
  title,
  description,
}: EmptyStateProps) {
  const { t } = useTranslation("common");

  return (
    <div className="flex min-h-56 flex-col items-center justify-center gap-3 rounded-lg border border-dashed p-8 text-center">
      <Inbox className="h-10 w-10 text-muted-foreground" />

      <h3 className="font-medium">
        {title ?? t("empty")}
      </h3>

      <p className="max-w-md text-sm text-muted-foreground">
        {description ?? t("noResults")}
      </p>
    </div>
  );
}