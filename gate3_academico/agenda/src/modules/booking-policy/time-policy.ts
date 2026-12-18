import { addDaysToDateKey, toTenantDateKey } from "../../lib/tenant-calendar";

// ---------------------------------------------------------------------------
// Booking time policy (pure, DST-safe)
// ---------------------------------------------------------------------------
//
// Single evaluator for the temporal rule that every booking flow (internal
// creation, public booking confirmation, reschedule) must apply before
// persisting an Appointment. NO database access, NO side effects — `now` is
// always injected by the caller so this is deterministic and unit-testable.
//
// Three checks, in order:
//   1. BOOKING_TIME_IN_PAST — domain invariant, never configurable:
//      startAt must be >= now.
//   2. MIN_BOOKING_NOTICE_NOT_MET — startAt must be >= now + minBookingNoticeMinutes.
//      Inclusive boundary: startAt === now + minBookingNoticeMinutes is valid.
//      When minBookingNoticeMinutes is 0 this collapses onto check 1, but it
//      still runs (and check 1 still wins the error code) so the two remain
//      independently testable and independently configurable in the future.
//   3. MAX_BOOKING_ADVANCE_EXCEEDED — compared as tenant-local CALENDAR DATES,
//      never as a fixed 24h-multiple offset from `now`. The entire calendar
//      day `tenantToday + maxBookingAdvanceDays` is allowed, in full,
//      regardless of the time of day of `now`.
// ---------------------------------------------------------------------------

export type BookingTimePolicyErrorCode =
  | "BOOKING_TIME_IN_PAST"
  | "MIN_BOOKING_NOTICE_NOT_MET"
  | "MAX_BOOKING_ADVANCE_EXCEEDED";

export type BookingTimePolicyValidation =
  | { ok: true }
  | { ok: false; code: BookingTimePolicyErrorCode; message: string };

export const BOOKING_TIME_POLICY_MESSAGES: Record<BookingTimePolicyErrorCode, string> = {
  BOOKING_TIME_IN_PAST:
    "El horario seleccionado ya no está disponible porque quedó en el pasado.",
  MIN_BOOKING_NOTICE_NOT_MET:
    "El horario seleccionado no cumple la anticipación mínima requerida.",
  MAX_BOOKING_ADVANCE_EXCEEDED:
    "El horario seleccionado supera la ventana máxima de reserva.",
};

export type ValidateBookingTimePolicyParams = {
  /** The instant the appointment would start at (UTC instant). */
  startAt: Date;
  /** Injected "current" instant — never read from the system clock inside this function. */
  now: Date;
  /** IANA timezone of the tenant. Calendar-day semantics are always computed here, never in server/browser local time. */
  tenantTimezone: string;
  minBookingNoticeMinutes: number;
  maxBookingAdvanceDays: number;
};

export const validateBookingTimePolicy = ({
  startAt,
  now,
  tenantTimezone,
  minBookingNoticeMinutes,
  maxBookingAdvanceDays,
}: ValidateBookingTimePolicyParams): BookingTimePolicyValidation => {
  // 1. Domain invariant — never configurable, always enforced.
  if (startAt.getTime() < now.getTime()) {
    return {
      ok: false,
      code: "BOOKING_TIME_IN_PAST",
      message: BOOKING_TIME_POLICY_MESSAGES.BOOKING_TIME_IN_PAST,
    };
  }

  // 2. Minimum notice, inclusive boundary.
  const earliestAllowedInstant = now.getTime() + minBookingNoticeMinutes * 60_000;
  if (startAt.getTime() < earliestAllowedInstant) {
    return {
      ok: false,
      code: "MIN_BOOKING_NOTICE_NOT_MET",
      message: BOOKING_TIME_POLICY_MESSAGES.MIN_BOOKING_NOTICE_NOT_MET,
    };
  }

  // 3. Maximum advance window — tenant-local calendar dates, not a millisecond offset.
  const todayDateKey = toTenantDateKey(now, tenantTimezone);
  const latestAllowedDateKey = addDaysToDateKey(todayDateKey, maxBookingAdvanceDays);
  const startAtDateKey = toTenantDateKey(startAt, tenantTimezone);

  if (startAtDateKey > latestAllowedDateKey) {
    return {
      ok: false,
      code: "MAX_BOOKING_ADVANCE_EXCEEDED",
      message: BOOKING_TIME_POLICY_MESSAGES.MAX_BOOKING_ADVANCE_EXCEEDED,
    };
  }

  return { ok: true };
};
