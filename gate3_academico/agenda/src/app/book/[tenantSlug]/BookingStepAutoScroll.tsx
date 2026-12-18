"use client";

import { useEffect, useRef } from "react";

type BookingStepAutoScrollProps = {
  hasSelectedService: boolean;
  hasSelectedProfessional: boolean;
  hasSelectedDate: boolean;
  hasSelectedSlot: boolean;
  autoScrollKey: string;
};

export function BookingStepAutoScroll({
  hasSelectedService,
  hasSelectedProfessional,
  hasSelectedDate,
  hasSelectedSlot,
  autoScrollKey,
}: BookingStepAutoScrollProps) {
  const lastProcessedKeyRef = useRef<string | null>(null);

  useEffect(() => {
    if (!autoScrollKey) {
      return;
    }

    if (lastProcessedKeyRef.current === autoScrollKey) {
      return;
    }

    const storageKey = `booking-step-autoscroll:${autoScrollKey}`;

    if (sessionStorage.getItem(storageKey) === "1") {
      lastProcessedKeyRef.current = autoScrollKey;
      return;
    }

    let targetId: string | null = null;

    if (hasSelectedService && !hasSelectedProfessional) {
      targetId = "professionals-section";
    } else if (hasSelectedService && hasSelectedProfessional && !hasSelectedDate) {
      targetId = "date-section";
    } else if (
      hasSelectedService &&
      hasSelectedProfessional &&
      hasSelectedDate &&
      !hasSelectedSlot
    ) {
      targetId = "time-section";
    } else if (
      hasSelectedService &&
      hasSelectedProfessional &&
      hasSelectedDate &&
      hasSelectedSlot
    ) {
      targetId = "customer-section";
    }

    if (!targetId) {
      return;
    }

    const timeoutId = window.setTimeout(() => {
      const target = document.getElementById(targetId);

      if (!target) {
        return;
      }

      const prefersReducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)",
      ).matches;

      target.scrollIntoView({
        behavior: prefersReducedMotion ? "auto" : "smooth",
        block: "start",
      });

      sessionStorage.setItem(storageKey, "1");
      lastProcessedKeyRef.current = autoScrollKey;
    }, 120);

    return () => window.clearTimeout(timeoutId);
  }, [
    autoScrollKey,
    hasSelectedService,
    hasSelectedProfessional,
    hasSelectedDate,
    hasSelectedSlot,
  ]);

  return null;
}
