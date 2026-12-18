import { randomUUID } from "node:crypto";

import { addDaysToDateKey, toTenantDateKey } from "../../lib/tenant-calendar";
import { getTenantBookingPolicy } from "../booking-policy/queries";
import { listActiveProfessionalsByTenant } from "../professionals/queries";
import { getPublicBookingSlotsForDateRange, type PublicBookingSlot } from "../public-booking/availability";
import { listActiveServicesByTenant } from "../services/queries";
import type {
  BookingAssistantAction,
  BookingAssistantContext,
  BookingAssistantMemory,
  BookingAssistantProfessionalCard,
  BookingAssistantRequest,
  BookingAssistantResponse,
  BookingAssistantServiceCard,
  BookingAssistantSlotChip,
  BookingAssistantSlotGroup,
  BookingAssistantTrace,
} from "./contract";
import { askDocumentsService, type DocumentsAnswer } from "./documents";
import { formatAssistantDate, formatAssistantPrice, joinNames, plural, timeToMinutes } from "./format";
import { formatMinutes, interpretMessage, type Interpretation } from "./interpret";

// ---------------------------------------------------------------------------
// Booking assistant — orchestration and validation
// ---------------------------------------------------------------------------
//
// One entry point: answerBookingAssistant. For a tenant ALREADY resolved from
// the URL slug it reads the message, decides which read-only query answers it
// and builds the reply.
//
//   Structured route  Services, prices, durations, professionals and hours
//                     come from the same queries the public agenda uses
//                     (services, professionals and the availability engine),
//                     always scoped by tenant.id. Nothing is inferred from
//                     documents and nothing is produced by a language model.
//
//   Documents route   Policies, procedures and conditions are asked to the
//                     retrieval service. Its answer is shown with the sources
//                     it cited; without evidence the assistant abstains.
//
// Guarantees enforced here:
//   · No writes. This module imports queries only; it has no command, no
//     action and no transaction.
//   · The tenant never comes from the message or from the body: only from the
//     route, resolved by the caller.
//   · Every identifier received (selection, conversation memory) is looked up
//     again in this tenant's catalogue; what does not belong is ignored and
//     reported in the trace.
//   · Every hour offered was returned by the availability engine in this same
//     request. The agenda checks it again when the customer opens it, and the
//     confirmation checks it once more.
// ---------------------------------------------------------------------------

/** How many days ahead the assistant looks for the next date with hours. */
const NEXT_DATE_SEARCH_DAYS = 14;
const MAX_CHIPS_SINGLE = 8;
const MAX_CHIPS_MULTIPLE = 4;

type AssistantTenant = {
  id: string;
  slug: string;
  name: string;
  timezone: string;
};

type CatalogService = Awaited<ReturnType<typeof listActiveServicesByTenant>>[number];
type CatalogProfessional = Awaited<ReturnType<typeof listActiveProfessionalsByTenant>>[number];

export type BookingAssistantOutcome = {
  status: number;
  body: BookingAssistantResponse;
};

type AnswerParams = {
  tenant: AssistantTenant;
  request: BookingAssistantRequest;
  /** Injectable "current" instant, for deterministic checks. Defaults to the real clock. */
  now?: Date;
};

type TimeWindow = {
  fromMinute: number | null;
  toMinute: number | null;
};

const describeWindow = ({ fromMinute, toMinute }: TimeWindow): string => {
  if (fromMinute === 0 && toMinute === 12 * 60) {
    return " por la mañana";
  }

  if (fromMinute === 12 * 60 && toMinute === 20 * 60) {
    return " por la tarde";
  }

  if (fromMinute === 19 * 60 && toMinute === 24 * 60) {
    return " por la noche";
  }

  if (fromMinute !== null && toMinute !== null) {
    return ` entre las ${formatMinutes(fromMinute)} y las ${formatMinutes(toMinute)}`;
  }

  if (fromMinute !== null) {
    return ` desde las ${formatMinutes(fromMinute)}`;
  }

  if (toMinute !== null) {
    return ` antes de las ${formatMinutes(toMinute)}`;
  }

  return "";
};

const inWindow = (slot: PublicBookingSlot, window: TimeWindow) => {
  const start = timeToMinutes(slot.startTime);

  return (
    (window.fromMinute === null || start >= window.fromMinute) &&
    (window.toMinute === null || start < window.toMinute)
  );
};

