// ---------------------------------------------------------------------------
// Tenant calendar helpers (pure, DST-safe)
// ---------------------------------------------------------------------------
//
// Shared by the availability engine and the booking policy module. NO
// database access, NO side effects — safe to unit-test and reuse from any
// layer. Relocated out of src/modules/availability/queries.ts (H139) so the
// booking-policy module can reuse the exact same tenant-local date-key
// semantics instead of duplicating them.
// ---------------------------------------------------------------------------

export type ZonedDateTimeParts = {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
};

export const pad2 = (value: number) => value.toString().padStart(2, "0");

/**
 * Reads the wall-clock date/time parts of a UTC instant as seen in the given
 * IANA timezone. Never falls back to the server's local timezone.
 */
export const getZonedParts = (date: Date, timezone: string): ZonedDateTimeParts => {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: timezone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });

  const parts = formatter.formatToParts(date);

  const getPart = (type: Intl.DateTimeFormatPartTypes) => {
    const value = parts.find((part) => part.type === type)?.value;

    if (!value) {
      throw new Error(`Could not read ${type} from date formatter.`);
    }

    return Number(value);
  };

  return {
    year: getPart("year"),
    month: getPart("month"),
    day: getPart("day"),
    hour: getPart("hour"),
    minute: getPart("minute"),
  };
};

/** Tenant-local calendar date, as YYYY-MM-DD, for a UTC instant in the given timezone. */
export const toTenantDateKey = (date: Date, timezone: string): string => {
  const parts = getZonedParts(date, timezone);

  return [parts.year, pad2(parts.month), pad2(parts.day)].join("-");
};

export const parseDateKey = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);

  if (!year || !month || !day) {
    throw new Error(`Invalid date key: ${dateKey}`);
  }

  return { year, month, day };
};

/** Adds calendar days to a YYYY-MM-DD date key, correctly across month/year/leap-year boundaries. */
export const addDaysToDateKey = (dateKey: string, daysToAdd: number): string => {
  const { year, month, day } = parseDateKey(dateKey);
  const date = new Date(Date.UTC(year, month - 1, day + daysToAdd));

  return [
    date.getUTCFullYear(),
    pad2(date.getUTCMonth() + 1),
    pad2(date.getUTCDate()),
  ].join("-");
};
