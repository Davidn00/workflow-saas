    import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { api } from "@/lib/api/client";

import { useOrganization } from "@/providers/OrganizationProvider";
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

export function OnboardingPage() {
  const { t } = useTranslation("organizations");

  const navigate = useNavigate();

  const { refreshOrganizations } = useOrganization();

  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function createOrganization(
    event: React.FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      // The backend assigns the initial OWNER membership.
      await api.post("/organizations", { name });

      await refreshOrganizations();

      navigate("/dashboard", { replace: true });
    } catch (err) {
      setError(translateApiError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-5">
      <Card className="w-full max-w-lg">
        <CardHeader>
          <CardTitle>{t("createOrganization")}</CardTitle>
          <p className="text-sm text-muted-foreground">
            {t("organizationDescription")}
          </p>
        </CardHeader>

        <CardContent>
          <form onSubmit={createOrganization} className="space-y-5">
            <div className="form-field">
              <Label htmlFor="organization-name">
                {t("organizationName")}
              </Label>

              <Input
                id="organization-name"
                value={name}
                onChange={(event) => setName(event.target.value)}
                minLength={2}
                maxLength={150}
                required
              />
            </div>

            {error && (
              <p role="alert" className="text-sm text-destructive">
                {error}
              </p>
            )}

            <Button
              type="submit"
              className="w-full"
              disabled={loading || name.trim().length < 2}
            >
              {loading ? t("creating") : t("createOrganization")}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}