export async function answerBookingAssistant({
  tenant,
  request,
  now = new Date(),
}: AnswerParams): Promise<BookingAssistantOutcome> {
  const startedAt = Date.now();
  const traceId = `bca-${randomUUID().replace(/-/g, "")}`;
  const dataSources = new Set<string>();
  const rejectedIdentifiers: string[] = [];
  const context: BookingAssistantContext = request.context ?? {};
  const previous: BookingAssistantMemory = request.memory ?? {};

  // ── Catalogue of THIS tenant ─────────────────────────────────────────────
  const [activeServices, professionals] = await Promise.all([
    listActiveServicesByTenant({ tenantId: tenant.id }),
    listActiveProfessionalsByTenant({ tenantId: tenant.id }),
  ]);
  dataSources.add("services");
  dataSources.add("professionals");

  // Same rule as the public agenda: a service without duration cannot be scheduled.
  const services = activeServices.filter((service) => service.durationMinutes > 0);
  const todayKey = toTenantDateKey(now, tenant.timezone);

  const findService = (id: string | undefined | null, origin: string): CatalogService | null => {
    if (!id) {
      return null;
    }

    const found = services.find((service) => service.id === id) ?? null;

    if (!found) {
      rejectedIdentifiers.push(`${origin}.serviceId`);
    }

    return found;
  };

  const findProfessional = (id: string | undefined | null, origin: string): CatalogProfessional | null => {
    if (!id) {
      return null;
    }

    const found = professionals.find((professional) => professional.id === id) ?? null;

    if (!found) {
      rejectedIdentifiers.push(`${origin}.professionalId`);
    }

    return found;
  };

  const interpretation = interpretMessage(
    request.message,
    {
      services: services.map((service) => ({ id: service.id, name: service.name })),
      professionals: professionals.map((professional) => ({ id: professional.id, displayName: professional.displayName })),
    },
    todayKey,
  );

  // ── Reply builder ────────────────────────────────────────────────────────
  // A structured reply rebuilds the memory from what it resolved. Any other
  // reply leaves the conversation where it was.
  const memory: BookingAssistantMemory = {};
  const keepPreviousMemory = () => Object.assign(memory, previous);

  const finish = (
    status: number,
    partial: Omit<BookingAssistantResponse, "memory" | "trace">,
    route: BookingAssistantTrace["route"],
    documents?: BookingAssistantTrace["documents"],
  ): BookingAssistantOutcome => {
    const trace: BookingAssistantTrace = {
      id: traceId,
      route,
      intent: interpretation.intent,
      status,
      elapsedMs: Date.now() - startedAt,
      dataSources: route === "structured" ? Array.from(dataSources) : [],
      rejectedIdentifiers,
      ...(documents ? { documents } : {}),
    };

    return { status, body: { ...partial, memory, trace } };
  };

  const bookHref = (params: { serviceId?: string; professionalId?: string; date?: string; slotStart?: string }) => {
    const query = [
      params.serviceId ? `serviceId=${params.serviceId}` : "",
      params.professionalId ? `professionalId=${params.professionalId}` : "",
      params.date ? `date=${params.date}` : "",
      params.slotStart ? `slotStart=${encodeURIComponent(params.slotStart)}` : "",
    ].filter(Boolean);

    return `/book/${tenant.slug}${query.length > 0 ? `?${query.join("&")}` : ""}`;
  };

  const serviceCard = (service: CatalogService): BookingAssistantServiceCard => ({
    serviceId: service.id,
    name: service.name,
    description: service.description,
    durationMinutes: service.durationMinutes,
    priceText: formatAssistantPrice(service.priceAmount, service.currency, service.priceIsStartingFrom),
    action: { label: "Elegir este servicio", href: bookHref({ serviceId: service.id }), step: "service" },
  });

  const slotChip = (slot: PublicBookingSlot): BookingAssistantSlotChip => ({
    startTime: slot.startTime,
    endTime: slot.endTime,
    action: {
      label: `Elegir las ${slot.startTime}`,
      href: bookHref({
        serviceId: slot.serviceId,
        professionalId: slot.professionalId,
        date: slot.date,
        slotStart: slot.startTime,
      }),
      step: "slot",
    },
  });

  const slotsFor = async (serviceId: string, professionalId: string, startDate: string, days: number) => {
    dataSources.add("availability");

    return getPublicBookingSlotsForDateRange({
      tenantId: tenant.id,
      serviceId,
      professionalId,
      startDate,
      days,
      now,
    });
  };

  // ── Requests the assistant must not carry out ───────────────────────────
  if (interpretation.intent === "mutation_request") {
    keepPreviousMemory();

    return finish(
      200,
      {
        kind: "read_only_notice",
        text:
          "No puedo crear, confirmar, modificar ni cancelar reservas. Puedo ayudarte a encontrar el servicio, el profesional y la hora; la reserva la confirmas tú en el formulario de la agenda.",
        actions: [{ label: "Ver los servicios", href: bookHref({}), step: "service" }],
      },
      "structured",
    );
  }

  if (interpretation.intent === "help") {
    keepPreviousMemory();

    return finish(
      200,
      {
        kind: "clarification",
        text: `Puedo ayudarte a encontrar tu hora en ${tenant.name}. Pregúntame por servicios, precios, duración, profesionales u horas disponibles: eso lo leo de la agenda. Las condiciones de una reserva las respondo citando un documento. La reserva la confirmas tú en el formulario.`,
      },
      "structured",
    );
  }

  // ── Documents route ─────────────────────────────────────────────────────
  if (interpretation.intent === "none") {
    keepPreviousMemory();

    return answerFromDocuments(request.message, finish);
  }

  // ── Structured route: resolve what the customer is talking about ────────
  // Precedence: this message, then the conversation, then the agenda's selection.
  const service =
    findService(interpretation.serviceId, "message") ??
    findService(previous.serviceId, "memory") ??
    findService(context.serviceId, "context");

  const eligible = service
    ? await listActiveProfessionalsByTenant({ tenantId: tenant.id, serviceId: service.id })
    : [];

  const namedProfessional = findProfessional(interpretation.professionalId, "message");
  const rememberedProfessional =
    findProfessional(previous.professionalId, "memory") ?? findProfessional(context.professionalId, "context");
  const isEligible = (professional: CatalogProfessional | null) =>
    Boolean(professional && eligible.some((candidate) => candidate.id === professional.id));

  const professional = isEligible(namedProfessional)
    ? namedProfessional
    : !namedProfessional && isEligible(rememberedProfessional)
      ? rememberedProfessional
      : null;
  const namedButNotEligible = Boolean(service && namedProfessional && !isEligible(namedProfessional));

  const requestedDate = interpretation.date ?? previous.date ?? context.date ?? null;
  const window: TimeWindow =
    interpretation.fromMinute !== null || interpretation.toMinute !== null
      ? { fromMinute: interpretation.fromMinute, toMinute: interpretation.toMinute }
      : interpretation.exactMinutes.length > 0 || interpretation.date !== null
        ? { fromMinute: null, toMinute: null }
        : { fromMinute: previous.fromMinute ?? null, toMinute: previous.toMinute ?? null };

  if (service) {
    memory.serviceId = service.id;
  }

  if (professional) {
    memory.professionalId = professional.id;
  }

  if (requestedDate) {
    memory.date = requestedDate;
  }

  if (window.fromMinute !== null) {
    memory.fromMinute = window.fromMinute;
  }

  if (window.toMinute !== null) {
    memory.toMinute = window.toMinute;
  }

  const allServiceCards = () => services.map(serviceCard);

  // ── Services, prices and durations ──────────────────────────────────────
  if (interpretation.intent === "list_services") {
    return finish(
      200,
      {
        kind: "services",
        text:
          services.length === 0
            ? `${tenant.name} no tiene servicios activos para reservar en este momento.`
            : `${tenant.name} tiene ${plural(services.length, "servicio activo", "servicios activos")}. Elige uno para ver quién puede atenderte.`,
        services: allServiceCards(),
      },
      "structured",
    );
  }

  if (interpretation.intent === "service_info") {
    const named = findService(interpretation.serviceId, "message") ?? (interpretation.ambiguousServiceIds.length === 0 ? service : null);

    if (!named) {
      const ambiguous = services.filter((candidate) => interpretation.ambiguousServiceIds.includes(candidate.id));

      return finish(
        200,
        {
          kind: "services",
          text:
            ambiguous.length > 0
              ? "Hay más de un servicio que calza con tu pregunta. Estos son sus precios y duraciones:"
              : "No reconocí un servicio en tu pregunta. Estos son los precios y duraciones vigentes:",
          services: ambiguous.length > 0 ? ambiguous.map(serviceCard) : allServiceCards(),
        },
        "structured",
      );
    }

    const price = formatAssistantPrice(named.priceAmount, named.currency, named.priceIsStartingFrom);
    const duration = `${named.durationMinutes} minutos`;
    const hasPrice = named.priceAmount !== null;
    let text: string;

    if (interpretation.asksPrice && !interpretation.asksDuration) {
      text = hasPrice
        ? `${named.name} cuesta ${price}. Dura ${duration}.`
        : `${named.name} todavía no tiene un precio publicado. Dura ${duration}.`;
    } else if (interpretation.asksDuration && !interpretation.asksPrice) {
      text = hasPrice ? `${named.name} dura ${duration}. Cuesta ${price}.` : `${named.name} dura ${duration}.`;
    } else {
      text = hasPrice ? `${named.name} cuesta ${price} y dura ${duration}.` : `${named.name} dura ${duration}.`;
    }

    memory.serviceId = named.id;

    return finish(
      200,
      {
        kind: "service_detail",
        text,
        note: `Precio y duración leídos del catálogo de ${tenant.name}.`,
        services: [serviceCard(named)],
      },
      "structured",
    );
  }

  // Everything below needs a service: professionals and hours depend on it.
  if (!service) {
    return finish(
      200,
      {
        kind: "clarification",
        text:
          interpretation.intent === "professionals"
            ? "¿Para qué servicio? Quién puede atenderte depende del servicio que elijas."
            : "¿Para qué servicio? Las horas disponibles dependen del servicio y de quién lo realiza.",
        services: allServiceCards(),
      },
      "structured",
    );
  }

  if (eligible.length === 0) {
    return finish(
      200,
      {
        kind: "professionals",
        text: `Por ahora ningún profesional tiene asignado ${service.name}.`,
        professionals: [],
      },
      "structured",
    );
  }

  if (requestedDate && requestedDate < todayKey) {
    delete memory.date;

    return finish(
      200,
      {
        kind: "clarification",
        text: `El ${formatAssistantDate(requestedDate)} ya pasó. Dime otro día y busco las horas.`,
      },
      "structured",
    );
  }

  const considered = professional ? [professional] : eligible;
  const policy = await getTenantBookingPolicy({ tenantId: tenant.id });
  dataSources.add("booking-policy");

  /** Slots of each considered professional for one date. */
  const slotsOnDate = async (dateKey: string) =>
    Promise.all(
      considered.map(async (candidate) => {
        const [day] = await slotsFor(service.id, candidate.id, dateKey, 1);

        return { professional: candidate, slots: day?.slots ?? [] };
      }),
    );

  /** First date, from startDate on, where a considered professional has an hour in the window. */
  const findNextDateWithHours = async (startDate: string, timeWindow: TimeWindow): Promise<string | null> => {
    const lastAllowed = addDaysToDateKey(todayKey, policy.maxBookingAdvanceDays);

    if (startDate > lastAllowed) {
      return null;
    }

    const ranges = await Promise.all(
      considered.map((candidate) => slotsFor(service.id, candidate.id, startDate, NEXT_DATE_SEARCH_DAYS)),
    );
    const dates = ranges
      .flat()
      .filter((day) => day.slots.some((slot) => inWindow(slot, timeWindow)))
      .map((day) => day.date)
      .sort();

    return dates[0] ?? null;
  };

  const nextDateAction = (dateKey: string): BookingAssistantAction => ({
    label: `Ver horas del ${formatAssistantDate(dateKey)}`,
    href: bookHref({
      serviceId: service.id,
      professionalId: professional?.id,
      date: professional ? dateKey : undefined,
    }),
    step: professional ? "date" : "professional",
  });

  const notEligibleNote = namedButNotEligible && namedProfessional
    ? `${namedProfessional.displayName} no realiza ${service.name}; te muestro quién sí.`
    : undefined;

  // ── Who can attend ───────────────────────────────────────────────────────
  if (interpretation.intent === "professionals") {
    if (!requestedDate) {
      const cards: BookingAssistantProfessionalCard[] = eligible.map((candidate) => ({
        professionalId: candidate.id,
        name: candidate.displayName,
        specialty: candidate.mainSpecialty?.isActive ? candidate.mainSpecialty.name : null,
        action: {
          label: `Elegir a ${candidate.displayName}`,
          href: bookHref({ serviceId: service.id, professionalId: candidate.id }),
          step: "professional",
        },
      }));

      return finish(
        200,
        {
          kind: "professionals",
          text: `${service.name} lo ${eligible.length === 1 ? "realiza" : "realizan"} ${joinNames(eligible.map((candidate) => candidate.displayName))}.`,
          note: notEligibleNote,
          professionals: cards,
        },
        "structured",
      );
    }

    const perProfessional = await Promise.all(
      eligible.map(async (candidate) => {
        const [day] = await slotsFor(service.id, candidate.id, requestedDate, 1);

        return { professional: candidate, slots: (day?.slots ?? []).filter((slot) => inWindow(slot, window)) };
      }),
    );
    const withHours = perProfessional.filter((entry) => entry.slots.length > 0);
    const dateLabel = formatAssistantDate(requestedDate);

    if (withHours.length === 0) {
      const nextDate = await findNextDateWithHours(addDaysToDateKey(requestedDate, 1), window);

      return finish(
        200,
        {
          kind: "professionals",
          text: `Nadie tiene horas para ${service.name} el ${dateLabel}${describeWindow(window)}.${nextDate ? ` La siguiente fecha con horas es el ${formatAssistantDate(nextDate)}.` : ""}`,
          professionals: [],
          actions: nextDate ? [nextDateAction(nextDate)] : undefined,
        },
        "structured",
      );
    }

    const cards: BookingAssistantProfessionalCard[] = withHours.map((entry) => ({
      professionalId: entry.professional.id,
      name: entry.professional.displayName,
      specialty: entry.professional.mainSpecialty?.isActive ? entry.professional.mainSpecialty.name : null,
      dateLabel,
      slotsCount: entry.slots.length,
      slots: entry.slots.slice(0, MAX_CHIPS_MULTIPLE).map(slotChip),
      action: {
        label: `Elegir a ${entry.professional.displayName}`,
        href: bookHref({ serviceId: service.id, professionalId: entry.professional.id, date: requestedDate }),
        step: "professional",
      },
    }));
    const summary = joinNames(
      withHours.map((entry) => `${entry.professional.displayName} (${plural(entry.slots.length, "hora", "horas")})`),
    );

    return finish(
      200,
      {
        kind: "professionals",
        text: `Para ${service.name}, el ${dateLabel}${describeWindow(window)} ${withHours.length === 1 ? "puede atenderte" : "pueden atenderte"} ${summary}.`,
        note: notEligibleNote,
        professionals: cards,
      },
      "structured",
    );
  }

  // ── A specific time ──────────────────────────────────────────────────────
  if (interpretation.intent === "choose_slot") {
    const dateKey = requestedDate ?? (await findNextDateWithHours(todayKey, { fromMinute: null, toMinute: null }));

    if (!dateKey) {
      return finish(
        200,
        {
          kind: "availability",
          text: `No hay horas para ${service.name} en los próximos ${NEXT_DATE_SEARCH_DAYS} días.`,
        },
        "structured",
      );
    }

    memory.date = dateKey;

    const perProfessional = await slotsOnDate(dateKey);
    const wanted = interpretation.exactMinutes.map(formatMinutes);
    const matches = perProfessional
      .map((entry) => ({
        professional: entry.professional,
        total: entry.slots.length,
        slots: entry.slots.filter((slot) => wanted.includes(slot.startTime)),
      }))
      .filter((entry) => entry.slots.length > 0);
    const dateLabel = formatAssistantDate(dateKey);

    if (matches.length > 0) {
      const time = matches[0].slots[0].startTime;
      const groups: BookingAssistantSlotGroup[] = matches.map((entry) => ({
        professionalName: entry.professional.displayName,
        serviceName: service.name,
        dateKey,
        dateLabel,
        totalForDate: entry.total,
        slots: entry.slots.map(slotChip),
      }));

      memory.fromMinute = timeToMinutes(time);
      delete memory.toMinute;

      return finish(
        200,
        {
          kind: "slot_options",
          text:
            matches.length === 1
              ? `Las ${time} del ${dateLabel} están disponibles con ${matches[0].professional.displayName} para ${service.name}. Elige el horario para seguir en la agenda.`
              : `Las ${time} del ${dateLabel} están disponibles para ${service.name} con ${joinNames(matches.map((entry) => entry.professional.displayName))}. Elige con quién.`,
          note: "Elegir el horario no reserva nada: la reserva la confirmas tú en el formulario, y ahí la disponibilidad se comprueba otra vez.",
          slotGroups: groups,
        },
        "structured",
      );
    }

    // The time asked for is not in the agenda: say so and show the closest real ones.
    const target = interpretation.exactMinutes.length > 1
      ? interpretation.exactMinutes[interpretation.exactMinutes[0] < 8 * 60 ? 1 : 0]
      : interpretation.exactMinutes[0];
    const groups: BookingAssistantSlotGroup[] = perProfessional
      .filter((entry) => entry.slots.length > 0)
      .map((entry) => ({
        professionalName: entry.professional.displayName,
        serviceName: service.name,
        dateKey,
        dateLabel,
        totalForDate: entry.slots.length,
        slots: [...entry.slots]
          .sort(
            (left, right) =>
              Math.abs(timeToMinutes(left.startTime) - target) - Math.abs(timeToMinutes(right.startTime) - target),
          )
          .slice(0, 3)
          .sort((left, right) => left.startAt.getTime() - right.startAt.getTime())
          .map(slotChip),
      }));

    return finish(
      200,
      {
        kind: "availability",
        text:
          groups.length > 0
            ? `Las ${formatMinutes(target)} no están disponibles para ${service.name} el ${dateLabel}. Estas son las horas más cercanas:`
            : `No hay horas para ${service.name} el ${dateLabel}.`,
        note: notEligibleNote,
        slotGroups: groups,
      },
      "structured",
    );
  }

  // ── Hours ────────────────────────────────────────────────────────────────
  const dateKey = requestedDate ?? (await findNextDateWithHours(todayKey, window));

  if (!dateKey) {
    return finish(
      200,
      {
        kind: "availability",
        text: `No hay horas para ${service.name}${describeWindow(window)} en los próximos ${NEXT_DATE_SEARCH_DAYS} días.`,
      },
      "structured",
    );
  }

  memory.date = dateKey;

  const perProfessional = await slotsOnDate(dateKey);
  const dateLabel = formatAssistantDate(dateKey);
  const inRange = perProfessional
    .map((entry) => ({
      professional: entry.professional,
      total: entry.slots.length,
      slots: entry.slots.filter((slot) => inWindow(slot, window)),
    }))
    .filter((entry) => entry.slots.length > 0);

  if (inRange.length === 0) {
    const otherHours = perProfessional.filter((entry) => entry.slots.length > 0);
    const nextDate = await findNextDateWithHours(addDaysToDateKey(dateKey, 1), window);
    const who = professional ? ` con ${professional.displayName}` : "";

    return finish(
      200,
      {
        kind: "availability",
        text:
          otherHours.length > 0
            ? `No hay horas para ${service.name}${who} el ${dateLabel}${describeWindow(window)}. Ese día sí hay horas en otro horario:`
            : `No hay horas para ${service.name}${who} el ${dateLabel}.${nextDate ? ` La siguiente fecha con horas${describeWindow(window)} es el ${formatAssistantDate(nextDate)}.` : ""}`,
        note: notEligibleNote,
        slotGroups: otherHours.map((entry) => ({
          professionalName: entry.professional.displayName,
          serviceName: service.name,
          dateKey,
          dateLabel,
          totalForDate: entry.slots.length,
          slots: entry.slots.slice(0, MAX_CHIPS_MULTIPLE).map(slotChip),
        })),
        actions: nextDate ? [nextDateAction(nextDate)] : undefined,
      },
      "structured",
    );
  }

  const maxChips = inRange.length === 1 ? MAX_CHIPS_SINGLE : MAX_CHIPS_MULTIPLE;
  const groups: BookingAssistantSlotGroup[] = inRange.map((entry) => ({
    professionalName: entry.professional.displayName,
    serviceName: service.name,
    dateKey,
    dateLabel,
    totalForDate: entry.total,
    slots: entry.slots.slice(0, maxChips).map(slotChip),
  }));
  const shown = groups.reduce((sum, group) => sum + group.slots.length, 0);
  const found = inRange.reduce((sum, entry) => sum + entry.slots.length, 0);

  const text =
    inRange.length === 1
      ? `${inRange[0].professional.displayName} tiene ${plural(inRange[0].slots.length, "hora", "horas")} para ${service.name} el ${dateLabel}${describeWindow(window)}.`
      : `Para ${service.name} el ${dateLabel}${describeWindow(window)} hay horas con ${joinNames(inRange.map((entry) => `${entry.professional.displayName} (${entry.slots.length})`))}.`;

  return finish(
    200,
    {
      kind: "availability",
      text,
      note:
        notEligibleNote ??
        (shown < found
          ? `Muestro las primeras ${shown} de ${found}. En la agenda están todas.`
          : "Horas calculadas por la agenda en este momento; se vuelven a comprobar al elegir y al confirmar."),
      slotGroups: groups,
    },
    "structured",
  );
}

