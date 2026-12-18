// Presentation helpers of the booking assistant. Pure: no database, no clock.

export const formatAssistantPrice = (
  priceAmount: { toString: () => string } | string | number | null,
  currency: string | null,
  isStartingFrom = false,
): string => {
  if (priceAmount === null || priceAmount === undefined) {
    return "precio por confirmar";
  }

  const numericPrice = Number(priceAmount.toString());

  if (Number.isNaN(numericPrice)) {
    return `${priceAmount.toString()} ${currency ?? ""}`.trim();
  }

  const formatted = new Intl.NumberFormat("es-CL", {
    style: "currency",
    currency: currency ?? "CLP",
    maximumFractionDigits: 0,
  }).format(numericPrice);

  return isStartingFrom ? `desde ${formatted}` : formatted;
};

const keyToUtcNoon = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);

  return new Date(Date.UTC(year, month - 1, day, 12, 0, 0));
};

/** "viernes 18 de diciembre" — the key is already a calendar day of the tenant. */
export const formatAssistantDate = (dateKey: string): string => {
  const date = keyToUtcNoon(dateKey);
  const weekday = new Intl.DateTimeFormat("es-CL", { weekday: "long", timeZone: "UTC" }).format(date);
  const dayAndMonth = new Intl.DateTimeFormat("es-CL", { day: "numeric", month: "long", timeZone: "UTC" }).format(date);

  return `${weekday} ${dayAndMonth}`;
};

export const isValidDateKey = (dateKey: string): boolean => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) {
    return false;
  }

  const [year, month, day] = dateKey.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));

  return date.getUTCFullYear() === year && date.getUTCMonth() + 1 === month && date.getUTCDate() === day;
};

export const isValidSlotStart = (value: string): boolean => /^([01]\d|2[0-3]):[0-5]\d$/.test(value);

export const timeToMinutes = (hhmm: string): number => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3));

/** "Bruno Salas", "Bruno Salas y Elena Paz", "A, B y C". */
export const joinNames = (names: string[]): string => {
  if (names.length <= 1) {
    return names[0] ?? "";
  }

  return `${names.slice(0, -1).join(", ")} y ${names[names.length - 1]}`;
};

export const plural = (count: number, one: string, many: string): string => `${count} ${count === 1 ? one : many}`;
