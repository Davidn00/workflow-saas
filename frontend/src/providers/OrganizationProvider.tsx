import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { useQueryClient } from "@tanstack/react-query";

import {
  api,
  setActiveOrganizationId,
} from "@/lib/api/client";

import { useAuth } from "@/providers/AuthProvider";

import type {
  Organization,
  OrganizationContext as OrganizationContextType,
} from "@/types";

interface OrganizationProviderValue {
  organizations: Organization[];
  activeOrganization: OrganizationContextType | null;
  isLoading: boolean;

  /**
   * True when the last attempt to load the organizations (or the context of
   * the selected one) failed. It lets consumers tell "the user has no
   * organizations" (empty list, hasError = false) apart from "organizations
   * could not be loaded" (hasError = true).
   */
  hasError: boolean;

  selectOrganization: (id: string) => Promise<void>;

  refreshOrganizations: () => Promise<void>;

  hasPermission: (permission: string) => boolean;
}

const OrganizationContext =
  createContext<OrganizationProviderValue | null>(null);

const STORAGE_KEY = "workflow-active-organization";

export function OrganizationProvider({
  children,
}: {
  children: ReactNode;
}) {
  const { user } = useAuth();

  const queryClient = useQueryClient();

  const [organizations, setOrganizations] =
    useState<Organization[]>([]);

  const [activeOrganization, setActiveOrganization] =
    useState<OrganizationContextType | null>(null);

  const [isRefreshing, setIsRefreshing] = useState(false);

  // Internal error flag. It is exposed to consumers as `hasError`.
  const [loadError, setLoadError] = useState(false);

  // Track the user for whom the organization context was loaded.
  // This prevents ProtectedRoute from redirecting prematurely.
  const [loadedForUserId, setLoadedForUserId] =
    useState<string | null>(null);

  const isLoading =
    user != null &&
    (isRefreshing || loadedForUserId !== user.id);

  const loadOrganizationContext = useCallback(
    async (organizationId: string) => {
      // Set the organization header before requesting the context.
      setActiveOrganizationId(organizationId);

      try {
        const response = await api.get<OrganizationContextType>(
          "/organizations/current/context",
        );

        // Never trust a response for a different organization.
        if (
          response.data.organization.id !== organizationId ||
          response.data.membership.organization_id !== organizationId
        ) {
          throw new Error("Organization context mismatch.");
        }

        setActiveOrganization(response.data);

        localStorage.setItem(STORAGE_KEY, organizationId);

        return response.data;
      } catch (error) {
        // Do not leave an unvalidated tenant header active.
        setActiveOrganizationId(null);
        setActiveOrganization(null);

        localStorage.removeItem(STORAGE_KEY);

        throw error;
      }
    },
    [],
  );

  const refreshOrganizations = useCallback(async () => {
    if (!user) {
      // Remove all tenant-specific state after logout.
      queryClient.clear();

      setLoadError(false);

      setOrganizations([]);
      setActiveOrganization(null);

      setActiveOrganizationId(null);

      localStorage.removeItem(STORAGE_KEY);

      setLoadedForUserId(null);

      return;
    }

    setIsRefreshing(true);

    // Every load attempt starts without error. Without this reset, a
    // successful retry would leave hasError stuck at true, because the flag
    // was previously cleared only on logout.
    setLoadError(false);

    // Prevent protected pages from rendering with stale context.
    setActiveOrganization(null);
    setActiveOrganizationId(null);

    try {
      const response = await api.get<Organization[]>(
        "/organizations",
      );

      const availableOrganizations = response.data;

      setOrganizations(availableOrganizations);

      if (availableOrganizations.length === 0) {
        queryClient.clear();

        localStorage.removeItem(STORAGE_KEY);

        setActiveOrganization(null);
        setActiveOrganizationId(null);

        // Organization loading is complete even if no organization exists.
        // This is not an error: hasError stays false.
        setLoadedForUserId(user.id);

        return;
      }

      const savedId = localStorage.getItem(STORAGE_KEY);

      const selected =
        availableOrganizations.find(
          (organization) => organization.id === savedId,
        ) ?? availableOrganizations[0];

      // A new organization context must start with an empty cache.
      queryClient.clear();

      await loadOrganizationContext(selected.id);

      setLoadedForUserId(user.id);
    } catch (error) {
      setActiveOrganization(null);
      setActiveOrganizationId(null);

      // Expose the failure (as hasError) and mark loading as finished so
      // consumers can show an error state instead of waiting forever.
      setLoadError(true);
      setLoadedForUserId(user.id);

      throw error;
    } finally {
      setIsRefreshing(false);
    }
  }, [
    user,
    queryClient,
    loadOrganizationContext,
  ]);

  useEffect(() => {
    let active = true;

    async function initialize() {
      try {
        await refreshOrganizations();
      } catch (error) {
        if (active) {
          console.error(
            "Unable to initialize organization context.",
            error,
          );
        }
      }
    }

    void initialize();

    return () => {
      active = false;
    };
  }, [refreshOrganizations]);

  const selectOrganization = useCallback(
    async (organizationId: string) => {
      const exists = organizations.some(
        (organization) => organization.id === organizationId,
      );

      if (!exists) {
        throw new Error("Invalid organization selection.");
      }

      const previousId = activeOrganization?.organization.id;

      if (previousId === organizationId) {
        return;
      }

      setIsRefreshing(true);

      // Remove data from the previous tenant before switching headers.
      queryClient.clear();

      setActiveOrganization(null);
      setActiveOrganizationId(null);

      try {
        await loadOrganizationContext(organizationId);

        // A successful switch means there is a valid context again, so any
        // previous error (for example, from a failed initial load) is over.
        setLoadError(false);
      } catch (error) {
        // The previous tenant can be restored only after revalidation.
        if (previousId) {
          try {
            await loadOrganizationContext(previousId);
          } catch {
            setActiveOrganization(null);
            setActiveOrganizationId(null);

            // Neither the new nor the previous organization could be
            // loaded: there is no usable context, so report it as an error
            // instead of looking like a user without organizations.
            setLoadError(true);
          }
        } else {
          // There was no previous context to restore (for example, the user
          // was in the error state), so the failure leaves it unusable.
          setLoadError(true);
        }

        throw error;
      } finally {
        setIsRefreshing(false);
      }
    },
    [
      organizations,
      activeOrganization,
      queryClient,
      loadOrganizationContext,
    ],
  );

  const hasPermission = useCallback(
    (permission: string) => {
      return (
        activeOrganization?.permissions.includes(permission) ?? false
      );
    },
    [activeOrganization],
  );

  // Typed with the provider interface so TypeScript reports any mismatch
  // between the interface and the value actually provided.
  const value = useMemo<OrganizationProviderValue>(
    () => ({
      organizations,
      activeOrganization,
      isLoading,
      hasError: loadError,
      selectOrganization,
      refreshOrganizations,
      hasPermission,
    }),
    [
      organizations,
      activeOrganization,
      isLoading,
      // Required: without it, consumers would never see hasError change.
      loadError,
      selectOrganization,
      refreshOrganizations,
      hasPermission,
    ],
  );

  return (
    <OrganizationContext.Provider value={value}>
      {children}
    </OrganizationContext.Provider>
  );
}

export function useOrganization() {
  const context = useContext(OrganizationContext);

  if (!context) {
    throw new Error(
      "useOrganization must be used inside OrganizationProvider.",
    );
  }

  return context;
}