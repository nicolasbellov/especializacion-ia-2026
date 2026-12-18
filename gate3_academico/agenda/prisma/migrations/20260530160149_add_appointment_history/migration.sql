-- CreateTable
CREATE TABLE "appointment_history" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "appointment_id" UUID NOT NULL,
    "event_type" TEXT NOT NULL,
    "from_status" "AppointmentStatus",
    "to_status" "AppointmentStatus",
    "from_start_at" TIMESTAMP(3),
    "to_start_at" TIMESTAMP(3),
    "from_end_at" TIMESTAMP(3),
    "to_end_at" TIMESTAMP(3),
    "from_professional_id" UUID,
    "to_professional_id" UUID,
    "from_resource_id" UUID,
    "to_resource_id" UUID,
    "reason" TEXT,
    "notes" TEXT,
    "actor_type" TEXT NOT NULL DEFAULT 'system',
    "actor_label" TEXT,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "appointment_history_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE INDEX "appointment_history_tenant_id_idx" ON "appointment_history"("tenant_id");

-- CreateIndex
CREATE INDEX "appointment_history_appointment_id_idx" ON "appointment_history"("appointment_id");

-- CreateIndex
CREATE INDEX "appointment_history_tenant_id_appointment_id_created_at_idx" ON "appointment_history"("tenant_id", "appointment_id", "created_at");

-- CreateIndex
CREATE INDEX "appointment_history_tenant_id_created_at_idx" ON "appointment_history"("tenant_id", "created_at");

-- CreateIndex
CREATE INDEX "appointment_history_tenant_id_event_type_idx" ON "appointment_history"("tenant_id", "event_type");

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_appointment_id_fkey" FOREIGN KEY ("appointment_id") REFERENCES "appointments"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_from_professional_id_fkey" FOREIGN KEY ("from_professional_id") REFERENCES "professionals"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_to_professional_id_fkey" FOREIGN KEY ("to_professional_id") REFERENCES "professionals"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_from_resource_id_fkey" FOREIGN KEY ("from_resource_id") REFERENCES "resources"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "appointment_history" ADD CONSTRAINT "appointment_history_to_resource_id_fkey" FOREIGN KEY ("to_resource_id") REFERENCES "resources"("id") ON DELETE SET NULL ON UPDATE CASCADE;
