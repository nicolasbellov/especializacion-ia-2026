import { prisma } from "../../lib/prisma";
import { getAvailableAppointmentSlotsForDateRange } from "../availability/queries";
import { listEligibleResourcesForProfessional } from "../professional-resources/queries";

export type PublicBookingResourceResolutionStrategy =
  | "not_required"
  | "first_available_resource_by_name"
  | "unresolved";

export type PublicBookingSlot = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  date: string;
  startAt: Date;
  endAt: Date;
  startTime: string;
  endTime: string;
  durationMinutes: number;
  hasResolvedResource: boolean;
  resourceResolutionStrategy: PublicBookingResourceResolutionStrategy;
};

type GetPublicBookingSlotsForDateInput = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  date: string;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

type GetPublicBookingSlotsForDateRangeInput = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  /** First tenant-local calendar day (YYYY-MM-DD). */
  startDate: string;
  /** Number of consecutive calendar days, starting at startDate. */
  days: number;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

export type PublicBookingSlotsForDate = {
  date: string;
  slots: PublicBookingSlot[];
};

type NormalizedAvailableSlot = {
  startAt: Date;
  endAt: Date;
  startTime: string;
  endTime: string;
  durationMinutes: number;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function toDate(value: unknown): Date | null {
  if (value instanceof Date && !Number.isNaN(value.getTime())) {
    return value;
  }

  if (typeof value === "string" || typeof value === "number") {
    const parsed = new Date(value);

    if (!Number.isNaN(parsed.getTime())) {
      return parsed;
    }
  }

  return null;
}

function formatTimeFromDate(value: Date): string {
  return value.toISOString().slice(11, 16);
}

function calculateDurationMinutes(startAt: Date, endAt: Date): number {
  return Math.round((endAt.getTime() - startAt.getTime()) / 60000);
}

function normalizeAvailableSlot(
  value: unknown,
  fallbackDurationMinutes: number,
): NormalizedAvailableSlot | null {
  if (!isRecord(value)) {
    return null;
  }

  const startAt = toDate(value.startAt);
  const endAt = toDate(value.endAt);

  if (!startAt || !endAt) {
    return null;
  }

  const calculatedDurationMinutes = calculateDurationMinutes(startAt, endAt);

  if (calculatedDurationMinutes <= 0) {
    return null;
  }

  const durationMinutes =
    typeof value.durationMinutes === "number" && value.durationMinutes > 0
      ? value.durationMinutes
      : fallbackDurationMinutes > 0
        ? fallbackDurationMinutes
        : calculatedDurationMinutes;

  return {
    startAt,
    endAt,
    startTime:
      typeof value.startTime === "string"
        ? value.startTime
        : formatTimeFromDate(startAt),
    endTime:
      typeof value.endTime === "string"
        ? value.endTime
        : formatTimeFromDate(endAt),
    durationMinutes,
  };
}

function toPublicBookingSlot(input: {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  date: string;
  slot: NormalizedAvailableSlot;
  hasResolvedResource: boolean;
  resourceResolutionStrategy: PublicBookingResourceResolutionStrategy;
}): PublicBookingSlot {
  return {
    tenantId: input.tenantId,
    serviceId: input.serviceId,
    professionalId: input.professionalId,
    resourceId: input.resourceId,
    date: input.date,
    startAt: input.slot.startAt,
    endAt: input.slot.endAt,
    startTime: input.slot.startTime,
    endTime: input.slot.endTime,
    durationMinutes: input.slot.durationMinutes,
    hasResolvedResource: input.hasResolvedResource,
    resourceResolutionStrategy: input.resourceResolutionStrategy,
  };
}

function buildSlotKey(slot: Pick<PublicBookingSlot, "startAt" | "endAt">): string {
  return `${slot.startAt.getTime()}|${slot.endAt.getTime()}`;
}

type CandidateSlotsForResourceInput = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  startDate: string;
  days: number;
  now?: Date;
  fallbackDurationMinutes: number;
  hasResolvedResource: boolean;
  resourceResolutionStrategy: PublicBookingResourceResolutionStrategy;
};

/**
 * Slots of one resource (or of no resource) for several consecutive days,
 * read from the availability engine in a single range call.
 */
