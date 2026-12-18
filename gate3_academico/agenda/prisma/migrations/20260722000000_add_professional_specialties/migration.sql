-- AlterTable
ALTER TABLE "professionals" ADD COLUMN     "specialty_id" UUID;

-- CreateTable
CREATE TABLE "specialties" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "name" TEXT NOT NULL,
    "normalized_name" TEXT NOT NULL,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "specialties_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "specialties_tenant_id_idx" ON "specialties"("tenant_id");

-- CreateIndex
CREATE INDEX "specialties_tenant_id_is_active_idx" ON "specialties"("tenant_id", "is_active");

-- CreateIndex
CREATE UNIQUE INDEX "specialties_tenant_id_normalized_name_key" ON "specialties"("tenant_id", "normalized_name");

-- CreateIndex
CREATE INDEX "professionals_tenant_id_specialty_id_idx" ON "professionals"("tenant_id", "specialty_id");

-- AddForeignKey
ALTER TABLE "professionals" ADD CONSTRAINT "professionals_specialty_id_fkey" FOREIGN KEY ("specialty_id") REFERENCES "specialties"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "specialties" ADD CONSTRAINT "specialties_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
