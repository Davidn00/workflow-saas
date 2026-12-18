import {
  Navigate,
  Outlet,
  useLocation,
} from "react-router-dom";

import { useAuth } from "@/providers/AuthProvider";
import { useOrganization } from "@/providers/OrganizationProvider";

import { ErrorState } from "@/components/feedback/ErrorState";
import { LoadingState } from "@/components/feedback/LoadingState";
import { useTranslation } from "react-i18next";

interface ProtectedRouteProps {
  permission?: string;
  requireOrganization?: boolean;
}

export function ProtectedRoute({
  permission,
  requireOrganization = true,
}: ProtectedRouteProps) {
  const { user, isLoading: authLoading } = useAuth();

  const {
    activeOrganization,
    hasError,
    refreshOrganizations,
  } = useOrganization();

  const { t } = useTranslation();
  const location = useLocation();

  // Wait for authentication restoration before redirecting.
  if (authLoading) {
    return <LoadingState />;
  }

  if (!user) {
    return (
      <Navigate
        to="/login"
        replace
        state={{ from: location }}
      />
    );
  }

  // Organization context must finish loading before deciding
  // whether the user needs onboarding.
  if (requireOrganization && hasError) {
    return (
      <ErrorState
        message={t("contextError", {
          ns: "organizations",
        })}
        onRetry={() => {
          void refreshOrganizations().catch(() => undefined);
        }}
      />
    );
  }

  if (requireOrganization && !activeOrganization) {
    return <Navigate to="/onboarding" replace />;
  }

  if (
    permission &&
    !activeOrganization?.permissions.includes(permission)
  ) {
    return <Navigate to="/forbidden" replace />;
  }

  return <Outlet />;
}