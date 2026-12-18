import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { Link } from "react-router-dom";

import { Search, Plus, Archive } from "lucide-react";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";

import type {
  Customer,
  Page,
} from "@/types";

import { formatDate } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { LoadingState } from "@/components/feedback/LoadingState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorState } from "@/components/feedback/ErrorState";

import { PermissionGate } from "@/components/common/PermissionGate";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

import { CustomerForm } from "./CustomerForm";

export function CustomersPage() {
  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("ACTIVE");
  const [formOpen, setFormOpen] = useState(false);

  const customersQuery = useQuery({
    queryKey: ["customers", page, search, status],

    queryFn: async () => {
      const response = await api.get<Page<Customer>>(
        "/customers",
        {
          params: {
            page,
            page_size: 20,
            search: search || undefined,
            status: status === "ALL" ? undefined : status,
            sort_by: "created_at",
            sort_order: "desc",
          },
        },
      );

      return response.data;
    },
  });

  const archiveMutation = useMutation({
    mutationFn: (id: string) =>
      api.delete(`/customers/${id}`),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["customers"],
      });
    },
  });

  if (customersQuery.isLoading) return <LoadingState />;

  if (customersQuery.isError) {
    return (
      <ErrorState
        message={translateApiError(customersQuery.error)}
        onRetry={() => void customersQuery.refetch()}
      />
    );
  }

  const result = customersQuery.data!;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="page-title">{t("customers")}</h1>
        </div>

        <PermissionGate permission="customer:create">
          <Dialog open={formOpen} onOpenChange={setFormOpen}>
            <DialogTrigger render={<Button />}>
              <Plus className="mr-2 h-4 w-4" />
              {t("newCustomer")}
            </DialogTrigger>

            <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-xl">
              <DialogHeader>
                <DialogTitle>{t("newCustomer")}</DialogTitle>
              </DialogHeader>

              <CustomerForm
                onSuccess={() => setFormOpen(false)}
              />
            </DialogContent>
          </Dialog>
        </PermissionGate>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative min-w-0 flex-1 sm:max-w-sm">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />

          <Input
            className="pl-9"
            placeholder={t("searchCustomers")}
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
          />
        </div>

        <Select
          value={status}
          onValueChange={(value) => {
            if (value !== null) {
              setStatus(value);
              setPage(1);
            }
          }}
        >
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>

          <SelectContent>
            <SelectItem value="ALL">{t("allStatuses")}</SelectItem>
            <SelectItem value="ACTIVE">{t("active")}</SelectItem>
            <SelectItem value="INACTIVE">{t("inactive")}</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {result.items.length === 0 ? (
        <EmptyState
          title={t("noCustomers")}
          description={t("createFirstCustomer")}
        />
      ) : (
        <>
          <div className="surface overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>{t("customerName")}</TableHead>
                  <TableHead>{t("customerType")}</TableHead>
                  <TableHead>{t("email")}</TableHead>
                  <TableHead>{t("status")}</TableHead>
                  <TableHead>{t("date")}</TableHead>
                  <TableHead>{t("actions")}</TableHead>
                </TableRow>
              </TableHeader>

              <TableBody>
                {result.items.map((customer) => (
                  <TableRow key={customer.id}>
                    <TableCell className="font-medium">
                      <Link
                        to={`/crm/customers/${customer.id}`}
                        className="hover:text-primary hover:underline"
                      >
                        {customer.name}
                      </Link>
                    </TableCell>

                    <TableCell>
                      {customer.customer_type === "COMPANY"
                        ? t("company")
                        : t("individual")}
                    </TableCell>

                    <TableCell>
                      {customer.email ?? "—"}
                    </TableCell>

                    <TableCell>
                      <Badge
                        variant={
                          customer.status === "ACTIVE"
                            ? "default"
                            : "secondary"
                        }
                      >
                        {t(
                          customer.status === "ACTIVE"
                            ? "active"
                            : "inactive",
                        )}
                      </Badge>
                    </TableCell>

                    <TableCell>
                      {formatDate(customer.created_at)}
                    </TableCell>

                    <TableCell>
                      <PermissionGate permission="customer:delete">
                        <Button
                          size="icon"
                          variant="ghost"
                          disabled={archiveMutation.isPending}
                          aria-label={t("archive")}
                          onClick={() => {
                            if (window.confirm(t("archiveConfirm"))) {
                              archiveMutation.mutate(customer.id);
                            }
                          }}
                        >
                          <Archive className="h-4 w-4" />
                        </Button>
                      </PermissionGate>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          <div className="flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              {t("total")}: {result.pagination.total}
            </p>

            <div className="flex gap-2">
              <Button
                variant="outline"
                disabled={page <= 1}
                onClick={() => setPage((current) => current - 1)}
              >
                {t("previous")}
              </Button>

              <Button
                variant="outline"
                disabled={page >= result.pagination.total_pages}
                onClick={() => setPage((current) => current + 1)}
              >
                {t("next")}
              </Button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}