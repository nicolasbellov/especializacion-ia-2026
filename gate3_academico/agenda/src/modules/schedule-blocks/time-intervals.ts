// ---------------------------------------------------------------------------
// Schedule block time-interval helpers (pure, DST-safe)
// ---------------------------------------------------------------------------
//
// These helpers validate the temporal interval of a professional schedule
// block and derive tenant-local day boundaries in a DST-safe way. They contain
// NO database access and NO side effects, so they are safe to unit-test and to
// reuse from commands, availability and the future UI layer.
//
// Design rules (H130-B1 contract):
//   — All day boundaries are computed from the tenant timezone using Intl,
//     never by adding a fixed 24h offset (which breaks on DST transitions).
//   — Interval validation is intentionally conservative for B1: a block must
//     live entirely within a single tenant-local day and start in the future.
//   — Domain error messages are sanitized: they never expose UTC instants,
//     raw offsets or internal identifiers.
// ---------------------------------------------------------------------------

export const MINUTES_PER_DAY = 24 * 60;

/** Minimum block duration accepted in B1. */
export const MIN_SCHEDULE_BLOCK_MINUTES = 15;

export type TenantZonedParts = {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
};

export type ScheduleBlockIntervalErrorCode =
  | "INTERVAL_INVALID_DATE"
  | "INTERVAL_END_NOT_AFTER_START"
  | "INTERVAL_TOO_SHORT"
  | "INTERVAL_START_IN_PAST"
  | "INTERVAL_CROSSES_DAY";

export type ScheduleBlockIntervalValidation =
  | { ok: true }
  | { ok: false; code: ScheduleBlockIntervalErrorCode; message: string };

const pad2 = (value: number) => value.toString().padStart(2, "0");

/**
 * Reads the wall-clock parts of an instant as seen in a tenant timezone.
 * DST-safe because it relies on the platform's IANA timezone database via Intl.
 */
export function getTenantZonedParts(
  date: Date,
  timezone: string,
): TenantZonedParts {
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
    if (value === undefined) {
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
}

/**
 * Resolves the UTC instant corresponding to a tenant-local wall-clock time.
 * Iteratively corrects for the zone offset so it stays accurate across DST
 * boundaries. Mirrors the proven approach used by the availability module.
 */
function tenantWallClockToUtc(
  year: number,
  month: number,
  day: number,
  minuteOfDay: number,
  timezone: string,
): Date {
  const hour = Math.floor(minuteOfDay / 60);
  const minute = minuteOfDay % 60;

  const targetUtcTime = Date.UTC(year, month - 1, day, hour, minute);
  let utcDate = new Date(targetUtcTime);

  for (let index = 0; index < 3; index += 1) {
    const parts = getTenantZonedParts(utcDate, timezone);
    const zonedUtcTime = Date.UTC(
      parts.year,
      parts.month - 1,
      parts.day,
      parts.hour,
      parts.minute,
    );
    const diff = zonedUtcTime - targetUtcTime;
    utcDate = new Date(utcDate.getTime() - diff);
  }

  return utcDate;
}

/**
 * Returns the UTC instant of the tenant-local start-of-day (00:00) for the
 * local day that contains `date`.
 */
export function tenantDayStartUtc(date: Date, timezone: string): Date {
  const parts = getTenantZonedParts(date, timezone);
  return tenantWallClockToUtc(parts.year, parts.month, parts.day, 0, timezone);
}

/**
 * Returns the UTC instant of the tenant-local start-of-day (00:00) for the day
 * AFTER the local day that contains `date`. DST-safe: derived from the calendar
 * date, not by adding 24h.
 */
export function tenantNextDayStartUtc(date: Date, timezone: string): Date {
  const parts = getTenantZonedParts(date, timezone);
  // Normalize the calendar day (handles month/year rollover) via Date.UTC math
  // on the pure date components, then map back to the tenant wall clock.
  const nextCalendar = new Date(
    Date.UTC(parts.year, parts.month - 1, parts.day + 1),
  );
  return tenantWallClockToUtc(
    nextCalendar.getUTCFullYear(),
    nextCalendar.getUTCMonth() + 1,
    nextCalendar.getUTCDate(),
    0,
    timezone,
  );
}

/**
 * Returns the tenant-local date key (YYYY-MM-DD) for an instant.
 */
export function tenantDateKey(date: Date, timezone: string): string {
  const parts = getTenantZonedParts(date, timezone);
  return [parts.year, pad2(parts.month), pad2(parts.day)].join("-");
}

/**
 * Resolves the UTC instant for a tenant-local wall-clock date/time. `dateKey`
 * must be a valid YYYY-MM-DD string and `minuteOfDay` an integer in
 * [0, MINUTES_PER_DAY]. Returns null when the inputs are malformed or the
 * calendar date is impossible (e.g. 2026-02-31).
 *
 * Exposed for the UI / Server Action layer so the browser never computes UTC
 * instants itself: it only sends functional local date/time strings and the
 * server performs the DST-safe conversion using the tenant timezone.
 */
export function tenantLocalDateTimeToUtc(
  dateKey: string,
  minuteOfDay: number,
  timezone: string,
): Date | null {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) {
    return null;
  }
  if (
    !Number.isInteger(minuteOfDay) ||
    minuteOfDay < 0 ||
    minuteOfDay > MINUTES_PER_DAY
  ) {
    return null;
  }

  const [year, month, day] = dateKey.split("-").map(Number);

  // Reject impossible calendar dates by round-tripping through Date.UTC.
  const probe = new Date(Date.UTC(year, month - 1, day));
  if (
    probe.getUTCFullYear() !== year ||
    probe.getUTCMonth() + 1 !== month ||
    probe.getUTCDate() !== day
  ) {
    return null;
  }

  return tenantWallClockToUtc(year, month, day, minuteOfDay, timezone);
}

