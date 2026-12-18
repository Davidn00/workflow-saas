import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";

import { translateApiError } from "@/lib/api/translate-error";

import { formatDateTime } from "@/lib/utils/formatters";

import type {
  Task,
  TaskComment,
} from "@/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

import { PermissionGate } from "@/components/common/PermissionGate";

interface TaskHistoryItem {
  id: string;
  action: string;
  changes: Record<string, unknown> | null;
  created_at: string;
}

interface TaskActivityProps {
  task: Task;
}

/**
 * Comentarios e historial de una tarea.
 *
 * Los permisos de lectura y escritura están separados:
 * - Leer comentarios lo decide quien monta este componente
 *   (task:comment:read, en TasksPage).
 * - Escribir comentarios: task:comment:create (formulario de abajo).
 * - Ver el historial: task:history:read (botón y contenido).
 *
 * Estos gates solo controlan lo que se muestra; el backend debe validar los
 * mismos permisos en cada endpoint.
 */
export function TaskActivity({
  task,
}: TaskActivityProps) {
  const { t } = useTranslation("tasks");

  const queryClient = useQueryClient();

  const [comment, setComment] = useState("");

  const [showHistory, setShowHistory] = useState(false);

  const commentsQuery = useQuery({
    queryKey: ["task-comments", task.id],

    queryFn: async () => {
      const response = await api.get<TaskComment[]>(
        `/tasks/${task.id}/comments`,
      );

      return response.data;
    },

    enabled: true,
  });

  // El historial solo se pide cuando se abre el panel. Ese panel solo es
  // accesible con task:history:read, porque el botón está dentro del gate.
  const historyQuery = useQuery({
    queryKey: ["task-history", task.id],

    queryFn: async () => {
      const response = await api.get<TaskHistoryItem[]>(
        `/tasks/${task.id}/history`,
      );

      return response.data;
    },

    enabled: showHistory,
  });

  const commentMutation = useMutation({
    mutationFn: () =>
      api.post(
        `/tasks/${task.id}/comments`,
        {
          body: comment.trim(),
        },
      ),

    onSuccess: async () => {
      setComment("");

      await queryClient.invalidateQueries({
        queryKey: ["task-comments", task.id],
      });
    },
  });

  return (
    <div className="space-y-4 border-t pt-4">
      <h4 className="font-medium">
        {t("comments")}
      </h4>

      {commentsQuery.isLoading && (
        <p className="text-sm text-muted-foreground">
          {t("loading")}
        </p>
      )}

      {commentsQuery.isError && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(commentsQuery.error)}
        </p>
      )}

      {commentsQuery.data?.map((item) => (
        <article
          key={item.id}
          className="rounded-md bg-muted/50 p-3"
        >
          <p className="whitespace-pre-wrap text-sm">
            {item.body}
          </p>

          <p className="mt-2 text-xs text-muted-foreground">
            {formatDateTime(item.created_at)}
          </p>
        </article>
      ))}

      {/* Escribir comentarios requiere task:comment:create. El error de la
          mutación va dentro del gate porque solo puede producirse desde
          este formulario. */}
      <PermissionGate permission="task:comment:create">
        <form
          className="flex gap-2"
          onSubmit={(event) => {
            event.preventDefault();

            if (comment.trim()) {
              commentMutation.mutate();
            }
          }}
        >
          <Input
            value={comment}
            onChange={(event) => setComment(event.target.value)}
            placeholder={t("addComment")}
            maxLength={5000}
          />

          <Button
            type="submit"
            disabled={
              commentMutation.isPending ||
              !comment.trim()
            }
          >
            {t("send")}
          </Button>
        </form>

        {commentMutation.isError && (
          <p role="alert" className="text-sm text-destructive">
            {translateApiError(commentMutation.error)}
          </p>
        )}
      </PermissionGate>

      {/* El bloque completo del historial, incluido el borde superior, queda
          dentro del gate para que sin permiso no se dibuje una línea vacía. */}
      <PermissionGate permission="task:history:read">
        <div className="border-t pt-3">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setShowHistory((value) => !value)}
          >
            {showHistory
              ? t("hideHistory")
              : t("history")}
          </Button>

          {showHistory && (
            <div className="mt-3 space-y-3">
              {historyQuery.isLoading && (
                <p className="text-sm text-muted-foreground">
                  {t("loading")}
                </p>
              )}

              {historyQuery.isError && (
                <p role="alert" className="text-sm text-destructive">
                  {translateApiError(historyQuery.error)}
                </p>
              )}

              {historyQuery.data?.map((item) => (
                <article
                  key={item.id}
                  className="border-l-2 border-border pl-3"
                >
                  <p className="text-sm font-medium">
                    {item.action}
                  </p>

                  <p className="text-xs text-muted-foreground">
                    {formatDateTime(item.created_at)}
                  </p>

                  {item.changes && (
                    <pre className="mt-2 overflow-x-auto text-xs">
                      {JSON.stringify(item.changes, null, 2)}
                    </pre>
                  )}
                </article>
              ))}
            </div>
          )}
        </div>
      </PermissionGate>
    </div>
  );
}