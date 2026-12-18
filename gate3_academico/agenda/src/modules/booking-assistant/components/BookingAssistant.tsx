"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode } from "react";

import {
  BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH,
  type BookingAssistantAction,
  type BookingAssistantContext,
  type BookingAssistantErrorBody,
  type BookingAssistantKind,
  type BookingAssistantMemory,
  type BookingAssistantResponse,
  type BookingAssistantSlotChip,
  type BookingAssistantStatus,
} from "../contract";

// ---------------------------------------------------------------------------
// Booking assistant — panel of the public agenda
// ---------------------------------------------------------------------------
//
// Lives in the layout of /book/[tenantSlug], so it keeps its conversation
// while the customer moves through the steps of the agenda.
//
// It never changes the selection by itself. Every option it shows is a link
// to a step of the agenda that the customer chooses to follow, and the
// booking is still confirmed in the original form. If this panel fails or is
// closed, the agenda underneath works exactly as before.
// ---------------------------------------------------------------------------

type BookingAssistantShellProps = {
  tenantSlug: string;
  tenantName: string;
  demoLabel: string | null;
  children: ReactNode;
};

type ChatMessage =
  | { id: string; role: "user"; text: string }
  | { id: string; role: "assistant"; response: BookingAssistantResponse }
  | { id: string; role: "assistant"; failure: { status: number | null; message: string; traceId: string | null } };

/**
 * What the conversation resolved, tied to the selection of the agenda it was
 * resolved under. When the customer moves in the agenda, the agenda's
 * selection is the truth again and this memory no longer applies.
 */
type ConversationMemory = {
  searchKey: string;
  value: BookingAssistantMemory;
};

type StoredConversation = {
  open: boolean;
  messages: ChatMessage[];
  memory: ConversationMemory;
};

const SUGGESTIONS = [
  "¿Qué servicios están disponibles?",
  "¿Quién puede atenderme mañana?",
  "¿Hay horas mañana por la tarde?",
  "¿Cuáles son las condiciones para modificar una reserva?",
];

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const SLOT_PATTERN = /^([01]\d|2[0-3]):[0-5]\d$/;

const KIND_LABELS: Record<BookingAssistantKind, { label: string; tone: string }> = {
  services: { label: "Datos de la agenda", tone: "border-cyan-400/40 text-cyan-200" },
  service_detail: { label: "Datos de la agenda", tone: "border-cyan-400/40 text-cyan-200" },
  professionals: { label: "Datos de la agenda", tone: "border-cyan-400/40 text-cyan-200" },
  availability: { label: "Datos de la agenda", tone: "border-cyan-400/40 text-cyan-200" },
  slot_options: { label: "Datos de la agenda", tone: "border-cyan-400/40 text-cyan-200" },
  clarification: { label: "Asistente", tone: "border-slate-600 text-slate-300" },
  read_only_notice: { label: "Solo consulta", tone: "border-amber-400/40 text-amber-200" },
  document: { label: "Documento citado", tone: "border-teal-400/40 text-teal-200" },
  abstention: { label: "Sin evidencia", tone: "border-amber-400/40 text-amber-200" },
  review_required: { label: "Solicitud retenida", tone: "border-rose-400/40 text-rose-200" },
  invalid_input: { label: "Entrada no válida", tone: "border-amber-400/40 text-amber-200" },
  unavailable: { label: "No disponible", tone: "border-amber-400/40 text-amber-200" },
};

const ROUTE_LABELS: Record<string, string> = {
  structured: "Datos estructurados de Booking Core",
  documents: "Servicio documental (RAG)",
  none: "Ninguna: la petición no pasó la validación",
};

const PENDING_MESSAGES: Record<BookingAssistantAction["step"], string> = {
  service: "Cargando profesionales disponibles...",
  professional: "Preparando fechas disponibles...",
  date: "Buscando horarios disponibles...",
  slot: "Preparando formulario de reserva...",
};

const newId = () => `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`;

const isAssistantResponse = (value: unknown): value is BookingAssistantResponse =>
  typeof value === "object" &&
  value !== null &&
  typeof (value as { kind?: unknown }).kind === "string" &&
  typeof (value as { text?: unknown }).text === "string" &&
  typeof (value as { trace?: unknown }).trace === "object";

function AssistantMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" className={className} fill="none" stroke="currentColor" strokeWidth="1.6">
      <path d="M12 3.5l1.9 4.6 4.6 1.9-4.6 1.9L12 16.5l-1.9-4.6L5.5 10l4.6-1.9L12 3.5z" strokeLinejoin="round" />
      <path d="M18.5 15.5l.8 1.9 1.9.8-1.9.8-.8 1.9-.8-1.9-1.9-.8 1.9-.8.8-1.9z" strokeLinejoin="round" />
    </svg>
  );
}

function ActionLink({
  action,
  onNavigate,
  className,
  children,
}: {
  action: BookingAssistantAction;
  onNavigate: () => void;
  className: string;
  children: ReactNode;
}) {
  return (
    <Link
      href={action.href}
      prefetch={false}
      onClick={onNavigate}
      data-assistant-action={action.step}
      data-booking-pending-trigger="true"
      data-booking-pending-step={action.step}
      data-booking-pending-message={PENDING_MESSAGES[action.step]}
      className={className}
    >
      {children}
    </Link>
  );
}

function SlotChips({ slots, onNavigate }: { slots: BookingAssistantSlotChip[]; onNavigate: () => void }) {
  return (
    <div className="mt-3 flex flex-wrap gap-2">
      {slots.map((slot) => (
        <ActionLink
          key={slot.action.href}
          action={slot.action}
          onNavigate={onNavigate}
          className="rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-3 py-2 text-sm font-semibold text-white transition hover:border-cyan-200 hover:bg-cyan-300/20 active:scale-[0.98]"
        >
          <span aria-hidden="true">{slot.startTime}</span>
          <span className="sr-only">{slot.action.label}</span>
        </ActionLink>
      ))}
    </div>
  );
}

function TechnicalDetail({ response }: { response: BookingAssistantResponse }) {
  const { trace } = response;
  const rows: Array<[string, string]> = [
    ["Traza", trace.id],
    ["Ruta", ROUTE_LABELS[trace.route] ?? trace.route],
    ["Intención", trace.intent],
    ["HTTP", String(trace.status)],
    ["Tiempo", `${trace.elapsedMs} ms`],
  ];

  if (trace.dataSources.length > 0) {
    rows.push(["Consultas", trace.dataSources.join(", ")]);
  }

  if (trace.rejectedIdentifiers.length > 0) {
    rows.push(["Identificadores ignorados", trace.rejectedIdentifiers.join(", ")]);
  }

  if (trace.documents) {
    rows.push(["Documental · HTTP", trace.documents.status === null ? "sin respuesta" : String(trace.documents.status)]);
    rows.push(["Documental · estado", trace.documents.state ?? "—"]);
    rows.push(["Documental · modo", trace.documents.mode ?? "—"]);
    rows.push(["Documental · traza", trace.documents.traceId ?? "—"]);
    rows.push(["Documental · tiempo", `${trace.documents.elapsedMs} ms`]);
  }

  return (
    <details data-assistant-technical="true" className="group mt-3 rounded-xl border border-slate-800 bg-slate-950/60">
      <summary className="cursor-pointer select-none px-3 py-2 text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500 transition hover:text-slate-300">
        Detalle técnico
      </summary>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 border-t border-slate-800 px-3 py-3 text-[11px] leading-5">
        {rows.map(([label, value]) => (
          <div key={label} className="contents">
            <dt className="text-slate-500">{label}</dt>
            <dd className="break-all font-mono text-slate-300">{value}</dd>
          </div>
        ))}
      </dl>
      {trace.documents?.text ? (
        <p className="border-t border-slate-800 px-3 py-3 text-[11px] leading-5 text-slate-400">
          <span className="block font-semibold uppercase tracking-[0.14em] text-slate-500">
            Respuesta original del servicio documental
          </span>
          <span className="mt-1 block whitespace-pre-wrap">{trace.documents.text}</span>
        </p>
      ) : null}
    </details>
  );
}

