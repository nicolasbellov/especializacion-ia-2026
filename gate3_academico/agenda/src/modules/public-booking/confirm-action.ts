"use server";

import { getPublicBookingSlotsForDate } from "./availability";
import { withSerializableTransaction } from "@/lib/serializable-transaction";
import { prisma } from "@/lib/prisma";
import type { Prisma } from "../../../generated/prisma/client";
import { normalizeToE164, CHILE_PHONE_OPTIONS } from "@/lib/phone";
import {
  PUBLIC_BOOKING_CREATION_ACTOR,
  recordAppointmentCreatedHistory,
} from "@/modules/appointment-history/commands";
import { getBufferedCollisionWindow } from "@/modules/booking-policy/appointment-buffer";
import { getTenantBookingPolicy } from "@/modules/booking-policy/queries";
import { validateBookingTimePolicy } from "@/modules/booking-policy/time-policy";

import type { ConfirmPublicBookingActionState } from "./confirm-state";
import { buildPublicBookingDraft } from "./drafts";
import type { PublicBookingDraftValidationIssue } from "./drafts";
import { buildPublicBookingDraftInputFromFormData } from "./form-data";

// --- Constants ---

const blockingAppointmentStatuses = [
  "pending",
  "confirmed",
  "arrived",
  "in_progress",
] as const;

// --- Helpers ---

/**
 * Normalizes a validated phone to E.164 for storage and lookup.
 * The draft validation already accepted the phone, so this should always succeed.
 * Falls back to the raw value only to avoid runtime crashes (defensive).
 */
const normalizePhoneForPersist = (phone: string): string => {
  const result = normalizeToE164(phone, CHILE_PHONE_OPTIONS);
  return result.ok ? result.e164 : phone;
};

const buildError = (
  field: PublicBookingDraftValidationIssue["field"],
  code: string,
  message: string,
): PublicBookingDraftValidationIssue => ({
  field,
  code,
  message,
});

const buildErrorState = (
  message: string,
  errors: PublicBookingDraftValidationIssue[],
): ConfirmPublicBookingActionState => ({
  success: false,
  message,
  errors,
  appointment: null,
  validatedSlot: null,
});

type CustomerSnapshot = {
  id: string;
  tenantId: string;
  firstName: string;
  lastName: string | null;
  phone: string | null;
  email: string | null;
  notes: string | null;
  isActive: boolean;
};

/**
 * Reactivates an inactive customer found by the find-or-create lookup, inside
 * the same authoritative transaction as the booking being confirmed.
 *
 * Customer.isActive=false means archived, not permanently blocked (H142
 * addendum) — a returning customer with the same identity must be reused and
 * reactivated here rather than spawning a duplicate. Only isActive changes;
 * createdAt and every other field, plus all past Appointments/History, are
 * left untouched.
 */
const reactivateCustomerInTx = async (
  tx: Prisma.TransactionClient,
  customer: CustomerSnapshot,
): Promise<CustomerSnapshot> => {
  const updated = await tx.customer.update({
    where: { id: customer.id },
    data: { isActive: true },
    select: {
      id: true,
      tenantId: true,
      firstName: true,
      lastName: true,
      phone: true,
      email: true,
      notes: true,
      isActive: true,
    },
  });

  return updated;
};

// --- Server Action ---

