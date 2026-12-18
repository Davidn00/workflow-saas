import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import { useOrganization } from "@/providers/OrganizationProvider";

import { useTranslation } from "react-i18next";

export function OrganizationSwitcher() {
  const { t } = useTranslation("organizations");

  const {
    organizations,
    activeOrganization,
    selectOrganization,
    isLoading,
  } = useOrganization();

  if (organizations.length === 0) {
    return null;
  }

  return (
    <Select
      disabled={isLoading}
      value={activeOrganization?.organization.id ?? ""}
      onValueChange={(value) => {
        if (value) {
          void selectOrganization(value).catch((error) => {
            console.error(
              "Organization switching failed.",
              error,
            );
          });
        }
      }}
    >
      <SelectTrigger
        className="w-full max-w-[230px]"
        aria-label={t("selectOrganization")}
      >
        <SelectValue placeholder={t("selectOrganization")} />
      </SelectTrigger>

      <SelectContent>
        {organizations.map((organization) => (
          <SelectItem
            key={organization.id}
            value={organization.id}
          >
            {organization.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}