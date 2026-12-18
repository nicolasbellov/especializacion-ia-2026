import { prisma } from "../../lib/prisma";

type ListWorkingHoursByTenantParams = {
  tenantId: string;
};

type ListWorkingHoursByProfessionalParams = {
  tenantId: string;
  professionalId: string;
};

type GetWorkingHourByIdParams = {
  tenantId: string;
  workingHourId: string;
};

const workingHourSelect = {
  id: true,
  tenantId: true,
  professionalId: true,
  dayOfWeek: true,
  startMinute: true,
  endMinute: true,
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

const workingHourOrderBy = [
  { dayOfWeek: "asc" as const },
  { startMinute: "asc" as const },
  { endMinute: "asc" as const },
  { createdAt: "asc" as const },
];

export const listWorkingHoursByTenant = async ({
  tenantId,
}: ListWorkingHoursByTenantParams) => {
  return prisma.workingHour.findMany({
    where: {
      tenantId,
    },
    orderBy: workingHourOrderBy,
    select: workingHourSelect,
  });
};

export const listActiveWorkingHoursByTenant = async ({
  tenantId,
}: ListWorkingHoursByTenantParams) => {
  return prisma.workingHour.findMany({
    where: {
      tenantId,
      isActive: true,
    },
    orderBy: workingHourOrderBy,
    select: workingHourSelect,
  });
};

export const listWorkingHoursByProfessional = async ({
  tenantId,
  professionalId,
}: ListWorkingHoursByProfessionalParams) => {
  return prisma.workingHour.findMany({
    where: {
      tenantId,
      professionalId,
    },
    orderBy: workingHourOrderBy,
    select: workingHourSelect,
  });
};

export const listActiveWorkingHoursByProfessional = async ({
  tenantId,
  professionalId,
}: ListWorkingHoursByProfessionalParams) => {
  return prisma.workingHour.findMany({
    where: {
      tenantId,
      professionalId,
      isActive: true,
    },
    orderBy: workingHourOrderBy,
    select: workingHourSelect,
  });
};

/**
 * Fetches a single WorkingHour scoped to the tenant — used by the edit page.
 * Returns null if it does not exist OR belongs to a different tenant (never
 * distinguishes the two, to avoid leaking cross-tenant existence).
 */
export const getWorkingHourById = async ({
  tenantId,
  workingHourId,
}: GetWorkingHourByIdParams) => {
  return prisma.workingHour.findFirst({
    where: {
      id: workingHourId,
      tenantId,
    },
    select: workingHourSelect,
  });
};
