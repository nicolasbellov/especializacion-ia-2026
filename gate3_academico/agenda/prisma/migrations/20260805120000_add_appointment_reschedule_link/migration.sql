-- AlterTable: add optional self-reference linking a replacement appointment to its original
ALTER TABLE "appointments" ADD COLUMN "rescheduled_from_id" UUID;

-- CreateIndex: unique constraint ensures at most one replacement per original appointment
CREATE UNIQUE INDEX "appointments_rescheduled_from_id_key" ON "appointments"("rescheduled_from_id");

-- AddForeignKey: CASCADE SET NULL so deleting an original does not cascade-delete the replacement
ALTER TABLE "appointments" ADD CONSTRAINT "appointments_rescheduled_from_id_fkey" FOREIGN KEY ("rescheduled_from_id") REFERENCES "appointments"("id") ON DELETE SET NULL ON UPDATE CASCADE;