function AssistantReply({ response, onNavigate }: { response: BookingAssistantResponse; onNavigate: () => void }) {
  const kind = KIND_LABELS[response.kind] ?? KIND_LABELS.clarification;

  return (
    <article
      data-assistant-message="assistant"
      data-assistant-kind={response.kind}
      data-assistant-route={response.trace.route}
      data-assistant-status={response.trace.status}
      className="rounded-2xl border border-slate-800 bg-slate-900 p-4 shadow-lg shadow-slate-950/30"
    >
      <p className={`inline-flex rounded-full border px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.16em] ${kind.tone}`}>
        {kind.label}
      </p>

      {response.documentTitle ? (
        <h3 className="mt-3 text-sm font-semibold text-white">{response.documentTitle}</h3>
      ) : null}

      <p data-assistant-text="true" className="mt-3 whitespace-pre-wrap text-sm leading-6 text-slate-100">
        {response.text}
      </p>

      {response.problems && response.problems.length > 0 ? (
        <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-5 text-amber-100">
          {response.problems.map((problem) => (
            <li key={`${problem.field}-${problem.problem}`}>{problem.problem}</li>
          ))}
        </ul>
      ) : null}

      {response.services && response.services.length > 0 ? (
        <ul className="mt-3 space-y-2">
          {response.services.map((service) => (
            <li
              key={service.serviceId}
              data-assistant-card="service"
              className="rounded-2xl border border-slate-800 bg-slate-950/50 p-3"
            >
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-semibold text-white">{service.name}</p>
                <p className="shrink-0 text-sm font-semibold text-cyan-200">{service.priceText}</p>
              </div>
              <div className="mt-2 flex items-center justify-between gap-3">
                <span className="rounded-full border border-slate-700 px-2.5 py-0.5 text-xs text-slate-300">
                  {service.durationMinutes} min
                </span>
                <ActionLink
                  action={service.action}
                  onNavigate={onNavigate}
                  className="rounded-full border border-cyan-400/40 bg-cyan-400/10 px-3 py-1 text-xs font-medium text-cyan-200 transition hover:border-cyan-300 hover:bg-cyan-400/20 active:scale-[0.99]"
                >
                  {service.action.label}
                </ActionLink>
              </div>
            </li>
          ))}
        </ul>
      ) : null}

      {response.professionals && response.professionals.length > 0 ? (
        <ul className="mt-3 space-y-2">
          {response.professionals.map((professional) => (
            <li
              key={professional.professionalId}
              data-assistant-card="professional"
              className="rounded-2xl border border-slate-800 bg-slate-950/50 p-3"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm font-semibold text-white">{professional.name}</p>
                  {professional.specialty ? (
                    <p className="mt-0.5 text-xs text-slate-400">{professional.specialty}</p>
                  ) : null}
                </div>
                {professional.slotsCount !== undefined ? (
                  <span className="shrink-0 rounded-full border border-teal-400/40 px-2.5 py-0.5 text-xs text-teal-200">
                    {professional.slotsCount} {professional.slotsCount === 1 ? "hora" : "horas"}
                  </span>
                ) : null}
              </div>
              {professional.slots && professional.slots.length > 0 ? (
                <SlotChips slots={professional.slots} onNavigate={onNavigate} />
              ) : null}
              <ActionLink
                action={professional.action}
                onNavigate={onNavigate}
                className="mt-3 inline-flex rounded-full border border-teal-400/40 bg-teal-400/10 px-3 py-1 text-xs font-medium text-teal-200 transition hover:border-teal-300 hover:bg-teal-400/20 active:scale-[0.99]"
              >
                {professional.action.label}
              </ActionLink>
            </li>
          ))}
        </ul>
      ) : null}

      {response.slotGroups && response.slotGroups.length > 0 ? (
        <ul className="mt-3 space-y-2">
          {response.slotGroups.map((group) => (
            <li
              key={`${group.professionalName}-${group.dateKey}`}
              data-assistant-card="slots"
              className="rounded-2xl border border-slate-800 bg-slate-950/50 p-3"
            >
              <p className="text-sm font-semibold text-white">{group.professionalName}</p>
              <p className="mt-0.5 text-xs text-slate-400">
                {group.serviceName} · {group.dateLabel}
              </p>
              <SlotChips slots={group.slots} onNavigate={onNavigate} />
            </li>
          ))}
        </ul>
      ) : null}

      {response.actions && response.actions.length > 0 ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {response.actions.map((action) => (
            <ActionLink
              key={action.href}
              action={action}
              onNavigate={onNavigate}
              className="rounded-full border border-cyan-400/40 bg-cyan-400/10 px-3 py-1.5 text-xs font-medium text-cyan-200 transition hover:border-cyan-300 hover:bg-cyan-400/20 active:scale-[0.99]"
            >
              {action.label}
            </ActionLink>
          ))}
        </div>
      ) : null}

      {response.sources && response.sources.length > 0 ? (
        <div data-assistant-sources="true" className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
            {response.sources.length === 1 ? "Fuente" : "Fuentes"}
          </span>
          {response.sources.map((source) => (
            <span
              key={source}
              className="rounded-full border border-teal-400/40 bg-teal-400/10 px-2.5 py-0.5 font-mono text-[11px] text-teal-100"
            >
              {source}
            </span>
          ))}
        </div>
      ) : null}

      {response.note ? <p className="mt-3 text-xs leading-5 text-slate-400">{response.note}</p> : null}

      <TechnicalDetail response={response} />
    </article>
  );
}

