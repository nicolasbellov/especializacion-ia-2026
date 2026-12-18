/**
 * Shared phone normalization and classification utilities (H135).
 *
 * Single source of truth for all phone handling in Booking Core:
 * - E.164 normalization (+56912345678 canonical form)
 * - wa.me-ready format (digits-only, no +)
 * - Phone status classification for UI display
 *
 * The Chilean regional assumption (country code 56) is encapsulated
 * in CHILE_PHONE_OPTIONS — the single opt-in used at data-entry sites.
 * This module has NO direct dependency on any tenant, environment, or config.
 *
 * No PII is logged, thrown, or returned as part of error messages.
 */

// ─── Options ─────────────────────────────────────────────────────────────────

export type PhoneNormalizeOptions = {
  /**
   * Country code digits (without +) to inject when the input looks like a
   * national number for that region. Only applied when the cleaned digits do
   * NOT already start with this prefix and the resulting E.164 length is valid.
   *
   * Example: { defaultCountryCode: "56" } accepts 9-digit Chilean numbers
   * like 912345678 and normalizes them to +56912345678.
   */
  defaultCountryCode?: string;
};

/**
 * The single canonical option set for the Chilean MVP regional assumption.
 * Pass this at data-entry sites (Customer, Professional forms, public booking).
 * Do NOT hardcode "56" elsewhere — import this constant instead.
 */
export const CHILE_PHONE_OPTIONS: PhoneNormalizeOptions = {
  defaultCountryCode: "56",
};

// ─── Result types ─────────────────────────────────────────────────────────────

export type PhoneNormalizeResult =
  | { ok: true; e164: string }
  | { ok: false; reason: "empty" | "invalid" };

// ─── E.164 bounds ─────────────────────────────────────────────────────────────

const MIN_E164_DIGITS = 10;
const MAX_E164_DIGITS = 15;

// ─── Normalization ────────────────────────────────────────────────────────────

/**
 * Normalizes a raw phone string to E.164 format (e.g. "+56912345678").
 *
 * Accepted input forms:
 *   +56912345678  → +56912345678
 *   56912345678   → +56912345678  (when defaultCountryCode absent or "56")
 *   912345678     → +56912345678  (requires defaultCountryCode: "56")
 *   +1234567890   → +1234567890   (any other E.164-length international number)
 *   0056912345678 → +56912345678  (00-prefix = international dial)
 *
 * Returns { ok: false, reason: "empty" } for null, undefined, or whitespace.
 * Returns { ok: false, reason: "invalid" } for non-parseable or out-of-range inputs.
 * Never includes PII in error messages or thrown values.
 */
export function normalizeToE164(
  raw: string | null | undefined,
  options?: PhoneNormalizeOptions,
): PhoneNormalizeResult {
  if (!raw || raw.trim() === "") {
    return { ok: false, reason: "empty" };
  }

  // Strip presentation characters: spaces, hyphens, dots, parentheses
  let cleaned = raw.trim().replace(/[\s()\-.]/g, "");

  // Convert ITU 00-prefix to +
  if (cleaned.startsWith("00")) {
    cleaned = "+" + cleaned.slice(2);
  }

  const hasPlus = cleaned.startsWith("+");
  const digits = hasPlus ? cleaned.slice(1) : cleaned;

  // Must be pure digits after stripping the +
  if (!/^\d+$/.test(digits) || digits.length === 0) {
    return { ok: false, reason: "invalid" };
  }

  // Determine the final digit string
  let finalDigits = digits;

  if (!hasPlus && options?.defaultCountryCode) {
    const cc = options.defaultCountryCode;
    if (!digits.startsWith(cc)) {
      // Number does not carry an explicit country code — inject the default.
      finalDigits = cc + digits;
    }
    // If it already starts with the country code digits, keep as-is.
  }

  // E.164 length validation
  if (finalDigits.length < MIN_E164_DIGITS || finalDigits.length > MAX_E164_DIGITS) {
    return { ok: false, reason: "invalid" };
  }

  return { ok: true, e164: "+" + finalDigits };
}

// ─── wa.me helper ──────────────────────────────────────────────────────────────

/**
 * Returns the digits-only representation of an E.164 number suitable for
 * embedding in a wa.me URL (e.g. "+56912345678" → "56912345678").
 *
 * Input must be an E.164 string produced by normalizeToE164. Behavior is
 * undefined for strings that are not valid E.164.
 */
export function getPhoneForWaMe(e164: string): string {
  return e164.startsWith("+") ? e164.slice(1) : e164;
}

// ─── Status classification ────────────────────────────────────────────────────

export type PhoneStatus = "valid" | "absent" | "review";

/**
 * Classifies a stored phone value for display in admin UI.
 *
 *   "valid"  — parses to a valid E.164 number
 *   "absent" — null, undefined, or empty string
 *   "review" — non-empty but invalid; needs correction in the maintainer
 *
 * Legacy data that was stored before normalization will show "review" if it
 * cannot be parsed. No backfill is performed here.
 */
export function classifyPhone(
  raw: string | null | undefined,
  options?: PhoneNormalizeOptions,
): PhoneStatus {
  if (!raw || raw.trim() === "") return "absent";
  const result = normalizeToE164(raw, options);
  return result.ok ? "valid" : "review";
}

// ─── Display helpers ──────────────────────────────────────────────────────────

const PHONE_STATUS_LABELS: Record<PhoneStatus, string> = {
  valid: "Teléfono válido",
  absent: "Sin teléfono",
  review: "Revisar teléfono",
};

const PHONE_STATUS_CLASSES: Record<PhoneStatus, string> = {
  valid: "rounded-full bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700",
  absent: "rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600",
  review: "rounded-full bg-amber-50 px-3 py-1 text-xs font-medium text-amber-700",
};

export function getPhoneStatusLabel(status: PhoneStatus): string {
  return PHONE_STATUS_LABELS[status];
}

export function getPhoneStatusClassName(status: PhoneStatus): string {
  return PHONE_STATUS_CLASSES[status];
}
