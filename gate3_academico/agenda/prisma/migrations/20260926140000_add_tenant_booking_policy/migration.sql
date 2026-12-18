-- CreateTable
CREATE TABLE "tenant_booking_policies" (
    "id" UUID NOT NULL,
    "tenant_id" UUID NOT NULL,
    "min_booking_notice_minutes" INTEGER NOT NULL DEFAULT 0,
    "max_booking_advance_days" INTEGER NOT NULL DEFAULT 90,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "tenant_booking_policies_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "tenant_booking_policies_tenant_id_key" ON "tenant_booking_policies"("tenant_id");

-- AddForeignKey
ALTER TABLE "tenant_booking_policies" ADD CONSTRAINT "tenant_booking_policies_tenant_id_fkey" FOREIGN KEY ("tenant_id") REFERENCES "tenants"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- AddCheckConstraint
-- Domain invariants not expressible in schema.prisma (Prisma has no declarative
-- CHECK constraint support): enforced here at the database level, in addition to
-- whatever application-level validation is added when this policy is consumed.
ALTER TABLE "tenant_booking_policies" ADD CONSTRAINT "tenant_booking_policies_min_booking_notice_minutes_check" CHECK ("min_booking_notice_minutes" >= 0);

ALTER TABLE "tenant_booking_policies" ADD CONSTRAINT "tenant_booking_policies_max_booking_advance_days_check" CHECK ("max_booking_advance_days" >= 1);

-- Backfill
-- Every tenant that already exists must end up with exactly one policy row,
-- using the same defaults declared in schema.prisma (0 / 90). Idempotent via
-- NOT EXISTS, so re-running this statement (e.g. against a database where it
-- already ran) is a no-op — mirrors the backfill style already used in
-- 20260613171102_backfill_membership_roles_and_professional_links.
INSERT INTO "tenant_booking_policies" ("id", "tenant_id", "min_booking_notice_minutes", "max_booking_advance_days", "created_at", "updated_at")
SELECT gen_random_uuid(), t."id", 0, 90, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
FROM "tenants" t
WHERE NOT EXISTS (
    SELECT 1 FROM "tenant_booking_policies" p WHERE p."tenant_id" = t."id"
);
