import { prisma } from "../../lib/prisma";

type ListActiveProfessionalsByTenantParams = {
  tenantId: string;
  serviceId?: string;
};

type ListProfessionalsByTenantParams = {
  tenantId: string;
};

type GetProfessionalByIdForTenantParams = {
  tenantId: string;
  professionalId: string;
};

// Fail-closed: always scoped by both id AND tenantId.
export const getProfessionalByIdForTenant = async ({
  tenantId,
  professionalId,
}: GetProfessionalByIdForTenantParams) => {
  return prisma.professional.findFirst({
    where: {
      id: professionalId,
      tenantId,
    },
    select: {
      id: true,
      displayName: true,
      phone: true,
      specialty: true,
      specialtyId: true,
      isActive: true,
      mainSpecialty: {
        select: {
          id: true,
          name: true,
          isActive: true,
        },
      },
    },
  });
};

export const listActiveProfessionalsByTenant = async ({
  tenantId,
  serviceId,
}: ListActiveProfessionalsByTenantParams) => {
  return prisma.professional.findMany({
    where: {
      tenantId,
      isActive: true,
      ...(serviceId
        ? {
            professionalServices: {
              some: {
                serviceId,
                isActive: true,
              },
            },
          }
        : {}),
    },
    orderBy: {
      displayName: "asc",
    },
    include: {
      mainSpecialty: {
        select: {
          id: true,
          name: true,
          isActive: true,
        },
      },
    },
  });
};

export const listProfessionalsByTenant = async ({
  tenantId,
}: ListProfessionalsByTenantParams) => {
  return prisma.professional.findMany({
    where: {
      tenantId,
    },
    orderBy: [
      { displayName: "asc" },
      { createdAt: "desc" },
    ],
    select: {
      id: true,
      displayName: true,
      email: true,
      phone: true,
      specialty: true,
      specialtyId: true,
      isActive: true,
      createdAt: true,
      updatedAt: true,
      mainSpecialty: {
        select: {
          id: true,
          name: true,
          isActive: true,
        },
      },
    },
  });
};