// ── Documents route ─────────────────────────────────────────────────────────

type Finish = (
  status: number,
  partial: Omit<BookingAssistantResponse, "memory" | "trace">,
  route: BookingAssistantTrace["route"],
  documents?: BookingAssistantTrace["documents"],
) => BookingAssistantOutcome;

/**
 * The offline retrieval service answers with a literal extract:
 *   "Extracto del corpus ficticio: # <title> <body> [1].\nFuentes citadas: [1] <file>"
 * Only the layout is separated here (title, body). The body is shown verbatim.
 */
const splitExtract = (text: string): { title: string | null; body: string } => {
  const match = text.match(
    /^Extracto del corpus ficticio:\s*#\s*(.+?)\s+(EJEMPLO FICTICIO\.\s[\s\S]*?)\s*(?:\[\d+(?:\s*,\s*\d+)*\]\.?)?\s*(?:\n+Fuentes citadas:[\s\S]*)?$/,
  );

  if (!match) {
    return { title: null, body: text.replace(/\n+Fuentes citadas:[\s\S]*$/, "").trim() };
  }

  return { title: match[1].trim(), body: match[2].trim() };
};

const describeMode = (answer: Extract<DocumentsAnswer, { outcome: "answered" }>): string => {
  if (answer.mode === "offline") {
    return "Modo offline: extracto textual del documento citado, sin modelo generativo.";
  }

  if (answer.mode === "respaldo") {
    return "Respuesta de la cadena de respaldo, a partir del documento citado.";
  }

  return "Respuesta generada a partir del documento citado.";
};

