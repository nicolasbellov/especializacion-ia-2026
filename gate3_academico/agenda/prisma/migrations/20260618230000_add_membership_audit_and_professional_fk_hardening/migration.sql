-- CreateEnum
CREATE TYPE "membership_audit_event_type" AS ENUM ('membership_activated', 'membership_deactivated', 'role_granted', 'role_revoked', 'professional_linked', 'professional_changed', 'professional_unlinked');

-- CreateTable
CREATE TABLE "membership_audit_logs" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "membership_id" UUID NOT NULL,
    "target_user_id" UUID NOT NULL,
    "actor_membership_id" UUID NOT NULL,
    "actor_user_id" UUID NOT NULL,
    "actor_role" "TenantRole" NOT NULL,
    "event_type" "membership_audit_event_type" NOT NULL,
    "role" "TenantRole",
    "previous_professional_id" UUID,
    "new_professional_id" UUID,
    "previous_membership_active" BOOLEAN,
    "new_membership_active" BOOLEAN,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "membership_audit_logs_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "membership_audit_logs_tenant_id_created_at_idx" ON "membership_audit_logs"("tenant_id", "created_at");

-- CreateIndex
CREATE INDEX "membership_audit_logs_tenant_id_event_type_created_at_idx" ON "membership_audit_logs"("tenant_id", "event_type", "created_at");

-- CreateIndex
CREATE INDEX "membership_audit_logs_membership_id_created_at_idx" ON "membership_audit_logs"("membership_id", "created_at");

-- CreateIndex
CREATE INDEX "membership_audit_logs_actor_membership_id_created_at_idx" ON "membership_audit_logs"("actor_membership_id", "created_at");

-- AddForeignKey (audit → tenant)
ALTER TABLE "membership_audit_logs" ADD CONSTRAINT "membership_audit_logs_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey (audit → target membership)
ALTER TABLE "membership_audit_logs" ADD CONSTRAINT "membership_audit_logs_membership_id_fkey" FOREIGN KEY ("membership_id") REFERENCES "tenant_memberships"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey (audit → actor membership)
ALTER TABLE "membership_audit_logs" ADD CONSTRAINT "membership_audit_logs_actor_membership_id_fkey" FOREIGN KEY ("actor_membership_id") REFERENCES "tenant_memberships"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- DropForeignKey (simple professional_id → professionals.id)
ALTER TABLE "tenant_memberships" DROP CONSTRAINT "tenant_memberships_professional_id_fkey";

-- CreateIndex (composite unique required by Prisma for one-to-one recognition)
CREATE UNIQUE INDEX "tenant_memberships_tenant_id_professional_id_key" ON "tenant_memberships"("tenant_id", "professional_id");

-- AddForeignKey (composite tenant-safe: tenant_memberships(tenant_id, professional_id) → professionals(tenant_id, id))
ALTER TABLE "tenant_memberships" ADD CONSTRAINT "tenant_memberships_tenant_id_professional_id_fkey" FOREIGN KEY ("tenant_id", "professional_id") REFERENCES "professionals"("tenant_id", "id") ON DELETE RESTRICT ON UPDATE CASCADE;
