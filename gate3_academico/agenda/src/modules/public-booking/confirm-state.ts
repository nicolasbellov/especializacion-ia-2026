import type { PublicBookingDraftValidationIssue } from "./drafts";

// H146: this state is serialized to the browser. It must never carry data read
// from the persisted Customer (fields, id, or whether it already existed), so
// the shape is the same for a new, an existing and a reactivated customer.
// Keep it an allow-list: anything added here is public.
export type ConfirmPublicBookingAppointmentSnapshot = {
  id: string;
  tenantId: string;
  serviceId: string;
  professionalId: string;
  resourceId: string | null;
  startAt: string;
  endAt: string;
  durationMinutes: number;
  priceAmount: string | null;
  currency: string | null;
  status: string;
};

export type ConfirmPublicBookingValidatedSlot = {
  startTime: string;
  endTime: string;
  durationMinutes: number;
};

export type ConfirmPublicBookingActionState = {
  success: boolean;
  message: string;
  errors: PublicBookingDraftValidationIssue[];
  appointment: ConfirmPublicBookingAppointmentSnapshot | null;
  validatedSlot: ConfirmPublicBookingValidatedSlot | null;
};

export const initialConfirmPublicBookingActionState: ConfirmPublicBookingActionState = {
  success: false,
  message: "Esperando confirmación de reserva pública.",
  errors: [],
  appointment: null,
  validatedSlot: null,
};
