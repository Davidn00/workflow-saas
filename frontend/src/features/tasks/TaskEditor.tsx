import { useForm } from "react-hook-form";

import { zodResolver } from "@hookform/resolvers/zod";

import { z } from "zod";

import {
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";

import { translateApiError } from "@/lib/api/translate-error";

import type { Task } from "@/types";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";

// Validación del formulario. El mensaje de error del título se muestra con
// una clave de traducción en el JSX, no con un texto fijo del esquema.
const schema = z.object({
  title: z.string().trim().min(3).max(200),
  description: z.string().max(10000),
  priority: z.enum([
    "LOW",
    "MEDIUM",
    "HIGH",
    "URGENT",
  ]),
  due_at: z.string(),
});

type TaskEditorData = z.infer<typeof schema>;

/**
 * Mapa explícito: prioridad del backend -> clave de traducción.
 * Evita depender de priority.toLowerCase(). Al tipar con
 * Record<Task["priority"], string>, si el backend añade una prioridad nueva,
 * el build falla aquí hasta que se agregue.
 */
const taskPriorityTranslationKeys: Record<Task["priority"], string> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
  URGENT: "urgent",
};

/**
 * Prioridades del selector, en el orden en que se muestran.
 */
const taskPriorityOptions: Task["priority"][] = [
  "LOW",
  "MEDIUM",
  "HIGH",
  "URGENT",
];

/**
 * Convierte una fecha ISO del backend (en UTC) al formato que espera
 * <input type="datetime-local"> ("YYYY-MM-DDTHH:mm") en HORA LOCAL.
 *
 * Cortar la cadena ISO con slice(0, 16) mostraría la hora UTC como si fuera
 * local, y al guardar la tarea cambiaría de hora sin que el usuario la tocara.
 */
function toDateTimeLocalValue(isoDate: string | null | undefined): string {
  if (!isoDate) return "";

  const date = new Date(isoDate);

  // Fecha no válida: se deja el campo vacío en lugar de mostrar "NaN".
  if (Number.isNaN(date.getTime())) return "";

  // getTimezoneOffset() devuelve los minutos que hay que SUMAR a la hora
  // local para obtener UTC; se restan para pasar de UTC a local.
  const localTime = new Date(
    date.getTime() - date.getTimezoneOffset() * 60_000,
  );

  return localTime.toISOString().slice(0, 16);
}

interface TaskEditorProps {
  task: Task;
  onSuccess: () => void;
}

export function TaskEditor({
  task,
  onSuccess,
}: TaskEditorProps) {
  const { t } = useTranslation("tasks");

  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: async (data: TaskEditorData) => {
      // expected_version prevents overwriting concurrent changes.
      return api.patch(`/tasks/${task.id}`, {
        title: data.title,
        description: data.description || null,
        priority: data.priority,
        // datetime-local no incluye zona horaria: se normaliza a ISO (UTC).
        due_at: data.due_at
          ? new Date(data.due_at).toISOString()
          : null,
        expected_version: task.version,
      });
    },

    onSuccess: async () => {
      // Refresca listas, detalle de la tarea y métricas del dashboard.
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["tasks"],
        }),

        queryClient.invalidateQueries({
          queryKey: ["task", task.id],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard"],
        }),
      ]);

      onSuccess();
    },
  });

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<TaskEditorData>({
    resolver: zodResolver(schema),

    defaultValues: {
      title: task.title,
      description: task.description ?? "",
      priority: task.priority,
      due_at: toDateTimeLocalValue(task.due_at),
    },
  });

  return (
    <form
      className="space-y-4"
      onSubmit={handleSubmit((data) => mutation.mutate(data))}
    >
      <div className="form-field">
        <Label>{t("taskTitle")}</Label>

        <Input {...register("title")} />

        {errors.title && (
          <p className="text-sm text-destructive">
            {t("invalidTaskTitle")}
          </p>
        )}
      </div>

      <div className="form-field">
        <Label>{t("description")}</Label>

        <Textarea {...register("description")} />
      </div>

      <div className="form-field">
        <Label>{t("priority")}</Label>

        <select
          {...register("priority")}
          className="h-10 w-full rounded-md border bg-background px-3"
        >
          {/* Texto traducido mediante el mapa explícito */}
          {taskPriorityOptions.map((priority) => (
            <option key={priority} value={priority}>
              {t(taskPriorityTranslationKeys[priority])}
            </option>
          ))}
        </select>
      </div>

      <div className="form-field">
        <Label>{t("dueDate")}</Label>

        <Input
          type="datetime-local"
          {...register("due_at")}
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