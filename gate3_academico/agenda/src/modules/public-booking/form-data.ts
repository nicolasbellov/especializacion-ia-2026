import type { PublicBookingDraftInput } from "./drafts";

const getTextValue = (formData: FormData, fieldName: string): string => {
  const value = formData.get(fieldName);

  if (typeof value !== "string") {
    return "";
  }

  return value;
};

const getOptionalTextValue = (formData: FormData, fieldName: string): string | null => {
  const value = getTextValue(formData, fieldName).trim();

  if (value.length === 0) {
    return null;
  }

  return value;
};

const getNumberValue = (formData: FormData, fieldName: string): number => {
  const value = getTextValue(formData, fieldName).trim();

  if (value.length === 0) {
    return Number.NaN;
  }

  return Number(value);
};

export const buildPublicBookingDraftInputFromFormData = (
  formData: FormData,
): PublicBookingDraftInput => {
  return {
    tenantId: getTextValue(formData, "tenantId"),
    serviceId: getTextValue(formData, "serviceId"),
    professionalId: getTextValue(formData, "professionalId"),
    resourceId: getOptionalTextValue(formData, "resourceId"),
    date: getTextValue(formData, "date"),
    slotStart: getTextValue(formData, "slotStart"),
    slotEnd: getTextValue(formData, "slotEnd"),
    durationMinutes: getNumberValue(formData, "durationMinutes"),
    customerFirstName: getTextValue(formData, "firstName"),
    customerLastName: getOptionalTextValue(formData, "lastName"),
    customerPhone: getTextValue(formData, "phone"),
    customerEmail: getOptionalTextValue(formData, "email"),
    customerNotes: getOptionalTextValue(formData, "notes"),
  };
};

