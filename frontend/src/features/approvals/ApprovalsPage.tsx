import { useRef, useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "@/lib/api/client";

import type {
  Approval,
  ApprovalDetail,
} from "@/types";

import { formatDateTime } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { useTranslation } from "react-i18next";

import { LoadingState } from "@/components/feedback/LoadingState";
import { ErrorState } from "@/components/feedback/ErrorState";
import { EmptyState } from "@/components/feedback/EmptyState";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { PermissionGate } from "@/components/common/PermissionGate";

interface Workflow {
  id: string;
  name: string;
  status: string;
}

interface WorkflowVersion {
  id: string;
  workflow_id: string;
  version_number: number;
  published_at: string;
}

// Tipos derivados de ApprovalDetail para que los mapas sigan al tipo real.
type ApprovalStepStatus = ApprovalDetail["steps"][number]["status"];
type ApprovalDecisionType = ApprovalDetail["decisions"][number]["decision"];

/**
 * Mapa explícito: estado de la solicitud -> clave de traducción.
 * Evita depender de status.toLowerCase().
 */
const approvalStatusKeys: Record<Approval["status"], string> = {
  PENDING: "pending",
  APPROVED: "approved",
  REJECTED: "rejected",
  CANCELLED: "cancelled",
};

/**
 * Mapa explícito: estado de cada paso -> clave de traducción.
 * SKIPPED aparece cuando la condición de un paso no se cumple.
 */
const approvalStepStatusKeys: Record<ApprovalStepStatus, string> = {
  PENDING: "pending",
  APPROVED: "approved",
  REJECTED: "rejected",
  SKIPPED: "skipped",
};

/**
 * Mapa explícito: decisión tomada -> clave de traducción.
 */
const approvalDecisionKeys: Record<ApprovalDecisionType, string> = {
  APPROVED: "approved",
  REJECTED: "rejected",
};

/**
 * Estados disponibles en los botones de filtro, en el orden en que se
 * muestran. Tipado con Approval["status"][] para que coincida con el mapa.
 */
const approvalStatusOptions: Approval["status"][] = [
  "PENDING",
  "APPROVED",
  "REJECTED",
  "CANCELLED",
];

export function ApprovalsPage() {
  const { t } = useTranslation("approvals");

  const queryClient = useQueryClient();

  const [status, setStatus] = useState<Approval["status"]>("PENDING");

  const [selected, setSelected] = useState<ApprovalDetail | null>(null);

  // Workflow elegido en el primer selector. Es independiente de
  // form.workflow_version_id, que guarda solo la VERSIÓN elegida.
  const [selectedWorkflowId, setSelectedWorkflowId] = useState("");

  const [form, setForm] = useState({
    workflow_version_id: "",
    title: "",
    description: "",
  });

  // Comentario de la decisión (aprobar o rechazar).
  const [comment, setComment] = useState("");

  // Motivo de cancelación de la solicitud seleccionada.
  const [cancellationReason, setCancellationReason] = useState("");

  // Versiones del workflow elegido.
  const [versions, setVersions] = useState<WorkflowVersion[]>([]);

  // Identifica la última petición de versiones. Si el usuario cambia de
  // workflow antes de que llegue la respuesta anterior, esa respuesta se
  // descarta en lugar de sobrescribir las versiones del workflow actual.
  const versionsRequestRef = useRef(0);

  const workflowsQuery = useQuery({
    queryKey: ["workflows"],

    queryFn: async () => {
      const response = await api.get<Workflow[]>("/workflows");

      return response.data.filter(
        (workflow) => workflow.status === "PUBLISHED",
      );
    },
  });

  const approvalsQuery = useQuery({
    queryKey: ["approvals", status],

    queryFn: async () => {
      const response = await api.get<Approval[]>("/approvals", {
        params: { status },
      });

      return response.data;
    },
  });

  // Solo pide las versiones; quien la llama decide si aplica el resultado.
  async function loadVersions(workflowId: string) {
    const response = await api.get<WorkflowVersion[]>(
      `/workflows/${workflowId}/versions`,
    );

    return response.data;
  }

  const createMutation = useMutation({
    mutationFn: () =>
      api.post("/approvals", {
        workflow_version_id: form.workflow_version_id,
        title: form.title,
        description: form.description || null,
        payload: {},
      }),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["approvals"],
      });

      // Se reinicia el formulario completo: workflow, versiones y campos.
      versionsRequestRef.current += 1;
      setSelectedWorkflowId("");
      setVersions([]);

      setForm({
        workflow_version_id: "",
        title: "",
        description: "",
      });
    },
  });

  const decisionMutation = useMutation({
    mutationFn: ({
      approval,
      decision,
    }: {
      approval: ApprovalDetail;
      decision: "APPROVED" | "REJECTED";
    }) =>
      api.post<ApprovalDetail>(
        `/approvals/${approval.id}/decision`,
        {
          decision,
          comment: comment || null,
          // Control de concurrencia optimista.
          expected_version: approval.version,
        },
      ),

    onSuccess: async (response) => {
      setSelected(response.data);

      setComment("");

      await queryClient.invalidateQueries({
        queryKey: ["approvals"],
      });
    },
  });

  // Cancelación de una solicitud pendiente. El backend exige reason
  // (3 a 2000 caracteres) y expected_version, y rechaza cualquier otro campo.
  const cancelMutation = useMutation({
    mutationFn: async (approval: ApprovalDetail) => {
      return api.post<ApprovalDetail>(
        `/approvals/${approval.id}/cancel`,
        {
          reason: cancellationReason.trim(),
          expected_version: approval.version,
        },
      );
    },

    onSuccess: async (response) => {
      // La respuesta trae la solicitud ya cancelada y con su versión nueva.
      setSelected(response.data);

      setCancellationReason("");

      await queryClient.invalidateQueries({
        queryKey: ["approvals"],
      });
    },
  });

  /**
   * Cambia la solicitud seleccionada (o la deselecciona con null).
   *
   * Al pasar a OTRA solicitud se limpian los textos escritos y los errores
   * de las mutaciones: sin esto, el motivo de cancelación escrito para una
   * solicitud podría enviarse al cancelar otra. Si se vuelve a abrir la misma
   * solicitud, solo se refresca el detalle y se conserva lo escrito.
   */
  function changeSelection(next: ApprovalDetail | null) {
    const sameApproval =
      next !== null && next.id === selected?.id;

    setSelected(next);

    if (!sameApproval) {
      setComment("");
      setCancellationReason("");

      decisionMutation.reset();
      cancelMutation.reset();
    }
  }

  async function openApproval(approvalId: string) {
    try {
      const response = await api.get<ApprovalDetail>(
        `/approvals/${approvalId}`,
      );

      changeSelection(response.data);
    } catch (error) {
      console.error("Unable to load approval details.", error);
    }
  }

  if (approvalsQuery.isLoading || workflowsQuery.isLoading) {
    return <LoadingState />;
  }

  if (approvalsQuery.isError || workflowsQuery.isError) {
    return (
      <ErrorState
        message={translateApiError(
          approvalsQuery.error ?? workflowsQuery.error,
        )}
      />
    );
  }

  // Cualquier operación sobre la solicitud abierta usa el mismo
  // expected_version, así que no deben ejecutarse a la vez.
  const actionPending =
    decisionMutation.isPending || cancelMutation.isPending;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">{t("title")}</h1>
      </div>

      <PermissionGate permission="approval:create">
        <div className="surface space-y-4 p-5">
          <h2 className="font-semibold">{t("newRequest")}</h2>

          {/* Selector de workflow: usa su propio estado. */}
          <select
            className="h-10 w-full rounded-md border bg-background px-3"
            value={selectedWorkflowId}
            onChange={async (event) => {
              const workflowId = event.target.value;

              setSelectedWorkflowId(workflowId);

              // Al cambiar de workflow, la versión anterior deja de ser
              // válida.
              setForm((current) => ({
                ...current,
                workflow_version_id: "",
              }));

              setVersions([]);

              // Cada cambio invalida cualquier petición anterior en curso.
              const requestId = ++versionsRequestRef.current;

              if (!workflowId) {
                return;
              }

              try {
                const loadedVersions = await loadVersions(workflowId);

                // Si mientras tanto se eligió otro workflow, se descarta.
                if (requestId !== versionsRequestRef.current) {
                  return;
                }

                setVersions(loadedVersions);
              } catch (error) {
                console.error(
                  "Unable to load workflow versions.",
                  error,
                );
              }
            }}
          >
            <option value="">
              {t("selectWorkflow")}
            </option>

            {workflowsQuery.data!.map((workflow) => (
              <option key={workflow.id} value={workflow.id}>
                {workflow.name}
              </option>
            ))}
          </select>

          {/* Selector de versión: form.workflow_version_id guarda solo la
              versión publicada elegida. */}
          <select
            className="h-10 w-full rounded-md border bg-background px-3"
            value={form.workflow_version_id}
            onChange={(event) =>
              setForm((current) => ({
                ...current,
                workflow_version_id: event.target.value,
              }))
            }
          >
            <option value="">
              {t("selectVersion")}
            </option>

            {versions.map((version) => (
              <option key={version.id} value={version.id}>
                v{version.version_number}
              </option>
            ))}
          </select>

          <Input
            placeholder={t("requestTitle")}
            value={form.title}
            onChange={(e) =>
              setForm({ ...form, title: e.target.value })
            }
            minLength={3}
            maxLength={200}
          />

          <Textarea
            placeholder={t("description")}
            value={form.description}
            onChange={(e) =>
              setForm({ ...form, description: e.target.value })
            }
          />

          <Button
            disabled={
              createMutation.isPending ||
              !form.workflow_version_id ||
              form.title.trim().length < 3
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

      <div className="flex flex-wrap gap-2">
        {approvalStatusOptions.map((value) => (
          <Button
            key={value}
            size="sm"
            variant={status === value ? "default" : "outline"}
            onClick={() => {
              setStatus(value);
              changeSelection(null);
            }}
          >
            {/* Texto traducido con el mapa explícito */}
            {t(approvalStatusKeys[value])}
          </Button>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <div className="space-y-3">
          {approvalsQuery.data!.length === 0 ? (
            <EmptyState title={t("noApprovals")} />
          ) : (
            approvalsQuery.data!.map((approval) => (
              <button
                key={approval.id}
                onClick={() => void openApproval(approval.id)}
                className="surface block w-full p-4 text-left transition-colors hover:bg-accent/40"
              >
                <div className="flex items-center justify-between gap-3">
                  <span className="font-medium">
                    {approval.title}
                  </span>

                  <Badge variant="secondary">
                    {t(approvalStatusKeys[approval.status])}
                  </Badge>
                </div>

                <p className="mt-2 text-xs text-muted-foreground">
                  {formatDateTime(approval.created_at)}
                </p>
              </button>
            ))
          )}
        </div>

        <div className="surface min-w-0 space-y-5 p-5">
          {!selected ? (
            <EmptyState title={t("selectApproval")} />
          ) : (
            <>
              <div>
                <h2 className="text-lg font-semibold">
                  {selected.title}
                </h2>

                <p className="mt-1 text-sm text-muted-foreground">
                  {selected.description}
                </p>

                {/* Estado traducido con el mapa explícito */}
                <Badge className="mt-3" variant="secondary">
                  {t(approvalStatusKeys[selected.status])}
                </Badge>
              </div>

              <div>
                <h3 className="mb-3 font-medium">{t("steps")}</h3>

                <div className="space-y-3">
                  {selected.steps.map((step) => (
                    <div key={step.id} className="rounded-lg border p-3">
                      <p className="font-medium">{step.name}</p>

                      <p className="text-xs text-muted-foreground">
                        {t("approver")}: {step.approver_user_id.slice(0, 8)}
                      </p>

                      <p className="text-xs text-muted-foreground">
                        {t(approvalStepStatusKeys[step.status])}
                      </p>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h3 className="mb-3 font-medium">{t("decisions")}</h3>

                {selected.decisions.map((decision) => (
                  <div key={decision.id} className="border-b py-2">
                    <p className="text-sm font-medium">
                      {t(approvalDecisionKeys[decision.decision])}
                    </p>

                    <p className="text-sm text-muted-foreground">
                      {decision.comment}
                    </p>

                    <p className="text-xs text-muted-foreground">
                      {formatDateTime(decision.created_at)}
                    </p>
                  </div>
                ))}
              </div>

              {selected.status === "PENDING" && (
                <PermissionGate permission="approval:decide">
                  <div className="space-y-3 border-t pt-4">
                    <Textarea
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                      placeholder={t("comment")}
                      maxLength={5000}
                    />

                    <div className="flex flex-wrap gap-2">
                      <Button
                        disabled={actionPending}
                        onClick={() =>
                          decisionMutation.mutate({
                            approval: selected,
                            decision: "APPROVED",
                          })
                        }
                      >
                        {t("approve")}
                      </Button>

                      <Button
                        variant="destructive"
                        disabled={actionPending}
                        onClick={() =>
                          decisionMutation.mutate({
                            approval: selected,
                            decision: "REJECTED",
                          })
                        }
                      >
                        {t("reject")}
                      </Button>
                    </div>
                  </div>
                </PermissionGate>
              )}

              {/* Cancelación: solo para solicitudes pendientes y con permiso.
                  El backend valida de nuevo el permiso y la versión. */}
              {selected.status === "PENDING" && (
                <PermissionGate permission="approval:cancel">
                  <div className="space-y-3 border-t pt-4">
                    <h3 className="font-medium">
                      {t("cancelRequest")}
                    </h3>

                    <Textarea
                      value={cancellationReason}
                      onChange={(event) =>
                        setCancellationReason(event.target.value)
                      }
                      placeholder={t("cancellationReason")}
                      minLength={3}
                      maxLength={2000}
                    />

                    <Button
                      variant="destructive"
                      disabled={
                        actionPending ||
                        cancellationReason.trim().length < 3
                      }
                      onClick={() => cancelMutation.mutate(selected)}
                    >
                      {cancelMutation.isPending
                        ? t("loading")
                        : t("confirmCancellation")}
                    </Button>
                  </div>
                </PermissionGate>
              )}

              {/* Confirmación de la cancelación. Se borra al abrir otra
                  solicitud (changeSelection reinicia la mutación). */}
              {cancelMutation.isSuccess && (
                <p role="status" className="text-sm text-muted-foreground">
                  {t("approvalCancelled")}
                </p>
              )}

              {decisionMutation.isError && (
                <p role="alert" className="text-sm text-destructive">
                  {translateApiError(decisionMutation.error)}
                </p>
              )}

              {cancelMutation.isError && (
                <p role="alert" className="text-sm text-destructive">
                  {translateApiError(cancelMutation.error)}
                </p>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}