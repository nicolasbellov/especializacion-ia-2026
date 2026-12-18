"use client";

import { useActionState, useState, type FormEvent } from "react";

import { confirmPublicBookingAction } from "./confirm-action";
import { initialConfirmPublicBookingActionState } from "./confirm-state";
import { fillFollowUpMessage, getPublicRequestReference } from "./copy";
import type { PublicBookingFormCopy } from "./copy";
import { buildWhatsappHref } from "../tenant-sites/whatsapp";
import type { PublicBookingDraftField } from "./drafts";

type PublicBookingCustomerFormProps = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  date: string;
  slotStart: string;
  slotEnd: string;
  durationMinutes: number;
  serviceName: string;
  professionalName: string;
  resourceName: string | null;
  formattedDate: string;
  formattedPrice: string;
  /** Optional wording override (H148). Without it the form uses its original texts. */
  copy?: PublicBookingFormCopy | null;
  /** Used only with a wording override: price as text, e.g. "desde $30.000". */
  priceText?: string;
  /** Used only with a wording override: the date written out, in the tenant's calendar. */
  longDate?: string;
  /** Business name and phone for the optional post-request contact (tenant data). */
  businessName?: string;
  followUpPhone?: string | null;
};

// Original wording of the form. Used whenever no override is passed, so the
// default public booking flow does not depend on any site configuration.
const DEFAULT_FORM_COPY: PublicBookingFormCopy = {
  submitIdle: "Confirmar reserva",
  submitPending: "Confirmando reserva...",
  submitDone: "Reserva recibida",
  successTitle: null,
  successBody:
    "Tu reserva fue recibida y quedo registrada con estado pendiente de confirmacion por parte del negocio.",
  summaryHeading: "Resumen de la reserva",
  priceLabel: "Precio",
  statusLabel: null,
  noResubmitTitle: "No es necesario volver a enviar este formulario.",
  noResubmitBody:
    "Tu reserva ya fue registrada con estado pendiente. El negocio la revisara y podra confirmarla. Si necesitas hacer cambios, contacta directamente al negocio.",
};

// H146: the confirmation summary may only echo what this visitor typed into the
// form. It is captured here, client-side, from the form's onSubmit (React
// resets uncontrolled fields once the action settles) and is never read back from the
// persisted Customer, so it is identical for new and returning customers.
type SubmittedContact = {
  firstName: string;
  lastName: string;
  phone: string;
  email: string;
  notes: string;
};

const readSubmittedText = (formData: FormData, key: string): string => {
  const value = formData.get(key);
  return typeof value === "string" ? value.trim() : "";
};

const inputClassName =
  "mt-2 w-full rounded-2xl border border-slate-600 bg-slate-950 px-4 py-3 text-sm text-white placeholder:text-slate-500 outline-none transition focus:border-cyan-300 focus:ring-2 focus:ring-cyan-300/20";

const disabledInputClassName =
  "mt-2 w-full rounded-2xl border border-slate-700 bg-slate-900/60 px-4 py-3 text-sm text-slate-500 outline-none cursor-not-allowed";

const textareaClassName =
  "mt-2 w-full resize-none rounded-2xl border border-slate-600 bg-slate-950 px-4 py-3 text-sm text-white placeholder:text-slate-500 outline-none transition focus:border-cyan-300 focus:ring-2 focus:ring-cyan-300/20";

const disabledTextareaClassName =
  "mt-2 w-full resize-none rounded-2xl border border-slate-700 bg-slate-900/60 px-4 py-3 text-sm text-slate-500 outline-none cursor-not-allowed";

const getFieldMessages = (
  issues: Array<{ field: PublicBookingDraftField; message: string }>,
  field: PublicBookingDraftField,
) => {
  return issues.filter((issue) => issue.field === field).map((issue) => issue.message);
};

