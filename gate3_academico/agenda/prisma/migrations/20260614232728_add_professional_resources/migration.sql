/*
  Warnings:

  - A unique constraint covering the columns `[tenant_id,id]` on the table `professionals` will be added. If there are existing duplicate values, this will fail.
  - A unique constraint covering the columns `[tenant_id,id]` on the table `resources` will be added. If there are existing duplicate values, this will fail.

*/
-- CreateEnum
CREATE TYPE "ResourceAllocationMode" AS ENUM ('dedicated', 'shared');

-- AlterTable
ALTER TABLE "resources" ADD COLUMN     "allocation_mode" "ResourceAllocationMode" NOT NULL DEFAULT 'shared';

-- CreateTable
CREATE TABLE "professional_resources" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "professional_id" UUID NOT NULL,
    "resource_id" UUID NOT NULL,
    "is_active" BOOLEAN NOT NULL DEFAULT true,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "professional_resources_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "professional_resources_tenant_id_professional_id_is_active_idx" ON "professional_resources"("tenant_id", "professional_id", "is_active");

-- CreateIndex
CREATE INDEX "professional_resources_tenant_id_resource_id_is_active_idx" ON "professional_resources"("tenant_id", "resource_id", "is_active");

-- CreateIndex
CREATE UNIQUE INDEX "professional_resources_tenant_id_professional_id_resource_i_key" ON "professional_resources"("tenant_id", "professional_id", "resource_id");

-- CreateIndex
CREATE UNIQUE INDEX "professionals_tenant_id_id_key" ON "professionals"("tenant_id", "id");

-- CreateIndex
CREATE UNIQUE INDEX "resources_tenant_id_id_key" ON "resources"("tenant_id", "id");

-- AddForeignKey
ALTER TABLE "professional_resources" ADD CONSTRAINT "professional_resources_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "professional_resources" ADD CONSTRAINT "professional_resources_tenant_id_professional_id_fkey" FOREIGN KEY ("tenant_id", "professional_id") REFERENCES "professionals"("tenant_id", "id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "professional_resources" ADD CONSTRAINT "professional_resources_tenant_id_resource_id_fkey" FOREIGN KEY ("tenant_id", "resource_id") REFERENCES "resources"("tenant_id", "id") ON DELETE RESTRICT ON UPDATE CASCADE;
