import { useState } from "react";
import { Link } from "react-router-dom";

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
  email: z.string().email(),
});

export function ForgotPasswordPage() {
  const { t } = useTranslation("auth");

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const {
    register,
    handleSubmit,
  } = useForm({
    resolver: zodResolver(schema),
  });

  async function onSubmit(data: { email: string }) {
    setError("");
    setMessage("");

    try {
      await api.post("/auth/password-reset/request", data);

      setMessage(t("resetRequestSuccess"));
    } catch (err) {
      setError(translateApiError(err));
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{t("forgotPassword")}</CardTitle>
      </CardHeader>

      <CardContent>
        <form
          onSubmit={handleSubmit(onSubmit)}
          className="space-y-5"
        >
          <div className="form-field">
            <Label htmlFor="email">{t("email")}</Label>

            <Input
              id="email"
              type="email"
              {...register("email")}
            />
          </div>

          {message && (
            <p role="status" className="text-sm text-green-600">
              {message}
            </p>
          )}

          {error && (
            <p role="alert" className="text-sm text-destructive">
              {error}
            </p>
          )}

          <Button type="submit" className="w-full">
            {t("resetPassword")}
          </Button>

          <Link to="/login" className="block text-center text-sm text-primary">
            {t("login")}
          </Link>
        </form>
      </CardContent>
    </Card>
  );
}