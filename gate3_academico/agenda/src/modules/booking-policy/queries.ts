import { prisma } from "../../lib/prisma";

// H138 defaults — must match the column defaults declared in schema.prisma
// (TenantBookingPolicy.minBookingNoticeMinutes / maxBookingAdvanceDays).
const DEFAULT_MIN_BOOKING_NOTICE_MINUTES = 0;
const DEFAULT_MAX_BOOKING_ADVANCE_DAYS = 90;
// H148 default — must match TenantBookingPolicy.appointmentBufferMinutes.
const DEFAULT_APPOINTMENT_BUFFER_MINUTES = 0;

type GetTenantBookingPolicyParams = {
  tenantId: string;
};

export type TenantBookingPolicySettings = {
  tenantId: string;
  minBookingNoticeMinutes: number;
  maxBookingAdvanceDays: number;
  /** Minimum idle gap between two blocking appointments (H148). 0 = none. */
  appointmentBufferMinutes: number;
};

/**
 * Resolves the booking policy for a single tenant.
 *
 * Read-only. Does not enforce anything and is not consumed by the
 * availability engine yet (H138 only builds the persistence + resolver
 * foundation — enforcement is scoped to a later hito).
 *
 * Falls back to the schema defaults when no row exists yet for the tenant
 * (e.g. a tenant created after the H138 migration/backfill ran), so callers
 * always get a defined answer instead of null/throw.
 */
export const getTenantBookingPolicy = async ({
  tenantId,
}: GetTenantBookingPolicyParams): Promise<TenantBookingPolicySettings> => {
  const policy = await prisma.tenantBookingPolicy.findUnique({
    where: {
      tenantId,
    },
    select: {
      tenantId: true,
      minBookingNoticeMinutes: true,
      maxBookingAdvanceDays: true,
      appointmentBufferMinutes: true,
    },
  });

  if (policy) {
    return policy;
  }

  return {
    tenantId,
    minBookingNoticeMinutes: DEFAULT_MIN_BOOKING_NOTICE_MINUTES,
    maxBookingAdvanceDays: DEFAULT_MAX_BOOKING_ADVANCE_DAYS,
    appointmentBufferMinutes: DEFAULT_APPOINTMENT_BUFFER_MINUTES,
  };
};
