import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "@/lib/api/client";

import type {
  Invitation,
  OrganizationMember,
  OrganizationRole,
} from "@/types";

import { formatDate } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { useTranslation } from "react-i18next";

import { LoadingState } from "@/components/feedback/LoadingState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorState } from "@/components/feedback/ErrorState";
import { PermissionGate } from "@/components/common/PermissionGate";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

const roleTranslationKeys: Record<string, string> = {
  OWNER: "owner",
  ADMIN: "administrator",
  MANAGER: "manager",
  MEMBER: "member",
  VIEWER: "viewer",
};

const membershipStatusKeys: Record<string, string> = {
  ACTIVE: "active",
  PENDING: "pending",
  SUSPENDED: "suspended",
};

export function MembersPage() {
  const { t } = useTranslation("admin");

  const queryClient = useQueryClient();

  const [email, setEmail] = useState("");
  const [roleId, setRoleId] = useState("");

  const membersQuery = useQuery({
    queryKey: ["organization", "members"],

    queryFn: async () => {
      const response = await api.get<OrganizationMember[]>(
        "/organizations/current/members",
      );

      return response.data;
    },
  });

  const invitationsQuery = useQuery({
    queryKey: ["organization", "invitations"],

    queryFn: async () => {
      const response = await api.get<Invitation[]>(
        "/organizations/current/invitations",
      );

      return response.data;
    },
  });

  const rolesQuery = useQuery({
    queryKey: ["organization", "roles"],

    queryFn: async () => {
      const response = await api.get<OrganizationRole[]>(
        "/organizations/current/roles",
      );

      return response.data;
    },
  });

  const inviteMutation = useMutation({
    mutationFn: () =>
      api.post("/organizations/current/invitations", {
        email,
        role_id: roleId,
      }),

    onSuccess: async () => {
      setEmail("");
      setRoleId("");

      await queryClient.invalidateQueries({
        queryKey: ["organization", "invitations"],
      });
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({
      id,
      status,
    }: {
      id: string;
      status: "ACTIVE" | "SUSPENDED";
    }) =>
      api.patch(
        `/organizations/current/members/${id}/status`,
        { status },
      ),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["organization", "members"],
      });
    },
  });

  const roleMutation = useMutation({
    mutationFn: ({
      id,
      role_id,
    }: {
      id: string;
      role_id: string;
    }) =>
      api.patch(
        `/organizations/current/members/${id}/role`,
        { role_id },
      ),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["organization", "members"],
      });
    },
  });

  const revokeMutation = useMutation({
    mutationFn: (id: string) =>
      api.delete(
        `/organizations/current/invitations/${id}`,
      ),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["organization", "invitations"],
      });
    },
  });

  if (
    membersQuery.isLoading ||
    invitationsQuery.isLoading ||
    rolesQuery.isLoading
  ) {
    return <LoadingState />;
  }

  if (
    membersQuery.isError ||
    invitationsQuery.isError ||
    rolesQuery.isError
  ) {
    return (
      <ErrorState
        message={translateApiError(
          membersQuery.error ??
          invitationsQuery.error ??
          rolesQuery.error,
        )}
      />
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">{t("members")}</h1>
      </div>

      <PermissionGate permission="organization:members:invite">
        <section className="surface space-y-4 p-5">
          <h2 className="font-semibold">{t("inviteMember")}</h2>

          <form
            className="flex flex-col gap-3 sm:flex-row"
            onSubmit={(event) => {
              event.preventDefault();

              if (!email || !roleId) return;

              inviteMutation.mutate();
            }}
          >
            <Input
              type="email"
              required
              placeholder={t("email")}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <select
              className="h-10 rounded-md border bg-background px-3"
              required
              value={roleId}
              onChange={(e) => setRoleId(e.target.value)}
            >
              <option value="">{t("selectRole")}</option>

              {rolesQuery.data!.map((role) => (
                <option key={role.id} value={role.id}>
                  {t(roleTranslationKeys[role.code] ?? "member")}
                </option>
              ))}
            </select>

            <Button
              type="submit"
              disabled={inviteMutation.isPending}
            >
              {t("sendInvitation")}
            </Button>
          </form>

          {inviteMutation.isError && (
            <p role="alert" className="text-sm text-destructive">
              {translateApiError(inviteMutation.error)}
            </p>
          )}
        </section>
      </PermissionGate>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">{t("members")}</h2>

        {membersQuery.data!.length === 0 ? (
          <EmptyState title={t("noMembers")} />
        ) : (
          <div className="space-y-3">
            {membersQuery.data!.map((member) => (
              <article
                key={member.id}
                className="surface flex flex-col justify-between gap-4 p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <p className="font-medium">
                    {member.user.full_name}
                  </p>

                  <p className="text-sm text-muted-foreground">
                    {member.user.email}
                  </p>

                  <div className="mt-2 flex gap-2">
                    <Badge variant="secondary">
                      {t(roleTranslationKeys[member.role.code] ?? "member")}
                    </Badge>

                    <Badge variant="outline">
                      {t(membershipStatusKeys[member.status] ?? "pending")}
                    </Badge>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <PermissionGate permission="organization:roles:assign">
                    <select
                      className="h-9 rounded-md border bg-background px-2 text-sm"
                      value={member.role.id}
                      onChange={(event) =>
                        roleMutation.mutate({
                          id: member.id,
                          role_id: event.target.value,
                        })
                      }
                    >
                      {rolesQuery.data!.map((role) => (
                        <option key={role.id} value={role.id}>
                          {t(roleTranslationKeys[member.role.code] ?? "member")}
                        </option>
                      ))}
                    </select>
                  </PermissionGate>

                  <PermissionGate permission="organization:members:suspend">
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={statusMutation.isPending}
                      onClick={() =>
                        statusMutation.mutate({
                          id: member.id,
                          status:
                            member.status === "ACTIVE"
                              ? "SUSPENDED"
                              : "ACTIVE",
                        })
                      }
                    >
                      {member.status === "ACTIVE"
                        ? t("suspend")
                        : t("activate")}
                    </Button>
                  </PermissionGate>
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-4">
        <h2 className="text-lg font-semibold">{t("invitations")}</h2>

        {invitationsQuery.data!.length === 0 ? (
          <EmptyState title={t("noInvitations")} />
        ) : (
          <div className="space-y-3">
            {invitationsQuery.data!.map((invitation) => (
              <article
                key={invitation.id}
                className="surface flex flex-wrap items-center justify-between gap-3 p-4"
              >
                <div>
                  <p className="font-medium">{invitation.email}</p>

                  <p className="text-xs text-muted-foreground">
                    {t("expires")}: {formatDate(invitation.expires_at)}
                  </p>
                </div>

                <PermissionGate permission="organization:members:invite">
                  <Button
                    size="sm"
                    variant="destructive"
                    disabled={revokeMutation.isPending}
                    onClick={() => {
                      if (window.confirm(t("revokeConfirm"))) {
                        revokeMutation.mutate(invitation.id);
                      }
                    }}
                  >
                    {t("revokeInvitation")}
                  </Button>
                </PermissionGate>
              </article>
            ))}
          </div>
        )}
      </section>

      {(statusMutation.isError ||
        roleMutation.isError ||
        revokeMutation.isError) && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(
            statusMutation.error ??
            roleMutation.error ??
            revokeMutation.error,
          )}
        </p>
      )}
    </div>
  );
}