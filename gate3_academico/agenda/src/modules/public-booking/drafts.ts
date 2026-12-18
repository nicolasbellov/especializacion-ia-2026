import { normalizeToE164, CHILE_PHONE_OPTIONS } from "@/lib/phone";

export type PublicBookingDraftInput = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId?: string | null;
  date: string;
  slotStart: string;
  slotEnd: string;
  durationMinutes: number;
  customerFirstName: string;
  customerLastName?: string | null;
  customerPhone: string;
  customerEmail?: string | null;
  customerNotes?: string | null;
};

export type PublicBookingDraftField = keyof PublicBookingDraftInput;

export type PublicBookingDraftValidationIssue = {
  field: PublicBookingDraftField;
  code: string;
  message: string;
};

export type PublicBookingDraft = {
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  date: string;
  slotStart: string;
  slotEnd: string;
  durationMinutes: number;
  customerFirstName: string;
  customerLastName: string | null;
  customerPhone: string;
  customerEmail: string | null;
  customerNotes: string | null;
};

export type BuildPublicBookingDraftResult =
  | {
      ok: true;
      draft: PublicBookingDraft;
      errors: [];
      warnings: PublicBookingDraftValidationIssue[];
    }
  | {
      ok: false;
      draft: null;
      errors: PublicBookingDraftValidationIssue[];
      warnings: PublicBookingDraftValidationIssue[];
    };

type RequiredPublicBookingTextField = Exclude<
  PublicBookingDraftField,
  "durationMinutes" | "resourceId" | "customerLastName" | "customerEmail" | "customerNotes"
>;

const requiredTextFields: Array<{
  field: RequiredPublicBookingTextField;
  label: string;
}> = [
  { field: "tenantId", label: "Tenant" },
  { field: "serviceId", label: "Servicio" },
  { field: "professionalId", label: "Profesional" },
  { field: "date", label: "Fecha" },
  { field: "slotStart", label: "Hora de inicio" },
  { field: "slotEnd", label: "Hora de termino" },
  { field: "customerFirstName", label: "Nombre" },
  { field: "customerPhone", label: "Telefono" },
];

const normalizeRequiredText = (value: string) => value.trim();

const normalizeOptionalText = (value: string | null | undefined) => {
  const normalizedValue = value?.trim() ?? "";

  return normalizedValue.length > 0 ? normalizedValue : null;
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

const timeToMinutes = (time: string) => {
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) {
    return null;
  }

  const [hour, minute] = time.split(":").map(Number);

  return hour * 60 + minute;
};

const isValidEmail = (email: string) => {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
};

const isValidPhone = (phone: string) => {
  const result = normalizeToE164(phone, CHILE_PHONE_OPTIONS);
  return result.ok;
};

const addError = (
  errors: PublicBookingDraftValidationIssue[],
  field: PublicBookingDraftField,
  code: string,
  message: string,
) => {
  errors.push({
    field,
    code,
    message,
  });
};

const addWarning = (
  warnings: PublicBookingDraftValidationIssue[],
  field: PublicBookingDraftField,
  code: string,
  message: string,
) => {
  warnings.push({
    field,
    code,
    message,
  });
};

export const buildPublicBookingDraft = (
  input: PublicBookingDraftInput,
): BuildPublicBookingDraftResult => {
  const errors: PublicBookingDraftValidationIssue[] = [];
  const warnings: PublicBookingDraftValidationIssue[] = [];

  const normalizedInput = {
    tenantId: normalizeRequiredText(input.tenantId),
    serviceId: normalizeRequiredText(input.serviceId),
    professionalId: normalizeRequiredText(input.professionalId),
    resourceId: normalizeOptionalText(input.resourceId),
    date: normalizeRequiredText(input.date),
    slotStart: normalizeRequiredText(input.slotStart),
    slotEnd: normalizeRequiredText(input.slotEnd),
    customerFirstName: normalizeRequiredText(input.customerFirstName),
    customerLastName: normalizeOptionalText(input.customerLastName),
    customerPhone: normalizeRequiredText(input.customerPhone),
    customerEmail: normalizeOptionalText(input.customerEmail),
    customerNotes: normalizeOptionalText(input.customerNotes),
  };

  for (const requiredField of requiredTextFields) {
    const value = normalizedInput[requiredField.field];

    if (typeof value !== "string" || value.length === 0) {
      addError(
        errors,
        requiredField.field,
        "REQUIRED",
        `${requiredField.label} es obligatorio.`,
      );
    }
  }

  if (!isValidDateKey(normalizedInput.date)) {
    addError(
      errors,
      "date",
      "INVALID_DATE",
      "La fecha debe tener formato YYYY-MM-DD y representar una fecha valida.",
    );
  }

  const startMinutes = timeToMinutes(normalizedInput.slotStart);
  const endMinutes = timeToMinutes(normalizedInput.slotEnd);

  if (startMinutes === null) {
    addError(
      errors,
      "slotStart",
      "INVALID_TIME",
      "La hora de inicio debe tener formato HH:mm.",
    );
  }

  if (endMinutes === null) {
    addError(
      errors,
      "slotEnd",
      "INVALID_TIME",
      "La hora de termino debe tener formato HH:mm.",
    );
  }

  if (
    startMinutes !== null &&
    endMinutes !== null &&
    startMinutes >= endMinutes
  ) {
    addError(
      errors,
      "slotEnd",
      "INVALID_SLOT_RANGE",
      "La hora de termino debe ser posterior a la hora de inicio.",
    );
  }

  if (
    !Number.isInteger(input.durationMinutes) ||
    input.durationMinutes <= 0
  ) {
    addError(
      errors,
      "durationMinutes",
      "INVALID_DURATION",
      "La duracion debe ser un entero positivo.",
    );
  }

  if (!isValidPhone(normalizedInput.customerPhone)) {
    addError(
      errors,
      "customerPhone",
      "INVALID_PHONE",
      "Ingresa un teléfono válido en formato internacional (ej: +56912345678).",
    );
  }

  if (
    normalizedInput.customerEmail !== null &&
    !isValidEmail(normalizedInput.customerEmail)
  ) {
    addError(
      errors,
      "customerEmail",
      "INVALID_EMAIL",
      "El email debe tener un formato valido.",
    );
  }

  if (normalizedInput.customerLastName === null) {
    addWarning(
      warnings,
      "customerLastName",
      "LAST_NAME_RECOMMENDED",
      "El apellido es recomendado para identificar mejor al cliente.",
    );
  }

  if (errors.length > 0) {
    return {
      ok: false,
      draft: null,
      errors,
      warnings,
    };
  }

  return {
    ok: true,
    draft: {
      tenantId: normalizedInput.tenantId,
      serviceId: normalizedInput.serviceId,
      professionalId: normalizedInput.professionalId,
      resourceId: normalizedInput.resourceId,
      date: normalizedInput.date,
      slotStart: normalizedInput.slotStart,
      slotEnd: normalizedInput.slotEnd,
      durationMinutes: input.durationMinutes,
      customerFirstName: normalizedInput.customerFirstName,
      customerLastName: normalizedInput.customerLastName,
      customerPhone: normalizedInput.customerPhone,
      customerEmail: normalizedInput.customerEmail?.toLowerCase() ?? null,
      customerNotes: normalizedInput.customerNotes,
    },
    errors: [],
    warnings,
  };
};