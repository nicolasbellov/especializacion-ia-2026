-- AlterTable
ALTER TABLE "app_users" ADD COLUMN     "password_changed_at" TIMESTAMP(3);

-- CreateTable
CREATE TABLE "app_user_password_reset_tokens" (
    "id" UUID NOT NULL,
    "user_id" UUID NOT NULL,
    "token_hash" TEXT NOT NULL,
    "expires_at" TIMESTAMP(3) NOT NULL,
    "used_at" TIMESTAMP(3),
    "revoked_at" TIMESTAMP(3),
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "delivery_status" VARCHAR(32) NOT NULL DEFAULT 'pending',
    "delivery_reason_code" VARCHAR(64),
    "delivery_resolved_at" TIMESTAMP(3),
    "provider_message_id" VARCHAR(255),
    "correlation_id" UUID NOT NULL,

    CONSTRAINT "app_user_password_reset_tokens_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "password_recovery_rate_limit_buckets" (
    "id" UUID NOT NULL,
    "key_type" VARCHAR(32) NOT NULL,
    "key_hash" CHAR(64) NOT NULL,
    "window_started_at" TIMESTAMP(3) NOT NULL,
    "request_count" INTEGER NOT NULL DEFAULT 0,
    "expires_at" TIMESTAMP(3) NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "password_recovery_rate_limit_buckets_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "app_user_security_audit_events" (
    "id" UUID NOT NULL,
    "user_id" UUID,
    "event_type" VARCHAR(64) NOT NULL,
    "correlation_id" UUID,
    "subject_key_hash" CHAR(64),
    "provider_message_id" VARCHAR(255),
    "reason_code" VARCHAR(64),
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "app_user_security_audit_events_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "app_user_password_reset_tokens_token_hash_key" ON "app_user_password_reset_tokens"("token_hash");

-- CreateIndex
CREATE UNIQUE INDEX "app_user_password_reset_tokens_correlation_id_key" ON "app_user_password_reset_tokens"("correlation_id");

-- CreateIndex
CREATE INDEX "app_user_password_reset_tokens_user_id_used_at_revoked_at_e_idx" ON "app_user_password_reset_tokens"("user_id", "used_at", "revoked_at", "expires_at");

-- CreateIndex
CREATE INDEX "app_user_password_reset_tokens_created_at_idx" ON "app_user_password_reset_tokens"("created_at");

-- CreateIndex
CREATE INDEX "password_recovery_rate_limit_buckets_expires_at_idx" ON "password_recovery_rate_limit_buckets"("expires_at");

-- CreateIndex
CREATE UNIQUE INDEX "password_recovery_rate_limit_buckets_key_type_key_hash_wind_key" ON "password_recovery_rate_limit_buckets"("key_type", "key_hash", "window_started_at");

-- CreateIndex
CREATE INDEX "app_user_security_audit_events_user_id_created_at_idx" ON "app_user_security_audit_events"("user_id", "created_at");

-- CreateIndex
CREATE INDEX "app_user_security_audit_events_event_type_created_at_idx" ON "app_user_security_audit_events"("event_type", "created_at");

-- CreateIndex
CREATE INDEX "app_user_security_audit_events_correlation_id_idx" ON "app_user_security_audit_events"("correlation_id");

-- CreateIndex
CREATE INDEX "app_user_security_audit_events_created_at_idx" ON "app_user_security_audit_events"("created_at");

-- AddForeignKey
ALTER TABLE "app_user_password_reset_tokens" ADD CONSTRAINT "app_user_password_reset_tokens_user_id_fkey" FOREIGN KEY ("user_id") REFERENCES "app_users"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "app_user_security_audit_events" ADD CONSTRAINT "app_user_security_audit_events_user_id_fkey" FOREIGN KEY ("user_id") REFERENCES "app_users"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- RenameIndex
ALTER INDEX "app_user_password_setup_tokens_user_id_used_at_revoked_at_ex" RENAME TO "app_user_password_setup_tokens_user_id_used_at_revoked_at_e_idx";
