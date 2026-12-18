import {
  LogOut,
  Menu,
} from "lucide-react";

import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";

import { LanguageSwitcher } from "./LanguageSwitcher";
import { ThemeSwitcher } from "./ThemeSwitcher";
import { OrganizationSwitcher } from "./OrganizationSwitcher";

import { useAuth } from "@/providers/AuthProvider";
import { useOrganization } from "@/providers/OrganizationProvider";

interface TopbarProps {
  onMenuClick: () => void;
}

export function Topbar({
  onMenuClick,
}: TopbarProps) {
  const { t } = useTranslation("common");

  const { user, logout } = useAuth();

  const { activeOrganization } = useOrganization();

  return (
    <header className="sticky top-0 z-30 flex min-h-16 items-center justify-between gap-3 border-b bg-background/95 px-3 backdrop-blur sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          className="shrink-0 lg:hidden"
          aria-label={t("openNavigation")}
          onClick={onMenuClick}
        >
          <Menu className="h-5 w-5" />
        </Button>

        <OrganizationSwitcher />
      </div>

      <div className="flex shrink-0 items-center gap-1 sm:gap-2">
        <LanguageSwitcher />

        <ThemeSwitcher />

        <div className="hidden max-w-44 text-right sm:block">
          <p className="truncate text-sm font-medium">
            {user?.full_name}
          </p>

          <p className="truncate text-xs text-muted-foreground">
            {activeOrganization?.role_name}
          </p>
        </div>

        <Button
          variant="ghost"
          size="icon"
          aria-label={t("logout")}
          title={t("logout")}
          onClick={() => void logout()}
        >
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}