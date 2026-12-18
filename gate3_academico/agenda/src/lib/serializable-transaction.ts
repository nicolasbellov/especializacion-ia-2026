import { Prisma } from "../../generated/prisma/client";
import { prisma } from "./prisma";

// ─── Constants ────────────────────────────────────────────────────────────────

const MAX_ATTEMPTS = 3;

// ─── Error recognition ────────────────────────────────────────────────────────

/**
 * Determines whether a caught error represents a serialization conflict
 * that is safe to retry. Recognizes:
 * - Prisma code P2034 (Transaction failed due to a write conflict or deadlock)
 * - SQLSTATE 40001 (serialization_failure)
 * - SQLSTATE 40P01 (deadlock_detected)
 * - adapter kind "TransactionWriteConflict"
 *
 * Does NOT classify as retryable:
 * - P2002 (unique constraint violation)
 * - P2003 (foreign key constraint violation)
 * - P2025 (record not found)
 * - Domain errors (MembershipCommandError, ResourceCommandError, etc.)
 * - Any other error
 */
function isSerializationConflict(error: unknown): boolean {
  if (error === null || error === undefined) return false;
  if (typeof error !== "object") return false;

  const err = error as Record<string, unknown>;

  // Prisma P2034 — the primary signal from Prisma's error wrapping
  if (err.code === "P2034") return true;

  // Check meta for Prisma-wrapped driver errors
  if (err.meta !== null && typeof err.meta === "object") {
    const meta = err.meta as Record<string, unknown>;
    if (meta.code === "40001" || meta.code === "40P01") return true;
  }

  // Adapter-level kind property
  if (err.kind === "TransactionWriteConflict") return true;

  // Check nested cause (Prisma sometimes wraps errors)
  if (err.cause !== null && typeof err.cause === "object") {
    const cause = err.cause as Record<string, unknown>;
    if (cause.code === "40001" || cause.code === "40P01") return true;
    if (cause.kind === "TransactionWriteConflict") return true;
  }

  // Check driverAdapterError (PrismaPg specific)
  if (err.driverAdapterError !== null && typeof err.driverAdapterError === "object") {
    const driverErr = err.driverAdapterError as Record<string, unknown>;
    if (driverErr.code === "40001" || driverErr.code === "40P01") return true;
    if (driverErr.kind === "TransactionWriteConflict") return true;
  }

  return false;
}

// ─── Result types ─────────────────────────────────────────────────────────────

export type SerializableTransactionResult<T> =
  | { ok: true; value: T }
  | { ok: false; exhausted: true };

// ─── Main helper ──────────────────────────────────────────────────────────────

/**
 * Executes a callback within a Prisma interactive transaction at Serializable
 * isolation level with controlled retry (max 3 attempts total).
 *
 * - Retries ONLY on serialization conflicts (P2034, SQLSTATE 40001/40P01).
 * - Propagates all other errors immediately without retry.
 * - Returns { ok: true, value } on success.
 * - Returns { ok: false, exhausted: true } when all attempts are exhausted
 *   due to serialization conflicts — the caller should map this to
 *   CONCURRENT_MODIFICATION.
 */
export async function withSerializableTransaction<T>(
  callback: (tx: Prisma.TransactionClient) => Promise<T>,
): Promise<SerializableTransactionResult<T>> {
  let lastError: unknown = null;

  for (let attempt = 1; attempt <= MAX_ATTEMPTS; attempt++) {
    try {
      const value = await prisma.$transaction(callback, {
        isolationLevel: Prisma.TransactionIsolationLevel.Serializable,
      });
      return { ok: true, value };
    } catch (error: unknown) {
      if (isSerializationConflict(error)) {
        lastError = error;
        continue;
      }
      // Non-retryable error — propagate immediately
      throw error;
    }
  }

  // All attempts exhausted due to serialization conflicts
  void lastError;
  return { ok: false, exhausted: true };
}
