/**
 * Builds a wa.me link from a phone stored in the tenant record. Returns null
 * when the phone has too few digits to be a real number, so callers hide the
 * action instead of rendering a broken link.
 */
export const buildWhatsappHref = (
  phone: string | null | undefined,
  message?: string,
): string | null => {
  const digits = (phone ?? "").replace(/\D/g, "");

  if (digits.length < 8) {
    return null;
  }

  const query = message ? `?text=${encodeURIComponent(message)}` : "";

  return `https://wa.me/${digits}${query}`;
};