export function BookingAssistantShell({ tenantSlug, tenantName, demoLabel, children }: BookingAssistantShellProps) {
  const searchParams = useSearchParams();
  const searchKey = searchParams.toString();
  const storageKey = `booking-assistant:${tenantSlug}`;
  const endpoint = `/api/public/booking-assistant/${tenantSlug}`;

  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [storedMemory, setStoredMemory] = useState<ConversationMemory>({ searchKey: "", value: {} });
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState<BookingAssistantStatus | null>(null);
  const [restored, setRestored] = useState(false);

  const logRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const memory = useMemo<BookingAssistantMemory>(
    () => (storedMemory.searchKey === searchKey ? storedMemory.value : {}),
    [storedMemory, searchKey],
  );

  /** The agenda's selection, read from its URL. Malformed values are not sent. */
  const context = useMemo<BookingAssistantContext>(() => {
    const params = new URLSearchParams(searchKey);
    const pick = (name: string, pattern: RegExp) => {
      const value = params.get(name)?.trim() ?? "";

      return pattern.test(value) ? value : undefined;
    };

    return {
      serviceId: pick("serviceId", UUID_PATTERN),
      professionalId: pick("professionalId", UUID_PATTERN),
      date: pick("date", DATE_PATTERN),
      slotStart: pick("slotStart", SLOT_PATTERN),
    };
  }, [searchKey]);

  // Restore the conversation of this tab, if any, once the page is interactive.
  useEffect(() => {
    const timer = window.setTimeout(() => {
      try {
        const stored = window.sessionStorage.getItem(storageKey);

        if (stored) {
          const parsed = JSON.parse(stored) as Partial<StoredConversation>;

          if (Array.isArray(parsed.messages)) {
            setMessages(parsed.messages);
          }

          if (parsed.memory && typeof parsed.memory.searchKey === "string" && typeof parsed.memory.value === "object") {
            setStoredMemory(parsed.memory);
          }

          if (parsed.open === true) {
            setOpen(true);
          }
        }
      } catch {
        // A broken or unavailable storage only means starting empty.
      }

      setRestored(true);
    }, 0);

    return () => window.clearTimeout(timer);
  }, [storageKey]);

  useEffect(() => {
    if (!restored) {
      return;
    }

    try {
      const conversation: StoredConversation = { open, messages: messages.slice(-40), memory: storedMemory };
      window.sessionStorage.setItem(storageKey, JSON.stringify(conversation));
    } catch {
      // Not being able to save is not an error for the customer.
    }
  }, [restored, open, messages, storedMemory, storageKey]);

  // What the assistant is working with (selection labels, documents mode).
  useEffect(() => {
    if (!open) {
      return;
    }

    const controller = new AbortController();

    fetch(`${endpoint}${searchKey ? `?${searchKey}` : ""}`, { signal: controller.signal, cache: "no-store" })
      .then((response) => (response.ok ? response.json() : null))
      .then((data: BookingAssistantStatus | null) => {
        if (data && typeof data.tenantName === "string") {
          setStatus(data);
        }
      })
      .catch(() => undefined);

    return () => controller.abort();
  }, [open, endpoint, searchKey]);

  useEffect(() => {
    const log = logRef.current;

    if (log) {
      log.scrollTo({ top: log.scrollHeight, behavior: "smooth" });
    }
  }, [messages, pending, open]);

  useEffect(() => {
    if (open) {
      inputRef.current?.focus({ preventScroll: true });
    }
  }, [open]);

  const ask = useCallback(
    async (rawText: string) => {
      const text = rawText.trim();

      if (!text || pending) {
        return;
      }

      setMessages((current) => [...current, { id: newId(), role: "user", text }]);
      setInput("");
      setPending(true);

      try {
        const response = await fetch(endpoint, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ message: text, context, memory }),
          cache: "no-store",
        });
        const data: unknown = await response.json().catch(() => null);

        if (isAssistantResponse(data)) {
          setStoredMemory({ searchKey, value: data.memory ?? {} });
          setMessages((current) => [...current, { id: newId(), role: "assistant", response: data }]);
        } else {
          const error = (data ?? {}) as Partial<BookingAssistantErrorBody>;

          setMessages((current) => [
            ...current,
            {
              id: newId(),
              role: "assistant",
              failure: {
                status: response.status,
                message:
                  typeof error.message === "string"
                    ? error.message
                    : "El asistente no pudo responder. La agenda sigue disponible.",
                traceId: error.trace?.id ?? response.headers.get("x-trace-id"),
              },
            },
          ]);
        }
      } catch {
        setMessages((current) => [
          ...current,
          {
            id: newId(),
            role: "assistant",
            failure: {
              status: null,
              message: "No pude conectar con el asistente. La agenda sigue disponible y puedes reservar como siempre.",
              traceId: null,
            },
          },
        ]);
      } finally {
        setPending(false);
      }
    },
    [context, endpoint, memory, pending, searchKey],
  );

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    void ask(input);
  };

  // On a phone the panel covers the agenda: following an option closes it so
  // the customer sees the step it leads to.
  const handleNavigate = useCallback(() => {
    if (window.matchMedia("(max-width: 639px)").matches) {
      setOpen(false);
    }
  }, []);

  const selection = status?.selection;
  const selectionParts = [
    selection?.serviceName,
    selection?.professionalName,
    selection?.dateLabel,
    selection?.slotStart,
  ].filter((part): part is string => Boolean(part));

  return (
    <div data-booking-assistant-shell={open ? "open" : "closed"} className={`bg-slate-950 ${open ? "lg:pr-[26rem]" : ""}`}>
      {demoLabel ? (
        <p
          data-assistant-demo-label="true"
          className="border-b border-amber-400/20 bg-slate-950 px-6 py-2 text-center text-[11px] font-semibold uppercase tracking-[0.2em] text-amber-200"
        >
          {demoLabel}
        </p>
      ) : null}

      {children}

      {/* Room for the launcher, so it never sits on top of the last controls. */}
      <div aria-hidden="true" className="h-20 bg-slate-950" />

      {!open ? (
        <button
          type="button"
          data-assistant-launcher="true"
          onClick={() => setOpen(true)}
          aria-label="Abrir el asistente de reservas"
          className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 rounded-full border border-cyan-300/60 bg-slate-900 px-5 py-3 text-sm font-semibold text-cyan-100 shadow-2xl shadow-cyan-950/60 transition hover:border-cyan-200 hover:bg-slate-800 active:scale-[0.98]"
        >
          <AssistantMark className="h-5 w-5 text-cyan-300" />
          Asistente
        </button>
      ) : null}

      {open ? (
        <aside
          data-assistant-panel="true"
          aria-label="Asistente de reservas"
          className="fixed inset-x-0 bottom-0 z-40 flex h-[88dvh] flex-col rounded-t-3xl border-t border-slate-800 bg-slate-950 shadow-2xl shadow-black/60 sm:inset-y-0 sm:left-auto sm:right-0 sm:h-auto sm:w-[26rem] sm:rounded-none sm:border-l sm:border-t-0"
        >
          <header className="border-b border-slate-800 px-5 py-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300">
                  <AssistantMark className="h-4 w-4" />
                  Booking Core AI
                </p>
                <h2 className="mt-2 text-lg font-semibold tracking-tight text-white">Asistente de reservas</h2>
              </div>
              <button
                type="button"
                data-assistant-close="true"
                onClick={() => setOpen(false)}
                aria-label="Cerrar el asistente"
                className="rounded-full border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-slate-500 hover:text-white"
              >
                Cerrar
              </button>
            </div>

            <div className="mt-3 flex flex-wrap gap-2 text-[10px] font-semibold uppercase tracking-[0.14em]">
              <span className="rounded-full border border-cyan-400/30 px-2.5 py-0.5 text-cyan-200">
                Agenda: datos de {status?.tenantName ?? tenantName}
              </span>
              {status ? (
                <span
                  data-assistant-documents-mode={status.documents.mode ?? "unavailable"}
                  title={status.documents.detail}
                  className={`rounded-full border px-2.5 py-0.5 ${
                    status.documents.available ? "border-teal-400/30 text-teal-200" : "border-amber-400/40 text-amber-200"
                  }`}
                >
                  {status.documents.available
                    ? status.documents.mode === "simulado"
                      ? "Documentos: modo offline"
                      : "Documentos: en línea"
                    : "Documentos: no disponibles"}
                </span>
              ) : null}
            </div>

            <p data-assistant-selection="true" className="mt-3 text-xs leading-5 text-slate-400">
              {selectionParts.length > 0 ? (
                <>
                  <span className="text-slate-500">Tu selección: </span>
                  {selectionParts.join(" · ")}
                </>
              ) : (
                "Aún no eliges un servicio en la agenda."
              )}
            </p>
          </header>

          <div
            ref={logRef}
            role="log"
            aria-live="polite"
            data-assistant-log="true"
            className="flex-1 space-y-3 overflow-y-auto px-5 py-4"
          >
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 text-sm leading-6 text-slate-300">
              Hola. Te ayudo a encontrar tu hora en {tenantName}: servicios, precios, profesionales y horas disponibles.
              También respondo las condiciones de una reserva citando su documento.
              <span className="mt-2 block text-xs text-slate-500">
                Solo consulto. La reserva la confirmas tú en el formulario de la agenda.
              </span>
            </div>

            {messages.map((message) => {
              if (message.role === "user") {
                return (
                  <p
                    key={message.id}
                    data-assistant-message="user"
                    className="ml-8 whitespace-pre-wrap rounded-2xl border border-cyan-400/30 bg-cyan-400/10 px-4 py-3 text-sm leading-6 text-cyan-50"
                  >
                    {message.text}
                  </p>
                );
              }

              if ("failure" in message) {
                return (
                  <article
                    key={message.id}
                    role="alert"
                    data-assistant-message="assistant"
                    data-assistant-kind="failure"
                    data-assistant-status={message.failure.status ?? "network"}
                    className="rounded-2xl border border-amber-500/30 bg-amber-950/30 p-4 text-sm leading-6 text-amber-100"
                  >
                    <p>{message.failure.message}</p>
                    <p className="mt-2 font-mono text-[11px] text-amber-200/70">
                      {message.failure.status === null ? "Sin respuesta del servidor" : `HTTP ${message.failure.status}`}
                      {message.failure.traceId ? ` · ${message.failure.traceId}` : ""}
                    </p>
                  </article>
                );
              }

              return <AssistantReply key={message.id} response={message.response} onNavigate={handleNavigate} />;
            })}

            {pending ? (
              <p
                data-assistant-pending="true"
                className="inline-flex items-center gap-2 rounded-2xl border border-slate-800 bg-slate-900 px-4 py-3 text-sm text-slate-300"
              >
                <span className="h-2 w-2 animate-pulse rounded-full bg-cyan-300" />
                Consultando...
              </p>
            ) : null}
          </div>

          <footer className="border-t border-slate-800 px-5 py-4">
            {messages.length === 0 ? (
              <div className="mb-3 flex flex-wrap gap-2">
                {SUGGESTIONS.map((suggestion) => (
                  <button
                    key={suggestion}
                    type="button"
                    data-assistant-suggestion="true"
                    disabled={pending}
                    onClick={() => void ask(suggestion)}
                    className="rounded-full border border-slate-700 px-3 py-1.5 text-left text-xs text-slate-300 transition hover:border-cyan-400/50 hover:text-cyan-100 disabled:opacity-50"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            ) : null}

            <form onSubmit={handleSubmit} className="flex items-end gap-2">
              <label htmlFor="booking-assistant-input" className="sr-only">
                Escribe tu pregunta
              </label>
              <textarea
                id="booking-assistant-input"
                ref={inputRef}
                data-assistant-input="true"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    void ask(input);
                  }
                }}
                rows={2}
                maxLength={BOOKING_ASSISTANT_MAX_MESSAGE_LENGTH}
                placeholder="Pregunta por un servicio, un día o una hora"
                className="min-h-[3.25rem] flex-1 resize-none rounded-2xl border border-slate-700 bg-slate-900 px-4 py-3 text-sm leading-5 text-white placeholder:text-slate-500 focus:border-cyan-300 focus:outline-none focus:ring-2 focus:ring-cyan-300/20"
              />
              <button
                type="submit"
                data-assistant-send="true"
                disabled={pending || input.trim().length === 0}
                className="rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-3 text-sm font-semibold text-cyan-100 transition hover:border-cyan-300 hover:bg-cyan-400/20 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-40"
              >
                Enviar
              </button>
            </form>
          </footer>
        </aside>
      ) : null}
    </div>
  );
}
