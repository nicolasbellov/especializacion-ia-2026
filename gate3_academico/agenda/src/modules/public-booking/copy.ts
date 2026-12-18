import type { TenantBookingCopyVariant } from "../../config/tenant-sites";

// ---------------------------------------------------------------------------
// Public booking wording (H148)
// ---------------------------------------------------------------------------
//
// Every public booking is created as `pending` for every tenant; that does not
// change here. What changes is only how the flow talks about it:
//
//   "default"  — the wording that existed before H148, verbatim.
//   "request"  — for tenants that review each booking before accepting it. The
//                flow calls it a request ("solicitud") from the first screen
//                to the last, never promises a confirmed time or a final
//                price, and can offer a follow-up contact, but only after the
//                server has stored the request.
//
// Plain serializable strings only in `form`: it is passed to a client component.
// ---------------------------------------------------------------------------

export type PublicBookingCopy = {
  eyebrow: string;
  pageTitle: (tenantName: string) => string;
  pageIntro: string;
  servicesEmpty: string;
  slotsHeading: (date: string) => string;
  slotsCount: (count: number) => string;
  /** Short count shown on each date of the selector. */
  dateOptionCount: (count: number) => string;
  slotLabel: string;
  slotsEmptyHint: string;
  summaryEyebrow: string;
  summaryIntro: string;
  summaryBadge: string;
  businessLabel: string;
  formHeading: string;
  formIntro: string;
  footerLabel: string;
  /** null = the form renders its own built-in (original) wording. */
  form: PublicBookingFormCopy | null;
};

export type PublicBookingFollowUp = {
  body: string;
  buttonLabel: string;
  /**
   * Prepared message. Placeholders: {reference} {business} {customer}
   * {service} {date} {time} {price}. The visitor decides whether to send it.
   */
  messageTemplate: string;
};

export type PublicBookingFormCopy = {
  submitIdle: string;
  submitPending: string;
  submitDone: string;
  /** Shown right above the submit button, before sending. */
  beforeSubmitNote?: string;
  /**
   * Replacements for messages returned by the server action, keyed by the
   * exact server text. Wording only: validation rules are untouched.
   */
  errorMessages?: Record<string, string>;
  /** When null, the message returned by the server action is shown. */
  successTitle: string | null;
  successBody: string;
  summaryHeading: string;
  priceLabel: string;
  /** When null, the raw appointment status is shown. */
  statusLabel: string | null;
  /** When set, a short public reference is shown under this label instead of the raw code. */
  referenceLabel?: string;
  /** When set, the name the visitor typed is repeated in the summary under this label. */
  customerLabel?: string;
  noResubmitTitle: string;
  noResubmitBody: string;
  /**
   * Optional contact offered ONLY after the server confirmed the request was
   * stored. Texts and template come from the tenant's site configuration.
   */
  followUp?: PublicBookingFollowUp;
};

export type PublicBookingCopyContext = {
  /** Who reviews the request, as the visitor knows them (e.g. a first name). */
  reviewerName?: string;
  followUp?: PublicBookingFollowUp;
};

const DEFAULT_COPY: PublicBookingCopy = {
  eyebrow: "Booking Core / Reserva publica",
  pageTitle: (tenantName) => `Agenda tu hora en ${tenantName}`,
  pageIntro:
    "Selecciona servicio, profesional, fecha y horario disponible para confirmar tu reserva.",
  servicesEmpty:
    "Este negocio aun no tiene servicios activos disponibles para reserva publica.",
  slotsHeading: (date) => `Slots para ${date}`,
  slotsCount: (count) => `${count} slots disponibles`,
  dateOptionCount: (count) => (count === 1 ? "1 slot" : `${count} slots`),
  slotLabel: "Slot disponible",
  slotsEmptyHint:
    "Selecciona una fecha para consultar horarios disponibles. Esta pantalla muestra disponibilidad real y permite confirmar una reserva.",
  summaryEyebrow: "Confirmacion de reserva",
  summaryIntro:
    "Revisa los datos antes de confirmar. Al enviar el formulario se creara la reserva real.",
  summaryBadge: "Confirmacion real",
  businessLabel: "Tenant",
  formHeading: "Completa tus datos para confirmar la reserva",
  formIntro:
    "Al enviar el formulario se creara tu reserva con estado pendiente de confirmacion.",
  footerLabel: "Booking Core public booking MVP.",
  // The default form wording lives in customer-form.tsx, next to the markup
  // it belongs to, exactly as before H148.
  form: null,
};

