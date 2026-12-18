import { useState } from "react";
import { Outlet } from "react-router-dom";

import { Sidebar } from "@/components/navigation/Sidebar";
import { Topbar } from "@/components/navigation/Topbar";

export function MainLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop navigation. */}
      <Sidebar />

      {/* Mobile navigation overlay. */}
      {mobileOpen && (
        <div
          className="fixed inset-0 z-50 bg-black/50 lg:hidden"
          onClick={() => setMobileOpen(false)}
        >
          <div
            className="h-full w-72 bg-card shadow-xl"
            onClick={(event) => event.stopPropagation()}
          >
            <Sidebar mobile />
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          onMenuClick={() => setMobileOpen(true)}
        />

        <main className="flex-1">
          <div className="page-container">
            <Outlet />
          </div>
        </main>

        <footer className="border-t px-6 py-4 text-center text-xs text-muted-foreground">
          WorkFlow SaaS
        </footer>
      </div>
    </div>
  );
}