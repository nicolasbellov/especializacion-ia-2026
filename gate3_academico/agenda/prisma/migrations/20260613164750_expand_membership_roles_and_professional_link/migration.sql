-- AlterTable
ALTER TABLE "tenant_memberships" ADD COLUMN     "professional_id" UUID;

-- CreateIndex
CREATE UNIQUE INDEX "tenant_memberships_professional_id_key" ON "tenant_memberships"("professional_id");
-- CreateTable
CREATE TABLE "tenant_membership_roles" (
    "id" UUID NOT NULL,
    "membership_id" UUID NOT NULL,
    "role" "TenantRole" NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "tenant_membership_roles_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "tenant_membership_roles_membership_id_idx" ON "tenant_membership_roles"("membership_id");

-- CreateIndex
CREATE UNIQUE INDEX "tenant_membership_roles_membership_id_role_key" ON "tenant_membership_roles"("membership_id", "role");

-- AddForeignKey
ALTER TABLE "tenant_memberships" ADD CONSTRAINT "tenant_memberships_professional_id_fkey" FOREIGN KEY ("professional_id") REFERENCES "professionals"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "tenant_membership_roles" ADD CONSTRAINT "tenant_membership_roles_membership_id_fkey" FOREIGN KEY ("membership_id") REFERENCES "tenant_memberships"("id") ON DELETE CASCADE ON UPDATE CASCADE;
