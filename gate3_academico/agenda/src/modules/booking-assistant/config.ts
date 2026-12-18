// ---------------------------------------------------------------------------
// Booking assistant — runtime configuration (server side)
// ---------------------------------------------------------------------------
//
// The assistant is OFF unless BOOKING_ASSISTANT_ENABLED is exactly "1". With
// the flag off the public agenda renders and behaves exactly as it did before
// this module existed, and the assistant endpoint answers 404.
//
// The retrieval service is reached only on a loopback address. Any other host
// is refused here, so a misconfiguration cannot send a customer's question to
// an external service.
// ---------------------------------------------------------------------------

const LOOPBACK_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

export const isBookingAssistantEnabled = (): boolean =>
  process.env.BOOKING_ASSISTANT_ENABLED === "1";

/** Short label shown while the agenda runs on demo data. null = no label. */
export const getBookingAssistantDemoLabel = (): string | null => {
  const label = process.env.BOOKING_ASSISTANT_DEMO_LABEL?.trim();

  return label ? label.slice(0, 80) : null;
};

export type DocumentsServiceConfig =
  | { ok: true; baseUrl: string }
  | { ok: false; reason: "not_configured" | "not_local" | "invalid_url" };

export const getDocumentsServiceConfig = (): DocumentsServiceConfig => {
  const raw = process.env.BOOKING_ASSISTANT_DOCUMENTS_URL?.trim();

  if (!raw) {
    return { ok: false, reason: "not_configured" };
  }

  let url: URL;

  try {
    url = new URL(raw);
  } catch {
    return { ok: false, reason: "invalid_url" };
  }

  if (url.protocol !== "http:" || !LOOPBACK_HOSTS.has(url.hostname)) {
    return { ok: false, reason: "not_local" };
  }

  return { ok: true, baseUrl: url.origin };
};
