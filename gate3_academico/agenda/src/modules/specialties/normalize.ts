/**
 * Specialty name normalization for per-tenant uniqueness.
 * No database access. No tenant logic. No client-side dependencies.
 */
export function normalizeSpecialtyName(name: string): string {
  return name.trim().toLowerCase().replace(/\s+/g, " ");
}
