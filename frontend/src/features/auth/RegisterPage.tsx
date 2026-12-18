import { useState } from "react";

import { Link, useNavigate } from "react-router-dom";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { useAuth } from "@/providers/AuthProvider";
import { translateApiError } from "@/lib/api/translate-error";

const schema = z.object({
  full_name: z.string().min(2).max(150),
  email: z.string().email(),
  password: z.string().min(12).max(128),
  confirm_password: z.string(),
}).refine(
  (data) => data.password === data.confirm_password,
  {
    path: ["confirm_password"],
    message: "passwordMismatch",
  },
);

type FormData = z.infer<typeof schema>;

export function RegisterPage() {
  const { t } = useTranslation("auth");

  const { register: createAccount } = useAuth();

  const navigate = useNavigate();

  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(schema),
  });

  async function onSubmit(data: FormData) {
    setError("");
    setSubmitting(true);

    try {
      await createAccount({
        full_name: data.full_name,
        email: data.email,
        password: data.password,
      });

      navigate("/login", {
        replace: true,
        state: { registered: true },
      });
    } catch (err) {
      setError(translateApiError(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("register")}</CardTitle>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="form-field">
            <Label htmlFor="full_name">{t("fullName")}</Label>

            <Input
              id="full_name"
              autoComplete="name"
              {...register("full_name")}
            />

            {errors.full_name && (
              <p className="text-sm text-destructive">
                {t("invalidName")}
              </p>
            )}
          </div>

          <div className="form-field">
            <Label htmlFor="email">{t("email")}</Label>

            <Input
              id="email"
              type="email"
              autoComplete="email"
              {...register("email")}
            />
          </div>

          <div className="form-field">
            <Label htmlFor="password">{t("password")}</Label>

            <Input
              id="password"
              type="password"
              autoComplete="new-password"
              {...register("password")}
            />

            {errors.password && (
              <p className="text-sm text-destructive">
                {t("passwordMinLength")}
              </p>
            )}
          </div>

          <div className="form-field">
            <Label htmlFor="confirm_password">
              {t("confirmPassword")}
            </Label>

            <Input
              id="confirm_password"
              type="password"
              autoComplete="new-password"
              {...register("confirm_password")}
            />

            {errors.confirm_password && (
              <p className="text-sm text-destructive">
                {t("passwordMismatch")}
              </p>
            )}
          </div>

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}

          <Button
            type="submit"
            className="w-full"
            disabled={submitting}
          >
            {t("register")}
          </Button>

          <p className="text-center text-sm text-muted-foreground">
            {t("hasAccount")}{" "}
            <Link to="/login" className="text-primary hover:underline">
              {t("login")}
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  );
}