import { useState } from "react";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";

import { api } from "@/lib/api/client";

import type { Deal, Customer, Page } from "@/types";

import { formatCurrency, formatDate } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { LoadingState } from "@/components/feedback/LoadingState";
import { ErrorState } from "@/components/feedback/ErrorState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { PermissionGate } from "@/components/common/PermissionGate";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import { DealForm } from "./DealForm";

import { useTranslation } from "react-i18next";

const stages = [
  "PROSPECTING",
  "QUALIFICATION",
  "PROPOSAL",
  "NEGOTIATION",
  "WON",
  "LOST",
] as const;

type DealStage = typeof stages[number];

/**
 * Mapa explícito: etapa del backend -> clave de traducción.
 * Evita depender de stage.toLowerCase(). Al tipar con Record<DealStage, string>,
 * si se añade una etapa a `stages` el build falla hasta que se agregue aquí.
 */
const dealStageTranslationKeys: Record<DealStage, string> = {
  PROSPECTING: "prospecting",
  QUALIFICATION: "qualification",
  PROPOSAL: "proposal",
  NEGOTIATION: "negotiation",
  WON: "won",
  LOST: "lost",
};

export function DealsPage() {
  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");

  // Oportunidad que se está editando (null = diálogo de edición cerrado).
  const [editingDeal, setEditingDeal] = useState<Deal | null>(null);

  // Oportunidad que se va a marcar como perdida (null = diálogo cerrado).
  const [lostDeal, setLostDeal] = useState<Deal | null>(null);

  // Motivo de pérdida escrito en el diálogo.
  const [lostReason, setLostReason] = useState("");

  const [form, setForm] = useState({
    customer_id: "",
    title: "",
    description: "",
    amount: "0",
    currency: "USD",
    expected_close_date: "",
  });

  const dealsQuery = useQuery({
    queryKey: ["deals", page, search],

    queryFn: async () => {
      const response = await api.get<Page<Deal>>(
        "/deals",
        {
          params: {
            page,
            page_size: 20,
            search: search || undefined,
            sort_by: "created_at",
            sort_order: "desc",
          },
        },
      );

      return response.data;
    },
  });

  // Clientes para el formulario de creación; se cargan al enfocar el select.
  const customersQuery = useQuery({
    queryKey: ["customers", "deal-form"],

    queryFn: async () => {
      const response = await api.get<Page<Customer>>(
        "/customers",
        {
          params: {
            page: 1,
            page_size: 100,
            status: "ACTIVE",
          },
        },
      );

      return response.data.items;
    },

    enabled: false,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.post("/deals", {
        ...form,
        amount: Number(form.amount),
        description: form.description || null,
        expected_close_date: form.expected_close_date || null,
      }),

    onSuccess: async () => {
      // Una oportunidad nueva también cambia las métricas del dashboard.
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["deals"],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard"],
        }),
      ]);

      setForm({
        customer_id: "",
        title: "",
        description: "",
        amount: "0",
        currency: "USD",
        expected_close_date: "",
      });
    },
  });

  // Cambio de etapa. lost_reason solo se envía al marcar una oportunidad
  // como perdida; en el resto de etapas se envía null.
  const stageMutation = useMutation({
    mutationFn: ({
      id,
      stage,
      lost_reason,
    }: {
      id: string;
      stage: DealStage;
      lost_reason?: string;
    }) =>
      api.post(`/deals/${id}/stage`, {
        stage,
        lost_reason: lost_reason ?? null,
      }),

    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["deals"],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard"],
        }),
      ]);

      // Si la transición venía del diálogo de pérdida, se cierra y se limpia.
      setLostDeal(null);
      setLostReason("");
    },
  });

  if (dealsQuery.isLoading) return <LoadingState />;

  if (dealsQuery.isError) {
    return (
      <ErrorState
        message={translateApiError(dealsQuery.error)}
        onRetry={() => void dealsQuery.refetch()}
      />
    );
  }

  // Tras descartar isLoading e isError, los datos están definidos.
  const result = dealsQuery.data!;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">{t("deals")}</h1>
      </div>

      <Input
        placeholder={t("searchDeals")}
        value={search}
        onChange={(event) => {
          setSearch(event.target.value);
          setPage(1);
        }}
        className="max-w-sm"
      />

      <PermissionGate permission="deal:create">
        <div className="surface space-y-4 p-5">
          <h2 className="font-semibold">{t("newDeal")}</h2>

          <select
            className="h-10 w-full rounded-md border bg-background px-3"
            value={form.customer_id}
            onChange={(e) =>
              setForm({ ...form, customer_id: e.target.value })
            }
            onFocus={() => void customersQuery.refetch()}
          >
            <option value="">{t("selectCustomer")}</option>

            {(customersQuery.data ?? []).map((customer) => (
              <option key={customer.id} value={customer.id}>
                {customer.name}
              </option>
            ))}
          </select>

          <Input
            placeholder={t("dealTitle")}
            value={form.title}
            onChange={(e) =>
              setForm({ ...form, title: e.target.value })
            }
            minLength={2}
            required
          />

          <div className="grid gap-3 sm:grid-cols-3">
            <Input
              type="number"
              min="0"
              step="0.01"
              value={form.amount}
              onChange={(e) =>
                setForm({ ...form, amount: e.target.value })
              }
            />

            <Input
              maxLength={3}
              value={form.currency}
              onChange={(e) =>
                setForm({
                  ...form,
                  currency: e.target.value.toUpperCase(),
                })
              }
            />

            <Input
              type="date"
              value={form.expected_close_date}
              onChange={(e) =>
                setForm({
                  ...form,
                  expected_close_date: e.target.value,
                })
              }
            />
          </div>

          <Button
            disabled={
              createMutation.isPending ||
              !form.customer_id ||
              form.title.trim().length < 2 ||
              Number(form.amount) < 0 ||
              !/^[A-Z]{3}$/.test(form.currency)
            }
            onClick={() => createMutation.mutate()}
          >
            {t("create")}
          </Button>

          {createMutation.isError && (
            <p role="alert" className="text-sm text-destructive">
              {translateApiError(createMutation.error)}
            </p>
          )}
        </div>
      </PermissionGate>

      {result.items.length === 0 ? (
        <EmptyState title={t("noDeals")} />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {result.items.map((deal) => (
            <article key={deal.id} className="surface space-y-4 p-5">
              <div className="flex items-start justify-between gap-3">
                <h3 className="font-semibold">{deal.title}</h3>

                {/* Etapa traducida con el mapa explícito */}
                <span className="rounded-full bg-secondary px-3 py-1 text-xs">
                  {t(dealStageTranslationKeys[deal.stage])}
                </span>
              </div>

              <p className="text-xl font-semibold tabular-nums">
                {formatCurrency(Number(deal.amount), deal.currency)}
              </p>

              <p className="text-sm text-muted-foreground">
                {t("expectedClose")}:{" "}
                {formatDate(deal.expected_close_date)}
              </p>

              <PermissionGate permission="deal:update">
                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setEditingDeal(deal)}
                  >
                    {t("edit")}
                  </Button>

                  {/* Select controlado: si se cancela el diálogo de pérdida,
                      vuelve a mostrar la etapa real de la oportunidad. */}
                  <select
                    className="h-10 min-w-0 flex-1 rounded-md border bg-background px-3"
                    value={deal.stage}
                    disabled={stageMutation.isPending}
                    onChange={(event) => {
                      const nextStage = event.target.value as DealStage;

                      // The backend requires a reason when an opportunity
                      // is lost.
                      if (nextStage === "LOST") {
                        // Descarta un error antiguo para que no aparezca
                        // dentro del diálogo al abrirlo.
                        stageMutation.reset();
                        setLostDeal(deal);
                        setLostReason("");
                        return;
                      }

                      stageMutation.mutate({
                        id: deal.id,
                        stage: nextStage,
                      });
                    }}
                  >
                    {stages.map((stage) => (
                      <option key={stage} value={stage}>
                        {t(dealStageTranslationKeys[stage])}
                      </option>
                    ))}
                  </select>
                </div>
              </PermissionGate>
            </article>
          ))}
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

      {/* Error de un cambio de etapa normal. Con el diálogo de pérdida
          abierto, el error se muestra dentro del diálogo y no aquí. */}
      {stageMutation.isError && !lostDeal && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(stageMutation.error)}
        </p>
      )}

      {/* Diálogo de edición de la oportunidad. */}
      <Dialog
        open={Boolean(editingDeal)}
        onOpenChange={(open) => {
          if (!open) {
            setEditingDeal(null);
          }
        }}
      >
        <DialogContent className="max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>
              {t("editDeal")}
            </DialogTitle>
          </DialogHeader>

          {/* key: recrea el formulario al cambiar de oportunidad, para no
              arrastrar los valores de la anterior. */}
          {editingDeal && (
            <DealForm
              key={editingDeal.id}
              deal={editingDeal}
              onSuccess={() => setEditingDeal(null)}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Diálogo para registrar el motivo de pérdida. */}
      <Dialog
        open={Boolean(lostDeal)}
        onOpenChange={(open) => {
          if (!open) {
            setLostDeal(null);
            setLostReason("");

            // Evita que un error del intento cancelado aparezca después
            // en la página.
            stageMutation.reset();
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {t("lossReason")}
            </DialogTitle>
          </DialogHeader>

          <Textarea
            value={lostReason}
            onChange={(event) => setLostReason(event.target.value)}
            maxLength={500}
            placeholder={t("lossReason")}
          />

          {stageMutation.isError && (
            <p role="alert" className="text-sm text-destructive">
              {translateApiError(stageMutation.error)}
            </p>
          )}

          <Button
            disabled={
              stageMutation.isPending ||
              lostReason.trim().length < 3
            }
            onClick={() => {
              if (!lostDeal) return;

              stageMutation.mutate({
                id: lostDeal.id,
                stage: "LOST",
                lost_reason: lostReason.trim(),
              });
            }}
          >
            {t("confirmLoss")}
          </Button>
        </DialogContent>
      </Dialog>
    </div>
  );
}