-- CreateTable
CREATE TABLE "schedule_blocks" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "professional_id" UUID NOT NULL,
    "start_at" TIMESTAMP(3) NOT NULL,
    "end_at" TIMESTAMP(3) NOT NULL,
    "reason" TEXT,
    "notes" TEXT,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "schedule_blocks_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "schedule_blocks_tenant_id_idx" ON "schedule_blocks"("tenant_id");

-- CreateIndex
CREATE INDEX "schedule_blocks_tenant_id_is_active_idx" ON "schedule_blocks"("tenant_id", "is_active");

-- CreateIndex
CREATE INDEX "schedule_blocks_tenant_id_professional_id_start_at_idx" ON "schedule_blocks"("tenant_id", "professional_id", "start_at");

-- CreateIndex
CREATE INDEX "schedule_blocks_tenant_id_professional_id_is_active_idx" ON "schedule_blocks"("tenant_id", "professional_id", "is_active");

-- AddForeignKey
ALTER TABLE "schedule_blocks" ADD CONSTRAINT "schedule_blocks_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "schedule_blocks" ADD CONSTRAINT "schedule_blocks_professional_id_fkey" FOREIGN KEY ("professional_id") REFERENCES "professionals"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