export function PublicBookingCustomerForm({
  tenantId,
  serviceId,
  professionalId,
  resourceId,
  date,
  slotStart,
  slotEnd,
  durationMinutes,
  serviceName,
  professionalName,
  resourceName,
  formattedDate,
  formattedPrice,
  copy,
  priceText,
  longDate,
  businessName,
  followUpPhone,
}: PublicBookingCustomerFormProps) {
  const formCopy = copy ?? DEFAULT_FORM_COPY;

  const [submittedContact, setSubmittedContact] =
    useState<SubmittedContact | null>(null);

  // The Server Action is passed to useActionState directly (no client wrapper)
  // so the form keeps its progressive-enhancement binding before hydration.
  const [state, formAction, isPending] = useActionState(
    confirmPublicBookingAction,
    initialConfirmPublicBookingActionState,
  );

  // No preventDefault: the submit continues to the Server Action untouched.
  const captureSubmittedContact = (event: FormEvent<HTMLFormElement>) => {
    const formData = new FormData(event.currentTarget);

    setSubmittedContact({
      firstName: readSubmittedText(formData, "firstName"),
      lastName: readSubmittedText(formData, "lastName"),
      phone: readSubmittedText(formData, "phone"),
      email: readSubmittedText(formData, "email"),
      notes: readSubmittedText(formData, "notes"),
    });
  };

  const isConfirmed = state.success && state.appointment !== null;

  // Post-request contact (H148). It exists only when the server confirmed the
  // request was stored: every value below comes from that result or from what
  // this visitor typed. Opening the link sends nothing and changes no state.
  const submittedName = submittedContact
    ? `${submittedContact.firstName}${submittedContact.lastName ? ` ${submittedContact.lastName}` : ""}`
    : "";
  const requestReference = state.appointment ? getPublicRequestReference(state.appointment.id) : "";
  const followUpHref =
    isConfirmed && state.appointment && formCopy.followUp
      ? buildWhatsappHref(
          followUpPhone,
          fillFollowUpMessage(formCopy.followUp.messageTemplate, {
            reference: requestReference,
            business: businessName ?? "",
            customer: submittedName,
            service: serviceName,
            date: longDate ?? formattedDate,
            time: state.validatedSlot?.startTime ?? slotStart,
            price: priceText ?? formattedPrice,
          }),
        )
      : null;

  const firstNameMessages = getFieldMessages(state.errors, "customerFirstName");
  const phoneMessages = getFieldMessages(state.errors, "customerPhone");
  const emailMessages = getFieldMessages(state.errors, "customerEmail");
  const slotMessages = getFieldMessages(state.errors, "slotStart");

  return (
    <form
      action={formAction}
      onSubmit={captureSubmittedContact}
      className="mt-6 grid gap-4 sm:grid-cols-2"
    >
      <input type="hidden" name="tenantId" value={tenantId} />
      <input type="hidden" name="serviceId" value={serviceId} />
      <input type="hidden" name="professionalId" value={professionalId} />
      <input type="hidden" name="resourceId" value={resourceId ?? ""} />
      <input type="hidden" name="date" value={date} />
      <input type="hidden" name="slotStart" value={slotStart} />
      <input type="hidden" name="slotEnd" value={slotEnd} />
      <input type="hidden" name="durationMinutes" value={durationMinutes} />

      <div>
        <label
          htmlFor="firstName"
          className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400"
        >
          Nombre
        </label>
        <input
          id="firstName"
          name="firstName"
          type="text"
          placeholder="Ej: Nicolas"
          autoComplete="given-name"
          disabled={isPending || isConfirmed}
          className={isConfirmed ? disabledInputClassName : inputClassName}
        />
        {firstNameMessages.length > 0 ? (
          <p className="mt-2 text-xs leading-5 text-rose-300">
            {firstNameMessages[0]}
          </p>
        ) : null}
      </div>

      <div>
        <label
          htmlFor="lastName"
          className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400"
        >
          Apellido
        </label>
        <input
          id="lastName"
          name="lastName"
          type="text"
          placeholder="Ej: Bello"
          autoComplete="family-name"
          disabled={isPending || isConfirmed}
          className={isConfirmed ? disabledInputClassName : inputClassName}
        />
      </div>

      <div>
        <label
          htmlFor="phone"
          className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400"
        >
          Telefono
        </label>
        <input
          id="phone"
          name="phone"
          type="tel"
          placeholder="Ej: +56912345678"
          autoComplete="tel"
          disabled={isPending || isConfirmed}
          className={isConfirmed ? disabledInputClassName : inputClassName}
        />
        {phoneMessages.length > 0 ? (
          <p className="mt-2 text-xs leading-5 text-rose-300">
            {phoneMessages[0]}
          </p>
        ) : null}
      </div>

      <div>
        <label
          htmlFor="email"
          className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400"
        >
          Email opcional
        </label>
        <input
          id="email"
          name="email"
          type="email"
          placeholder="Ej: cliente@correo.cl"
          autoComplete="email"
          disabled={isPending || isConfirmed}
          className={isConfirmed ? disabledInputClassName : inputClassName}
        />
        {emailMessages.length > 0 ? (
          <p className="mt-2 text-xs leading-5 text-rose-300">
            {emailMessages[0]}
          </p>
        ) : null}
      </div>

      <div className="sm:col-span-2">
        <label
          htmlFor="notes"
          className="text-xs font-semibold uppercase tracking-[0.16em] text-slate-400"
        >
          Nota opcional
        </label>
        <textarea
          id="notes"
          name="notes"
          placeholder="Ej: comentario o preferencia para la atencion"
          rows={4}
          disabled={isPending || isConfirmed}
          className={isConfirmed ? disabledTextareaClassName : textareaClassName}
        />
      </div>

      {/* -- Error state -- */}
      {!state.success && state.errors.length > 0 ? (
        <div className="sm:col-span-2 rounded-2xl border border-rose-400/40 bg-rose-950/30 px-4 py-3 text-sm leading-6 text-rose-100">
          <p className="font-semibold">{formCopy.errorMessages?.[state.message] ?? state.message}</p>

          <div className="mt-3 space-y-2 text-xs">
            {slotMessages.length > 0 ? <p>{slotMessages[0]}</p> : null}

            {state.errors.length > 0 ? (
              <ul className="list-disc space-y-1 pl-5">
                {state.errors.map((error) => (
                  <li key={`${error.field}-${error.code}-${error.message}`}>
                    {error.message}
                  </li>
                ))}
              </ul>
            ) : null}
          </div>
        </div>
      ) : null}

      {/* -- Success state: post-confirmation summary -- */}
      {isConfirmed && state.appointment ? (
        <div className="sm:col-span-2 space-y-5 rounded-2xl border border-emerald-400/40 bg-emerald-950/30 px-5 py-5 text-sm leading-6 text-emerald-100">
          {/* Header */}
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-emerald-400/20 text-emerald-300">
                &#10003;
              </span>
              <p className="text-base font-semibold text-emerald-50">
                {formCopy.successTitle ?? state.message}
              </p>
            </div>
            <p className="mt-2 text-sm text-emerald-200/80">
              {formCopy.successBody}
            </p>
          </div>

          {/* Booking summary */}
          <div className="rounded-2xl border border-emerald-300/20 bg-slate-950/30 p-4">
            <p className="text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-emerald-300/70">
              {formCopy.summaryHeading}
            </p>

            <dl className="mt-3 grid gap-x-6 gap-y-2 text-xs sm:grid-cols-2">
              {formCopy.referenceLabel ? (
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">{formCopy.referenceLabel}</dt>
                  <dd className="font-mono font-semibold tracking-wider text-emerald-50">
                    {requestReference}
                  </dd>
                </div>
              ) : null}
              {formCopy.customerLabel && submittedName ? (
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">{formCopy.customerLabel}</dt>
                  <dd className="font-medium text-emerald-50">{submittedName}</dd>
                </div>
              ) : null}
              <div className="flex justify-between sm:block">
                <dt className="text-emerald-300/60">Servicio</dt>
                <dd className="font-medium text-emerald-50">{serviceName}</dd>
              </div>
              <div className="flex justify-between sm:block">
                <dt className="text-emerald-300/60">Profesional</dt>
                <dd className="font-medium text-emerald-50">{professionalName}</dd>
              </div>
              {resourceName ? (
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">Recurso</dt>
                  <dd className="font-medium text-emerald-50">{resourceName}</dd>
                </div>
              ) : null}
              <div className="flex justify-between sm:block">
                <dt className="text-emerald-300/60">Fecha</dt>
                <dd className="font-medium text-emerald-50">
                  {copy && longDate ? longDate : formattedDate}
                </dd>
              </div>
              {state.validatedSlot ? (
                <>
                  <div className="flex justify-between sm:block">
                    <dt className="text-emerald-300/60">Hora</dt>
                    <dd className="font-medium text-emerald-50">
                      {state.validatedSlot.startTime} - {state.validatedSlot.endTime}
                    </dd>
                  </div>
                  <div className="flex justify-between sm:block">
                    <dt className="text-emerald-300/60">Duracion</dt>
                    <dd className="font-medium text-emerald-50">
                      {state.validatedSlot.durationMinutes} minutos
                    </dd>
                  </div>
                </>
              ) : null}
              <div className="flex justify-between sm:block">
                <dt className="text-emerald-300/60">{formCopy.priceLabel}</dt>
                <dd className="font-medium text-emerald-50">
                  {copy && priceText
                    ? priceText
                    : state.appointment.priceAmount
                      ? `${state.appointment.priceAmount} ${state.appointment.currency ?? ""}`.trim()
                      : formattedPrice}
                </dd>
              </div>
              <div className="flex justify-between sm:block">
                <dt className="text-emerald-300/60">Estado</dt>
                <dd className="inline-flex items-center gap-1.5 font-medium text-amber-200">
                  <span className="inline-block h-1.5 w-1.5 rounded-full bg-amber-400" />
                  {formCopy.statusLabel ?? state.appointment.status}
                </dd>
              </div>
            </dl>

            {formCopy.referenceLabel ? null : (
              <p className="mt-3 font-mono text-[0.65rem] text-emerald-200/40">
                Codigo: {state.appointment.id}
              </p>
            )}
          </div>

          {/* Submitted contact data (echo of this visitor's own input) */}
          {submittedContact ? (
            <div className="rounded-2xl border border-emerald-300/20 bg-slate-950/30 p-4">
              <p className="text-[0.65rem] font-semibold uppercase tracking-[0.16em] text-emerald-300/70">
                Datos ingresados
              </p>

              <dl className="mt-3 grid gap-x-6 gap-y-2 text-xs sm:grid-cols-2">
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">Nombre</dt>
                  <dd className="font-medium text-emerald-50">
                    {submittedContact.firstName}
                    {submittedContact.lastName
                      ? ` ${submittedContact.lastName}`
                      : ""}
                  </dd>
                </div>
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">Telefono</dt>
                  <dd className="font-medium text-emerald-50">
                    {submittedContact.phone || "No informado"}
                  </dd>
                </div>
                <div className="flex justify-between sm:block">
                  <dt className="text-emerald-300/60">Email</dt>
                  <dd className="font-medium text-emerald-50">
                    {submittedContact.email || "No informado"}
                  </dd>
                </div>
                {submittedContact.notes ? (
                  <div className="flex justify-between sm:block">
                    <dt className="text-emerald-300/60">Notas</dt>
                    <dd className="font-medium text-emerald-50">
                      {submittedContact.notes}
                    </dd>
                  </div>
                ) : null}
              </dl>
            </div>
          ) : null}

          {/* No-resubmit notice */}
          <div className="rounded-xl border border-emerald-300/30 bg-emerald-400/10 px-4 py-3 text-xs leading-5 text-emerald-100">
            <p className="font-semibold">
              {formCopy.noResubmitTitle}
            </p>
            <p className="mt-1 text-emerald-200/70">
              {formCopy.noResubmitBody}
            </p>
          </div>

          {/* Optional contact, offered only now that the request is stored */}
          {formCopy.followUp && followUpHref ? (
            <div className="rounded-xl border border-emerald-300/30 bg-slate-950/30 px-4 py-4">
              <p className="text-sm leading-6 text-emerald-100">{formCopy.followUp.body}</p>
              <a
                href={followUpHref}
                target="_blank"
                rel="noopener noreferrer"
                className="mt-3 inline-flex w-full justify-center rounded-2xl border border-emerald-300/40 bg-emerald-400/10 px-5 py-3 text-center text-sm font-semibold text-emerald-50 transition hover:bg-emerald-400/20"
              >
                {formCopy.followUp.buttonLabel}
              </a>
            </div>
          ) : null}
        </div>
      ) : null}

      {formCopy.beforeSubmitNote && !isConfirmed ? (
        <p className="sm:col-span-2 text-sm leading-6 text-slate-300">{formCopy.beforeSubmitNote}</p>
      ) : null}

      {/* -- Submit button -- */}
      <div className="sm:col-span-2">
        <button
          type="submit"
          disabled={isPending || isConfirmed}
          className="w-full rounded-2xl border border-cyan-400/40 bg-cyan-400/10 px-5 py-3 text-sm font-semibold text-cyan-100 transition hover:border-cyan-300 hover:bg-cyan-400/20 disabled:cursor-not-allowed disabled:border-slate-700 disabled:bg-slate-800/80 disabled:text-slate-400"
        >
          {isConfirmed
            ? formCopy.submitDone
            : isPending
              ? formCopy.submitPending
              : formCopy.submitIdle}
        </button>
      </div>
    </form>
  );
}
