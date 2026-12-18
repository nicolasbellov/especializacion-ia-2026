import { prisma } from "../../lib/prisma";

type GetTenantBySlugParams = {
  slug: string;
  onlyActive?: boolean;
};

export const getTenantBySlug = async ({
  slug,
  onlyActive = true,
}: GetTenantBySlugParams) => {
  return prisma.tenant.findFirst({
    where: {
      slug,
      ...(onlyActive ? { isActive: true } : {}),
    },
  });
};
