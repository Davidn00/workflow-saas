import { useOrganization } from "@/providers/OrganizationProvider";

export function usePermission(permission: string): boolean {
  const { hasPermission } = useOrganization();

  return hasPermission(permission);
}