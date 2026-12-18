// ---------------------------------------------------------------------------
// Booking assistant — public contract (shared by server and client)
// ---------------------------------------------------------------------------
//
// Plain serializable types only. Nothing here touches the database.
//
// The assistant is READ-ONLY. It never creates, confirms, modifies or cancels
// an appointment: every action it returns is a link to a step of the public
// agenda, built by the server from identifiers it has just validated against
// the tenant. The customer confirms in the original form, as always.
// ---------------------------------------------------------------------------

export const BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH = 2000;

/** What the public agenda currently has selected (its URL parameters). */
export type BookingAssistantContext = {
  serviceId?: string;
  professionalId?: string;
  date?: string;
  slotStart?: string;
};

/**
 * What the conversation has resolved so far. Identifiers only: the server
 * validates each one against the tenant again on every request.
 */
export type BookingAssistantMemory = {
  serviceId?: string;
  professionalId?: string;
  date?: string;
  fromMinute?: number;
  toMinute?: number;
};

export type BookingAssistantRequest = {
  message: string;
  context?: BookingAssistantContext;
  memory?: BookingAssistantMemory;
};

export type BookingAssistantKind =
  /** Structured answers, read from Booking Core data. */
  | "services"
  | "service_detail"
  | "professionals"
  | "availability"
  | "slot_options"
  | "clarification"
  | "read_only_notice"
  /** Documentary answers, from the retrieval service. */
  | "document"
  | "abstention"
  | "review_required"
  /** Failures, reported as such. */
  | "invalid_input"
  | "unavailable";

export type BookingAssistantRoute = "structured" | "documents" | "none";

export type BookingAssistantStep = "service" | "professional" | "date" | "slot";

export type BookingAssistantAction = {
  label: string;
  /** Always a path of the public agenda of the same tenant. */
  href: string;
  step: BookingAssistantStep;
};

export type BookingAssistantSlotChip = {
  startTime: string;
  endTime: string;
  action: BookingAssistantAction;
};

export type BookingAssistantServiceCard = {
  serviceId: string;
  name: string;
  description: string | null;
  durationMinutes: number;
  priceText: string;
  action: BookingAssistantAction;
};

export type BookingAssistantProfessionalCard = {
  professionalId: string;
  name: string;
  specialty: string | null;
  /** Present only when a date was asked for. */
  dateLabel?: string;
  slotsCount?: number;
  slots?: BookingAssistantSlotChip[];
  action: BookingAssistantAction;
};

export type BookingAssistantSlotGroup = {
  professionalName: string;
  serviceName: string;
  dateKey: string;
  dateLabel: string;
  totalForDate: number;
  slots: BookingAssistantSlotChip[];
};

export type BookingAssistantDocumentsMode = "offline" | "real" | "respaldo";

export type BookingAssistantTrace = {
  /** Identifier of this exchange in Booking Core. */
  id: string;
  route: BookingAssistantRoute;
  intent: string;
  /** HTTP status of this response. */
  status: number;
  elapsedMs: number;
  /** Booking Core read models consulted for a structured answer. */
  dataSources: string[];
  /** Identifiers received that do not belong to this tenant (ignored). */
  rejectedIdentifiers: string[];
  /** Present when the retrieval service was called. */
  documents?: {
    status: number | null;
    traceId: string | null;
    state: string | null;
    mode: BookingAssistantDocumentsMode | null;
    /** Text returned by the retrieval service, verbatim, for audit. */
    text: string | null;
    elapsedMs: number;
  };
};

export type BookingAssistantResponse = {
  kind: BookingAssistantKind;
  text: string;
  /** Extra line shown under the text (scope, caveats). */
  note?: string;
  services?: BookingAssistantServiceCard[];
  professionals?: BookingAssistantProfessionalCard[];
  slotGroups?: BookingAssistantSlotGroup[];
  actions?: BookingAssistantAction[];
  /** Documents actually cited by the retrieval service. */
  sources?: string[];
  /** Title of the cited document, when the answer is an extract. */
  documentTitle?: string;
  /** Present on invalid input: what is wrong, field by field. */
  problems?: Array<{ field: string; problem: string }>;
  memory: BookingAssistantMemory;
  trace: BookingAssistantTrace;
};

/** Answer of GET: what the assistant is working with right now. */
export type BookingAssistantStatus = {
  tenantName: string;
  timezone: string;
  demoLabel: string | null;
  documents: {
    available: boolean;
    /** How the retrieval service says it is answering. */
    mode: "simulado" | "real" | "respaldo" | null;
    detail: string;
  };
  /** Human labels of the current selection, validated against the tenant. */
  selection: {
    serviceName: string | null;
    professionalName: string | null;
    dateLabel: string | null;
    slotStart: string | null;
  };
};

export type BookingAssistantErrorBody = {
  code: string;
  message: string;
  fields?: Array<{ field: string; problem: string }>;
  trace?: { id: string; status: number };
};
