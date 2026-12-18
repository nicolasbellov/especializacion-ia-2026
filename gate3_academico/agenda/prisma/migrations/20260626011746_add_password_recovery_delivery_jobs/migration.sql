-- CreateEnum
CREATE TYPE "password_recovery_delivery_job_status" AS ENUM ('pending', 'processing', 'accepted', 'rejected', 'indeterminate', 'suppressed', 'dead');

-- CreateTable
CREATE TABLE "password_recovery_delivery_jobs" (
    "id" UUID NOT NULL,
    "request_fingerprint" CHAR(64) NOT NULL,
    "recipient_encrypted" TEXT,
    "app_user_id" UUID,
    "reset_token_id" UUID,
    "status" "password_recovery_delivery_job_status" NOT NULL DEFAULT 'pending',
    "attempts" INTEGER NOT NULL DEFAULT 0,
    "next_attempt_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "locked_at" TIMESTAMP(3),
    "locked_by" VARCHAR(64),
    "accepted_at" TIMESTAMP(3),
    "rejected_at" TIMESTAMP(3),
    "indeterminate_at" TIMESTAMP(3),
    "completed_at" TIMESTAMP(3),
    "provider_message_id" VARCHAR(255),
    "idempotency_key" VARCHAR(128) NOT NULL,
    "last_error_code" VARCHAR(64),
    "expires_at" TIMESTAMP(3) NOT NULL,
    "created_at" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updated_at" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "password_recovery_delivery_jobs_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "password_recovery_delivery_jobs_reset_token_id_key" ON "password_recovery_delivery_jobs"("reset_token_id");

-- CreateIndex
CREATE UNIQUE INDEX "password_recovery_delivery_jobs_idempotency_key_key" ON "password_recovery_delivery_jobs"("idempotency_key");

-- CreateIndex
CREATE INDEX "password_recovery_delivery_jobs_request_fingerprint_idx" ON "password_recovery_delivery_jobs"("request_fingerprint");

-- CreateIndex
CREATE INDEX "password_recovery_delivery_jobs_status_next_attempt_at_crea_idx" ON "password_recovery_delivery_jobs"("status", "next_attempt_at", "created_at");

-- CreateIndex
CREATE INDEX "password_recovery_delivery_jobs_status_locked_at_idx" ON "password_recovery_delivery_jobs"("status", "locked_at");

-- CreateIndex
CREATE INDEX "password_recovery_delivery_jobs_expires_at_idx" ON "password_recovery_delivery_jobs"("expires_at");

-- CreateIndex
CREATE INDEX "password_recovery_delivery_jobs_app_user_id_idx" ON "password_recovery_delivery_jobs"("app_user_id");

-- AddForeignKey
ALTER TABLE "password_recovery_delivery_jobs" ADD CONSTRAINT "password_recovery_delivery_jobs_app_user_id_fkey" FOREIGN KEY ("app_user_id") REFERENCES "app_users"("id") ON DELETE SET NULL ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "password_recovery_delivery_jobs" ADD CONSTRAINT "password_recovery_delivery_jobs_reset_token_id_fkey" FOREIGN KEY ("reset_token_id") REFERENCES "app_user_password_reset_tokens"("id") ON DELETE SET NULL ON UPDATE CASCADE;
