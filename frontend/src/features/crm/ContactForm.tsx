import { useForm } from "react-hook-form";

import { zodResolver } from "@hookform/resolvers/zod";

import { z } from "zod";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";

import { translateApiError } from "@/lib/api/translate-error";

import type { Contact } from "@/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const schema = z.object({
  first_name: z.string().trim().min(1).max(100),
  last_name: z.string().trim().min(1).max(100),
  email: z.union([
    z.string().email(),
    z.literal(""),
  ]),
  phone: z.string().max(40),
  job_title: z.string().max(120),
  is_primary: z.boolean(),
});

type ContactFormData = z.infer<typeof schema>;

interface ContactFormProps {
  customerId: string;
  contact?: Contact;
  onSuccess: () => void;
}

export function ContactForm({
  customerId,
  contact,
  onSuccess,
}: ContactFormProps) {
  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: async (data: ContactFormData) => {
      const payload = {
        ...data,

        // Convert empty optional fields into explicit null values.
        email: data.email || null,
        phone: data.phone || null,
        job_title: data.job_title || null,
      };

      if (contact) {
        return api.patch(
          `/contacts/${contact.id}`,
          payload,
        );
      }

      return api.post(
        `/customers/${customerId}/contacts`,
        payload,
      );
    },

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["customer", customerId, "contacts"],
      });

      onSuccess();
    },
  });

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<ContactFormData>({
    resolver: zodResolver(schema),

    defaultValues: {
      first_name: contact?.first_name ?? "",
      last_name: contact?.last_name ?? "",
      email: contact?.email ?? "",
      phone: contact?.phone ?? "",
      job_title: contact?.job_title ?? "",
      is_primary: contact?.is_primary ?? false,
    },
  });

  return (
    <form
      className="space-y-4"
      onSubmit={handleSubmit((data) => mutation.mutate(data))}
    >
      <div className="form-field">
        <Label>{t("firstName")}</Label>

        <Input {...register("first_name")} />

        {errors.first_name && (
          <p className="text-sm text-destructive">
            {t("invalidName")}
          </p>
        )}
      </div>

      <div className="form-field">
        <Label>{t("lastName")}</Label>

        <Input {...register("last_name")} />
      </div>

      <div className="form-field">
        <Label>{t("email")}</Label>

        <Input
          type="email"
          {...register("email")}
        />
      </div>

      <div className="form-field">
        <Label>{t("phone")}</Label>

        <Input {...register("phone")} />
      </div>

      <div className="form-field">
        <Label>{t("jobTitle")}</Label>

        <Input {...register("job_title")} />
      </div>

      <label className="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          {...register("is_primary")}
        />

        {t("primaryContact")}
      </label>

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