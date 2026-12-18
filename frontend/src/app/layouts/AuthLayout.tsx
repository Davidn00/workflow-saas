import { Outlet } from "react-router-dom";

import { LanguageSwitcher } from "@/components/navigation/LanguageSwitcher";
import { ThemeSwitcher } from "@/components/navigation/ThemeSwitcher";

export function AuthLayout() {
  return (
    <div className="flex min-h-screen flex-col bg-background">
      <header className="flex h-16 items-center justify-between border-b px-5 sm:px-8">
        <span className="font-bold tracking-tight">
          WorkFlow <span className="text-primary">SaaS</span>
        </span>

        <div className="flex items-center gap-2">
          <LanguageSwitcher />
          <ThemeSwitcher />
        </div>
      </header>

      <main className="flex flex-1 items-center justify-center p-5">
        <div className="w-full max-w-md">
          <Outlet />
        </div>
      </main>

      <footer className="border-t py-4 text-center text-xs text-muted-foreground">
        WorkFlow SaaS
      </footer>
    </div>
  );
}