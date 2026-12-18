import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

import { useAuth } from "@/providers/AuthProvider";
import { translateApiError } from "@/lib/api/translate-error";

const schema = z.object({
  email: z.string().email(),
  password: z.string().min(1),
});

type FormData = z.infer<typeof schema>;

export function LoginPage() {
  const { t } = useTranslation("auth");

  const { login } = useAuth();

  const navigate = useNavigate();
  const location = useLocation();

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
      await login(data);

      const destination =
        (location.state as { from?: { pathname: string } })?.from
          ?.pathname ?? "/dashboard";

      navigate(destination, { replace: true });
    } catch (err) {
      setError(translateApiError(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("login")}</CardTitle>

        <p className="text-sm text-muted-foreground">
          WorkFlow SaaS
        </p>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
          <div className="form-field">
            <Label htmlFor="email">{t("email")}</Label>

            <Input
              id="email"
              type="email"
              autoComplete="email"
              {...register("email")}
            />

            {errors.email && (
              <p className="text-sm text-destructive">
                {t("invalidEmail")}
              </p>
            )}
          </div>

          <div className="form-field">
            <Label htmlFor="password">{t("password")}</Label>

            <Input
              id="password"
              type="password"
              autoComplete="current-password"
              {...register("password")}
            />

            {errors.password && (
              <p className="text-sm text-destructive">
                {t("required")}
              </p>
            )}
          </div>

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}

          <Button
            className="w-full"
            type="submit"
            disabled={submitting}
          >
            {submitting ? t("loading") : t("login")}
          </Button>

          <div className="flex justify-between text-sm">
            <Link
              to="/forgot-password"
              className="text-primary hover:underline"
            >
              {t("forgotPassword")}
            </Link>

            <Link
              to="/register"
              className="text-primary hover:underline"
            >
              {t("register")}
            </Link>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}