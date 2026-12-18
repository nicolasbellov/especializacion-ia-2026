import type { Prisma } from "../../../generated/prisma/client";

// Appointment creation event (H145).
//
// Written inside the SAME transaction that persists the Appointment, by both
// creation flows (internal createAppointment and public
// confirmPublicBookingAction), so the appointment and its "created" history
// row commit or roll back together. Reschedule replacement appointments keep
// their own "reschedule_created" event and must NOT call this helper.

export const APPOINTMENT_CREATED_EVENT_TYPE = "created";

export type AppointmentCreatedActor = {
  actorType: string;
  actorLabel: string;
};

export const INTERNAL_CREATION_ACTOR: AppointmentCreatedActor = {
  actorType: "internal_user",
  actorLabel: "internal-console",
};

export const PUBLIC_BOOKING_CREATION_ACTOR: AppointmentCreatedActor = {
  actorType: "public_customer",
  actorLabel: "public-booking",
};

type CreatedAppointmentSnapshot = {
  id: string;
  tenantId: string;
  professionalId: string;
  resourceId: string | null;
  startAt: Date;
  endAt: Date;
  status: Prisma.AppointmentHistoryUncheckedCreateInput["toStatus"];
};

export const recordAppointmentCreatedHistory = async (
  tx: Prisma.TransactionClient,
  appointment: CreatedAppointmentSnapshot,
  actor: AppointmentCreatedActor,
): Promise<void> => {
  await tx.appointmentHistory.create({
    data: {
      tenantId: appointment.tenantId,
      appointmentId: appointment.id,
      eventType: APPOINTMENT_CREATED_EVENT_TYPE,
      fromStatus: null,
      toStatus: appointment.status,
      fromStartAt: null,
      toStartAt: appointment.startAt,
      fromEndAt: null,
      toEndAt: appointment.endAt,
      fromProfessionalId: null,
      toProfessionalId: appointment.professionalId,
      fromResourceId: null,
      toResourceId: appointment.resourceId,
      reason: null,
      notes: null,
      actorType: actor.actorType,
      actorLabel: actor.actorLabel,
    },
  });
};
