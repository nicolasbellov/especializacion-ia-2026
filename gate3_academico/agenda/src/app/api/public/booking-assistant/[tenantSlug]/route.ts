import { randomUUID } from "node:crypto";

import { isValidUuid } from "@/lib/ids";
import { answerBookingAssistant } from "@/modules/booking-assistant/assistant";
import { getBookingAssistantDemoLabel, isBookingAssistantEnabled } from "@/modules/booking-assistant/config";
import type {
  BookingAssistantErrorBody,
  BookingAssistantResponse,
  BookingAssistantStatus,
} from "@/modules/booking-assistant/contract";
import { getDocumentsServiceHealth } from "@/modules/booking-assistant/documents";
import { formatAssistantDate, isValidDateKey, isValidSlotStart } from "@/modules/booking-assistant/format";
import { parseAssistantRequest } from "@/modules/booking-assistant/request";
import { listActiveProfessionalsByTenant } from "@/modules/professionals/queries";
import { listActiveServicesByTenant } from "@/modules/services/queries";
import { getTenantBySlug } from "@/modules/tenants/queries";

// ---------------------------------------------------------------------------
// Public booking assistant endpoint
// ---------------------------------------------------------------------------
//
//   GET  /api/public/booking-assistant/{tenantSlug}   what the assistant is working with
//   POST /api/public/booking-assistant/{tenantSlug}   one question, one answer
//
// Read-only: neither handler writes anything. The tenant is resolved from the
// URL slug and from nothing else. With BOOKING_ASSISTANT_ENABLED off both
// answer 404, exactly as if the route did not exist.
//
// Logs carry the trace, the tenant slug, the route taken and the status. The
// customer's message is never logged.
// ---------------------------------------------------------------------------

export const dynamic = "force-dynamic";

/** Upper bound of the raw body. A question is 2000 characters at most. */
const MAX_BODY_CHARACTERS = 16_384;

type RouteParams = { params: Promise<{ tenantSlug: string }> };

const json = (status: number, body: unknown, traceId?: string) =>
  Response.json(body, {
    status,
    headers: {
      "Cache-Control": "no-store",
      ...(traceId ? { "X-Trace-ID": traceId } : {}),
    },
  });

const notFound = () =>
  json(404, { code: "no_encontrado", message: "El recurso solicitado no existe." } satisfies BookingAssistantErrorBody);

const resolveTenant = async (params: RouteParams["params"]) => {
  const { tenantSlug } = await params;

  return getTenantBySlug({ slug: tenantSlug.trim().toLowerCase() });
};

export async function GET(request: Request, { params }: RouteParams) {
  if (!isBookingAssistantEnabled()) {
    return notFound();
  }

  const tenant = await resolveTenant(params);

  if (!tenant) {
    return notFound();
  }

  const query = new URL(request.url).searchParams;
  const serviceId = query.get("serviceId")?.trim() ?? "";
  const professionalId = query.get("professionalId")?.trim() ?? "";
  const date = query.get("date")?.trim() ?? "";
  const slotStart = query.get("slotStart")?.trim() ?? "";

  const [services, professionals, documents] = await Promise.all([
    listActiveServicesByTenant({ tenantId: tenant.id }),
    listActiveProfessionalsByTenant({ tenantId: tenant.id }),
    getDocumentsServiceHealth(),
  ]);

  const service = isValidUuid(serviceId) ? services.find((candidate) => candidate.id === serviceId) : undefined;
  const professional = isValidUuid(professionalId)
    ? professionals.find((candidate) => candidate.id === professionalId)
    : undefined;

  const status: BookingAssistantStatus = {
    tenantName: tenant.name,
    timezone: tenant.timezone,
    demoLabel: getBookingAssistantDemoLabel(),
    documents,
    selection: {
      serviceName: service?.name ?? null,
      professionalName: professional?.displayName ?? null,
      dateLabel: isValidDateKey(date) ? formatAssistantDate(date) : null,
      slotStart: isValidSlotStart(slotStart) ? slotStart : null,
    },
  };

  return json(200, status);
}

export async function POST(request: Request, { params }: RouteParams) {
  if (!isBookingAssistantEnabled()) {
    return notFound();
  }

  const tenant = await resolveTenant(params);

  if (!tenant) {
    return notFound();
  }

  const startedAt = Date.now();
  const invalid = (problems: Array<{ field: string; problem: string }>, text: string) => {
    const traceId = `bca-${randomUUID().replace(/-/g, "")}`;
    const body: BookingAssistantResponse = {
      kind: "invalid_input",
      text,
      problems,
      memory: {},
      trace: {
        id: traceId,
        route: "none",
        intent: "none",
        status: 422,
        elapsedMs: Date.now() - startedAt,
        dataSources: [],
        rejectedIdentifiers: [],
      },
    };

    console.info(`[booking-assistant] trace=${traceId} tenant=${tenant.slug} route=none kind=invalid_input status=422`);

    return json(422, body, traceId);
  };

  let raw: string;

  try {
    raw = await request.text();
  } catch {
    return json(400, { code: "peticion_invalida", message: "No se pudo leer la petición." } satisfies BookingAssistantErrorBody);
  }

  if (raw.length > MAX_BODY_CHARACTERS) {
    return invalid([{ field: "body", problem: "La petición es demasiado grande." }], "La petición es demasiado grande.");
  }

  let parsedBody: unknown;

  try {
    parsedBody = JSON.parse(raw);
  } catch {
    return json(400, { code: "peticion_invalida", message: "La petición no es JSON válido." } satisfies BookingAssistantErrorBody);
  }

  const parsed = parseAssistantRequest(parsedBody);

  if (!parsed.ok) {
    return invalid(parsed.problems, "No pude leer esa pregunta. Escríbela de nuevo, con un máximo de 2000 caracteres.");
  }

  try {
    const outcome = await answerBookingAssistant({ tenant, request: parsed.request });
    const { trace } = outcome.body;

    console.info(
      `[booking-assistant] trace=${trace.id} tenant=${tenant.slug} route=${trace.route} intent=${trace.intent} kind=${outcome.body.kind} status=${outcome.status} ms=${trace.elapsedMs}` +
        (trace.documents ? ` documents_status=${trace.documents.status ?? "-"} documents_trace=${trace.documents.traceId ?? "-"}` : ""),
    );

    return json(outcome.status, outcome.body, trace.id);
  } catch (error) {
    const traceId = `bca-${randomUUID().replace(/-/g, "")}`;

    // The error type only: never the message, the question or a stack with data.
    console.error(
      `[booking-assistant] trace=${traceId} tenant=${tenant.slug} status=500 error=${error instanceof Error ? error.name : "unknown"}`,
    );

    return json(
      500,
      {
        code: "error_interno",
        message: "Ocurrió un error inesperado. La agenda sigue disponible.",
        trace: { id: traceId, status: 500 },
      } satisfies BookingAssistantErrorBody,
      traceId,
    );
  }
}
