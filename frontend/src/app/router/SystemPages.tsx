import { useTranslation } from "react-i18next";

export function ForbiddenPage() {
  const { t } = useTranslation("common");

  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-4 text-center">
      <h1 className="text-3xl font-semibold">403</h1>

      <p className="text-muted-foreground">
        {t("forbiddenTitle")}
      </p>

      <p className="max-w-md text-sm text-muted-foreground">
        {t("forbiddenDescription")}
      </p>
    </div>
  );
}

export function NotFoundPage() {
  const { t } = useTranslation("common");

  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-4 text-center">
      <h1 className="text-3xl font-semibold">404</h1>

      <p className="text-muted-foreground">
        {t("notFoundTitle")}
      </p>

      <p className="max-w-md text-sm text-muted-foreground">
        {t("notFoundDescription")}
      </p>
    </div>
  );
}