const buildRequestCopy = ({ reviewerName, followUp }: PublicBookingCopyContext): PublicBookingCopy => {
  const name = reviewerName?.trim();
  const reviewer = name || "El negocio";
  const reviewerInSentence = name || "el negocio";

  return {
    eyebrow: "Solicitud de hora",
    pageTitle: (tenantName) => `Solicita tu hora con ${tenantName}`,
    pageIntro: `Elige el servicio, la fecha y el horario, y envía tu solicitud. Queda registrada como pendiente hasta que ${reviewerInSentence} la confirme.`,
    servicesEmpty:
      "Todavía no hay servicios habilitados para solicitudes en línea. Vuelve a intentarlo más adelante.",
    slotsHeading: (date) => `Horarios para el ${date}`,
    slotsCount: (count) =>
      count === 1 ? "1 horario disponible" : `${count} horarios disponibles`,
    dateOptionCount: (count) => (count === 1 ? "1 horario" : `${count} horarios`),
    slotLabel: "Horario disponible",
    slotsEmptyHint: "Elige una fecha para ver los horarios disponibles.",
    summaryEyebrow: "Tu solicitud",
    summaryIntro:
      "Revisa los datos antes de enviarla. El precio publicado es referencial y está sujeto a cotización previa.",
    summaryBadge: "Requiere confirmación",
    businessLabel: "Negocio",
    formHeading: "Completa tus datos para enviar la solicitud",
    formIntro:
      "Tu solicitud queda registrada apenas la envías. Después podrás coordinar la evaluación de tu cabello.",
    footerLabel: "Agenda en línea con Booking Core.",
    form: {
      submitIdle: "Enviar solicitud",
      submitPending: "Enviando solicitud...",
      submitDone: "Solicitud registrada",
      beforeSubmitNote: `Enviar esta solicitud no confirma tu hora ni el precio final. ${reviewer} revisará los detalles contigo antes de confirmar la atención.`,
      successTitle: "Tu solicitud quedó registrada",
      successBody: `Tu solicitud está pendiente de confirmación. El precio publicado es referencial; ${reviewerInSentence} revisará contigo el valor final antes de la atención.`,
      errorMessages: {
        "Revisa los datos ingresados antes de confirmar.":
          "Revisa los datos ingresados antes de enviar la solicitud.",
        "No se pudo confirmar la reserva por alta demanda. Intenta de nuevo.":
          "No se pudo registrar la solicitud por alta demanda. Intenta de nuevo.",
        "Ocurrio un error inesperado al crear la reserva. Intenta de nuevo.":
          "Ocurrió un error inesperado al registrar la solicitud. Intenta de nuevo.",
      },
      summaryHeading: "Resumen de la solicitud",
      priceLabel: "Precio referencial",
      statusLabel: "Pendiente de confirmación",
      referenceLabel: "Referencia",
      customerLabel: "Nombre",
      noResubmitTitle: "No necesitas enviar la solicitud otra vez.",
      noResubmitBody: "Tu solicitud ya está guardada, aunque cierres esta página.",
      followUp,
    },
  };
};

export const getPublicBookingCopy = (
  variant: TenantBookingCopyVariant | undefined,
  context: PublicBookingCopyContext = {},
): PublicBookingCopy => (variant === "request" ? buildRequestCopy(context) : DEFAULT_COPY);

/**
 * Short, human-friendly reference of a stored request, derived from the id the
 * server returned. Not a credential: it grants no access to anything.
 */
export const getPublicRequestReference = (appointmentId: string): string =>
  appointmentId.replace(/-/g, "").slice(0, 8).toUpperCase();

export type FollowUpMessageValues = {
  reference: string;
  business: string;
  customer: string;
  service: string;
  date: string;
  time: string;
  price: string;
};

const FOLLOW_UP_PLACEHOLDER = /\{(reference|business|customer|service|date|time|price)\}/g;

export const fillFollowUpMessage = (template: string, values: FollowUpMessageValues): string =>
  template.replace(FOLLOW_UP_PLACEHOLDER, (_, key: keyof FollowUpMessageValues) => values[key]);
