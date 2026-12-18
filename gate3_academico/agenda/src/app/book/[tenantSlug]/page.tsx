import Image from "next/image";
import Link from "next/link";
import { notFound } from "next/navigation";

import { getTenantSiteBySlug } from "@/config/tenant-sites";
import { getPublicBookingCopy } from "@/modules/public-booking/copy";
import { getSiteThemeFontClassName } from "@/modules/tenant-sites/theme";

import { getTenantBookingPolicy } from "@/modules/booking-policy/queries";
import {
  getPublicBookingSlotsForDate,
  getPublicBookingSlotsForDateRange,
  type PublicBookingSlot,
} from "@/modules/public-booking/availability";
import { PublicBookingCustomerForm } from "@/modules/public-booking/customer-form";
import { isValidUuid } from "@/lib/ids";
import { listActiveProfessionalsByTenant } from "@/modules/professionals/queries";
import { listActiveServicesByTenant } from "@/modules/services/queries";
import { getTenantBySlug } from "@/modules/tenants/queries";
import { BookingStepAutoScroll } from "./BookingStepAutoScroll";
import { BookingPendingFeedback } from "./BookingPendingFeedback";

export const dynamic = "force-dynamic";

type PublicBookingPageProps = {
  params: Promise<{
    tenantSlug: string;
  }>;
  searchParams?: Promise<{
    serviceId?: string | string[];
    professionalId?: string | string[];
    date?: string | string[];
    slotStart?: string | string[];
  }>;
};

// How far ahead this screen looks for dates with hours. It is the reach of the
// selector, not a booking rule: the tenant policy decides what can be booked,
// and a date asked for explicitly beyond this reach is still honoured.
const PUBLIC_DATE_HORIZON_DAYS = 28;
// Dates shown before the rest is folded under "Ver más fechas".
const VISIBLE_DATE_OPTIONS = 12;

const getSearchParamValue = (value: string | string[] | undefined) => {
  return Array.isArray(value) ? value[0] : value;
};

const formatPrice = (
  priceAmount: { toString: () => string } | string | number | null,
  currency: string | null,
  isStartingFrom = false,
) => {
  if (priceAmount === null || priceAmount === undefined) {
    return "Precio por confirmar";
  }

  const numericPrice = Number(priceAmount.toString());

  if (Number.isNaN(numericPrice)) {
    return `${priceAmount.toString()} ${currency ?? ""}`.trim();
  }

  const formattedPrice = new Intl.NumberFormat("es-CL", {
    style: "currency",
    currency: currency ?? "CLP",
    maximumFractionDigits: 0,
  }).format(numericPrice);

  // H148: a starting ("desde") reference price is never shown as a fixed price.
  return isStartingFrom ? `Desde ${formattedPrice}` : formattedPrice;
};

const isValidDateKey = (dateKey: string) => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) {
    return false;
  }

  const [year, month, day] = dateKey.split("-").map(Number);

  if (
    !Number.isInteger(year) ||
    !Number.isInteger(month) ||
    !Number.isInteger(day)
  ) {
    return false;
  }

  const date = new Date(Date.UTC(year, month - 1, day));

  return (
    date.getUTCFullYear() === year &&
    date.getUTCMonth() + 1 === month &&
    date.getUTCDate() === day
  );
};

const getDatePartsInTimezone = (date: Date, timezone: string) => {
  const formatter = new Intl.DateTimeFormat("en-CA", {
    timeZone: timezone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  });

  const parts = formatter.formatToParts(date);

  const getPart = (type: Intl.DateTimeFormatPartTypes) => {
    const value = parts.find((part) => part.type === type)?.value;

    if (!value) {
      throw new Error(`Could not read ${type} from date formatter.`);
    }

    return value;
  };

  return {
    year: getPart("year"),
    month: getPart("month"),
    day: getPart("day"),
  };
};

const getDateKeyInTimezone = (timezone: string, now: Date) => {
  const parts = getDatePartsInTimezone(now, timezone);

  return `${parts.year}-${parts.month}-${parts.day}`;
};

const addDaysToDateKey = (dateKey: string, daysToAdd: number) => {
  const [year, month, day] = dateKey.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day + daysToAdd));

  return [
    date.getUTCFullYear(),
    String(date.getUTCMonth() + 1).padStart(2, "0"),
    String(date.getUTCDate()).padStart(2, "0"),
  ].join("-");
};

