-- ============================================================
-- H126.3-C.1 — Expand migration: identity normalization,
--              credentials_initialized_at, and password setup tokens
-- ============================================================
-- Strategy: expand-contract (phase 1 only — no contract yet)
-- Safe for existing data: no columns dropped, no data deleted.
-- ============================================================

-- ─── Step 0: Verify no normalizedEmail collisions ──────────────────────────
DO $$
DECLARE
  collision_count INT;
BEGIN
  SELECT COUNT(*) INTO collision_count
  FROM (
    SELECT LOWER(TRIM(email)) AS norm
    FROM app_users
    GROUP BY LOWER(TRIM(email))
    HAVING COUNT(*) > 1
  ) AS dupes;

  IF collision_count > 0 THEN
    RAISE EXCEPTION
      'MIGRATION ABORTED: % email(s) normalise to duplicate values in app_users. Resolve collisions before running this migration.',
      collision_count;
  END IF;
END $$;

-- ─── Step 1: Add normalized_email as nullable ──────────────────────────────
ALTER TABLE "app_users" ADD COLUMN "normalized_email" TEXT;

-- ─── Step 2: Backfill normalized_email ────────────────────────────────────
UPDATE "app_users"
SET "normalized_email" = LOWER(TRIM("email"));

-- ─── Step 3: Validate — no nulls, no duplicates ────────────────────────────
DO $$
DECLARE
  null_count  INT;
  dup_count   INT;
BEGIN
  SELECT COUNT(*) INTO null_count
  FROM app_users
  WHERE normalized_email IS NULL;

  IF null_count > 0 THEN
    RAISE EXCEPTION
      'MIGRATION ABORTED: % app_users rows have NULL normalized_email after backfill.',
      null_count;
  END IF;

  SELECT COUNT(*) INTO dup_count
  FROM (
    SELECT normalized_email
    FROM app_users
    GROUP BY normalized_email
    HAVING COUNT(*) > 1
  ) AS dupes;

  IF dup_count > 0 THEN
    RAISE EXCEPTION
      'MIGRATION ABORTED: % duplicate normalized_email values found after backfill.',
      dup_count;
  END IF;
END $$;

-- ─── Step 4: Apply NOT NULL constraint ────────────────────────────────────
ALTER TABLE "app_users" ALTER COLUMN "normalized_email" SET NOT NULL;

-- ─── Step 5: Add unique index on normalized_email ─────────────────────────
-- (email unique index is preserved unchanged)
CREATE UNIQUE INDEX "app_users_normalized_email_key" ON "app_users"("normalized_email");

-- ─── Step 6: Add credentials_initialized_at (nullable) ────────────────────
ALTER TABLE "app_users" ADD COLUMN "credentials_initialized_at" TIMESTAMP(3);

-- ─── Step 7: Backfill credentials_initialized_at for all existing users ───
UPDATE "app_users"
SET "credentials_initialized_at" = CURRENT_TIMESTAMP
WHERE "credentials_initialized_at" IS NULL;

-- No DEFAULT set permanently — future rows created by incorporation command
-- should be NULL until password setup is completed.

-- ─── Step 8: Create app_user_password_setup_tokens table ──────────────────
CREATE TABLE "app_user_password_setup_tokens" (
    "id"                       UUID         NOT NULL,
    "user_id"                  UUID         NOT NULL,
    "token_hash"               TEXT         NOT NULL,
    "expires_at"               TIMESTAMP(3) NOT NULL,
    "used_at"                  TIMESTAMP(3),
    "revoked_at"               TIMESTAMP(3),
    "created_at"               TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "created_by_membership_id" UUID,

    CONSTRAINT "app_user_password_setup_tokens_pkey" PRIMARY KEY ("id")
);

-- Unique index on token_hash (no redundant index needed; unique covers it)
CREATE UNIQUE INDEX "app_user_password_setup_tokens_token_hash_key"
    ON "app_user_password_setup_tokens"("token_hash");

-- Composite index for token lifecycle queries
CREATE INDEX "app_user_password_setup_tokens_user_id_used_at_revoked_at_ex"
    ON "app_user_password_setup_tokens"("user_id", "used_at", "revoked_at", "expires_at");

-- Index for creator membership lookups
CREATE INDEX "app_user_password_setup_tokens_created_by_membership_id_idx"
    ON "app_user_password_setup_tokens"("created_by_membership_id");

-- FK: token → app_users (Restrict: cannot delete user with tokens)
ALTER TABLE "app_user_password_setup_tokens"
    ADD CONSTRAINT "app_user_password_setup_tokens_user_id_fkey"
    FOREIGN KEY ("user_id") REFERENCES "app_users"("id") ON DELETE RESTRICT ON UPDATE CASCADE;

-- FK: token → tenant_memberships (SetNull: deleting membership nullifies creator ref)
ALTER TABLE "app_user_password_setup_tokens"
    ADD CONSTRAINT "app_user_password_setup_tokens_created_by_membership_id_fkey"
    FOREIGN KEY ("created_by_membership_id") REFERENCES "tenant_memberships"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- ─── Step 9: Add membership_created to the audit event type enum ──────────
ALTER TYPE "membership_audit_event_type" ADD VALUE IF NOT EXISTS 'membership_created';
