import { Monitor, Moon, Sun } from "lucide-react";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import { usePreferences } from "@/providers/PreferencesProvider";
import { useTranslation } from "react-i18next";

export function ThemeSwitcher() {
  const { theme, setTheme } = usePreferences();
  const { t } = useTranslation("common");

  return (
    <Select
      value={theme}
      onValueChange={(value) =>
        void setTheme(value as "light" | "dark" | "system")
      }
    >
      <SelectTrigger className="w-[135px]">
        <SelectValue />
      </SelectTrigger>

      <SelectContent>
        <SelectItem value="light">
          <span className="flex items-center gap-2">
            <Sun className="h-4 w-4" />
            {t("light")}
          </span>
        </SelectItem>

        <SelectItem value="dark">
          <span className="flex items-center gap-2">
            <Moon className="h-4 w-4" />
            {t("dark")}
          </span>
        </SelectItem>

        <SelectItem value="system">
          <span className="flex items-center gap-2">
            <Monitor className="h-4 w-4" />
            {t("system")}
          </span>
        </SelectItem>
      </SelectContent>
    </Select>
  );
}