const formatPublicDate = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day, 12, 0, 0));

  return new Intl.DateTimeFormat("es-CL", {
    weekday: "short",
    day: "2-digit",
    month: "short",
    timeZone: "UTC",
  }).format(date);
};

// Parts of a date card: "miércoles" and "25 nov".
const formatDateCardParts = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day, 12, 0, 0));

  return {
    weekday: new Intl.DateTimeFormat("es-CL", { weekday: "long", timeZone: "UTC" }).format(date),
    dayAndMonth: new Intl.DateTimeFormat("es-CL", { day: "numeric", month: "short", timeZone: "UTC" }).format(date),
  };
};

// Date written out in full (e.g. "jueves, 26 de noviembre de 2026"). The key is
// already a calendar date in the tenant's timezone, so it is formatted as such.
const formatLongPublicDate = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);

  return new Intl.DateTimeFormat("es-CL", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(Date.UTC(year, month - 1, day, 12, 0, 0)));
};

export default async function PublicBookingPage({
  params,
  searchParams,
}: PublicBookingPageProps) {
  const { tenantSlug } = await params;
  const resolvedSearchParams = searchParams ? await searchParams : {};
  const normalizedTenantSlug = tenantSlug.trim().toLowerCase();

  const selectedServiceId =
    getSearchParamValue(resolvedSearchParams.serviceId)?.trim() ?? "";
  const selectedProfessionalId =
    getSearchParamValue(resolvedSearchParams.professionalId)?.trim() ?? "";
  // The date asked for in the URL. The date actually shown (`selectedDate`,
  // below) is this one only while it still has hours.
  const requestedDate =
    getSearchParamValue(resolvedSearchParams.date)?.trim() ?? "";
  const selectedSlotStart =
    getSearchParamValue(resolvedSearchParams.slotStart)?.trim() ?? "";

  const tenant = await getTenantBySlug({
    slug: normalizedTenantSlug,
  });

  if (!tenant) {
    notFound();
  }

  // H148: presentation only (theme + wording). Tenants without a site entry
  // render exactly as before. Data access below stays scoped by tenant.id.
  const site = getTenantSiteBySlug(tenant.slug);
  const copy = getPublicBookingCopy(site?.bookingCopy, {
    reviewerName: site?.requestFlow?.reviewerName,
    followUp: site?.requestFlow?.followUp,
  });
  const usesRequestCopy = site?.bookingCopy === "request";

  const [activeServices, professionals] = await Promise.all([
    listActiveServicesByTenant({
      tenantId: tenant.id,
    }),
    listActiveProfessionalsByTenant({
      tenantId: tenant.id,
      serviceId: selectedServiceId && isValidUuid(selectedServiceId) ? selectedServiceId : undefined,
    }),
  ]);

  // H148: a service without a defined duration cannot be scheduled (the
  // availability engine returns no slots for it), so it is not offered here.
  const services = activeServices.filter((service) => service.durationMinutes > 0);

  const selectedService =
    selectedServiceId && isValidUuid(selectedServiceId)
      ? services.find((service) => service.id === selectedServiceId) ?? null
      : null;

  const selectedProfessional =
    selectedService && selectedProfessionalId && isValidUuid(selectedProfessionalId)
      ? professionals.find(
          (professional) => professional.id === selectedProfessionalId,
        ) ?? null
      : null;

  const hasInvalidServiceSelection = Boolean(
    selectedServiceId && !selectedService,
  );

  const hasInvalidProfessionalSelection = Boolean(
    selectedService && selectedProfessionalId && !selectedProfessional,
  );

  const hasInvalidDateSelection = Boolean(
    requestedDate && !isValidDateKey(requestedDate),
  );

  const canSelectDate = Boolean(
    selectedService && selectedProfessional,
  );

  const dateSelectionHrefBase =
    selectedService && selectedProfessional && canSelectDate
      ? `/book/${tenant.slug}?serviceId=${selectedService.id}&professionalId=${selectedProfessional.id}`
      : null;

  // One instant for "today" and for the booking time policy of this render.
  const now = new Date();
  const tenantTodayDateKey = getDateKeyInTimezone(tenant.timezone, now);

  // Dates with at least one real hour for this service and professional, as
  // answered by the availability engine (duration, working hours, schedule
  // blocks, minimum notice, buffer, appointments and resources). Days without
  // hours are not listed at all.
  let availableDates: Array<{ dateKey: string; slots: PublicBookingSlot[] }> = [];
  let horizonEndDateKey = tenantTodayDateKey;
  let selectedDate = "";
  // Set when the date asked for in the URL has no hours: the date offered instead.
  let nextAvailableDateKey: string | null = null;
  // A failed query is reported as such; it is never shown as "no hours".
  let hasAvailabilityError = false;

  if (selectedService && selectedProfessional && dateSelectionHrefBase) {
    try {
      const policy = await getTenantBookingPolicy({ tenantId: tenant.id });
      const horizonDays = Math.max(
        1,
        Math.min(PUBLIC_DATE_HORIZON_DAYS, policy.maxBookingAdvanceDays + 1),
      );
      horizonEndDateKey = addDaysToDateKey(tenantTodayDateKey, horizonDays - 1);

      const slotQuery = {
        tenantId: tenant.id,
        serviceId: selectedService.id,
        professionalId: selectedProfessional.id,
        now,
      };
      const daysInHorizon = await getPublicBookingSlotsForDateRange({
        ...slotQuery,
        startDate: tenantTodayDateKey,
        days: horizonDays,
      });

      availableDates = daysInHorizon
        .filter((day) => day.slots.length > 0)
        .map((day) => ({ dateKey: day.date, slots: day.slots }));

      const hasValidRequestedDate = Boolean(requestedDate) && !hasInvalidDateSelection;

      // A valid date beyond the reach of this screen is still shown when it has hours.
      if (hasValidRequestedDate && requestedDate > horizonEndDateKey) {
        const slots = await getPublicBookingSlotsForDate({ ...slotQuery, date: requestedDate });

        if (slots.length > 0) {
          availableDates.push({ dateKey: requestedDate, slots });
        }
      }

      if (hasValidRequestedDate) {
        if (availableDates.some((option) => option.dateKey === requestedDate)) {
          selectedDate = requestedDate;
        } else {
          // The requested date has no hours (full, blocked, too soon or not a
          // working day). Nothing is selected in its place: the page says so
          // and offers the next date that has hours, so the address, the
          // highlighted date and the hours never disagree.
          nextAvailableDateKey =
            (availableDates.find((option) => option.dateKey > requestedDate) ?? availableDates[0])
              ?.dateKey ?? null;
        }
      } else if (!requestedDate) {
        // No explicit choice: show the first date that has hours.
        selectedDate = availableDates[0]?.dateKey ?? "";
      }
    } catch (error) {
      console.error("[public-booking] availability query failed", error);
      hasAvailabilityError = true;
      availableDates = [];
      selectedDate = "";
    }
  }

  const dateOptions = availableDates.map((option) => ({
    dateKey: option.dateKey,
    ...formatDateCardParts(option.dateKey),
    slotsCount: option.slots.length,
    isSelected: option.dateKey === selectedDate,
  }));
  const visibleDateOptions = dateOptions.slice(0, VISIBLE_DATE_OPTIONS);
  const foldedDateOptions = dateOptions.slice(VISIBLE_DATE_OPTIONS);

  const availableSlots =
    availableDates.find((option) => option.dateKey === selectedDate)?.slots ?? [];

  const selectedSlot =
    selectedSlotStart && availableSlots.length > 0
      ? availableSlots.find((slot) => slot.startTime === selectedSlotStart) ?? null
      : null;

  const hasInvalidSlotSelection = Boolean(
    selectedSlotStart && !hasAvailabilityError && (!selectedDate || hasInvalidDateSelection || !selectedSlot),
  );

  // Derive resourceId from the slot resolved by getPublicBookingSlotsForDate.
  // The client never selects this — it comes from internal resource resolution.
  const resolvedResourceId = selectedSlot?.resourceId ?? null;

  return (
    <main
      data-booking-theme={site?.theme}
      className={`min-h-screen bg-slate-950 text-slate-100 ${getSiteThemeFontClassName(site?.theme)}`.trim()}
    >
      <BookingPendingFeedback />
      <BookingStepAutoScroll
        hasSelectedService={Boolean(selectedServiceId)}
        hasSelectedProfessional={Boolean(selectedProfessionalId)}
        hasSelectedDate={Boolean(requestedDate)}
        hasSelectedSlot={Boolean(selectedSlotStart)}
        autoScrollKey={[
          selectedServiceId ?? "",
          selectedProfessionalId ?? "",
          requestedDate ?? "",
          selectedSlotStart ?? "",
        ].join(":")}
      />
      <section className="mx-auto flex w-full max-w-6xl flex-col gap-10 px-6 py-10 sm:py-14">
        <header className="rounded-3xl border border-slate-800 bg-slate-900/80 p-6 shadow-2xl shadow-slate-950/30 sm:p-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.24em] text-cyan-300">
                {copy.eyebrow}
              </p>

              <h1 className="mt-4 text-3xl font-semibold tracking-tight text-white sm:text-5xl">
                {copy.pageTitle(tenant.name)}
              </h1>

              <p className="mt-4 max-w-3xl text-sm leading-6 text-slate-300 sm:text-base sm:leading-7">
                {copy.pageIntro}
              </p>
            </div>

            {site?.landing ? (
              <Link
                href={`/site/${tenant.slug}`}
                className="flex w-fit items-center gap-3 rounded-2xl border border-slate-800 bg-slate-950/60 p-4 text-sm font-medium text-slate-300 transition hover:border-cyan-300"
              >
                {site.landing.logo ? (
                  <Image
                    src={site.landing.logo.src}
                    width={site.landing.logo.width}
                    height={site.landing.logo.height}
                    alt=""
                    sizes="56px"
                    className="h-14 w-14"
                  />
                ) : null}
                <span>Volver a {tenant.name}</span>
              </Link>
            ) : (
              <div className="rounded-2xl border border-slate-800 bg-slate-950/60 p-5 text-sm text-slate-300">
                <p className="font-medium text-white">{tenant.name}</p>
                <p className="mt-1 text-slate-400">/{tenant.slug}</p>
                <p className="mt-3 text-xs uppercase tracking-[0.18em] text-slate-500">
                  Zona horaria
                </p>
                <p className="mt-1 text-slate-300">{tenant.timezone}</p>
              </div>
            )}
          </div>
        </header>

        {hasInvalidServiceSelection ||
        hasInvalidProfessionalSelection ||
        hasInvalidDateSelection ? (
          <section className="rounded-3xl border border-amber-400/30 bg-amber-950/20 p-6 text-sm leading-6 text-amber-100">
            {hasInvalidServiceSelection ? (
              <p>El servicio seleccionado no existe o ya no esta activo.</p>
            ) : null}
            {hasInvalidProfessionalSelection ? (
              <p>El profesional seleccionado no existe o ya no esta activo.</p>
            ) : null}
            {hasInvalidDateSelection ? (
              <p>La fecha seleccionada no tiene formato valido YYYY-MM-DD.</p>
            ) : null}
          </section>
        ) : null}

        <section id="services-section" className="space-y-5 scroll-mt-24">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">
                Servicios activos
              </p>
              <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                Elige el servicio
              </h2>
            </div>

            <p className="text-sm text-slate-400">
              Total disponible: {services.length}
            </p>
          </div>

          {services.length === 0 ? (
            <div className="rounded-3xl border border-slate-800 bg-slate-900 p-8 text-sm leading-6 text-slate-300">
              {copy.servicesEmpty}
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {services.map((service) => {
                const isSelected = service.id === selectedService?.id;

                return (
                  <article
                    key={service.id}
                    className={`flex min-h-64 flex-col justify-between rounded-3xl border bg-slate-900 p-6 shadow-xl shadow-slate-950/20 ${
                      isSelected
                        ? "border-cyan-400 ring-2 ring-cyan-400/20"
                        : "border-slate-800"
                    }`}
                  >
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-[0.18em] text-cyan-300">
                        Servicio
                      </p>
                      <h3 className="mt-3 text-xl font-semibold tracking-tight text-white">
                        {service.name}
                      </h3>
                      <p className="mt-4 text-sm leading-6 text-slate-400">
                        {service.description || "Servicio disponible para reserva online."}
                      </p>
                      <div className="mt-5 flex flex-wrap gap-2 text-xs text-slate-300">
                        <span className="rounded-full border border-slate-700 px-3 py-1">
                          {service.durationMinutes} min
                        </span>
                        <span className="rounded-full border border-slate-700 px-3 py-1">
                          {formatPrice(service.priceAmount, service.currency, service.priceIsStartingFrom)}
                        </span>
                      </div>
                    </div>

                    <Link
                      href={`/book/${tenant.slug}?serviceId=${service.id}`}
                      data-booking-pending-trigger="true"
                      data-booking-pending-step="service"
                      data-booking-pending-message="Cargando profesionales disponibles..."
                      className="mt-6 inline-flex w-full justify-center rounded-full border border-cyan-400/40 bg-cyan-400/10 px-4 py-2 text-sm font-medium text-cyan-200 transition hover:border-cyan-300 hover:bg-cyan-400/20 active:scale-[0.99]"
                    >
                      {isSelected ? "Servicio seleccionado" : "Seleccionar servicio"}
                    </Link>
                  </article>
                );
              })}
            </div>
          )}
        </section>

        {selectedService ? (
          <section id="professionals-section" className="space-y-5 scroll-mt-24">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">
                  Profesionales activos
                </p>
                <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                  Elige el profesional
                </h2>
              </div>

              <p className="text-sm text-slate-400">
                Total disponible: {professionals.length}
              </p>
            </div>

            {professionals.length === 0 ? (
              <div className="rounded-3xl border border-slate-800 bg-slate-900 p-8 text-sm leading-6 text-slate-300">
                No hay profesionales disponibles para este servicio.
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {professionals.map((professional) => {
                  const isSelected = professional.id === selectedProfessional?.id;

                  return (
                    <article
                      key={professional.id}
                      className={`flex min-h-56 flex-col justify-between rounded-3xl border bg-slate-900 p-6 shadow-xl shadow-slate-950/20 ${
                        isSelected
                          ? "border-teal-400 ring-2 ring-teal-400/20"
                          : "border-slate-800"
                      }`}
                    >
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-[0.18em] text-teal-300">
                          Profesional
                        </p>
                        <h3 className="mt-3 text-xl font-semibold tracking-tight text-white">
                          {professional.displayName}
                        </h3>
                        {professional.mainSpecialty?.isActive ? (
                          <p className="mt-4 text-sm leading-6 text-slate-400">
                            {professional.mainSpecialty.name}
                          </p>
                        ) : null}
                      </div>

                      <Link
                        href={`/book/${tenant.slug}?serviceId=${selectedService.id}&professionalId=${professional.id}`}
                        data-booking-pending-trigger="true"
                        data-booking-pending-step="professional"
                        data-booking-pending-message="Preparando fechas disponibles..."
                        className="mt-6 inline-flex w-full justify-center rounded-full border border-teal-400/40 bg-teal-400/10 px-4 py-2 text-sm font-medium text-teal-200 transition hover:border-teal-300 hover:bg-teal-400/20 active:scale-[0.99]"
                      >
                        {isSelected
                          ? "Profesional seleccionado"
                          : "Seleccionar profesional"}
                      </Link>
                    </article>
                  );
                })}
              </div>
            )}
          </section>
        ) : null}

        {canSelectDate && dateSelectionHrefBase ? (
          <section id="date-section" className="space-y-5 scroll-mt-24">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">
                  Fechas disponibles
                </p>
                <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                  Elige una fecha para ver horarios
                </h2>
              </div>

              <p className="text-sm text-slate-400">
                Próximas fechas con horas disponibles
              </p>
            </div>

            {hasAvailabilityError ? (
              <div
                role="alert"
                className="rounded-3xl border border-amber-500/30 bg-amber-950/30 p-6 text-sm leading-6 text-amber-100"
              >
                No pudimos consultar la disponibilidad en este momento. No
                significa que no haya horas: vuelve a intentarlo en unos minutos.
              </div>
            ) : null}

            {!hasAvailabilityError && dateOptions.length === 0 ? (
              <div className="rounded-3xl border border-slate-800 bg-slate-900 p-6 text-sm leading-6 text-slate-300">
                No hay horas disponibles entre el {formatLongPublicDate(tenantTodayDateKey)} y
                el {formatLongPublicDate(horizonEndDateKey)} para este servicio y profesional.
              </div>
            ) : null}

            {[visibleDateOptions, foldedDateOptions].map((options, groupIndex) => {
              if (options.length === 0) {
                return null;
              }

              const list = (
                <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
                  {options.map((option) => (
                    <li key={option.dateKey}>
                      <Link
                        href={`${dateSelectionHrefBase}&date=${option.dateKey}`}
                        aria-current={option.isSelected ? "date" : undefined}
                        data-booking-pending-trigger="true"
                        data-booking-pending-step="date"
                        data-booking-pending-message="Buscando horarios disponibles..."
                        className={`block h-full rounded-2xl border px-4 py-3 text-left transition active:scale-[0.98] ${
                          option.isSelected
                            ? "border-cyan-300 bg-cyan-300/15 text-cyan-100 ring-2 ring-cyan-300/20"
                            : "border-slate-800 bg-slate-900 text-slate-300 hover:border-cyan-400/50 hover:bg-cyan-400/10 hover:text-cyan-100"
                        }`}
                      >
                        <span className="block text-xs font-semibold uppercase tracking-[0.16em] text-slate-500">
                          {option.weekday}
                        </span>
                        <span className="mt-1 block text-base font-semibold">
                          {option.dayAndMonth}
                        </span>
                        <span className="mt-1 block text-xs text-slate-400">
                          {copy.dateOptionCount(option.slotsCount)}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              );

              return groupIndex === 0 ? (
                <div key="visible">{list}</div>
              ) : (
                <details
                  key="folded"
                  open={options.some((option) => option.isSelected)}
                  className="space-y-3"
                >
                  <summary className="cursor-pointer text-sm font-medium text-cyan-200">
                    Ver más fechas ({options.length})
                  </summary>
                  <div className="mt-3">{list}</div>
                </details>
              );
            })}
          </section>
        ) : null}

        {canSelectDate && !hasAvailabilityError && dateOptions.length > 0 ? (
          <section id="time-section" className="space-y-5 rounded-3xl border border-slate-800 bg-slate-900/70 p-6 shadow-xl shadow-slate-950/20 sm:p-8 scroll-mt-24">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-300">
                  Horarios disponibles
                </p>
                <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                  {selectedDate
                    ? copy.slotsHeading(usesRequestCopy ? formatPublicDate(selectedDate) : selectedDate)
                    : "Selecciona una fecha"}
                </h2>
              </div>

              <p className="text-sm text-slate-400">
                {selectedDate
                  ? copy.slotsCount(availableSlots.length)
                  : "Sin fecha seleccionada"}
              </p>
            </div>

            {nextAvailableDateKey && dateSelectionHrefBase ? (
              <div
                role="status"
                className="rounded-3xl border border-amber-500/30 bg-amber-950/30 p-6 text-sm leading-6 text-amber-100"
              >
                <p>
                  El {formatLongPublicDate(requestedDate)} no tiene horas disponibles.
                  La siguiente fecha con horas es el {formatLongPublicDate(nextAvailableDateKey)}.
                </p>
                <Link
                  href={`${dateSelectionHrefBase}&date=${nextAvailableDateKey}`}
                  data-booking-pending-trigger="true"
                  data-booking-pending-step="date"
                  data-booking-pending-message="Buscando horarios disponibles..."
                  className="mt-4 inline-flex rounded-full border border-amber-500/50 px-4 py-2 text-sm font-semibold text-amber-100 underline-offset-4 transition hover:underline"
                >
                  Ver horarios del {formatLongPublicDate(nextAvailableDateKey)}
                </Link>
              </div>
            ) : null}

            {!selectedDate && !nextAvailableDateKey ? (
              <div className="rounded-3xl border border-slate-800 bg-slate-950/40 p-6 text-sm leading-6 text-slate-300">
                {copy.slotsEmptyHint}
              </div>
            ) : null}

            {selectedDate && availableSlots.length > 0 ? (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {availableSlots.map((slot) => (
                  <Link
                    key={`${slot.startAt.toISOString()}-${slot.endAt.toISOString()}`}
                    href={`${dateSelectionHrefBase}&date=${selectedDate}&slotStart=${encodeURIComponent(slot.startTime)}`}
                    data-booking-pending-trigger="true"
                    data-booking-pending-step="slot"
                    data-booking-pending-message="Preparando formulario de reserva..."
                    className={`rounded-2xl border p-4 shadow-lg shadow-slate-950/20 transition active:scale-[0.98] ${
                      selectedSlotStart === slot.startTime
                        ? "border-cyan-200 bg-cyan-300/20 text-cyan-50 ring-2 ring-cyan-300/20"
                        : "border-cyan-400/30 bg-cyan-400/10 hover:border-cyan-200 hover:bg-cyan-300/15"
                    }`}
                  >
                    <p className="text-xs font-semibold uppercase tracking-[0.16em] text-cyan-300">
                      {copy.slotLabel}
                    </p>
                    <p className="mt-2 text-xl font-semibold text-white">
                      {slot.startTime} - {slot.endTime}
                    </p>
                    <p className="mt-2 text-xs text-slate-400">
                      Duracion: {slot.durationMinutes} min
                    </p>
                    <p className="mt-4 text-xs font-medium text-cyan-200">
                      Seleccionar horario
                    </p>
                  </Link>
                ))}
              </div>
            ) : null}
            {hasInvalidSlotSelection ? (
              <div className="rounded-3xl border border-amber-500/30 bg-amber-950/30 p-6 text-sm leading-6 text-amber-100">
                El horario seleccionado ya no esta disponible o no corresponde a un
                slot real para esta combinacion. Selecciona otro horario disponible.
              </div>
            ) : null}

            {selectedSlot && selectedDate && selectedService && selectedProfessional ? (
              <div id="customer-section" className="rounded-3xl border border-cyan-300/30 bg-cyan-950/30 p-6 shadow-xl shadow-slate-950/20 sm:p-8 scroll-mt-24">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-300">
                      {copy.summaryEyebrow}
                    </p>
                    <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
                      Resumen final
                    </h2>
                    <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-300">
                      {copy.summaryIntro}
                    </p>
                  </div>

                  <span className="inline-flex w-fit rounded-full border border-cyan-300/30 bg-cyan-300/10 px-4 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-cyan-100">
                    {copy.summaryBadge}
                  </span>
                </div>

                <dl className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      {copy.businessLabel}
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {tenant.name}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Servicio
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedService.name}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Profesional
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedProfessional.displayName}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Fecha
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedDate}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Hora inicio
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedSlot.startTime}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Hora termino
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedSlot.endTime}
                    </dd>
                  </div>

                  <div className="rounded-2xl border border-slate-800 bg-slate-950/40 p-4">
                    <dt className="text-xs uppercase tracking-[0.16em] text-slate-500">
                      Duracion
                    </dt>
                    <dd className="mt-2 text-sm font-medium text-white">
                      {selectedSlot.durationMinutes} min
                    </dd>
                  </div>
                </dl>
                  <div className="mt-6 rounded-3xl border border-slate-700 bg-slate-950/50 p-6">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">
                          Datos del cliente
                        </p>
                        <h3 className="mt-2 text-xl font-semibold tracking-tight text-white">
                          {copy.formHeading}
                        </h3>
                        <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-300">
                          {copy.formIntro}
                        </p>
                      </div>

                      <span className="inline-flex w-fit rounded-full border border-slate-600 bg-slate-800/70 px-4 py-2 text-xs font-semibold uppercase tracking-[0.16em] text-slate-200">
                        {copy.summaryBadge}
                      </span>
                    </div>

                    <PublicBookingCustomerForm
                      tenantId={tenant.id}
                      serviceId={selectedService.id}
                      professionalId={selectedProfessional.id}
                      resourceId={resolvedResourceId}
                      date={selectedDate}
                      slotStart={selectedSlot.startTime}
                      slotEnd={selectedSlot.endTime}
                      durationMinutes={selectedSlot.durationMinutes}
                      serviceName={selectedService.name}
                      professionalName={selectedProfessional.displayName}
                      resourceName={null}
                      formattedDate={`${formatPublicDate(selectedDate)} ${selectedDate}`}
                      formattedPrice={formatPrice(selectedService.priceAmount, selectedService.currency, selectedService.priceIsStartingFrom)}
                      copy={copy.form}
                      priceText={
                        selectedService.priceIsStartingFrom
                          ? `desde ${formatPrice(selectedService.priceAmount, selectedService.currency)}`
                          : formatPrice(selectedService.priceAmount, selectedService.currency)
                      }
                      longDate={formatLongPublicDate(selectedDate)}
                      businessName={tenant.name}
                      followUpPhone={tenant.phone}
                    />
                  </div>
              </div>
            ) : null}
          </section>
        ) : null}

        <footer className="flex flex-col gap-3 border-t border-slate-800 pt-6 text-sm text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <span>{copy.footerLabel}</span>
          <Link href={`/book/${tenant.slug}`} className="text-cyan-300 transition hover:text-cyan-200">
            Volver a servicios
          </Link>
        </footer>
      </section>
    </main>
  );
}