async function getCandidateSlotsForResourceInRange(
  input: CandidateSlotsForResourceInput,
): Promise<PublicBookingSlotsForDate[]> {
  const days = await getAvailableAppointmentSlotsForDateRange({
    tenantId: input.tenantId,
    serviceId: input.serviceId,
    professionalId: input.professionalId,
    resourceId: input.resourceId,
    startDate: input.startDate,
    days: input.days,
    ...(input.now ? { now: input.now } : {}),
  });

  return days.map((day) => ({
    date: day.date,
    slots: (day.slots as unknown[])
      .map((rawSlot) =>
        normalizeAvailableSlot(rawSlot, input.fallbackDurationMinutes),
      )
      .filter((slot): slot is NormalizedAvailableSlot => slot !== null)
      .map((slot) =>
        toPublicBookingSlot({
          tenantId: input.tenantId,
          serviceId: input.serviceId,
          professionalId: input.professionalId,
          resourceId: input.resourceId,
          date: day.date,
          slot,
          hasResolvedResource: input.hasResolvedResource,
          resourceResolutionStrategy: input.resourceResolutionStrategy,
        }),
      ),
  }));
}

/**
 * Public availability for several consecutive tenant-local days, in order.
 * Same rules as getPublicBookingSlotsForDate (which is this function with a
 * one-day range): duration, working hours, schedule blocks, booking time
 * policy, buffer, existing appointments and, when the service requires one,
 * the first eligible resource that is free at each time.
 *
 * The number of queries does not grow with the number of days: one engine
 * range call per eligible resource (a single call when no resource is needed).
 *
 * Returns an empty array when the combination is not bookable at all.
 */
export async function getPublicBookingSlotsForDateRange(
  input: GetPublicBookingSlotsForDateRangeInput,
): Promise<PublicBookingSlotsForDate[]> {
  const service = await prisma.service.findFirst({
    where: {
      id: input.serviceId,
      tenantId: input.tenantId,
      isActive: true,
    },
    select: {
      id: true,
      tenantId: true,
      durationMinutes: true,
      requiresResource: true,
    },
  });

  if (!service) {
    return [];
  }

  if (service.durationMinutes <= 0) {
    return [];
  }

  if (!service.requiresResource) {
    return getCandidateSlotsForResourceInRange({
      tenantId: input.tenantId,
      serviceId: input.serviceId,
      professionalId: input.professionalId,
      resourceId: null,
      startDate: input.startDate,
      days: input.days,
      now: input.now,
      fallbackDurationMinutes: service.durationMinutes,
      hasResolvedResource: false,
      resourceResolutionStrategy: "not_required",
    });
  }

  const resources = await listEligibleResourcesForProfessional({ tenantId: input.tenantId, professionalId: input.professionalId });

  if (resources.length === 0) {
    return [];
  }

  const dates: string[] = [];
  const slotsByDateAndTime = new Map<string, Map<string, PublicBookingSlot>>();

  for (const resource of resources) {
    const daysForResource = await getCandidateSlotsForResourceInRange({
      tenantId: input.tenantId,
      serviceId: input.serviceId,
      professionalId: input.professionalId,
      resourceId: resource.id,
      startDate: input.startDate,
      days: input.days,
      now: input.now,
      fallbackDurationMinutes: service.durationMinutes,
      hasResolvedResource: true,
      resourceResolutionStrategy: "first_available_resource_by_name",
    });

    for (const day of daysForResource) {
      let slotsByTime = slotsByDateAndTime.get(day.date);

      if (!slotsByTime) {
        slotsByTime = new Map<string, PublicBookingSlot>();
        slotsByDateAndTime.set(day.date, slotsByTime);
        dates.push(day.date);
      }

      for (const slot of day.slots) {
        const key = buildSlotKey(slot);

        if (!slotsByTime.has(key)) {
          slotsByTime.set(key, slot);
        }
      }
    }
  }

  return dates.sort().map((date) => ({
    date,
    slots: Array.from(slotsByDateAndTime.get(date)?.values() ?? []).sort(
      (left, right) => left.startAt.getTime() - right.startAt.getTime(),
    ),
  }));
}

export async function getPublicBookingSlotsForDate(
  input: GetPublicBookingSlotsForDateInput,
): Promise<PublicBookingSlot[]> {
  const [day] = await getPublicBookingSlotsForDateRange({
    tenantId: input.tenantId,
    serviceId: input.serviceId,
    professionalId: input.professionalId,
    startDate: input.date,
    days: 1,
    now: input.now,
  });

  return day?.slots ?? [];
}
