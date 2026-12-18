import { useForm } from "react-hook-form";

import { zodResolver } from "@hookform/resolvers/zod";

import { z } from "zod";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";

import { translateApiError } from "@/lib/api/translate-error";

import type {
  Customer,
  Deal,
  Page,
} from "@/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

// Validación del formulario. Los mensajes de error se muestran con claves
// de traducción en el JSX, no con textos fijos del esquema.
const schema = z.object({
  customer_id: z.string().uuid(),
  title: z.string().trim().min(2).max(200),
  description: z.string().max(5000),
  // coerce: los <input type="number"> entregan texto y aquí se convierte.
  amount: z.coerce.number().finite().min(0),
  // Código de divisa ISO de tres letras mayúsculas (USD, MXN...).
  currency: z.string().regex(/^[A-Z]{3}$/),
  expected_close_date: z.string(),
});

/**
 * Dos tipos distintos, porque z.coerce.number() acepta cualquier entrada:
 * - DealFormInput: lo que el formulario maneja mientras se escribe
 *   (amount es "unknown").
 * - DealFormData: lo que queda tras validar (amount ya es number).
 */
type DealFormInput = z.input<typeof schema>;
type DealFormData = z.output<typeof schema>;

interface DealFormProps {
  deal: Deal;
  onSuccess: () => void;
}

export function DealForm({
  deal,
  onSuccess,
}: DealFormProps) {
  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  // Clientes activos para el selector (los 100 primeros).
  const customersQuery = useQuery({
    queryKey: ["customers", "deal-editor"],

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
  });

  const mutation = useMutation({
    // Recibe los datos YA validados y convertidos (amount: number).
    mutationFn: async (data: DealFormData) => {
      return api.patch(
        `/deals/${deal.id}`,
        {
          ...data,

          // Cadenas vacías -> null para que el backend las trate como
          // "sin valor".
          description: data.description || null,

          expected_close_date:
            data.expected_close_date || null,
        },
      );
    },

    onSuccess: async () => {
      // Refresca el listado de oportunidades y las métricas del dashboard.
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["deals"],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard"],
        }),
      ]);

      onSuccess();
    },
  });

  // Los hooks deben ejecutarse siempre en el mismo orden: por eso useForm
  // va antes de los retornos anticipados de más abajo.
  //
  // Los tres genéricos son: entrada del formulario, contexto (sin usar) y
  // salida validada. Así handleSubmit entrega DealFormData al onSubmit.
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<DealFormInput, unknown, DealFormData>({
    resolver: zodResolver(schema),

    defaultValues: {
      customer_id: deal.customer_id,
      title: deal.title,
      description: deal.description ?? "",
      amount: Number(deal.amount),
      currency: deal.currency,
      expected_close_date:
        deal.expected_close_date ?? "",
    },
  });

  if (customersQuery.isLoading) {
    return <p>{t("loading")}</p>;
  }

  // Sin la lista de clientes no se puede editar la oportunidad de forma
  // segura, así que se muestra un mensaje traducido en lugar del formulario.
  if (customersQuery.isError) {
    return (
      <p role="alert" className="text-sm text-destructive">
        {t("formLoadError")}
      </p>
    );
  }

  return (
    <form
      className="space-y-4"
      // Sin genérico explícito: el tipo de "data" ya sale de useForm.
      onSubmit={handleSubmit((data) => mutation.mutate(data))}
    >
      <div className="form-field">
        <Label>{t("selectCustomer")}</Label>

        <select
          {...register("customer_id")}
          className="h-10 w-full rounded-md border bg-background px-3"
        >
          {customersQuery.data!.map((customer) => (
            <option key={customer.id} value={customer.id}>
              {customer.name}
            </option>
          ))}
        </select>

        {errors.customer_id && (
          <p className="text-sm text-destructive">
            {t("selectCustomer")}
          </p>
        )}
      </div>

      <div className="form-field">
        <Label>{t("dealTitle")}</Label>

        <Input {...register("title")} />

        {errors.title && (
          <p className="text-sm text-destructive">
            {t("invalidDealTitle")}
          </p>
        )}
      </div>

      <div className="form-field">
        <Label>{t("description")}</Label>

        <Textarea {...register("description")} />
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <div className="form-field">
          <Label>{t("amount")}</Label>

          <Input
            type="number"
            min="0"
            step="0.01"
            {...register("amount")}
          />
        </div>

        <div className="form-field">
          <Label>{t("currency")}</Label>

          <Input
            maxLength={3}
            {...register("currency")}
          />
        </div>
      </div>

      <div className="form-field">
        <Label>{t("expectedClose")}</Label>

        <Input
          type="date"
          {...register("expected_close_date")}
        />
      </div>

      {mutation.isError && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(mutation.error)}
        </p>
      )}

      <div className="flex justify-end">
        <Button
          type="submit"
          disabled={mutation.isPending}
        >
          {mutation.isPending ? t("saving") : t("save")}
        </Button>
      </div>
    </form>
  );
}