import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";

import { api } from "@/lib/api/client";
import { translateApiError } from "@/lib/api/translate-error";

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

const schema = z.object({
  password: z.string().min(12).max(128),
  confirmPassword: z.string(),
}).refine(
  (data) => data.password === data.confirmPassword,
  {
    path: ["confirmPassword"],
  },
);

export function ResetPasswordPage() {
  const { t } = useTranslation("auth");

  const [params] = useSearchParams();
  const navigate = useNavigate();

  const token = params.get("token");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const { register, handleSubmit } = useForm({
    resolver: zodResolver(schema),
  });

  async function onSubmit(data: {
    password: string;
    confirmPassword: string;
  }) {
    setError("");

    if (!token) {
      setError(t("invalidResetToken"));
      return;
    }

    try {
      await api.post("/auth/password-reset/confirm", {
        token,
        new_password: data.password,
      });

      setSuccess(true);
    } catch (err) {
      setError(translateApiError(err));
    }
  }

  if (!token) {
    return (
      <Card>
        <CardContent className="space-y-4 p-6">
          <p role="alert">{t("invalidResetToken")}</p>
          <Link to="/forgot-password">{t("forgotPassword")}</Link>
        </CardContent>
      </Card>
    );
  }

  if (success) {
    return (
      <Card>
        <CardContent className="space-y-4 p-6">
          <p role="status">{t("resetConfirmSuccess")}</p>

          <Button
            onClick={() => navigate("/login")}
            className="w-full"
          >
            {t("login")}
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("resetPassword")}</CardTitle>
      </CardHeader>

      <CardContent>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="form-field">
            <Label htmlFor="password">{t("password")}</Label>

            <Input
              id="password"
              type="password"
              autoComplete="new-password"
              {...register("password")}
            />
          </div>

          <div className="form-field">
            <Label htmlFor="confirmPassword">
              {t("confirmPassword")}
            </Label>

            <Input
              id="confirmPassword"
              type="password"
              autoComplete="new-password"
              {...register("confirmPassword")}
            />
          </div>

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}

          <Button type="submit" className="w-full">
            {t("save")}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}