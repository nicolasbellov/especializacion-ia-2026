import { prisma } from "../../lib/prisma";
import { addDaysToDateKey, getZonedParts, pad2, parseDateKey, toTenantDateKey } from "../../lib/tenant-calendar";
import { toBufferMs } from "../booking-policy/appointment-buffer";
import { getTenantBookingPolicy } from "../booking-policy/queries";
import { listActiveProfessionalsByTenant } from "../professionals/queries";
import { isProfessionalAssignedToResource } from "../professional-resources/queries";
import { listActiveScheduleBlocksByProfessionalInRange } from "../schedule-blocks/queries";
import { listActiveWorkingHoursByProfessional } from "../working-hours/queries";

const MINUTES_PER_DAY = 24 * 60;

type AvailabilityDateInput = Date | string;

type GetProfessionalAvailabilityForDateParams = {
  tenantId: string;
  professionalId: string;
  date: AvailabilityDateInput;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

type ListProfessionalAvailabilityForDateParams = {
  tenantId: string;
  date: AvailabilityDateInput;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

type MinuteRange = {
  startMinute: number;
  endMinute: number;
};

type WorkingHourRecord = Awaited<
  ReturnType<typeof listActiveWorkingHoursByProfessional>
>[number];

type ScheduleBlockRecord = Awaited<
  ReturnType<typeof listActiveScheduleBlocksByProfessionalInRange>
>[number];

export type AvailabilityBlock = {
  tenantId: string;
  professionalId: string;
  date: string;
  timezone: string;
  dayOfWeek: number;
  startMinute: number;
  endMinute: number;
  startTime: string;
  endTime: string;
  startAt: Date;
  endAt: Date;
  /**
   * Where the slot grid of this block starts: the beginning of the working
   * range once real schedule blocks are removed, BEFORE the booking time
   * policy trims it. Equal to startMinute/startAt unless the policy cut the
   * start of the block. Slots are generated from here so the minimum notice
   * discards early hours without shifting the remaining ones.
   */
  gridStartMinute: number;
  gridStartAt: Date;
  sourceWorkingHourId: string;
};

export type ProfessionalAvailabilityForDate = {
  tenantId: string;
  professionalId: string;
  professional: {
    id: string;
    displayName: string;
    specialty: string | null;
    isActive: boolean;
  };
  date: string;
  timezone: string;
  dayOfWeek: number;
  workingHoursCount: number;
  scheduleBlocksCount: number;
  /** Tenant buffer between blocking appointments (H148), resolved once here. */
  appointmentBufferMinutes: number;
  /** now + minimum notice: the first instant an appointment may start at. */
  earliestBookableAt: Date;
  availableBlocks: AvailabilityBlock[];
};

export const formatMinuteOfDay = (minute: number) => {
  const safeMinute = Math.max(0, Math.min(MINUTES_PER_DAY, minute));
  const hours = Math.floor(safeMinute / 60);
  const minutes = safeMinute % 60;

  return `${pad2(hours)}:${pad2(minutes)}`;
};

const toTenantMinuteOfDay = (date: Date, timezone: string) => {
  const parts = getZonedParts(date, timezone);

  return parts.hour * 60 + parts.minute;
};

const normalizeDateInputToDateKey = (
  date: AvailabilityDateInput,
  timezone: string,
) => {
  if (typeof date === "string") {
    if (/^\d{4}-\d{2}-\d{2}$/.test(date)) {
      return date;
    }

    const parsedDate = new Date(date);

    if (Number.isNaN(parsedDate.getTime())) {
      throw new Error(`Invalid date input: ${date}`);
    }

    return toTenantDateKey(parsedDate, timezone);
  }

  if (Number.isNaN(date.getTime())) {
    throw new Error("Invalid date input.");
  }

  return toTenantDateKey(date, timezone);
};

const getDayOfWeekFromDateKey = (dateKey: string) => {
  const { year, month, day } = parseDateKey(dateKey);

  return new Date(Date.UTC(year, month - 1, day)).getUTCDay();
};

const zonedTimeToUtcDate = (
  dateKey: string,
  minuteOfDay: number,
  timezone: string,
) => {
  const { year, month, day } = parseDateKey(dateKey);
  const hour = Math.floor(minuteOfDay / 60);
  const minute = minuteOfDay % 60;

  const targetUtcTime = Date.UTC(year, month - 1, day, hour, minute);
  let utcDate = new Date(targetUtcTime);

  for (let index = 0; index < 3; index += 1) {
    const parts = getZonedParts(utcDate, timezone);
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
};

const clampMinute = (minute: number) => {
  return Math.max(0, Math.min(MINUTES_PER_DAY, minute));
};

const normalizeAndMergeRanges = (ranges: MinuteRange[]) => {
  const sortedRanges = ranges
    .filter((range) => range.endMinute > range.startMinute)
    .map((range) => ({
      startMinute: clampMinute(range.startMinute),
      endMinute: clampMinute(range.endMinute),
    }))
    .sort((left, right) => {
      if (left.startMinute !== right.startMinute) {
        return left.startMinute - right.startMinute;
      }

      return left.endMinute - right.endMinute;
    });

  const mergedRanges: MinuteRange[] = [];

  for (const range of sortedRanges) {
    const lastRange = mergedRanges.at(-1);

    if (!lastRange || range.startMinute > lastRange.endMinute) {
      mergedRanges.push({ ...range });
      continue;
    }

    lastRange.endMinute = Math.max(lastRange.endMinute, range.endMinute);
  }

  return mergedRanges;
};

const subtractBlockedRanges = (
  workingRange: MinuteRange,
  blockedRanges: MinuteRange[],
) => {
  let availableRanges: MinuteRange[] = [workingRange];

  for (const blockedRange of normalizeAndMergeRanges(blockedRanges)) {
    const nextAvailableRanges: MinuteRange[] = [];

    for (const availableRange of availableRanges) {
      const hasNoOverlap =
        blockedRange.endMinute <= availableRange.startMinute ||
        blockedRange.startMinute >= availableRange.endMinute;

      if (hasNoOverlap) {
        nextAvailableRanges.push(availableRange);
        continue;
      }

      if (blockedRange.startMinute > availableRange.startMinute) {
        nextAvailableRanges.push({
          startMinute: availableRange.startMinute,
          endMinute: blockedRange.startMinute,
        });
      }

      if (blockedRange.endMinute < availableRange.endMinute) {
        nextAvailableRanges.push({
          startMinute: blockedRange.endMinute,
          endMinute: availableRange.endMinute,
        });
      }
    }

    availableRanges = nextAvailableRanges;
  }

  return availableRanges;
};

const getScheduleBlockRangeForDate = ({
  scheduleBlock,
  dateKey,
  timezone,
}: {
  scheduleBlock: ScheduleBlockRecord;
  dateKey: string;
  timezone: string;
}) => {
  const blockStartDateKey = toTenantDateKey(scheduleBlock.startAt, timezone);
  const blockEndDateKey = toTenantDateKey(scheduleBlock.endAt, timezone);

  const startMinute =
    blockStartDateKey < dateKey
      ? 0
      : toTenantMinuteOfDay(scheduleBlock.startAt, timezone);

  const endMinute =
    blockEndDateKey > dateKey
      ? MINUTES_PER_DAY
      : toTenantMinuteOfDay(scheduleBlock.endAt, timezone);

  return {
    startMinute: clampMinute(startMinute),
    endMinute: clampMinute(endMinute),
  };
};

const buildAvailabilityBlocksFromWorkingHour = ({
  tenantId,
  professionalId,
  dateKey,
  timezone,
  dayOfWeek,
  workingHour,
  scheduleBlocks,
  extraBlockedRanges = [],
}: {
  tenantId: string;
  professionalId: string;
  dateKey: string;
  timezone: string;
  dayOfWeek: number;
  workingHour: WorkingHourRecord;
  scheduleBlocks: ScheduleBlockRecord[];
  /**
   * Additional minute-ranges to subtract on top of real ScheduleBlocks — used
   * by the booking time policy (H139) to truncate/exclude a calendar day
   * without introducing a second range-subtraction mechanism.
   */
  extraBlockedRanges?: MinuteRange[];
}) => {
  const workingRange = {
    startMinute: workingHour.startMinute,
    endMinute: workingHour.endMinute,
  };

  const scheduleBlockRanges = scheduleBlocks.map((scheduleBlock) =>
    getScheduleBlockRangeForDate({
      scheduleBlock,
      dateKey,
      timezone,
    }),
  );

  // What the working hour offers once real schedule blocks are removed. The
  // booking time policy is NOT applied here: these ranges only say where a
  // slot grid starts.
  const gridRanges = subtractBlockedRanges(workingRange, scheduleBlockRanges);

  const availableRanges = subtractBlockedRanges(workingRange, [
    ...scheduleBlockRanges,
    ...extraBlockedRanges,
  ]);

  return availableRanges.map((availableRange) => {
    const gridRange = gridRanges.find(
      (range) =>
        range.startMinute <= availableRange.startMinute &&
        range.endMinute >= availableRange.endMinute,
    );
    const gridStartMinute = gridRange?.startMinute ?? availableRange.startMinute;

    return {
      tenantId,
      professionalId,
      date: dateKey,
      timezone,
      dayOfWeek,
      startMinute: availableRange.startMinute,
      endMinute: availableRange.endMinute,
      startTime: formatMinuteOfDay(availableRange.startMinute),
      endTime: formatMinuteOfDay(availableRange.endMinute),
      startAt: zonedTimeToUtcDate(
        dateKey,
        availableRange.startMinute,
        timezone,
      ),
      endAt: zonedTimeToUtcDate(dateKey, availableRange.endMinute, timezone),
      gridStartMinute,
      gridStartAt: zonedTimeToUtcDate(dateKey, gridStartMinute, timezone),
      sourceWorkingHourId: workingHour.id,
    };
  });
};

/**
 * Everything the availability of one professional depends on that does not
 * change from one calendar day to the next. Loaded once per call, also when a
 * call covers several days.
 */
type ProfessionalAvailabilityBase = {
  tenantId: string;
  professionalId: string;
  timezone: string;
  professional: ProfessionalAvailabilityForDate["professional"];
  policy: Awaited<ReturnType<typeof getTenantBookingPolicy>>;
  workingHours: WorkingHourRecord[];
};

const loadProfessionalAvailabilityBase = async ({
  tenantId,
  professionalId,
}: {
  tenantId: string;
  professionalId: string;
}): Promise<ProfessionalAvailabilityBase> => {
  const tenant = await prisma.tenant.findUnique({
    where: {
      id: tenantId,
    },
    select: {
      id: true,
      timezone: true,
    },
  });

  if (!tenant) {
    throw new Error("Tenant not found.");
  }

  const [professional, policy] = await Promise.all([
    prisma.professional.findFirst({
      where: {
        id: professionalId,
        tenantId,
        isActive: true,
      },
      select: {
        id: true,
        displayName: true,
        specialty: true,
        isActive: true,
      },
    }),
    getTenantBookingPolicy({ tenantId }),
  ]);

  if (!professional) {
    throw new Error("Professional not found for tenant.");
  }

  const workingHours = await listActiveWorkingHoursByProfessional({
    tenantId,
    professionalId,
  });

  return {
    tenantId,
    professionalId,
    timezone: tenant.timezone,
    professional,
    policy,
    workingHours,
  };
};

/**
 * Availability of one professional for one tenant-local calendar day. Pure:
 * no database access. `scheduleBlocks` may cover more days than this one;
 * only the blocks that touch the day are used.
 */
const computeProfessionalAvailabilityForDate = ({
  base,
  scheduleBlocks,
  dateKey,
  now,
}: {
  base: ProfessionalAvailabilityBase;
  scheduleBlocks: ScheduleBlockRecord[];
  dateKey: string;
  now: Date;
}): ProfessionalAvailabilityForDate => {
  const { tenantId, professionalId, timezone, policy } = base;
  const nextDateKey = addDaysToDateKey(dateKey, 1);
  const dayOfWeek = getDayOfWeekFromDateKey(dateKey);

  const dayStartAt = zonedTimeToUtcDate(dateKey, 0, timezone);
  const dayEndAt = zonedTimeToUtcDate(nextDateKey, 0, timezone);

  // Booking time policy (H139), resolved once for this call — never per slot.
  // Expressed as an extra "blocked" minute-range so it reuses the exact same
  // interval-subtraction machinery as real ScheduleBlocks, instead of a
  // second filtering mechanism.
  const todayDateKey = toTenantDateKey(now, timezone);
  const latestAllowedDateKey = addDaysToDateKey(todayDateKey, policy.maxBookingAdvanceDays);
  const earliestAllowedInstant = new Date(now.getTime() + policy.minBookingNoticeMinutes * 60_000);
  const earliestAllowedDateKey = toTenantDateKey(earliestAllowedInstant, timezone);

  let policyBlockedRange: MinuteRange | null = null;
  if (dateKey < earliestAllowedDateKey || dateKey > latestAllowedDateKey) {
    // The whole calendar day is excluded: either entirely before the
    // notice-adjusted earliest instant, or beyond the max advance window.
    policyBlockedRange = { startMinute: 0, endMinute: MINUTES_PER_DAY };
  } else if (dateKey === earliestAllowedDateKey) {
    const earliestAllowedMinute = toTenantMinuteOfDay(earliestAllowedInstant, timezone);
    if (earliestAllowedMinute > 0) {
      policyBlockedRange = { startMinute: 0, endMinute: earliestAllowedMinute };
    }
  }

  const scheduleBlocksForDay = scheduleBlocks.filter((scheduleBlock) => {
    return (
      scheduleBlock.startAt.getTime() < dayEndAt.getTime() &&
      scheduleBlock.endAt.getTime() > dayStartAt.getTime()
    );
  });

  const workingHoursForDay = base.workingHours.filter((workingHour) => {
    return workingHour.dayOfWeek === dayOfWeek;
  });

  const availableBlocks = workingHoursForDay.flatMap((workingHour) =>
    buildAvailabilityBlocksFromWorkingHour({
      tenantId,
      professionalId,
      dateKey,
      timezone,
      dayOfWeek,
      workingHour,
      scheduleBlocks: scheduleBlocksForDay,
      extraBlockedRanges: policyBlockedRange ? [policyBlockedRange] : [],
    }),
  );

  return {
    tenantId,
    professionalId,
    professional: base.professional,
    date: dateKey,
    timezone,
    dayOfWeek,
    workingHoursCount: workingHoursForDay.length,
    scheduleBlocksCount: scheduleBlocksForDay.length,
    appointmentBufferMinutes: policy.appointmentBufferMinutes,
    earliestBookableAt: earliestAllowedInstant,
    availableBlocks,
  };
};

export const getProfessionalAvailabilityForDate = async ({
  tenantId,
  professionalId,
  date,
  now = new Date(),
}: GetProfessionalAvailabilityForDateParams): Promise<ProfessionalAvailabilityForDate> => {
  const base = await loadProfessionalAvailabilityBase({ tenantId, professionalId });

  const dateKey = normalizeDateInputToDateKey(date, base.timezone);

  const scheduleBlocks = await listActiveScheduleBlocksByProfessionalInRange({
    tenantId,
    professionalId,
    startAt: zonedTimeToUtcDate(dateKey, 0, base.timezone),
    endAt: zonedTimeToUtcDate(addDaysToDateKey(dateKey, 1), 0, base.timezone),
  });

  return computeProfessionalAvailabilityForDate({
    base,
    scheduleBlocks,
    dateKey,
    now,
  });
};

export const listProfessionalAvailabilityForDate = async ({
  tenantId,
  date,
  now = new Date(),
}: ListProfessionalAvailabilityForDateParams) => {
  const professionals = await listActiveProfessionalsByTenant({
    tenantId,
  });

  return Promise.all(
    professionals.map((professional) =>
      getProfessionalAvailabilityForDate({
        tenantId,
        now,
        professionalId: professional.id,
        date,
      }),
    ),
  );
};

type GetAvailableAppointmentSlotsForDateParams = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId?: string | null;
  date: AvailabilityDateInput;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

export type AppointmentAvailabilitySlot = {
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
};

const appointmentSlotBlockingStatuses = [
  "pending",
  "confirmed",
  "arrived",
  "in_progress",
] as const;

type SlotCollisionRecord = {
  id: string;
  startAt: Date;
  endAt: Date;
};

// H148: a slot collides with an existing blocking appointment when the gap
// between them is shorter than the tenant buffer. bufferMs = 0 reduces to the
// plain half-open overlap test.
const hasSlotCollision = (
  slot: AppointmentAvailabilitySlot,
  appointments: SlotCollisionRecord[],
  bufferMs: number,
) => {
  const collisionStartTime = slot.startAt.getTime() - bufferMs;
  const collisionEndTime = slot.endAt.getTime() + bufferMs;

  return appointments.some((appointment) => {
    return (
      appointment.startAt.getTime() < collisionEndTime &&
      appointment.endAt.getTime() > collisionStartTime
    );
  });
};

/**
 * Candidate slots of one day, before looking at existing appointments.
 *
 * The grid is anchored where the working range starts (after real schedule
 * blocks) and advances by duration + buffer. The booking time policy only
 * DISCARDS the candidates that start too early; it never moves the origin of
 * the grid. A request made at 16:03 for the next day therefore offers 16:15
 * (the next point of the 10:00 grid), not 16:03.
 */
const buildCandidateSlotsForDay = ({
  availability,
  durationMinutes,
  serviceId,
  resourceId,
}: {
  availability: ProfessionalAvailabilityForDate;
  durationMinutes: number;
  serviceId: string;
  resourceId: string | null;
}): AppointmentAvailabilitySlot[] => {
  const durationMs = durationMinutes * 60 * 1000;
  // H148: consecutive candidate slots leave the tenant buffer between them.
  const stepMs = durationMs + toBufferMs(availability.appointmentBufferMinutes);
  const earliestBookableTime = availability.earliestBookableAt.getTime();

  return availability.availableBlocks.flatMap((block) => {
    const slots: AppointmentAvailabilitySlot[] = [];
    const blockEndTime = block.endAt.getTime();
    // Inclusive boundary, same as validateBookingTimePolicy: a slot starting
    // exactly at now + notice is allowed.
    const firstAllowedTime = Math.max(block.startAt.getTime(), earliestBookableTime);

    let slotStartTime = block.gridStartAt.getTime();
    if (slotStartTime < firstAllowedTime) {
      slotStartTime += Math.ceil((firstAllowedTime - slotStartTime) / stepMs) * stepMs;
    }

    for (; slotStartTime + durationMs <= blockEndTime; slotStartTime += stepMs) {
      const startAt = new Date(slotStartTime);
      const endAt = new Date(slotStartTime + durationMs);

      slots.push({
        tenantId: availability.tenantId,
        serviceId,
        professionalId: availability.professionalId,
        resourceId,
        date: availability.date,
        startAt,
        endAt,
        startTime: formatMinuteOfDay(
          toTenantMinuteOfDay(startAt, availability.timezone),
        ),
        endTime: formatMinuteOfDay(toTenantMinuteOfDay(endAt, availability.timezone)),
        durationMinutes,
      });
    }

    return slots;
  });
};

/** Upper bound for one range call. Not a booking rule: the policy decides what is bookable. */
const MAX_SLOT_RANGE_DAYS = 92;

type GetAvailableAppointmentSlotsForDateRangeParams = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId?: string | null;
  /** First tenant-local calendar day of the range. */
  startDate: AvailabilityDateInput;
  /** Number of consecutive calendar days, starting at startDate. */
  days: number;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

export type AppointmentAvailabilitySlotsForDate = {
  date: string;
  slots: AppointmentAvailabilitySlot[];
};

/**
 * Available slots for several consecutive days with a fixed number of
 * queries: service, professional, assignment, resource, policy, working
 * hours, schedule blocks and appointments are read once for the whole range,
 * never once per day or per slot. getAvailableAppointmentSlotsForDate is this
 * same function with a one-day range, so both always agree.
 *
 * Returns one entry per day, in order. Returns an empty array when the
 * combination itself is not bookable (unknown or inactive service,
 * professional, assignment or resource).
 */
export const getAvailableAppointmentSlotsForDateRange = async ({
  tenantId,
  serviceId,
  professionalId,
  resourceId,
  startDate,
  days,
  now = new Date(),
}: GetAvailableAppointmentSlotsForDateRangeParams): Promise<AppointmentAvailabilitySlotsForDate[]> => {
  const normalizedResourceId = resourceId?.trim() || null;

  const service = await prisma.service.findFirst({
    where: {
      id: serviceId,
      tenantId,
      isActive: true,
    },
    select: {
      id: true,
      durationMinutes: true,
      requiresResource: true,
    },
  });

  if (!service || service.durationMinutes <= 0) {
    return [];
  }

  if (service.requiresResource && !normalizedResourceId) {
    return [];
  }

  const professional = await prisma.professional.findFirst({
    where: {
      id: professionalId,
      tenantId,
      isActive: true,
    },
    select: {
      id: true,
    },
  });

  if (!professional) {
    return [];
  }

  const professionalService = await prisma.professionalService.findUnique({
    where: {
      tenantId_professionalId_serviceId: {
        tenantId,
        professionalId,
        serviceId,
      },
    },
  });

  if (!professionalService || !professionalService.isActive) {
    return [];
  }

  if (normalizedResourceId) {
    const resource = await prisma.resource.findFirst({
      where: {
        id: normalizedResourceId,
        tenantId,
        isActive: true,
      },
      select: {
        id: true,
      },
    });

    if (!resource) {
      return [];
    }

    if (service.requiresResource) {
      const isAssigned = await isProfessionalAssignedToResource({
        tenantId,
        professionalId,
        resourceId: normalizedResourceId,
      });

      if (!isAssigned) {
        return [];
      }
    }
  }

  const base = await loadProfessionalAvailabilityBase({ tenantId, professionalId });

  const firstDateKey = normalizeDateInputToDateKey(startDate, base.timezone);
  const dayCount = Math.max(1, Math.min(MAX_SLOT_RANGE_DAYS, Math.trunc(days) || 1));
  const dateKeys = Array.from({ length: dayCount }, (_, index) =>
    addDaysToDateKey(firstDateKey, index),
  );

  const scheduleBlocks = await listActiveScheduleBlocksByProfessionalInRange({
    tenantId,
    professionalId,
    startAt: zonedTimeToUtcDate(firstDateKey, 0, base.timezone),
    endAt: zonedTimeToUtcDate(addDaysToDateKey(firstDateKey, dayCount), 0, base.timezone),
  });

  const candidatesByDate = dateKeys.map((dateKey) => ({
    date: dateKey,
    slots: buildCandidateSlotsForDay({
      availability: computeProfessionalAvailabilityForDate({
        base,
        scheduleBlocks,
        dateKey,
        now,
      }),
      durationMinutes: service.durationMinutes,
      serviceId: service.id,
      resourceId: normalizedResourceId,
    }),
  }));

  const candidateSlots = candidatesByDate.flatMap((day) => day.slots);

  if (candidateSlots.length === 0) {
    return candidatesByDate;
  }

  const bufferMs = toBufferMs(base.policy.appointmentBufferMinutes);
  const rangeStartAt = new Date(
    candidateSlots.reduce((min, slot) => Math.min(min, slot.startAt.getTime()), Infinity) - bufferMs,
  );
  const rangeEndAt = new Date(
    candidateSlots.reduce((max, slot) => Math.max(max, slot.endAt.getTime()), -Infinity) + bufferMs,
  );

  const [professionalAppointments, resourceAppointments] = await Promise.all([
    prisma.appointment.findMany({
      where: {
        tenantId,
        professionalId,
        status: {
          in: [...appointmentSlotBlockingStatuses],
        },
        startAt: {
          lt: rangeEndAt,
        },
        endAt: {
          gt: rangeStartAt,
        },
      },
      select: {
        id: true,
        startAt: true,
        endAt: true,
      },
    }),
    normalizedResourceId
      ? prisma.appointment.findMany({
          where: {
            tenantId,
            resourceId: normalizedResourceId,
            status: {
              in: [...appointmentSlotBlockingStatuses],
            },
            startAt: {
              lt: rangeEndAt,
            },
            endAt: {
              gt: rangeStartAt,
            },
          },
          select: {
            id: true,
            startAt: true,
            endAt: true,
          },
        })
      : Promise.resolve([]),
  ]);

  return candidatesByDate.map((day) => ({
    date: day.date,
    slots: day.slots.filter((slot) => {
      const hasProfessionalCollision = hasSlotCollision(
        slot,
        professionalAppointments,
        bufferMs,
      );
      const hasResourceCollision = hasSlotCollision(
        slot,
        resourceAppointments,
        bufferMs,
      );

      return !hasProfessionalCollision && !hasResourceCollision;
    }),
  }));
};

export const getAvailableAppointmentSlotsForDate = async ({
  tenantId,
  serviceId,
  professionalId,
  resourceId,
  date,
  now = new Date(),
}: GetAvailableAppointmentSlotsForDateParams): Promise<AppointmentAvailabilitySlot[]> => {
  const [day] = await getAvailableAppointmentSlotsForDateRange({
    tenantId,
    serviceId,
    professionalId,
    resourceId,
    startDate: date,
    days: 1,
    now,
  });

  return day?.slots ?? [];
};

// ─── Exported timezone helpers (used by reschedule command) ──────────────────

/** Day of week (0=Sun … 6=Sat) for a UTC instant in the given tenant timezone. */
export const getTenantDayOfWeek = (date: Date, timezone: string): number => {
  const { year, month, day } = getZonedParts(date, timezone);
  return new Date(Date.UTC(year, month - 1, day)).getUTCDay();
};

/** Minutes elapsed since midnight in the given tenant timezone. */
export const getTenantMinuteOfDay = (date: Date, timezone: string): number => {
  const { hour, minute } = getZonedParts(date, timezone);
  return hour * 60 + minute;
};

// ─── Reschedule availability query ───────────────────────────────────────────

export type GetAvailableRescheduleSlotsParams = {
  tenantId: string;
  professionalId: string;
  resourceId: string | null;
  /** Historical duration from the appointment snapshot — NOT the current service catalog. */
  durationMinutes: number;
  date: AvailabilityDateInput;
  /** Appointment ID to exclude from collision detection (the original being rescheduled). */
  excludeAppointmentId: string;
  /** Injectable "current" instant, for deterministic tests. Defaults to the real clock. */
  now?: Date;
};

/**
 * Returns available slots for a reschedule operation.
 *
 * Identical contract to getAvailableAppointmentSlotsForDate except:
 * - Uses durationMinutes from the historical appointment snapshot (not the service catalog).
 * - Excludes the original appointment from professional and resource collision checks.
 */
export const getAvailableRescheduleSlots = async ({
  tenantId,
  professionalId,
  resourceId,
  durationMinutes,
  date,
  excludeAppointmentId,
  now = new Date(),
}: GetAvailableRescheduleSlotsParams): Promise<AppointmentAvailabilitySlot[]> => {
  if (durationMinutes <= 0) return [];

  const professional = await prisma.professional.findFirst({
    where: { id: professionalId, tenantId, isActive: true },
    select: { id: true },
  });
  if (!professional) return [];

  const availability = await getProfessionalAvailabilityForDate({
    tenantId,
    professionalId,
    date,
    now,
  });

  // H148: same buffer rule as getAvailableAppointmentSlotsForDate.
  const bufferMs = toBufferMs(availability.appointmentBufferMinutes);

  // Same grid as a new appointment: anchored to the working range, with the
  // booking time policy only discarding the candidates that start too early.
  const candidateSlots = buildCandidateSlotsForDay({
    availability,
    durationMinutes,
    serviceId: "",
    resourceId: resourceId ?? null,
  });

  if (candidateSlots.length === 0) return [];

  const rangeStartAt = new Date(
    Math.min(...candidateSlots.map((s) => s.startAt.getTime())) - bufferMs,
  );
  const rangeEndAt = new Date(
    Math.max(...candidateSlots.map((s) => s.endAt.getTime())) + bufferMs,
  );

  const [professionalAppointments, resourceAppointments] = await Promise.all([
    prisma.appointment.findMany({
      where: {
        tenantId,
        professionalId,
        id: { not: excludeAppointmentId },
        status: { in: [...appointmentSlotBlockingStatuses] },
        startAt: { lt: rangeEndAt },
        endAt: { gt: rangeStartAt },
      },
      select: { id: true, startAt: true, endAt: true },
    }),
    resourceId
      ? prisma.appointment.findMany({
          where: {
            tenantId,
            resourceId,
            id: { not: excludeAppointmentId },
            status: { in: [...appointmentSlotBlockingStatuses] },
            startAt: { lt: rangeEndAt },
            endAt: { gt: rangeStartAt },
          },
          select: { id: true, startAt: true, endAt: true },
        })
      : Promise.resolve([]),
  ]);

  return candidateSlots.filter((slot) => {
    return (
      !hasSlotCollision(slot, professionalAppointments, bufferMs) &&
      !hasSlotCollision(slot, resourceAppointments, bufferMs)
    );
  });
};
