import { useState } from "react";

import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { api } from "@/lib/api/client";
import type { OrganizationMember, Page, Task } from "@/types";

import { formatDateTime } from "@/lib/utils/formatters";
import { translateApiError } from "@/lib/api/translate-error";

import { useTranslation } from "react-i18next";

import { useOrganization } from "@/providers/OrganizationProvider";

import { TaskEditor } from "./TaskEditor";
import { TaskActivity } from "./TaskActivity";

import { LoadingState } from "@/components/feedback/LoadingState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { ErrorState } from "@/components/feedback/ErrorState";
import { PermissionGate } from "@/components/common/PermissionGate";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

/**
 * Mapa explícito: valor del backend (estado) -> clave de traducción.
 *
 * Se usa un mapa en lugar de `status.toLowerCase()` porque la conversión
 * automática no produce las claves reales (p. ej. "IN_PROGRESS".toLowerCase()
 * da "in_progress", pero la clave del JSON es "inProgress").
 * Al tipar con Record<Task["status"], string>, TypeScript obliga a cubrir
 * todos los estados: si el backend añade uno nuevo, el build falla aquí.
 */
const taskStatusTranslationKeys: Record<Task["status"], string> = {
  TODO: "todo",
  IN_PROGRESS: "inProgress",
  BLOCKED: "blocked",
  COMPLETED: "completed",
  CANCELLED: "cancelled",
};

/**
 * Mapa explícito: valor del backend (prioridad) -> clave de traducción.
 * Mismo criterio que el mapa de estados.
 */
const taskPriorityTranslationKeys: Record<Task["priority"], string> = {
  LOW: "low",
  MEDIUM: "medium",
  HIGH: "high",
  URGENT: "urgent",
};

/**
 * Prioridades disponibles en el selector, en el orden en que se muestran.
 * Está tipado con Task["priority"][] para que no se pueda escribir un valor
 * inexistente; así el select y el mapa de traducción siempre coinciden.
 */
const taskPriorityOptions: Task["priority"][] = [
  "LOW",
  "MEDIUM",
  "HIGH",
  "URGENT",
];

/**
 * Estado inicial (y de reseteo) del formulario de nueva tarea.
 * Una sola constante evita duplicar el objeto en useState y en onSuccess.
 */
const emptyForm: {
  title: string;
  description: string;
  priority: Task["priority"];
  due_at: string;
  assigned_to_user_id: string;
} = {
  title: "",
  description: "",
  priority: "MEDIUM",
  due_at: "",
  assigned_to_user_id: "",
};

