import type { ElementType } from "react";

import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import {
  Users,
  BriefcaseBusiness,
  CheckSquare,
  Trophy,
} from "lucide-react";

import { api } from "@/lib/api/client";

import type {
  Page,
  Customer,
  Task,
  DealMetrics,
} from "@/types";

import { formatCurrency, formatNumber } from "@/lib/utils/formatters";

import { LoadingState } from "@/components/feedback/LoadingState";
import { ErrorState } from "@/components/feedback/ErrorState";

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface MetricCardProps {
  title: string;
  value: string;
  // Importado como tipo desde "react" en lugar de usar el global React.
  icon: ElementType;
}

function MetricCard({
  title,
  value,
  icon: Icon,
}: MetricCardProps) {
  return (
    <Card>
      <CardContent className="flex items-center justify-between p-5">
        <div>
          <p className="text-sm text-muted-foreground">{title}</p>
          <p className="mt-2 text-2xl font-semibold">{value}</p>
        </div>

        <div className="rounded-lg bg-primary/10 p-3">
          <Icon className="h-6 w-6 text-primary" />
        </div>
      </CardContent>
    </Card>
  );
}

export function DashboardPage() {
  const { t } = useTranslation("dashboard");

  // Total de clientes activos. page_size = 1 porque solo se necesita
  // pagination.total, no la lista.
  const customersQuery = useQuery({
    queryKey: ["dashboard", "customers"],
    queryFn: async () => {
      const response = await api.get<Page<Customer>>(
        "/customers",
        {
          params: {
            page: 1,
            page_size: 1,
            status: "ACTIVE",
          },
        },
      );

      return response.data;
    },
  });

  // Métricas de oportunidades (abiertas, ganadas e importe por divisa).
  const metricsQuery = useQuery({
    queryKey: ["dashboard", "deal-metrics"],
    queryFn: async () => {
      const response = await api.get<DealMetrics>(
        "/deals/metrics",
      );

      return response.data;
    },
  });

  // Total de tareas del usuario; igual que en clientes, solo importa el total.
  const tasksQuery = useQuery({
    queryKey: ["dashboard", "my-tasks"],
    queryFn: async () => {
      const response = await api.get<Page<Task>>(
        "/tasks/mine",
        {
          params: {
            page: 1,
            page_size: 1,
          },
        },
      );

      return response.data;
    },
  });

  const isLoading =
    customersQuery.isLoading ||
    metricsQuery.isLoading ||
    tasksQuery.isLoading;

  if (isLoading) return <LoadingState />;

  // Si falla cualquiera de las tres consultas no se muestra un dashboard
  // parcial, para no enseñar métricas incompletas como si fueran correctas.
  if (
    customersQuery.isError ||
    metricsQuery.isError ||
    tasksQuery.isError
  ) {
    return (
      <ErrorState
        message={t("loadError")}
      />
    );
  }

  // Tras descartar isLoading e isError, los datos están definidos.
  const metrics = metricsQuery.data!;

  return (
    <div className="space-y-8">
      <div>
        <h1 className="page-title">{t("title")}</h1>
        <p className="page-description">{t("subtitle")}</p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title={t("customers")}
          value={formatNumber(
            customersQuery.data!.pagination.total,
          )}
          icon={Users}
        />

        <MetricCard
          title={t("openDeals")}
          value={formatNumber(metrics.open_count)}
          icon={BriefcaseBusiness}
        />

        <MetricCard
          title={t("wonDeals")}
          value={formatNumber(metrics.won_count)}
          icon={Trophy}
        />

        <MetricCard
          title={t("myTasks")}
          value={formatNumber(
            tasksQuery.data!.pagination.total,
          )}
          icon={CheckSquare}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("openPipeline")}</CardTitle>
        </CardHeader>

        <CardContent className="space-y-4">
          {metrics.open_amount_by_currency.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              {/* Antes era un texto fijo en inglés */}
              {t("noOpenDeals")}
            </p>
          ) : (
            metrics.open_amount_by_currency.map((item) => (
              <div
                key={item.currency}
                className="flex items-center justify-between border-b pb-3 last:border-0"
              >
                <span className="text-sm text-muted-foreground">
                  {item.currency}
                </span>

                <span className="font-semibold tabular-nums">
                  {formatCurrency(
                    Number(item.amount),
                    item.currency,
                  )}
                </span>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}