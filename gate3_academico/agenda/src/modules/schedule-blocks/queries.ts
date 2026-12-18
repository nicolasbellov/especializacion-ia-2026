import type { TenantRole } from "../../../generated/prisma/client";
import { prisma } from "../../lib/prisma";

type ListScheduleBlocksByTenantParams = {
  tenantId: string;
};

type ListScheduleBlocksByProfessionalParams = {
  tenantId: string;
  professionalId: string;
};

type ListScheduleBlocksByTenantInRangeParams = {
  tenantId: string;
  startAt: Date;
  endAt: Date;
};

type ListScheduleBlocksByProfessionalInRangeParams = {
  tenantId: string;
  professionalId: string;
  startAt: Date;
  endAt: Date;
};

const scheduleBlockSelect = {
  id: true,
  tenantId: true,
  professionalId: true,
  startAt: true,
  endAt: true,
  reason: true,
  notes: true,
  isActive: true,
  createdAt: true,
  updatedAt: true,
  professional: {
    select: {
      id: true,
      displayName: true,
      specialty: true,
      isActive: true,
    },
  },
} as const;

const scheduleBlockOrderBy = [
  { startAt: "asc" as const },
  { endAt: "asc" as const },
  { createdAt: "asc" as const },
];

export const listScheduleBlocksByTenant = async ({
  tenantId,
}: ListScheduleBlocksByTenantParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

export const listActiveScheduleBlocksByTenant = async ({
  tenantId,
}: ListScheduleBlocksByTenantParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      isActive: true,
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

export const listScheduleBlocksByProfessional = async ({
  tenantId,
  professionalId,
}: ListScheduleBlocksByProfessionalParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      professionalId,
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

export const listActiveScheduleBlocksByProfessional = async ({
  tenantId,
  professionalId,
}: ListScheduleBlocksByProfessionalParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

export const listActiveScheduleBlocksByTenantInRange = async ({
  tenantId,
  startAt,
  endAt,
}: ListScheduleBlocksByTenantInRangeParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      isActive: true,
      startAt: {
        lt: endAt,
      },
      endAt: {
        gt: startAt,
      },
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

export const listActiveScheduleBlocksByProfessionalInRange = async ({
  tenantId,
  professionalId,
  startAt,
  endAt,
}: ListScheduleBlocksByProfessionalInRangeParams) => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
      startAt: {
        lt: endAt,
      },
      endAt: {
        gt: startAt,
      },
    },
    orderBy: scheduleBlockOrderBy,
    select: scheduleBlockSelect,
  });
};

// ---------------------------------------------------------------------------
// H130-B2 — Professional self-service "Mis bloqueos" read model
// ---------------------------------------------------------------------------
//
// Read-only projection used by the professional portal (/internal/my-agenda)
// to list the authenticated professional's OWN active, current-or-future
// schedule blocks. It deliberately exposes only the minimal presentation
// fields (no professional, membership, audit or tenant identifiers) so the UI
// layer cannot leak internal data. tenantId and professionalId MUST come from
// the validated professional session, never from a query string.
// ---------------------------------------------------------------------------

export type OwnScheduleBlockListItem = {
  id: string;
  startAt: Date;
  endAt: Date;
  reason: string | null;
  isActive: boolean;
  createdAt: Date;
};

type ListUpcomingActiveScheduleBlocksForProfessionalParams = {
  tenantId: string;
  professionalId: string;
  /** Lower bound: only blocks still ending after this instant (now). */
  from: Date;
  /** Upper bound: only blocks starting before this instant (reasonable window). */
  to: Date;
};

export const listUpcomingActiveScheduleBlocksForProfessional = async ({
  tenantId,
  professionalId,
  from,
  to,
}: ListUpcomingActiveScheduleBlocksForProfessionalParams): Promise<
  OwnScheduleBlockListItem[]
> => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
      // Current or future: the block has not fully elapsed yet.
      endAt: { gt: from },
      // Bounded to a reasonable forward window.
      startAt: { lt: to },
    },
    orderBy: [{ startAt: "asc" }, { endAt: "asc" }],
    select: {
      id: true,
      startAt: true,
      endAt: true,
      reason: true,
      isActive: true,
      createdAt: true,
    },
  });
};

// ---------------------------------------------------------------------------
// H141 — Admin maintainer read model
// ---------------------------------------------------------------------------
//
// Dedicated select (own function, own type) so the shared `scheduleBlockSelect`
// used by availability and the professional self-service queries above is
// never touched. Includes the audit fields (createdByRole, deactivatedAt)
// already present on the model, reasonably useful for the admin listing.
// ---------------------------------------------------------------------------

export type AdminScheduleBlockListItem = {
  id: string;
  professionalId: string;
  professional: {
    id: string;
    displayName: string;
    specialty: string | null;
    isActive: boolean;
  };
  startAt: Date;
  endAt: Date;
  reason: string | null;
  notes: string | null;
  isActive: boolean;
  createdByRole: TenantRole | null;
  deactivatedAt: Date | null;
  createdAt: Date;
};

export const listScheduleBlocksForAdmin = async ({
  tenantId,
}: ListScheduleBlocksByTenantParams): Promise<AdminScheduleBlockListItem[]> => {
  return prisma.scheduleBlock.findMany({
    where: {
      tenantId,
    },
    orderBy: scheduleBlockOrderBy,
    select: {
      id: true,
      professionalId: true,
      professional: {
        select: {
          id: true,
          displayName: true,
          specialty: true,
          isActive: true,
        },
      },
      startAt: true,
      endAt: true,
      reason: true,
      notes: true,
      isActive: true,
      createdByRole: true,
      deactivatedAt: true,
      createdAt: true,
    },
  });
};