export function TasksPage() {
  const { t } = useTranslation("tasks");

  const queryClient = useQueryClient();

  // Se usa para decidir si se carga la lista de miembros (reasignación).
  const { hasPermission } = useOrganization();

  // "mine": tareas asignadas al usuario actual; "team": tareas del equipo.
  const [scope, setScope] = useState<"mine" | "team">("mine");

  const [form, setForm] = useState(emptyForm);

  // Tarea en edición (null = diálogo de edición cerrado).
  const [editingTask, setEditingTask] = useState<Task | null>(null);

  // Tarea que se está reasignando (null = diálogo de reasignación cerrado).
  const [assigningTask, setAssigningTask] = useState<Task | null>(null);

  // Responsable elegido en el diálogo de reasignación.
  const [selectedAssignee, setSelectedAssignee] = useState("");

  const tasksQuery = useQuery({
    // El scope forma parte de la clave para que cada vista tenga su caché.
    queryKey: ["tasks", scope],

    queryFn: async () => {
      const response = await api.get<Page<Task>>(
        scope === "mine" ? "/tasks/mine" : "/tasks/team",
        {
          params: {
            page: 1,
            page_size: 50,
          },
        },
      );

      return response.data;
    },
  });

  // Miembros activos de la organización, para elegir responsable.
  // El endpoint exige organization:members:read, así que la consulta solo se
  // ejecuta si el usuario puede leer miembros y además asignar tareas. No se
  // expone la lista a otros roles: el backend sigue siendo quien decide.
  const membersQuery = useQuery({
    queryKey: ["organization", "members"],

    queryFn: async () => {
      const response = await api.get<OrganizationMember[]>(
        "/organizations/current/members",
      );

      return response.data.filter(
        (member) => member.status === "ACTIVE",
      );
    },

    enabled:
      hasPermission("organization:members:read") &&
      hasPermission("task:assign"),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      api.post("/tasks", {
        ...form,
        // datetime-local no incluye zona horaria: se normaliza a ISO (UTC).
        due_at: form.due_at
          ? new Date(form.due_at).toISOString()
          : null,
        // Cadenas vacías -> null para que el backend las trate como "sin valor".
        assigned_to_user_id:
          form.assigned_to_user_id || null,
        description: form.description || null,
      }),

    onSuccess: async () => {
      // Refresca todas las listas de tareas (mine y team).
      await queryClient.invalidateQueries({
        queryKey: ["tasks"],
      });

      setForm(emptyForm);
    },
  });

  const transitionMutation = useMutation({
    mutationFn: ({
      task,
      status,
    }: {
      task: Task;
      status: Task["status"];
    }) =>
      api.post(`/tasks/${task.id}/transition`, {
        status,
        // Control de concurrencia optimista: el backend rechaza el cambio
        // si otra persona modificó la tarea después de que la cargamos.
        expected_version: task.version,
      }),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["tasks"],
      });
    },
  });

  // Reasignación de una tarea. También envía expected_version para no
  // sobrescribir cambios concurrentes.
  const assignMutation = useMutation({
    mutationFn: ({
      task,
      userId,
    }: {
      task: Task;
      userId: string;
    }) =>
      api.post(`/tasks/${task.id}/assign`, {
        assigned_to_user_id: userId,
        expected_version: task.version,
      }),

    onSuccess: async () => {
      // Reasignar cambia el contador "Mis tareas" del dashboard.
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["tasks"],
        }),

        queryClient.invalidateQueries({
          queryKey: ["dashboard"],
        }),
      ]);

      setAssigningTask(null);
      setSelectedAssignee("");
    },
  });

  if (tasksQuery.isLoading) return <LoadingState />;

  if (tasksQuery.isError) {
    return (
      <ErrorState
        message={translateApiError(tasksQuery.error)}
        onRetry={() => void tasksQuery.refetch()}
      />
    );
  }

  // Tras descartar isLoading e isError, data está definido.
  const tasks = tasksQuery.data!.items;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title">{t("title")}</h1>
      </div>

      <div className="flex gap-2">
        <Button
          variant={scope === "mine" ? "default" : "outline"}
          onClick={() => setScope("mine")}
        >
          {t("myTasks")}
        </Button>

        <Button
          variant={scope === "team" ? "default" : "outline"}
          onClick={() => setScope("team")}
        >
          {t("teamTasks")}
        </Button>
      </div>

      <PermissionGate permission="task:create">
        <div className="surface space-y-4 p-5">
          <h2 className="font-semibold">{t("newTask")}</h2>

          <Input
            placeholder={t("taskTitle")}
            value={form.title}
            maxLength={200}
            onChange={(e) =>
              setForm({ ...form, title: e.target.value })
            }
          />

          <Textarea
            placeholder={t("description")}
            value={form.description}
            onChange={(e) =>
              setForm({ ...form, description: e.target.value })
            }
          />

          <div className="grid gap-3 sm:grid-cols-2">
            <select
              className="h-10 rounded-md border bg-background px-3"
              value={form.priority}
              onChange={(e) =>
                setForm({
                  ...form,
                  // El value de cada <option> proviene de taskPriorityOptions,
                  // por lo que este cast es seguro.
                  priority: e.target.value as Task["priority"],
                })
              }
            >
              {/* Texto traducido mediante el mapa explícito, sin toLowerCase() */}
              {taskPriorityOptions.map((value) => (
                <option key={value} value={value}>
                  {t(taskPriorityTranslationKeys[value])}
                </option>
              ))}
            </select>

            <Input
              type="datetime-local"
              value={form.due_at}
              onChange={(e) =>
                setForm({ ...form, due_at: e.target.value })
              }
            />
          </div>

          {/* Se conserva la validación mínima de tres caracteres del título. */}
          <Button
            disabled={
              createMutation.isPending ||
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

      {tasks.length === 0 ? (
        <EmptyState title={t("noTasks")} />
      ) : (
        <div className="space-y-3">
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              // La transición siempre envía expected_version (ver
              // transitionMutation).
              onTransition={(status) =>
                transitionMutation.mutate({ task, status })
              }
              onEdit={() => setEditingTask(task)}
              onAssign={() => {
                // Descarta un error anterior para que no aparezca al abrir.
                assignMutation.reset();

                setAssigningTask(task);

                // La tarea puede no tener responsable (null).
                setSelectedAssignee(task.assigned_to_user_id ?? "");
              }}
              busy={transitionMutation.isPending}
            />
          ))}
        </div>
      )}

      {transitionMutation.isError && (
        <p role="alert" className="text-sm text-destructive">
          {translateApiError(transitionMutation.error)}
        </p>
      )}

      {/* Diálogo de edición: TaskEditor hace su propio PATCH (con
          expected_version) y refresca las listas al terminar. */}
      <Dialog
        open={Boolean(editingTask)}
        onOpenChange={(open) => {
          if (!open) setEditingTask(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {t("editTask")}
            </DialogTitle>
          </DialogHeader>

          {/* key: recrea el formulario al cambiar de tarea, para no arrastrar
              los valores de la anterior. */}
          {editingTask && (
            <TaskEditor
              key={editingTask.id}
              task={editingTask}
              onSuccess={() => setEditingTask(null)}
            />
          )}
        </DialogContent>
      </Dialog>

      {/* Diálogo de reasignación. */}
      <Dialog
        open={Boolean(assigningTask)}
        onOpenChange={(open) => {
          if (!open) {
            setAssigningTask(null);
            setSelectedAssignee("");

            // Evita que un error del intento cancelado reaparezca después.
            assignMutation.reset();
          }
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {t("reassign")}
            </DialogTitle>
          </DialogHeader>

          {membersQuery.isLoading && (
            <LoadingState />
          )}

          {membersQuery.isError && (
            <ErrorState
              message={translateApiError(membersQuery.error)}
              onRetry={() => void membersQuery.refetch()}
            />
          )}

          {membersQuery.data && (
            <select
              className="h-10 w-full rounded-md border bg-background px-3"
              value={selectedAssignee}
              onChange={(event) =>
                setSelectedAssignee(event.target.value)
              }
            >
              <option value="">
                {t("selectAssignee")}
              </option>

              {membersQuery.data.map((member) => (
                <option key={member.user_id} value={member.user_id}>
                  {member.user.full_name} ({member.user.email})
                </option>
              ))}
            </select>
          )}

          {assignMutation.isError && (
            <p role="alert" className="text-sm text-destructive">
              {translateApiError(assignMutation.error)}
            </p>
          )}

          {/* Desactivado si no hay selección o si se eligió al responsable
              actual (no habría ningún cambio). */}
          <Button
            disabled={
              !assigningTask ||
              !selectedAssignee ||
              selectedAssignee === assigningTask.assigned_to_user_id ||
              assignMutation.isPending
            }
            onClick={() => {
              if (!assigningTask) return;

              assignMutation.mutate({
                task: assigningTask,
                userId: selectedAssignee,
              });
            }}
          >
            {t("reassign")}
          </Button>
        </DialogContent>
      </Dialog>
    </div>
  );
}

interface TaskCardProps {
  task: Task;
  busy: boolean;

  onTransition: (status: Task["status"]) => void;

  onEdit: () => void;

  onAssign: () => void;
}

function TaskCard({
  task,
  busy,
  onTransition,
  onEdit,
  onAssign,
}: TaskCardProps) {
  const { t } = useTranslation("tasks");

  return (
    <article className="surface space-y-4 p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-semibold">{task.title}</h3>

          <p className="mt-1 text-sm text-muted-foreground">
            {task.description ?? "—"}
          </p>
        </div>

        {/* Estado traducido con el mapa explícito */}
        <Badge variant="secondary">
          {t(taskStatusTranslationKeys[task.status])}
        </Badge>
      </div>

      <div className="flex flex-wrap gap-4 text-xs text-muted-foreground">
        {/* Prioridad traducida con el mapa explícito */}
        <span>{t(taskPriorityTranslationKeys[task.priority])}</span>

        <span>{formatDateTime(task.due_at)}</span>

        <span>
          {/* La tarea puede no tener responsable (se crea con null) */}
          {t("assignedTo")}:{" "}
          {task.assigned_to_user_id?.slice(0, 8) ?? "—"}
        </span>
      </div>

      <PermissionGate permission="task:update">
        <div className="flex flex-wrap gap-2">
          {task.status === "TODO" && (
            <Button
              size="sm"
              disabled={busy}
              onClick={() => onTransition("IN_PROGRESS")}
            >
              {t("startTask")}
            </Button>
          )}

          {["TODO", "IN_PROGRESS", "BLOCKED"].includes(task.status) && (
            <Button
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={() => onTransition("COMPLETED")}
            >
              {t("complete")}
            </Button>
          )}

          {task.status === "IN_PROGRESS" && (
            <Button
              size="sm"
              variant="outline"
              disabled={busy}
              onClick={() => onTransition("BLOCKED")}
            >
              {t("block")}
            </Button>
          )}
        </div>
      </PermissionGate>

      {/* Edición y reasignación. empty:hidden oculta la fila si el usuario no
          tiene ninguno de los permisos, para que space-y-4 no deje un hueco. */}
      <div className="flex flex-wrap gap-2 empty:hidden">
        <PermissionGate permission="task:update">
          <Button
            size="sm"
            variant="outline"
            onClick={onEdit}
          >
            {t("editTask")}
          </Button>
        </PermissionGate>

        {/* Reasignar necesita task:assign y también poder leer los miembros,
            porque de ahí sale la lista de responsables. */}
        <PermissionGate permission="task:assign">
          <PermissionGate permission="organization:members:read">
            <Button
              size="sm"
              variant="outline"
              onClick={onAssign}
            >
              {t("reassign")}
            </Button>
          </PermissionGate>
        </PermissionGate>
      </div>

      {/* TaskActivity gestiona comentarios e historial; sustituye al
          formulario de comentarios que había aquí. */}
      <PermissionGate permission="task:comment:read">
        <TaskActivity task={task} />
      </PermissionGate>
    </article>
  );
}