async function answerFromDocuments(question: string, finish: Finish): Promise<BookingAssistantOutcome> {
  const answer = await askDocumentsService(question);

  if (answer.outcome === "invalid") {
    return finish(
      422,
      {
        kind: "invalid_input",
        text: "No pude leer esa pregunta. Escríbela de nuevo con palabras, en un máximo de 2000 caracteres.",
      },
      "documents",
      { status: answer.status, traceId: null, state: answer.code, mode: null, text: null, elapsedMs: answer.elapsedMs },
    );
  }

  if (answer.outcome === "unavailable") {
    return finish(
      503,
      {
        kind: "unavailable",
        text:
          "El servicio de documentos no está disponible ahora, así que no puedo responder sobre políticas ni condiciones. La agenda sigue funcionando, y puedo ayudarte con servicios, profesionales y horas.",
      },
      "documents",
      { status: answer.status, traceId: null, state: answer.reason, mode: null, text: null, elapsedMs: answer.elapsedMs },
    );
  }

  const documents: BookingAssistantTrace["documents"] = {
    status: answer.status,
    traceId: answer.traceId,
    state: answer.state,
    mode: answer.mode,
    text: answer.text,
    elapsedMs: answer.elapsedMs,
  };

  if (answer.state === "RESPONDIDA" && answer.sources.length > 0) {
    const extract = splitExtract(answer.text);

    return finish(
      200,
      {
        kind: "document",
        text: extract.body,
        note: describeMode(answer),
        sources: answer.sources,
        documentTitle: extract.title ?? undefined,
      },
      "documents",
      documents,
    );
  }

  if (answer.state === "REQUIERE_REVISION" || answer.state === "REVISAR_CITAS" || answer.state === "CONTEXTO_LISTO") {
    return finish(
      200,
      {
        kind: "review_required",
        text: "No puedo atender esa solicitud. Quedó retenida y requiere revisión manual.",
        note: "El filtro del servicio documental la retuvo antes de buscar en los documentos.",
      },
      "documents",
      documents,
    );
  }

  // SIN_EVIDENCIA, an answer without sources, or the academic fixture agenda:
  // nothing here is backed by a document of this business.
  return finish(
    200,
    {
      kind: "abstention",
      text:
        "No encontré un documento que respalde una respuesta a esa pregunta, así que prefiero no responder. Puedes consultarlo directamente con el comercio.",
      note: "Sí puedo ayudarte con servicios, precios, duración, profesionales y horas: eso lo leo de la agenda.",
    },
    "documents",
    documents,
  );
}

export type { Interpretation };
