import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";
import { translateApiError } from "@/lib/api/translate-error";

import type { CustomerInput } from "@/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

interface CustomerFormProps {
  customer?: CustomerInput & { id: string };
  onSuccess: () => void;
}

const schema = z.object({
  name: z.string().min(2).max(200),
  customer_type: z.enum(["COMPANY", "PERSON"]),
  status: z.enum(["ACTIVE", "INACTIVE"]),
  email: z.union([z.string().email(), z.literal("")]),
  phone: z.string().max(40),
  industry: z.string().max(100),
  website: z.string().max(255),
  description: z.string().max(5000),
});

type FormData = z.infer<typeof schema>;

export function CustomerForm({
  customer,
  onSuccess,
}: CustomerFormProps) {
  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: async (data: FormData) => {
      const payload = {
        ...data,
        email: data.email || null,
        phone: data.phone || null,
        industry: data.industry || null,
        website: data.website || null,
        description: data.description || null,
      };

      if (customer?.id) {
        return api.patch(`/customers/${customer.id}`, payload);
      }

      return api.post("/customers", payload);
    },

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["customers"],
      });

      onSuccess();
    },
  });

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),

    defaultValues: {
      name: customer?.name ?? "",
      customer_type: customer?.customer_type ?? "COMPANY",
      status: customer?.status ?? "ACTIVE",
      email: customer?.email ?? "",
      phone: customer?.phone ?? "",
      industry: customer?.industry ?? "",
      website: customer?.website ?? "",
      description: customer?.description ?? "",
    },
  });

  return (
    <form
      onSubmit={handleSubmit((data) => mutation.mutate(data))}
      className="space-y-4"
    >
      <div className="form-field">
        <Label>{t("customerName")}</Label>
        <Input {...register("name")} />

        {errors.name && (
          <p className="text-sm text-destructive">
            {t("invalidCustomerName")}
          </p>
        )}
      </div>

      <div className="form-field">
        <Label>{t("customerType")}</Label>

        <select
          {...register("customer_type")}
          className="h-10 w-full rounded-md border bg-background px-3"
        >
          <option value="COMPANY">{t("company")}</option>
          <option value="PERSON">{t("individual")}</option>
        </select>
      </div>

      <div className="form-field">
        <Label>{t("status")}</Label>

        <select
          {...register("status")}
          className="h-10 w-full rounded-md border bg-background px-3"
        >
          <option value="ACTIVE">{t("active")}</option>
          <option value="INACTIVE">{t("inactive")}</option>
        </select>
      </div>

      <div className="form-field">
        <Label>{t("email")}</Label>
        <Input type="email" {...register("email")} />
      </div>

      <div className="form-field">
        <Label>{t("phone")}</Label>
        <Input {...register("phone")} />
      </div>

      <div className="form-field">
        <Label>{t("industry")}</Label>
        <Input {...register("industry")} />
      </div>

      <div className="form-field">
        <Label>{t("website")}</Label>
        <Input {...register("website")} />
      </div>

      <div className="form-field">
        <Label>{t("description")}</Label>
        <Textarea {...register("description")} />
      </div>

      {mutation.isError && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(mutation.error)}
        </p>
      )}

      <div className="flex justify-end gap-2">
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