/**
 * Validates the temporal interval of a schedule block against the B1 rules.
 *
 * Rules enforced:
 *   1. Both instants must be valid dates.
 *   2. endAt must be strictly after startAt.
 *   3. Duration must be at least MIN_SCHEDULE_BLOCK_MINUTES.
 *   4. startAt must not be in the past (relative to `now`).
 *   5. The interval must live within a single tenant-local day; endAt may reach
 *      but not cross the next local midnight (max one local day).
 *
 * Pure function: `now` is injected so callers control the clock. Error messages
 * are sanitized and never expose UTC instants.
 */
export function validateScheduleBlockInterval(params: {
  startAt: Date;
  endAt: Date;
  timezone: string;
  now: Date;
}): ScheduleBlockIntervalValidation {
  const { startAt, endAt, timezone, now } = params;

  if (
    !(startAt instanceof Date) ||
    !(endAt instanceof Date) ||
    Number.isNaN(startAt.getTime()) ||
    Number.isNaN(endAt.getTime())
  ) {
    return {
      ok: false,
      code: "INTERVAL_INVALID_DATE",
      message: "El rango de fechas del bloqueo no es válido.",
    };
  }

  if (endAt.getTime() <= startAt.getTime()) {
    return {
      ok: false,
      code: "INTERVAL_END_NOT_AFTER_START",
      message: "La hora de término debe ser posterior a la hora de inicio.",
    };
  }

  const durationMinutes = (endAt.getTime() - startAt.getTime()) / 60000;
  if (durationMinutes < MIN_SCHEDULE_BLOCK_MINUTES) {
    return {
      ok: false,
      code: "INTERVAL_TOO_SHORT",
      message: `El bloqueo debe durar al menos ${MIN_SCHEDULE_BLOCK_MINUTES} minutos.`,
    };
  }

  if (startAt.getTime() < now.getTime()) {
    return {
      ok: false,
      code: "INTERVAL_START_IN_PAST",
      message: "El bloqueo no puede comenzar en el pasado.",
    };
  }

  const nextDayStart = tenantNextDayStartUtc(startAt, timezone);
  if (endAt.getTime() > nextDayStart.getTime()) {
    return {
      ok: false,
      code: "INTERVAL_CROSSES_DAY",
      message:
        "El bloqueo debe estar contenido dentro de un mismo día del calendario local.",
    };
  }

  return { ok: true };
}

/**
 * Pure overlap predicate for two half-open intervals [aStart, aEnd) and
 * [bStart, bEnd). Two intervals overlap iff aStart < bEnd AND aEnd > bStart.
 * This is the canonical formula reused across appointments and schedule blocks.
 */
export function intervalsOverlap(
  aStart: Date,
  aEnd: Date,
  bStart: Date,
  bEnd: Date,
): boolean {
  return aStart.getTime() < bEnd.getTime() && aEnd.getTime() > bStart.getTime();
}
