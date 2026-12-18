import { Hanken_Grotesk, Poiret_One } from "next/font/google";

import type { TenantSiteTheme } from "../../config/tenant-sites";

// Typefaces of the "rose-ivory" theme. Poiret One continues the art-deco
// lettering of the tenant logo; Hanken Grotesk carries text and prices.
// preload is off on purpose: this module is imported by the shared booking
// page, and tenants without the theme must not download these files. The
// browser fetches them only where a themed subtree actually uses them.
// Both are exposed as CSS variables and consumed only inside the
// [data-site-theme] / [data-booking-theme] scopes declared in globals.css.
const roseIvoryDisplay = Poiret_One({
  weight: "400",
  subsets: ["latin"],
  variable: "--font-poiret-one",
  display: "swap",
  preload: false,
});

const roseIvoryText = Hanken_Grotesk({
  subsets: ["latin"],
  variable: "--font-hanken-grotesk",
  display: "swap",
  preload: false,
});

const THEME_FONT_CLASSNAMES: Record<TenantSiteTheme, string> = {
  "rose-ivory": `${roseIvoryDisplay.variable} ${roseIvoryText.variable}`,
};

/** Class names that make a theme's font variables available to a subtree. */
export const getSiteThemeFontClassName = (theme: TenantSiteTheme | undefined): string =>
  theme ? THEME_FONT_CLASSNAMES[theme] : "";
