import { isValidUuid } from "../../lib/ids";
import {
  BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH,
  type BookingAssistantContext,
  type BookingAssistantMemory,
  type BookingAssistantRequest,
} from "./contract";
import { isValidDateKey, isValidSlotStart } from "./format";

// ---------------------------------------------------------------------------
// Booking assistant — strict validation of the request body
// ---------------------------------------------------------------------------
//
// Pure. Unknown properties are rejected, identifiers must be well-formed
// UUIDs, dates must be real calendar days and times must be HH:MM. A value
// that passes here is only well-formed: whether it belongs to the tenant is
// decided later, against the tenant's catalogue.
// ---------------------------------------------------------------------------

export type RequestProblem = { field: string; problem: string };

export type ParsedAssistantRequest =
  | { ok: true; request: BookingAssistantRequest }
  | { ok: false; problems: RequestProblem[] };

const MINUTES_PER_DAY = 24 * 60;

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

const unknownKeys = (value: Record<string, unknown>, allowed: string[]) =>
  Object.keys(value).filter((key) => !allowed.includes(key));

const readSelection = (
  value: unknown,
  field: "context" | "memory",
  problems: RequestProblem[],
): BookingAssistantContext & BookingAssistantMemory => {
  const result: BookingAssistantContext & BookingAssistantMemory = {};

  if (value === undefined || value === null) {
    return result;
  }

  if (!isRecord(value)) {
    problems.push({ field, problem: "Debe ser un objeto." });
    return result;
  }

  const allowed =
    field === "context"
      ? ["serviceId", "professionalId", "date", "slotStart"]
      : ["serviceId", "professionalId", "date", "fromMinute", "toMinute"];

  if (unknownKeys(value, allowed).length > 0) {
    problems.push({ field, problem: "No se admiten propiedades adicionales." });
  }

  for (const key of ["serviceId", "professionalId"] as const) {
    const raw = value[key];

    if (raw === undefined || raw === null || raw === "") {
      continue;
    }

    if (typeof raw !== "string" || !isValidUuid(raw)) {
      problems.push({ field: `${field}.${key}`, problem: "Identificador con formato no válido." });
      continue;
    }

    result[key] = raw.toLowerCase();
  }

  const date = value.date;

  if (date !== undefined && date !== null && date !== "") {
    if (typeof date !== "string" || !isValidDateKey(date)) {
      problems.push({ field: `${field}.date`, problem: "La fecha debe ser un día real con formato AAAA-MM-DD." });
    } else {
      result.date = date;
    }
  }

  if (field === "context") {
    const slotStart = value.slotStart;

    if (slotStart !== undefined && slotStart !== null && slotStart !== "") {
      if (typeof slotStart !== "string" || !isValidSlotStart(slotStart)) {
        problems.push({ field: "context.slotStart", problem: "La hora debe tener formato HH:MM." });
      } else {
        result.slotStart = slotStart;
      }
    }
  } else {
    for (const key of ["fromMinute", "toMinute"] as const) {
      const raw = value[key];

      if (raw === undefined || raw === null) {
        continue;
      }

      if (typeof raw !== "number" || !Number.isInteger(raw) || raw < 0 || raw > MINUTES_PER_DAY) {
        problems.push({ field: `memory.${key}`, problem: "Debe ser un minuto del día entre 0 y 1440." });
        continue;
      }

      result[key] = raw;
    }
  }

  return result;
};

export const parseAssistantRequest = (body: unknown): ParsedAssistantRequest => {
  const problems: RequestProblem[] = [];

  if (!isRecord(body)) {
    return { ok: false, problems: [{ field: "body", problem: "Se espera un objeto JSON." }] };
  }

  if (unknownKeys(body, ["message", "context", "memory"]).length > 0) {
    problems.push({ field: "body", problem: "No se admiten propiedades adicionales." });
  }

  let message = "";

  if (typeof body.message !== "string") {
    problems.push({ field: "message", problem: "Debe ser texto." });
  } else {
    message = body.message.trim();

    if (message.length === 0) {
      problems.push({ field: "message", problem: "Escribe una pregunta." });
    } else if (message.length > BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH) {
      problems.push({
        field: "message",
        problem: `Debe tener como máximo ${BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH} caracteres.`,
      });
    }
  }

  const context = readSelection(body.context, "context", problems) as BookingAssistantContext;
  const memory = readSelection(body.memory, "memory", problems) as BookingAssistantMemory;

  if (problems.length > 0) {
    return { ok: false, problems };
  }

  return { ok: true, request: { message, context, memory } };
};
