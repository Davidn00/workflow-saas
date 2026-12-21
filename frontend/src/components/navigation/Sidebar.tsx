import {
  LayoutDashboard,
  Users,
  BriefcaseBusiness,
  CheckSquare,
  ClipboardCheck,
  Settings,
  ShieldCheck,
} from "lucide-react";

import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { useOrganization } from "@/providers/OrganizationProvider";

import { Bot } from "lucide-react";

const navigation = [
  {
    path: "/dashboard",
    key: "dashboard",
    icon: LayoutDashboard,
    permission: "organization:read",
  },
  {
    path: "/crm/customers",
    key: "customers",
    icon: Users,
    permission: "customer:read",
  },
  {
    path: "/crm/deals",
    key: "deals",
    icon: BriefcaseBusiness,
    permission: "deal:read",
  },
  {
    path: "/tasks",
    key: "tasks",
    icon: CheckSquare,
    permission: "task:read",
  },
  {
    path: "/approvals",
    key: "approvals",
    icon: ClipboardCheck,
    permission: "approval:read",
  },
  {
    path: "/admin/members",
    key: "members",
    icon: Settings,
    permission: "organization:members:read",
  },
  {
    path: "/admin/audit",
    key: "audit",
    icon: ShieldCheck,
    permission: "audit:read",
  },
  {
    path: "/assistant",
    key: "assistant",
    icon: Bot,
    permission: "assistant:use",
  },
];

interface SidebarProps {
  mobile?: boolean;
}

export function Sidebar({
  mobile = false,
}: SidebarProps) {
  const { t } = useTranslation();
  const { hasPermission } = useOrganization();

  return (
    <aside
      className={[
        "w-64 shrink-0 border-r bg-card",
        mobile
          ? "flex h-full flex-col lg:hidden"
          : "hidden lg:flex lg:flex-col",
      ].join(" ")}
    >
      <div className="flex h-16 items-center border-b px-6">
        <span className="text-lg font-bold tracking-tight">
          WorkFlow
          <span className="text-primary"> SaaS</span>
        </span>
      </div>

      <nav className="flex-1 space-y-1 p-4">
        {navigation
          .filter((item) => hasPermission(item.permission))
          .map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  [
                    "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors",
                    isActive
                      ? "bg-primary text-primary-foreground"
                      : "text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                  ].join(" ")
                }
              >
                <Icon className="h-4 w-4" />

                {t(item.key, { ns: "common" })}
              </NavLink>
            );
          })}
      </nav>
    </aside>
  );
}