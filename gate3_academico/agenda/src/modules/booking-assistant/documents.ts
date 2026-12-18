import type { BookingAssistantDocumentsMode } from "./contract";
import { getDocumentsServiceConfig } from "./config";

// ---------------------------------------------------------------------------
// Booking assistant — client of the documentary retrieval service
// ---------------------------------------------------------------------------
//
// Policies, procedures and conditions are NOT stored in Booking Core. They are
// answered by a separate retrieval service (FastAPI) that returns a text
// grounded on a document, the documents it cited, a trace identifier and how
// it produced the answer (offline simulation, real model or fallback).
//
// This client sends the customer's question and nothing else: no tenant
// identifier, no selection, no customer data. It never retries with a
// different provider and never invents an answer when the service fails.
// ---------------------------------------------------------------------------

const REQUEST_TIMEOUT_MS = 8000;
const HEALTH_TIMEOUT_MS = 2500;

export type DocumentsState =
  | "RESPONDIDA"
  | "SIN_EVIDENCIA"
  | "CONTEXTO_LISTO"
  | "REQUIERE_REVISION"
  | "REVISAR_CITAS"
  | "AGENDA_SIMULADA";

export type DocumentsAnswer =
  | {
      outcome: "answered";
      status: number;
      state: DocumentsState;
      text: string;
      sources: string[];
      traceId: string | null;
      mode: BookingAssistantDocumentsMode | null;
      elapsedMs: number;
    }
  | {
      /** The service rejected the question itself (its own input contract). */
      outcome: "invalid";
      status: number;
      code: string;
      elapsedMs: number;
    }
  | {
      /** No usable answer: service down, without model, slow or malformed. */
      outcome: "unavailable";
      status: number | null;
      reason: "not_configured" | "not_local" | "invalid_url" | "unreachable" | "timeout" | "model_unavailable" | "unexpected";
      elapsedMs: number;
    };

const KNOWN_STATES = new Set<string>([
  "RESPONDIDA",
  "SIN_EVIDENCIA",
  "CONTEXTO_LISTO",
  "REQUIERE_REVISION",
  "REVISAR_CITAS",
  "AGENDA_SIMULADA",
]);
const KNOWN_MODES = new Set<string>(["offline", "real", "respaldo"]);

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const readJson = async (response: Response): Promise<Record<string, unknown> | null> => {
  try {
    const data: unknown = await response.json();

    return isRecord(data) ? data : null;
  } catch {
    return null;
  }
};

export async function askDocumentsService(question: string): Promise<DocumentsAnswer> {
  const startedAt = Date.now();
  const elapsed = () => Date.now() - startedAt;
  const config = getDocumentsServiceConfig();

  if (!config.ok) {
    return { outcome: "unavailable", status: null, reason: config.reason, elapsedMs: 0 };
  }

  let response: Response;

  try {
    response = await fetch(`${config.baseUrl}/consulta`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ pregunta: question }),
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    });
  } catch (error) {
    const timedOut = error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError");

    return { outcome: "unavailable", status: null, reason: timedOut ? "timeout" : "unreachable", elapsedMs: elapsed() };
  }

  const body = await readJson(response);

  if (response.status === 422) {
    return {
      outcome: "invalid",
      status: 422,
      code: typeof body?.codigo === "string" ? body.codigo : "entrada_invalida",
      elapsedMs: elapsed(),
    };
  }

  if (response.status === 503) {
    return { outcome: "unavailable", status: 503, reason: "model_unavailable", elapsedMs: elapsed() };
  }

  if (
    response.status !== 200 ||
    !body ||
    typeof body.estado !== "string" ||
    !KNOWN_STATES.has(body.estado) ||
    typeof body.respuesta !== "string"
  ) {
    return { outcome: "unavailable", status: response.status, reason: "unexpected", elapsedMs: elapsed() };
  }

  const sources = Array.isArray(body.fuentes)
    ? body.fuentes.filter((source): source is string => typeof source === "string")
    : [];
  const bodyTrace = typeof body.trace_id === "string" ? body.trace_id : null;

  return {
    outcome: "answered",
    status: 200,
    state: body.estado as DocumentsState,
    text: body.respuesta,
    sources,
    traceId: bodyTrace ?? response.headers.get("x-trace-id"),
    mode: typeof body.modo === "string" && KNOWN_MODES.has(body.modo) ? (body.modo as BookingAssistantDocumentsMode) : null,
    elapsedMs: elapsed(),
  };
}

export type DocumentsHealth = {
  available: boolean;
  mode: "simulado" | "real" | "respaldo" | null;
  detail: string;
};

/** What the retrieval service says about itself. Never throws. */
export async function getDocumentsServiceHealth(): Promise<DocumentsHealth> {
  const config = getDocumentsServiceConfig();

  if (!config.ok) {
    return {
      available: false,
      mode: null,
      detail:
        config.reason === "not_configured"
          ? "El servicio documental no está configurado."
          : "El servicio documental configurado no es local y no se usa.",
    };
  }

  try {
    const response = await fetch(`${config.baseUrl}/salud`, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(HEALTH_TIMEOUT_MS),
    });
    const body = await readJson(response);

    if (response.status === 200 && body?.estado === "ok") {
      const mode = body.modelo_activo;

      if (mode === "simulado") {
        return { available: true, mode, detail: "Modo offline: extractos del documento, sin modelo generativo." };
      }

      if (mode === "real" || mode === "respaldo") {
        return { available: true, mode, detail: mode === "real" ? "Modelo real configurado." : "Cadena de respaldo." };
      }
    }

    return { available: false, mode: null, detail: "El servicio documental no tiene un modelo disponible." };
  } catch {
    return { available: false, mode: null, detail: "El servicio documental no responde." };
  }
}
