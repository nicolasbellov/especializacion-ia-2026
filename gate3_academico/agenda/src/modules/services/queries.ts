import { prisma } from "../../lib/prisma";

type ListActiveServicesByTenantParams = {
  tenantId: string;
};

type ListServicesByTenantParams = {
  tenantId: string;
};

export const listActiveServicesByTenant = async ({
  tenantId,
}: ListActiveServicesByTenantParams) => {
  return prisma.service.findMany({
    where: {
      tenantId,
      isActive: true,
    },
    include: {
      serviceCategory: true,
    },
    orderBy: {
      name: "asc",
    },
  });
};

export const listServicesByTenant = async ({
  tenantId,
}: ListServicesByTenantParams) => {
  return prisma.service.findMany({
    where: {
      tenantId,
    },
    orderBy: [
      { name: "asc" },
      { createdAt: "desc" },
    ],
    select: {
      id: true,
      name: true,
      description: true,
      durationMinutes: true,
      priceAmount: true,
      currency: true,
      requiresResource: true,
      isActive: true,
      createdAt: true,
      updatedAt: true,
      serviceCategory: {
        select: {
          id: true,
          name: true,
          isActive: true,
          displayOrder: true,
        },
      },
    },
  });
};
