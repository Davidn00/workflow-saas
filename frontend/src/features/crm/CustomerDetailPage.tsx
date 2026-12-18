import { useState } from "react";
import { useParams } from "react-router-dom";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";

import { api } from "@/lib/api/client";
import { translateApiError } from "@/lib/api/translate-error";
import { formatDateTime } from "@/lib/utils/formatters";

import type {
  Customer,
  Contact,
  CustomerNote,
} from "@/types";

import { LoadingState } from "@/components/feedback/LoadingState";
import { ErrorState } from "@/components/feedback/ErrorState";
import { EmptyState } from "@/components/feedback/EmptyState";
import { PermissionGate } from "@/components/common/PermissionGate";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

import { CustomerForm } from "./CustomerForm";
import { ContactForm } from "./ContactForm";

import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";

export function CustomerDetailPage() {
  const { id } = useParams<{ id: string }>();

  const { t } = useTranslation("crm");

  const queryClient = useQueryClient();

  const [note, setNote] = useState("");

  // Controla la visibilidad del diálogo de edición del cliente.
  const [editCustomerOpen, setEditCustomerOpen] = useState(false);

  // Diálogo del formulario de contacto (crear o editar).
  const [contactDialogOpen, setContactDialogOpen] = useState(false);

  // Contacto en edición; null significa "crear un contacto nuevo".
  const [editingContact, setEditingContact] =
    useState<Contact | null>(null);

  const customerQuery = useQuery({
    queryKey: ["customer", id],

    queryFn: async () => {
      const response = await api.get<Customer>(`/customers/${id}`);
      return response.data;
    },

    enabled: Boolean(id),
  });

  const contactsQuery = useQuery({
    queryKey: ["customer", id, "contacts"],

    queryFn: async () => {
      const response = await api.get<Contact[]>(
        `/customers/${id}/contacts`,
      );

      return response.data;
    },

    enabled: Boolean(id),
  });

  const notesQuery = useQuery({
    queryKey: ["customer", id, "notes"],

    queryFn: async () => {
      const response = await api.get<CustomerNote[]>(
        `/customers/${id}/notes`,
      );

      return response.data;
    },

    enabled: Boolean(id),
  });

  const noteMutation = useMutation({
    mutationFn: () =>
      api.post(`/customers/${id}/notes`, {
        body: note,
      }),

    onSuccess: async () => {
      setNote("");

      await queryClient.invalidateQueries({
        queryKey: ["customer", id, "notes"],
      });
    },
  });

  // Eliminación de un contacto; al terminar se refresca la lista.
  const deleteContactMutation = useMutation({
    mutationFn: (contactId: string) =>
      api.delete(`/contacts/${contactId}`),

    onSuccess: async () => {
      await queryClient.invalidateQueries({
        queryKey: ["customer", id, "contacts"],
      });
    },
  });

  if (
    customerQuery.isLoading ||
    contactsQuery.isLoading ||
    notesQuery.isLoading
  ) {
    return <LoadingState />;
  }

  if (
    customerQuery.isError ||
    contactsQuery.isError ||
    notesQuery.isError
  ) {
    return (
      <ErrorState
        message={translateApiError(
          customerQuery.error ??
          contactsQuery.error ??
          notesQuery.error,
        )}
      />
    );
  }

  // Tras descartar isLoading e isError, los datos están definidos.
  const customer = customerQuery.data!;

  return (
    <div className="space-y-6">
      {/* Cabecera: título del cliente y botón de edición. */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="page-title">{customer.name}</h1>

          <p className="page-description">
            {t("customerDetails")}
          </p>
        </div>

        {/* Solo se muestra a quien tenga permiso para editar clientes. */}
        <PermissionGate permission="customer:update">
          <Button
            variant="outline"
            onClick={() => setEditCustomerOpen(true)}
          >
            {t("editCustomer")}
          </Button>
        </PermissionGate>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>{t("customerDetails")}</CardTitle>
        </CardHeader>

        <CardContent className="grid gap-4 sm:grid-cols-2">
          <div>
            <p className="text-sm text-muted-foreground">
              {t("email")}
            </p>
            <p>{customer.email ?? "—"}</p>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">
              {t("phone")}
            </p>
            <p>{customer.phone ?? "—"}</p>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">
              {t("industry")}
            </p>
            <p>{customer.industry ?? "—"}</p>
          </div>

          <div>
            <p className="text-sm text-muted-foreground">
              {t("date")}
            </p>
            <p>{formatDateTime(customer.created_at)}</p>
          </div>

          <div className="sm:col-span-2">
            <p className="text-sm text-muted-foreground">
              {t("description")}
            </p>
            <p>{customer.description ?? "—"}</p>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>{t("contacts")}</CardTitle>
          </CardHeader>

          <CardContent className="space-y-4">
            {contactsQuery.data!.length === 0 ? (
              <EmptyState title={t("noContacts")} />
            ) : (
              contactsQuery.data!.map((item) => (
                <div key={item.id} className="border-b pb-3">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <p className="font-medium">
                        {item.first_name} {item.last_name}
                      </p>

                      <p className="text-sm text-muted-foreground">
                        {item.job_title ?? "—"}
                      </p>

                      <p className="text-sm">
                        {item.email ?? "—"}
                      </p>

                      <p className="text-sm">
                        {item.phone ?? "—"}
                      </p>
                    </div>

                    <div className="flex gap-2">
                      {/* Editar: abre el diálogo con los datos del contacto. */}
                      <PermissionGate permission="contact:update">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setEditingContact(item);
                            setContactDialogOpen(true);
                          }}
                        >
                          {t("edit")}
                        </Button>
                      </PermissionGate>

                      {/* Eliminar: pide confirmación antes de llamar a la API. */}
                      <PermissionGate permission="contact:delete">
                        <AlertDialog>
                          <AlertDialogTrigger
                            render={
                              <Button
                                size="sm"
                                variant="destructive"
                              />
                            }
                          >
                            {t("delete")}
                          </AlertDialogTrigger>

                          <AlertDialogContent>
                            <AlertDialogHeader>
                              <AlertDialogTitle>
                                {t("deleteContact")}
                              </AlertDialogTitle>

                              <AlertDialogDescription>
                                {t("confirmDeleteContact")}
                              </AlertDialogDescription>
                            </AlertDialogHeader>

                            <AlertDialogFooter>
                              <AlertDialogCancel>
                                {t("cancel")}
                              </AlertDialogCancel>

                              <AlertDialogAction
                                disabled={deleteContactMutation.isPending}
                                onClick={() =>
                                  deleteContactMutation.mutate(item.id)
                                }
                              >
                                {t("delete")}
                              </AlertDialogAction>
                            </AlertDialogFooter>
                          </AlertDialogContent>
                        </AlertDialog>
                      </PermissionGate>
                    </div>
                  </div>
                </div>
              ))
            )}

            {/* El AlertDialog se cierra al confirmar, así que el error del
                borrado se muestra aquí, junto a la lista. */}
            {deleteContactMutation.isError && (
              <p role="alert" className="text-sm text-destructive">
                {translateApiError(deleteContactMutation.error)}
              </p>
            )}

            {/* Crear: abre el diálogo sin contacto (modo creación). */}
            <PermissionGate permission="contact:create">
              <Button
                onClick={() => {
                  setEditingContact(null);
                  setContactDialogOpen(true);
                }}
              >
                {t("newContact")}
              </Button>
            </PermissionGate>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>{t("customerActivity")}</CardTitle>
          </CardHeader>

          <CardContent className="space-y-4">
            <PermissionGate permission="customer:note:create">
              <form
                onSubmit={(event) => {
                  event.preventDefault();

                  if (note.trim().length === 0) return;

                  noteMutation.mutate();
                }}
                className="space-y-3"
              >
                <Textarea
                  value={note}
                  onChange={(event) => setNote(event.target.value)}
                  placeholder={t("writeNote")}
                  maxLength={10000}
                  required
                />

                <Button
                  type="submit"
                  disabled={noteMutation.isPending}
                >
                  {t("addNote")}
                </Button>

                {noteMutation.isError && (
                  <p role="alert" className="text-sm text-destructive">
                    {translateApiError(noteMutation.error)}
                  </p>
                )}
              </form>
            </PermissionGate>

            <div className="space-y-4 border-t pt-4">
              {notesQuery.data!.length === 0 ? (
                <EmptyState title={t("noActivity")} />
              ) : (
                notesQuery.data!.map((item) => (
                  <article
                    key={item.id}
                    className="rounded-lg border p-4"
                  >
                    <p className="whitespace-pre-wrap text-sm">
                      {item.body}
                    </p>

                    <p className="mt-3 text-xs text-muted-foreground">
                      {formatDateTime(item.created_at)}
                    </p>
                  </article>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Diálogo de edición del cliente: reutiliza CustomerForm para no
          duplicar campos ni validaciones. */}
      <Dialog
        open={editCustomerOpen}
        onOpenChange={setEditCustomerOpen}
      >
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>
              {t("editCustomer")}
            </DialogTitle>
          </DialogHeader>

          <CustomerForm
            customer={customer}
            onSuccess={() => {
              setEditCustomerOpen(false);

              // Al ser prefijo, también refresca contactos y notas
              // (["customer", id, ...]); es inofensivo y mantiene todo al día.
              void queryClient.invalidateQueries({
                queryKey: ["customer", id],
              });
            }}
          />
        </DialogContent>
      </Dialog>

      {/* Diálogo de contacto, fuera del listado: sirve para crear
          (editingContact = null) y para editar. */}
      <Dialog
        open={contactDialogOpen}
        onOpenChange={(open) => {
          setContactDialogOpen(open);

          // Al cerrar por cualquier vía (Escape, X, clic fuera) se limpia el
          // contacto en edición para que el próximo "Nuevo contacto" empiece
          // vacío.
          if (!open) setEditingContact(null);
        }}
      >
        <DialogContent>
          <DialogHeader>
            <DialogTitle>
              {editingContact ? t("editContact") : t("newContact")}
            </DialogTitle>
          </DialogHeader>

          {/* key: recrea el formulario al cambiar de contacto o pasar a
              "nuevo", evitando arrastrar valores del anterior. */}
          <ContactForm
            key={editingContact?.id ?? "new"}
            customerId={id!}
            contact={editingContact ?? undefined}
            onSuccess={() => {
              setContactDialogOpen(false);
              setEditingContact(null);

              // Refresca la lista por si ContactForm no lo hace por su
              // cuenta; si ya lo hace, la repetición es inofensiva.
              void queryClient.invalidateQueries({
                queryKey: ["customer", id, "contacts"],
              });
            }}
          />
        </DialogContent>
      </Dialog>
    </div>
  );
}