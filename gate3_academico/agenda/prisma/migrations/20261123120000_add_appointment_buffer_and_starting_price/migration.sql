-- H148: additive, backwards-compatible columns. Both default to the current
-- behavior (no buffer, fixed price), so existing tenants are unaffected.

-- AlterTable
ALTER TABLE "tenant_booking_policies" ADD COLUMN "appointment_buffer_minutes" INTEGER NOT NULL DEFAULT 0;

-- AddCheckConstraint
-- Same style as the H138 policy constraints: domain invariant enforced at the
-- database level because Prisma has no declarative CHECK support.
ALTER TABLE "tenant_booking_policies" ADD CONSTRAINT "tenant_booking_policies_appointment_buffer_minutes_check" CHECK ("appointment_buffer_minutes" >= 0);

-- AlterTable
ALTER TABLE "services" ADD COLUMN "price_is_starting_from" BOOLEAN NOT NULL DEFAULT false;