export async function confirmPublicBookingAction(
  _previousState: ConfirmPublicBookingActionState,
  formData: FormData,
): Promise<ConfirmPublicBookingActionState> {
  // -- 1. Parse FormData into draft input --
  const draftInput = buildPublicBookingDraftInputFromFormData(formData);

  // -- 2. Build and validate the public booking draft --
  const draftResult = buildPublicBookingDraft(draftInput);

  if (!draftResult.ok) {
    return buildErrorState(
      "Revisa los datos ingresados antes de confirmar.",
      draftResult.errors,
    );
  }

  const draft = draftResult.draft;

  // -- 3. Re-validate public slot availability --
  // Never trust resourceId, slotEnd or durationMinutes coming from the browser.
  // The public booking URL only defines service, professional, date and slotStart.
  // resourceId is re-resolved internally from getPublicBookingSlotsForDate.
  let availableSlots;

  try {
    availableSlots = await getPublicBookingSlotsForDate({
      tenantId: draft.tenantId,
      serviceId: draft.serviceId,
      professionalId: draft.professionalId,
      date: draft.date,
    });
  } catch {
    return buildErrorState(
      "No se pudo verificar la disponibilidad. Intenta de nuevo.",
      [
        buildError(
          "slotStart",
          "AVAILABILITY_CHECK_FAILED",
          "Error al consultar disponibilidad del horario.",
        ),
      ],
    );
  }

  const validatedSlot =
    availableSlots.find((slot) => {
      return slot.startTime === draft.slotStart;
    }) ?? null;

  if (!validatedSlot) {
    return buildErrorState(
      "El horario seleccionado ya no esta disponible. Vuelve a elegir un slot.",
      [
        buildError(
          "slotStart",
          "SLOT_NOT_AVAILABLE",
          "El horario seleccionado ya no esta disponible o no corresponde a un slot real.",
        ),
      ],
    );
  }

  if (
    validatedSlot.endTime !== draft.slotEnd ||
    validatedSlot.durationMinutes !== draft.durationMinutes
  ) {
    return buildErrorState(
      "Los datos del horario no coinciden con la disponibilidad real. Vuelve a elegir el horario.",
      [
        buildError(
          "slotStart",
          "SLOT_PAYLOAD_MISMATCH",
          "El horario enviado no coincide con el slot real disponible.",
        ),
      ],
    );
  }

  const submittedResourceId = draft.resourceId ?? null;
  const resolvedResourceId = validatedSlot.resourceId ?? null;

  if (submittedResourceId !== resolvedResourceId) {
    return buildErrorState(
      "No se pudo validar el recurso interno de la reserva. Vuelve a elegir el horario.",
      [
        buildError(
          "resourceId",
          "RESOURCE_PAYLOAD_MISMATCH",
          "El recurso enviado no coincide con el recurso interno resuelto para el slot.",
        ),
      ],
    );
  }

  // -- 4. Prepare appointment timestamps --
  const startAt = validatedSlot.startAt;
  const endAt = validatedSlot.endAt;

  // -- 4-bis. Resolve tenant timezone + booking policy once for this request --
  // Needed for the authoritative temporal re-check inside the transaction
  // below (step 5c-ter). The availability engine already excludes temporally
  // invalid slots (so a stale slotStart normally fails as SLOT_NOT_AVAILABLE
  // above), but this explicit re-check gives a specific, distinguishable
  // error code and closes the TOCTOU gap against a serializable-transaction
  // retry that might run moments later.
  const tenantForTimePolicy = await prisma.tenant.findFirst({
    where: { id: draft.tenantId, isActive: true },
    select: { timezone: true },
  });

  if (!tenantForTimePolicy) {
    return buildErrorState(
      "El tenant no está disponible.",
      [buildError("tenantId", "TENANT_NOT_FOUND_OR_INACTIVE", "El tenant no existe o no está activo.")],
    );
  }

  const bookingPolicy = await getTenantBookingPolicy({ tenantId: draft.tenantId });

  // H148: appointment collisions are tested against the slot expanded by the
  // tenant buffer, so the authoritative guard enforces the same gap that the
  // availability engine used to offer the slot. Buffer 0 = exact slot range.
  const { collisionStartAt, collisionEndAt } = getBufferedCollisionWindow({
    startAt,
    endAt,
    bufferMinutes: bookingPolicy.appointmentBufferMinutes,
  });

  // -- 5. Transactional persistence --
  try {
    const txResult = await withSerializableTransaction(async (tx) => {
      // -- 5a. Find or create customer --
      // Normalize the submitted phone to E.164 for consistent lookup and storage.
      const normalizedPhone = normalizePhoneForPersist(draft.customerPhone);

      // Primary lookup: exact E.164 match (new-style normalized phone).
      // Intentionally NOT filtered by isActive: an inactive customer (archived,
      // not blocked — see H142 addendum) must still be found here so it can be
      // reactivated and reused below, instead of silently spawning a duplicate.
      const existingCustomer = await tx.customer.findFirst({
        where: {
          tenantId: draft.tenantId,
          phone: normalizedPhone,
        },
        select: {
          id: true,
          tenantId: true,
          firstName: true,
          lastName: true,
          phone: true,
          email: true,
          notes: true,
          isActive: true,
        },
      });

      // H146: the persisted Customer (its data, its id, and whether it already
      // existed) stays inside this transaction. Nothing read from the Customer
      // table may reach the value returned to the browser.
      let customerId: string;

      if (existingCustomer) {
        customerId = existingCustomer.id;
        if (!existingCustomer.isActive) {
          await reactivateCustomerInTx(tx, existingCustomer);
        }
      } else {
        // Secondary lookup: digits-only match for legacy phones stored before
        // E.164 normalization was introduced. We compare the stripped digits
        // of each stored phone against the submitted phone's stripped digits.
        // Also not filtered by isActive, for the same reason as above.
        let matchByDigits = null;

        const submittedDigits = normalizedPhone.replace(/\D/g, "");
        if (submittedDigits.length >= 7) {
          const candidateCustomers = await tx.customer.findMany({
            where: {
              tenantId: draft.tenantId,
              phone: { not: null },
            },
            select: {
              id: true,
              tenantId: true,
              firstName: true,
              lastName: true,
              phone: true,
              email: true,
              notes: true,
              isActive: true,
            },
          });

          matchByDigits =
            candidateCustomers.find((c) => {
              return c.phone !== null && c.phone.replace(/\D/g, "") === submittedDigits;
            }) ?? null;
        }

        if (matchByDigits) {
          customerId = matchByDigits.id;
          if (!matchByDigits.isActive) {
            await reactivateCustomerInTx(tx, matchByDigits);
          }
        } else {
          const newCustomer = await tx.customer.create({
            data: {
              tenantId: draft.tenantId,
              firstName: draft.customerFirstName,
              lastName: draft.customerLastName,
              phone: normalizedPhone,
              email: draft.customerEmail,
              notes: draft.customerNotes,
              isActive: true,
            },
            select: {
              id: true,
              tenantId: true,
              firstName: true,
              lastName: true,
              phone: true,
              email: true,
              notes: true,
              isActive: true,
            },
          });

          customerId = newCustomer.id;
        }
      }

      // -- 5b. Collision guard: professional --
      const professionalCollision = await tx.appointment.findFirst({
        where: {
          tenantId: draft.tenantId,
          professionalId: draft.professionalId,
          status: {
            in: [...blockingAppointmentStatuses],
          },
          startAt: {
            lt: collisionEndAt,
          },
          endAt: {
            gt: collisionStartAt,
          },
        },
        select: {
          id: true,
        },
      });

      if (professionalCollision) {
        throw new FunctionalTransactionError(
          "El profesional ya tiene una reserva en ese horario.",
          buildError(
            "professionalId",
            "PROFESSIONAL_APPOINTMENT_COLLISION",
            "El profesional ya tiene una reserva bloqueante en el rango solicitado.",
          ),
        );
      }

      // -- 5c. Collision guard: resource (when applicable) --
      if (resolvedResourceId) {
        const resourceCollision = await tx.appointment.findFirst({
          where: {
            tenantId: draft.tenantId,
            resourceId: resolvedResourceId,
            status: {
              in: [...blockingAppointmentStatuses],
            },
            startAt: {
              lt: collisionEndAt,
            },
            endAt: {
              gt: collisionStartAt,
            },
          },
          select: {
            id: true,
          },
        });

        if (resourceCollision) {
          throw new FunctionalTransactionError(
            "El recurso ya tiene una reserva en ese horario.",
            buildError(
              "resourceId",
              "RESOURCE_APPOINTMENT_COLLISION",
              "El recurso ya tiene una reserva bloqueante en el rango solicitado.",
            ),
          );
        }
      }

      // -- 5c-bis. Collision guard: professional schedule block --
      // Revalidated inside the serializable transaction to close the TOCTOU gap
      // between the pre-transaction availability check and persistence.
      const blockingScheduleBlock = await tx.scheduleBlock.findFirst({
        where: {
          tenantId: draft.tenantId,
          professionalId: draft.professionalId,
          isActive: true,
          startAt: {
            lt: endAt,
          },
          endAt: {
            gt: startAt,
          },
        },
        select: {
          id: true,
        },
      });

      if (blockingScheduleBlock) {
        throw new FunctionalTransactionError(
          "El horario seleccionado ya no esta disponible.",
          buildError(
            "slotStart",
            "PROFESSIONAL_SCHEDULE_BLOCKED",
            "El profesional tiene un bloqueo de agenda en el rango solicitado.",
          ),
        );
      }

      // -- 5d. Snapshot the service for historical price --
      const serviceSnapshot = await tx.service.findFirst({
        where: {
          id: draft.serviceId,
          tenantId: draft.tenantId,
          isActive: true,
        },
        select: {
          id: true,
          priceAmount: true,
          currency: true,
        },
      });

      if (!serviceSnapshot) {
        throw new FunctionalTransactionError(
          "El servicio ya no esta disponible o fue desactivado.",
          buildError(
            "serviceId",
            "SERVICE_NOT_FOUND_OR_INACTIVE",
            "El servicio no existe, no pertenece al tenant o ya no esta activo.",
          ),
        );
      }

      // -- 5e. Professional active check --
      const professionalSnapshot = await tx.professional.findFirst({
        where: {
          id: draft.professionalId,
          tenantId: draft.tenantId,
          isActive: true,
        },
        select: {
          id: true,
        },
      });

      if (!professionalSnapshot) {
        throw new FunctionalTransactionError(
          "El profesional seleccionado no está disponible.",
          buildError(
            "professionalId",
            "PROFESSIONAL_NOT_AVAILABLE",
            "El profesional seleccionado no está disponible.",
          ),
        );
      }

      // -- 5f. ProfessionalService check --
      const professionalService = await tx.professionalService.findFirst({
        where: {
          tenantId: draft.tenantId,
          professionalId: draft.professionalId,
          serviceId: draft.serviceId,
          isActive: true,
        },
        select: { id: true },
      });

      if (!professionalService) {
        throw new FunctionalTransactionError(
          "El profesional no esta habilitado para realizar este servicio.",
          buildError(
            "professionalId",
            "PROFESSIONAL_SERVICE_NOT_ASSIGNED",
            "El profesional no esta habilitado para realizar este servicio.",
          ),
        );
      }

      // -- 5g. ProfessionalResource check --
      if (resolvedResourceId) {
        const pr = await tx.professionalResource.findUnique({
          where: {
            tenantId_professionalId_resourceId: {
              tenantId: draft.tenantId,
              professionalId: draft.professionalId,
              resourceId: resolvedResourceId,
            },
          },
          select: {
            isActive: true,
            professional: { select: { isActive: true } },
            resource: { select: { isActive: true } },
          },
        });

        const isAssigned =
          pr !== null &&
          pr.isActive &&
          pr.professional.isActive &&
          pr.resource.isActive;

        if (!isAssigned) {
          throw new FunctionalTransactionError(
            "El recurso no esta asignado al profesional.",
            buildError(
              "resourceId",
              "PROFESSIONAL_RESOURCE_NOT_ASSIGNED",
              "El recurso no esta asignado al profesional o la asignacion no esta activa.",
            ),
          );
        }
      }

      // -- 5c-ter. Authoritative temporal re-check --
      // Fresh clock reading, right before persisting, inside the same
      // serializable transaction as every other collision/schedule-block
      // re-check above. Never trust the date URL param, the slotStart
      // submitted by the client, or a draft computed minutes earlier.
      const timePolicyResult = validateBookingTimePolicy({
        startAt,
        now: new Date(),
        tenantTimezone: tenantForTimePolicy.timezone,
        minBookingNoticeMinutes: bookingPolicy.minBookingNoticeMinutes,
        maxBookingAdvanceDays: bookingPolicy.maxBookingAdvanceDays,
      });

      if (!timePolicyResult.ok) {
        throw new FunctionalTransactionError(
          timePolicyResult.message,
          buildError("slotStart", timePolicyResult.code, timePolicyResult.message),
        );
      }

      // -- 5h. Create appointment --
      const appointment = await tx.appointment.create({
        data: {
          tenantId: draft.tenantId,
          customerId,
          serviceId: draft.serviceId,
          professionalId: draft.professionalId,
          resourceId: resolvedResourceId,
          startAt,
          endAt,
          durationMinutes: draft.durationMinutes,
          priceAmount: serviceSnapshot.priceAmount,
          currency: serviceSnapshot.currency,
          status: "pending",
          notes: draft.customerNotes,
        },
        select: {
          id: true,
          tenantId: true,
          customerId: true,
          serviceId: true,
          professionalId: true,
          resourceId: true,
          startAt: true,
          endAt: true,
          durationMinutes: true,
          priceAmount: true,
          currency: true,
          status: true,
          notes: true,
        },
      });

      // -- 5i. Creation history event (H145), atomic with the insert above --
      await recordAppointmentCreatedHistory(
        tx,
        appointment,
        PUBLIC_BOOKING_CREATION_ACTOR,
      );

      // H146: explicit allow-list for the public response. customerId and the
      // appointment notes are deliberately NOT part of it.
      return {
        appointment: {
          id: appointment.id,
          tenantId: appointment.tenantId,
          serviceId: appointment.serviceId,
          professionalId: appointment.professionalId,
          resourceId: appointment.resourceId,
          startAt: appointment.startAt.toISOString(),
          endAt: appointment.endAt.toISOString(),
          durationMinutes: appointment.durationMinutes,
          priceAmount: appointment.priceAmount?.toString() ?? null,
          currency: appointment.currency,
          status: appointment.status,
        },
      };
    });

    if (!txResult.ok) {
      return buildErrorState(
        "No se pudo confirmar la reserva por alta demanda. Intenta de nuevo.",
        [
          buildError(
            "slotStart",
            "CONCURRENT_MODIFICATION",
            "No se pudo confirmar la reserva por conflicto de concurrencia. Intenta nuevamente.",
          ),
        ],
      );
    }

    const result = txResult.value;

    return {
      success: true,
      message: "Reserva creada exitosamente.",
      errors: [],
      appointment: result.appointment,
      validatedSlot: {
        startTime: validatedSlot.startTime,
        endTime: validatedSlot.endTime,
        durationMinutes: validatedSlot.durationMinutes,
      },
    };
  } catch (error: unknown) {
    if (error instanceof FunctionalTransactionError) {
      return buildErrorState(error.message, [error.issue]);
    }

    // Unexpected error -- return functional error, never leak technical details.
    return buildErrorState(
      "Ocurrio un error inesperado al crear la reserva. Intenta de nuevo.",
      [
        buildError(
          "tenantId",
          "UNEXPECTED_ERROR",
          "Error inesperado durante la persistencia de la reserva.",
        ),
      ],
    );
  }
}

// --- Internal error class for functional rollback inside transaction ---

class FunctionalTransactionError extends Error {
  public readonly issue: PublicBookingDraftValidationIssue;

  constructor(message: string, issue: PublicBookingDraftValidationIssue) {
    super(message);
    this.name = "FunctionalTransactionError";
    this.issue = issue;
  }
}
