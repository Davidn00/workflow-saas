import { useState } from "react";

import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api/client";

import type {
  AuditEvent,
  Page,
} from "@/types";

import { formatDateTime } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { LoadingState } from "@/components/feedback/LoadingState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorState } from "@/components/feedback/ErrorState";

import { useTranslation } from "react-i18next";

import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

export function AuditPage() {
  const { t } = useTranslation("admin");

  const [page, setPage] = useState(1);
  const [action, setAction] = useState("");

  const auditQuery = useQuery({
    queryKey: ["audit", page, action],

    queryFn: async () => {
      const response = await api.get<{
        items: AuditEvent[];
        pagination: Page<AuditEvent>["pagination"];
      }>("/audit/events", {
        params: {
          page,
          page_size: 20,
          action: action || undefined,
        },
      });

      return response.data;
    },
  });

  if (auditQuery.isLoading) return <LoadingState />;

  if (auditQuery.isError) {
    return (
      <ErrorState
        message={translateApiError(auditQuery.error)}
        onRetry={() => void auditQuery.refetch()}
      />
    );
  }

  const result = auditQuery.data!;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">{t("audit")}</h1>
      </div>

      <Input
        className="max-w-sm"
        placeholder={t("filterAction")}
        value={action}
        onChange={(e) => {
          setAction(e.target.value);
          setPage(1);
        }}
      />

      {result.items.length === 0 ? (
        <EmptyState title={t("noAuditEvents")} />
      ) : (
        <div className="surface overflow-x-auto">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("date")}</TableHead>
                <TableHead>{t("actor")}</TableHead>
                <TableHead>{t("auditAction")}</TableHead>
                <TableHead>{t("resource")}</TableHead>
                <TableHead>{t("outcome")}</TableHead>
              </TableRow>
            </TableHeader>

            <TableBody>
              {result.items.map((event) => (
                <TableRow key={event.id}>
                  <TableCell>
                    {formatDateTime(event.created_at)}
                  </TableCell>

                  <TableCell>
                    {event.actor_user_id?.slice(0, 8) ?? t("systemActor", { ns: "common" })}
                  </TableCell>

                  <TableCell>{event.action}</TableCell>

                  <TableCell>
                    {event.resource_type}
                  </TableCell>

                  <TableCell>
                    <Badge
                      variant={
                        event.outcome === "SUCCESS"
                          ? "default"
                          : "destructive"
                      }
                    >
                      {t(
                        event.outcome === "SUCCESS"
                          ? "successful"
                          : "failed",
                      )}
                    </Badge>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}

      <div className="flex justify-between">
        <Button
          variant="outline"
          disabled={page <= 1}
          onClick={() => setPage((value) => value - 1)}
        >
          {t("previous")}
        </Button>

        <Button
          variant="outline"
          disabled={page >= result.pagination.total_pages}
          onClick={() => setPage((value) => value + 1)}
        >
          {t("next")}
        </Button>
      </div>
    </div>
  );
}