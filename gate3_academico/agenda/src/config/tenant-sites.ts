// ---------------------------------------------------------------------------
// Tenant public sites (H148)
// ---------------------------------------------------------------------------
//
// Presentation-only registry: which hostnames belong to which tenant, what the
// root of those hosts shows, which visual theme applies and the editorial
// content of the tenant's landing page.
//
// What lives here:  copy, photos, theme, host names.
// What does NOT:    catalog, prices, professionals, phone, address, booking
//                   policy. Those are read from the database, always scoped by
//                   the tenant resolved from the slug — this file can never
//                   widen what a tenant's pages are allowed to show.
//
// Components stay generic: they render whatever a TenantSiteConfig describes
// and never branch on a tenant name.
// ---------------------------------------------------------------------------

export type TenantSiteTheme = "rose-ivory";

/** Wording of the public booking flow. "request" stresses that the booking is a request pending approval. */
export type TenantBookingCopyVariant = "default" | "request";

export type TenantSiteImage = {
  src: string;
  width: number;
  height: number;
  /** Describes what is visible in the picture. */
  alt: string;
  /** Only set when the business itself named the technique shown. */
  caption?: string;
  /** CSS object-position used when the picture is cropped by its frame. */
  focus?: string;
};

/** Where a specialty block sends the visitor: always a section of the same page. */
export type TenantSpecialtyAction = { label: string; href: string };

/**
 * Contact offered on the result screen of the request flow, only after the
 * request was stored. The destination phone is the tenant's own phone (database).
 */
export type TenantRequestFollowUp = {
  body: string;
  buttonLabel: string;
  /** Placeholders: {reference} {business} {customer} {service} {date} {time} {price}. */
  messageTemplate: string;
};

export type TenantLandingContent = {
  logo?: TenantSiteImage;
  hero: {
    title: string;
    body: string;
    image: TenantSiteImage;
    /** Label of the main action, which opens the request flow. */
    actionLabel: string;
    /** Label of the secondary link, which jumps to the gallery. */
    galleryLinkLabel: string;
  };
  specialties: {
    title: string;
    items: ReadonlyArray<{
      name: string;
      body: string;
      image: TenantSiteImage;
      action: TenantSpecialtyAction;
    }>;
  };
  gallery: {
    title: string;
    images: ReadonlyArray<TenantSiteImage>;
  };
  about: {
    /** Short label for the navigation, e.g. the professional's first name. */
    navLabel: string;
    title: string;
    paragraphs: ReadonlyArray<string>;
    /** A detail of the work, used when no real portrait is available. */
    detailImage?: TenantSiteImage;
  };
  services: {
    title: string;
    note: string;
    /** Per-service action, shown when the service can be requested online. */
    requestLabel: string;
    /** Shown instead when a service cannot be requested online yet. */
    unavailableLabel: string;
    /** Informative only: it has no action until a compatible request flow exists. */
    promotion?: { title: string; body: string };
  };
  booking: {
    title: string;
    body: string;
    /** States plainly that a request still needs the professional's confirmation. */
    pendingNote: string;
    /** Practical condition for requesting (e.g. minimum notice). */
    noticeNote?: string;
    actionLabel: string;
  };
  contact: {
    /** Where the business attends, when it operates inside another venue. */
    venueLine: string;
    /** Shown while the tenant has no verified address stored. */
    addressPendingLabel: string;
  };
};

export type TenantSiteConfig = {
  tenantSlug: string;
  /** Hostnames (lowercase, no port) whose root belongs to this tenant. */
  hosts: ReadonlyArray<string>;
  /** What "/" shows on those hosts. */
  home: "landing" | "booking";
  theme?: TenantSiteTheme;
  bookingCopy?: TenantBookingCopyVariant;
  /** Wording details of the "request" flow that belong to this tenant. */
  requestFlow?: {
    /** Who reviews each request, as visitors know them. */
    reviewerName: string;
    followUp?: TenantRequestFollowUp;
  };
  landing?: TenantLandingContent;
};

// Edicion academica: el registro original describe los sitios publicos de comercios
// reales (nombres, textos y fotografias). Aqui queda vacio: la demostracion usa solo
// los dos negocios ficticios del seed, que no tienen sitio propio.
const TENANT_SITES: ReadonlyArray<TenantSiteConfig> = [];

const normalizeHost = (host: string): string =>
  host.trim().toLowerCase().replace(/:\d+$/, "");

export const getTenantSiteByHost = (host: string | null | undefined): TenantSiteConfig | null => {
  if (!host) return null;
  const normalized = normalizeHost(host);
  return TENANT_SITES.find((site) => site.hosts.includes(normalized)) ?? null;
};

export const getTenantSiteBySlug = (tenantSlug: string): TenantSiteConfig | null => {
  const normalized = tenantSlug.trim().toLowerCase();
  return TENANT_SITES.find((site) => site.tenantSlug === normalized) ?? null;
};
