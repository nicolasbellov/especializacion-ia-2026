// Fixed identifiers of the fictional demo data, shared by the seed and by the
// validation scripts. They are arbitrary constants, not real records.

export const DEMO_TENANT_SLUG = "barberia-demo";
export const OTHER_TENANT_SLUG = "spa-demo";

export const DEMO_IDS = {
  tenants: {
    demo: "a0000000-0000-4000-8000-000000000001",
    other: "b0000000-0000-4000-8000-000000000001",
  },
  services: {
    corte: "a1000000-0000-4000-8000-000000000001",
    barba: "a1000000-0000-4000-8000-000000000002",
    corteBarba: "a1000000-0000-4000-8000-000000000003",
    perfilado: "a1000000-0000-4000-8000-000000000004",
    manicure: "a1000000-0000-4000-8000-000000000005",
    pedicure: "a1000000-0000-4000-8000-000000000006",
  },
  professionals: {
    bruno: "a2000000-0000-4000-8000-000000000001",
    elena: "a2000000-0000-4000-8000-000000000002",
    dante: "a2000000-0000-4000-8000-000000000003",
  },
  otherServices: {
    corte: "b1000000-0000-4000-8000-000000000001",
    masaje: "b1000000-0000-4000-8000-000000000002",
  },
  otherProfessionals: {
    irene: "b2000000-0000-4000-8000-000000000001",
  },
} as const;
