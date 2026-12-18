import { prisma } from "../../lib/prisma";

// ─── Param types ──────────────────────────────────────────────────────────────

type ListProfessionalResourcesByTenantParams = {
  tenantId: string;
};

type ListActiveProfessionalResourcesByProfessionalParams = {
  tenantId: string;
  professionalId: string;
};

type ListActiveProfessionalResourcesByResourceParams = {
  tenantId: string;
  resourceId: string;
};

type ListEligibleResourcesForProfessionalParams = {
  tenantId: string;
  professionalId: string;
};

type IsProfessionalAssignedToResourceParams = {
  tenantId: string;
  professionalId: string;
  resourceId: string;
};

// ─── Selects ─────────────────────────────────────────────────────────────────

const professionalSelect = {
  id: true,
  displayName: true,
  isActive: true,
} as const;

const resourceSelect = {
  id: true,
  name: true,
  type: true,
  capacity: true,
  allocationMode: true,
  isActive: true,
} as const;

const professionalResourceSelect = {
  id: true,
  tenantId: true,
  professionalId: true,
  resourceId: true,
  isActive: true,
  createdAt: true,
  updatedAt: true,
} as const;

// ─── Queries ─────────────────────────────────────────────────────────────────

/**
 * Lists all ProfessionalResource rows (active and inactive) for a tenant.
 * Ordered by resource name then professional name for stable output.
 * Serves the future administrative maintainer.
 */
export const listProfessionalResourcesByTenant = async ({
  tenantId,
}: ListProfessionalResourcesByTenantParams) => {
  return prisma.professionalResource.findMany({
    where: {
      tenantId,
    },
    select: {
      ...professionalResourceSelect,
      professional: { select: professionalSelect },
      resource: { select: resourceSelect },
    },
    orderBy: [
      { resource: { name: "asc" } },
      { professional: { displayName: "asc" } },
    ],
  });
};

/**
 * Lists active ProfessionalResource rows for a specific professional.
 * Validates tenant membership explicitly — does not rely on FK alone.
 */
export const listActiveProfessionalResourcesByProfessional = async ({
  tenantId,
  professionalId,
}: ListActiveProfessionalResourcesByProfessionalParams) => {
  return prisma.professionalResource.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
      professional: {
        tenantId,
        isActive: true,
      },
      resource: {
        tenantId,
        isActive: true,
      },
    },
    select: {
      ...professionalResourceSelect,
      professional: { select: professionalSelect },
      resource: { select: resourceSelect },
    },
    orderBy: [
      { resource: { name: "asc" } },
    ],
  });
};

/**
 * Lists active ProfessionalResource rows for a specific resource.
 * Validates tenant membership explicitly — does not rely on FK alone.
 */
export const listActiveProfessionalResourcesByResource = async ({
  tenantId,
  resourceId,
}: ListActiveProfessionalResourcesByResourceParams) => {
  return prisma.professionalResource.findMany({
    where: {
      tenantId,
      resourceId,
      isActive: true,
      professional: {
        tenantId,
        isActive: true,
      },
      resource: {
        tenantId,
        isActive: true,
      },
    },
    select: {
      ...professionalResourceSelect,
      professional: { select: professionalSelect },
      resource: { select: resourceSelect },
    },
    orderBy: [
      { professional: { displayName: "asc" } },
    ],
  });
};

/**
 * Returns the eligible resources for a professional: only resources the
 * professional has an active ProfessionalResource row for, and where both
 * the professional and the resource are active and belong to the tenant.
 *
 * Order: dedicated first, then shared; within each mode by name asc,
 * then by id asc as tiebreaker.
 *
 * Does NOT evaluate working hours, schedule blocks, or appointments.
 * Does NOT calculate slots.
 */
export const listEligibleResourcesForProfessional = async ({
  tenantId,
  professionalId,
}: ListEligibleResourcesForProfessionalParams) => {
  const rows = await prisma.professionalResource.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
      professional: {
        tenantId,
        isActive: true,
      },
      resource: {
        tenantId,
        isActive: true,
      },
    },
    select: {
      resource: { select: resourceSelect },
    },
  });

  const resources = rows.map((r) => r.resource);

  // Explicit TypeScript sort: dedicated < shared, then name asc, then id asc.
  resources.sort((a, b) => {
    const modeOrder = (mode: string) => (mode === "dedicated" ? 0 : 1);
    const modeDiff = modeOrder(a.allocationMode) - modeOrder(b.allocationMode);
    if (modeDiff !== 0) return modeDiff;
    const nameDiff = a.name.localeCompare(b.name);
    if (nameDiff !== 0) return nameDiff;
    return a.id.localeCompare(b.id);
  });

  return resources;
};

/**
 * Returns true only when:
 * - the ProfessionalResource row exists and is active;
 * - the professional is active and belongs to tenantId;
 * - the resource is active and belongs to tenantId.
 *
 * Returns false (never throws) for all absent or inactive cases.
 */
export const isProfessionalAssignedToResource = async ({
  tenantId,
  professionalId,
  resourceId,
}: IsProfessionalAssignedToResourceParams): Promise<boolean> => {
  const row = await prisma.professionalResource.findUnique({
    where: {
      tenantId_professionalId_resourceId: {
        tenantId,
        professionalId,
        resourceId,
      },
    },
    select: {
      isActive: true,
      professional: { select: { tenantId: true, isActive: true } },
      resource: { select: { tenantId: true, isActive: true } },
    },
  });

  if (!row) return false;
  if (!row.isActive) return false;
  if (!row.professional.isActive) return false;
  if (!row.resource.isActive) return false;
  if (row.professional.tenantId !== tenantId) return false;
  if (row.resource.tenantId !== tenantId) return false;

  return true;
};
