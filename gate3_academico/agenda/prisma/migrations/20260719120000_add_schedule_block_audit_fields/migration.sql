-- AlterTable
ALTER TABLE "schedule_blocks" ADD COLUMN     "created_by_membership_id" UUID,
ADD COLUMN     "created_by_role" "TenantRole",
ADD COLUMN     "deactivated_at" TIMESTAMP(3),
ADD COLUMN     "deactivated_by_membership_id" UUID;

-- CreateIndex
CREATE INDEX "schedule_blocks_created_by_membership_id_idx" ON "schedule_blocks"("created_by_membership_id");

-- CreateIndex
CREATE INDEX "schedule_blocks_deactivated_by_membership_id_idx" ON "schedule_blocks"("deactivated_by_membership_id");

-- AddForeignKey
ALTER TABLE "schedule_blocks" ADD CONSTRAINT "schedule_blocks_created_by_membership_id_fkey" FOREIGN KEY ("created_by_membership_id") REFERENCES "tenant_memberships"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "schedule_blocks" ADD CONSTRAINT "schedule_blocks_deactivated_by_membership_id_fkey" FOREIGN KEY ("deactivated_by_membership_id") REFERENCES "tenant_memberships"("id") ON DELETE SET NULL ON UPDATE CASCADE;
