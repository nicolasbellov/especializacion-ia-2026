import { Suspense, type ReactNode } from "react";

import { BookingAssistantShell } from "@/modules/booking-assistant/components/BookingAssistant";
import { getBookingAssistantDemoLabel, isBookingAssistantEnabled } from "@/modules/booking-assistant/config";
import { getTenantBySlug } from "@/modules/tenants/queries";

type PublicBookingLayoutProps = {
  children: ReactNode;
  params: Promise<{ tenantSlug: string }>;
};

// The booking assistant lives here, and not in the page, so it keeps its
// conversation while the customer moves through the steps of the agenda
// (a layout is not rendered again when only the query string changes).
//
// With BOOKING_ASSISTANT_ENABLED off, or for a tenant that does not exist,
// this layout renders the page and nothing else: the agenda is the original.
export default async function PublicBookingLayout({ children, params }: PublicBookingLayoutProps) {
  if (!isBookingAssistantEnabled()) {
    return children;
  }

  const { tenantSlug } = await params;
  const tenant = await getTenantBySlug({ slug: tenantSlug.trim().toLowerCase() });

  if (!tenant) {
    return children;
  }

  return (
    <Suspense fallback={children}>
      <BookingAssistantShell
        tenantSlug={tenant.slug}
        tenantName={tenant.name}
        demoLabel={getBookingAssistantDemoLabel()}
      >
        {children}
      </BookingAssistantShell>
    </Suspense>
  );
}
