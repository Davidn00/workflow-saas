import i18n from "@/i18n";

function getLocale(): string {
  return i18n.language.startsWith("es")
    ? "es-MX"
    : "en-US";
}

function parseValidDate(
  value: string | Date | null,
): Date | null {
  if (!value) {
    return null;
  }

  const date = value instanceof Date
    ? value
    : new Date(value);

  return Number.isNaN(date.getTime())
    ? null
    : date;
}

export function formatDate(
  value: string | Date | null,
): string {
  const date = parseValidDate(value);

  if (!date) {
    return "—";
  }

  return new Intl.DateTimeFormat(getLocale(), {
    dateStyle: "medium",
  }).format(date);
}

export function formatDateTime(
  value: string | Date | null,
): string {
  const date = parseValidDate(value);

  if (!date) {
    return "—";
  }

  return new Intl.DateTimeFormat(getLocale(), {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatNumber(value: number): string {
  if (!Number.isFinite(value)) {
    return "—";
  }

  return new Intl.NumberFormat(getLocale()).format(value);
}

export function formatCurrency(
  amount: number,
  currency: string,
): string {
  if (
    !Number.isFinite(amount) ||
    !/^[A-Z]{3}$/.test(currency)
  ) {
    return "—";
  }

  try {
    return new Intl.NumberFormat(getLocale(), {
      style: "currency",
      currency,
      maximumFractionDigits: 2,
    }).format(amount);
  } catch {
    return "—";
  }
}