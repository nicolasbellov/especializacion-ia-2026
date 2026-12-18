"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { usePathname, useSearchParams } from "next/navigation";

type PendingState = {
  message: string;
  step: string;
};

const DEFAULT_MESSAGE = "Actualizando tu reserva...";

export function BookingPendingFeedback() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const searchParamsKey = useMemo(() => searchParams.toString(), [searchParams]);
  const [pending, setPending] = useState<PendingState | null>(null);
  const timeoutRef = useRef<number | null>(null);

  useEffect(() => {
    function clearPending() {
      if (timeoutRef.current !== null) {
        window.clearTimeout(timeoutRef.current);
        timeoutRef.current = null;
      }

      window.setTimeout(() => {
        setPending(null);
      }, 120);
    }

    clearPending();
  }, [pathname, searchParamsKey]);

  useEffect(() => {
    function handleClick(event: MouseEvent) {
      if (event.defaultPrevented) {
        return;
      }

      if (event.button !== 0) {
        return;
      }

      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
        return;
      }

      const target = event.target;

      if (!(target instanceof Element)) {
        return;
      }

      const trigger = target.closest<HTMLElement>("[data-booking-pending-trigger='true']");

      if (!trigger) {
        return;
      }

      const link = trigger.closest<HTMLAnchorElement>("a");

      if (link?.target === "_blank") {
        return;
      }

      const message =
        trigger.dataset.bookingPendingMessage?.trim() || DEFAULT_MESSAGE;

      const step = trigger.dataset.bookingPendingStep?.trim() || "booking";

      setPending({
        message,
        step,
      });

      if (timeoutRef.current !== null) {
        window.clearTimeout(timeoutRef.current);
      }

      timeoutRef.current = window.setTimeout(() => {
        setPending(null);
        timeoutRef.current = null;
      }, 12000);
    }

    document.addEventListener("click", handleClick, true);

    return () => {
      document.removeEventListener("click", handleClick, true);

      if (timeoutRef.current !== null) {
        window.clearTimeout(timeoutRef.current);
        timeoutRef.current = null;
      }
    };
  }, []);

  if (!pending) {
    return null;
  }

  return (
    <div
      className="fixed inset-x-3 bottom-3 z-50 rounded-2xl border border-slate-800 bg-slate-900/95 p-4 text-slate-100 shadow-xl shadow-slate-950/50 backdrop-blur md:left-auto md:right-6 md:max-w-sm"
      role="status"
      aria-live="polite"
      data-booking-pending-step={pending.step}
    >
      <div className="flex items-start gap-3">
        <div
          className="mt-0.5 h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-slate-700 border-t-cyan-400"
          aria-hidden="true"
        />
        <div className="space-y-1">
          <p className="text-sm font-semibold text-white">{pending.message}</p>
          <p className="text-xs text-slate-400">
            Un momento, estamos actualizando tu reserva.
          </p>
        </div>
      </div>
    </div>
  );
}
