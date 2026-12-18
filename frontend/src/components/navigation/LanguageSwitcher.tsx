import { Languages } from "lucide-react";

import { Button } from "@/components/ui/button";

import { usePreferences } from "@/providers/PreferencesProvider";
import { useTranslation } from "react-i18next";

export function LanguageSwitcher() {
  const { locale, setLocale } = usePreferences();

  const { t } = useTranslation("common");

  const nextLocale = locale === "es" ? "en" : "es";

  return (
    <Button
      variant="ghost"
      size="sm"
      aria-label={
        locale === "es"
          ? t("switchToEnglish")
          : t("switchToSpanish")
      }
      onClick={() => void setLocale(nextLocale)}
    >
      <Languages className="mr-2 h-4 w-4" />

      {locale.toUpperCase()}
    </Button>
  );
}