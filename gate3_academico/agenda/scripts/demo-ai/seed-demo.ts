import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "../../generated/prisma/client";
import { addDaysToDateKey, toTenantDateKey } from "../../src/lib/tenant-calendar";
import { tenantLocalDateTimeToUtc } from "../../src/modules/schedule-blocks/time-intervals";
import { normalizeSpecialtyName } from "../../src/modules/specialties/normalize";
import { assertLocalDemoDatabase } from "./local-database-guard";
import { DEMO_IDS, DEMO_TENANT_SLUG, OTHER_TENANT_SLUG } from "./demo-fixture";

// ---------------------------------------------------------------------------
// Booking Core AI demo — reproducible seed (100% fictional data)
// ---------------------------------------------------------------------------
//
//   npx tsx scripts/demo-ai/seed-demo.ts
//
// Empties the LOCAL demo database and loads it again: two fictional
// businesses, their services, professionals, working hours and a few
// synthetic appointments placed on the days that follow the day it runs.
//
// It never runs against anything but the disposable local database: the guard
// below refuses any other host, port or database name. No real business,
// professional, customer, phone or price is used here.
// ---------------------------------------------------------------------------

const target = assertLocalDemoDatabase();
const connectionString = process.env.DATABASE_URL as string;
const prisma = new PrismaClient({ adapter: new PrismaPg({ connectionString }) });

const TZ = "America/Santiago";

type ServiceSeed = {
  id: string;
  name: string;
  category: string;
  description: string;
  durationMinutes: number;
  priceAmount: string;
};

type ProfessionalSeed = {
  id: string;
  displayName: string;
  specialty: string;
  services: string[];
  /** 0 = Sunday … 6 = Saturday, as in WorkingHour.dayOfWeek. */
  days: number[];
  startMinute: number;
  endMinute: number;
};

const minutes = (hhmm: string) => Number(hhmm.slice(0, 2)) * 60 + Number(hhmm.slice(3));

const demoServices: ServiceSeed[] = [
  { id: DEMO_IDS.services.corte, name: "Corte", category: "Barbería", description: "Corte de pelo a tijera o máquina, con lavado incluido.", durationMinutes: 30, priceAmount: "12000" },
  { id: DEMO_IDS.services.barba, name: "Barba", category: "Barbería", description: "Perfilado y arreglo de barba con toalla caliente.", durationMinutes: 20, priceAmount: "8000" },
  { id: DEMO_IDS.services.corteBarba, name: "Corte + barba", category: "Barbería", description: "Corte de pelo y arreglo de barba en una sola visita.", durationMinutes: 50, priceAmount: "18000" },
  { id: DEMO_IDS.services.perfilado, name: "Perfilado", category: "Estética", description: "Perfilado de cejas con pinza y navaja.", durationMinutes: 15, priceAmount: "5000" },
  { id: DEMO_IDS.services.manicure, name: "Manicure tradicional", category: "Manos y pies", description: "Limado, cutículas y esmaltado tradicional.", durationMinutes: 40, priceAmount: "10000" },
  { id: DEMO_IDS.services.pedicure, name: "Pedicure tradicional", category: "Manos y pies", description: "Cuidado de pies, limado y esmaltado tradicional.", durationMinutes: 50, priceAmount: "14000" },
];

const demoProfessionals: ProfessionalSeed[] = [
  {
    id: DEMO_IDS.professionals.bruno,
    displayName: "Bruno Salas",
    specialty: "Barbería",
    services: [DEMO_IDS.services.corte, DEMO_IDS.services.barba, DEMO_IDS.services.corteBarba],
    days: [0, 1, 2, 3, 4, 5, 6],
    startMinute: minutes("10:00"),
    endMinute: minutes("19:30"),
  },
  {
    id: DEMO_IDS.professionals.elena,
    displayName: "Elena Paz",
    specialty: "Barbería y perfilado",
    services: [DEMO_IDS.services.corte, DEMO_IDS.services.corteBarba, DEMO_IDS.services.perfilado],
    days: [0, 1, 2, 3, 4, 5, 6],
    startMinute: minutes("11:00"),
    endMinute: minutes("20:00"),
  },
  {
    id: DEMO_IDS.professionals.dante,
    displayName: "Dante Ríos",
    specialty: "Manicure y pedicure",
    services: [DEMO_IDS.services.manicure, DEMO_IDS.services.pedicure],
    days: [1, 2, 3, 4, 5],
    startMinute: minutes("10:00"),
    endMinute: minutes("18:00"),
  },
];

// Edicion academica: Bruno y Elena atienden los siete dias (en el original descansan
// un dia cada uno), para que «mañana» de el mismo resultado cualquier dia de la semana.
/** Synthetic appointments, relative to the day the seed runs (tenant calendar). */
const demoAppointments: Array<{ dayOffset: number; start: string; professionalId: string; serviceId: string }> = [
  { dayOffset: 1, start: "15:00", professionalId: DEMO_IDS.professionals.bruno, serviceId: DEMO_IDS.services.corteBarba },
  { dayOffset: 1, start: "17:00", professionalId: DEMO_IDS.professionals.bruno, serviceId: DEMO_IDS.services.corteBarba },
  { dayOffset: 1, start: "16:00", professionalId: DEMO_IDS.professionals.elena, serviceId: DEMO_IDS.services.corteBarba },
  { dayOffset: 2, start: "11:00", professionalId: DEMO_IDS.professionals.bruno, serviceId: DEMO_IDS.services.corteBarba },
  { dayOffset: 2, start: "13:00", professionalId: DEMO_IDS.professionals.elena, serviceId: DEMO_IDS.services.corteBarba },
  { dayOffset: 3, start: "12:00", professionalId: DEMO_IDS.professionals.bruno, serviceId: DEMO_IDS.services.corte },
  { dayOffset: 4, start: "18:00", professionalId: DEMO_IDS.professionals.elena, serviceId: DEMO_IDS.services.corte },
];

async function emptyDatabase() {
  const tables = await prisma.$queryRawUnsafe<Array<{ tablename: string }>>(
    "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> '_prisma_migrations'",
  );

  if (tables.length === 0) {
    return 0;
  }

  const list = tables.map((table) => `"public"."${table.tablename}"`).join(", ");
  await prisma.$executeRawUnsafe(`TRUNCATE TABLE ${list} RESTART IDENTITY CASCADE`);

  return tables.length;
}

async function seedTenant(params: {
  id: string;
  name: string;
  slug: string;
  phone: string;
  policy: { notice: number; advance: number; buffer: number };
  services: ServiceSeed[];
  professionals: ProfessionalSeed[];
}) {
  const tenant = await prisma.tenant.create({
    data: { id: params.id, name: params.name, slug: params.slug, timezone: TZ, phone: params.phone, isActive: true },
  });

  await prisma.tenantBookingPolicy.create({
    data: {
      tenantId: tenant.id,
      minBookingNoticeMinutes: params.policy.notice,
      maxBookingAdvanceDays: params.policy.advance,
      appointmentBufferMinutes: params.policy.buffer,
    },
  });

  const categoryIds = new Map<string, string>();
  const categoryNames = Array.from(new Set(params.services.map((service) => service.category)));

  for (const [index, name] of categoryNames.entries()) {
    const category = await prisma.serviceCategory.create({
      data: { tenantId: tenant.id, name, description: "Categoría ficticia de la demo.", displayOrder: (index + 1) * 10 },
    });
    categoryIds.set(name, category.id);
  }

  for (const service of params.services) {
    await prisma.service.create({
      data: {
        id: service.id,
        tenantId: tenant.id,
        serviceCategoryId: categoryIds.get(service.category),
        name: service.name,
        description: service.description,
        durationMinutes: service.durationMinutes,
        priceAmount: service.priceAmount,
        currency: "CLP",
        requiresResource: false,
        isActive: true,
      },
    });
  }

  for (const professional of params.professionals) {
    const specialty = await prisma.specialty.upsert({
      where: { tenantId_normalizedName: { tenantId: tenant.id, normalizedName: normalizeSpecialtyName(professional.specialty) } },
      update: {},
      create: { tenantId: tenant.id, name: professional.specialty, normalizedName: normalizeSpecialtyName(professional.specialty) },
    });

    await prisma.professional.create({
      data: {
        id: professional.id,
        tenantId: tenant.id,
        displayName: professional.displayName,
        specialtyId: specialty.id,
        isActive: true,
      },
    });

    for (const serviceId of professional.services) {
      await prisma.professionalService.create({
        data: { tenantId: tenant.id, professionalId: professional.id, serviceId, isActive: true },
      });
    }

    for (const dayOfWeek of professional.days) {
      await prisma.workingHour.create({
        data: {
          tenantId: tenant.id,
          professionalId: professional.id,
          dayOfWeek,
          startMinute: professional.startMinute,
          endMinute: professional.endMinute,
          isActive: true,
        },
      });
    }
  }

  return tenant;
}

async function main() {
  console.log(`Local demo database: ${target.host}:${target.port}/${target.database}`);

  const emptied = await emptyDatabase();
  console.log(`Emptied ${emptied} tables.`);

  const demo = await seedTenant({
    id: DEMO_IDS.tenants.demo,
    name: "Barbería Demo",
    slug: DEMO_TENANT_SLUG,
    phone: "+56 9 0000 0000",
    policy: { notice: 60, advance: 30, buffer: 10 },
    services: demoServices,
    professionals: demoProfessionals,
  });

  // A second fictional business. It exists to prove isolation: it has a
  // service with the same name and a very different price.
  await seedTenant({
    id: DEMO_IDS.tenants.other,
    name: "Spa Demo",
    slug: OTHER_TENANT_SLUG,
    phone: "+56 9 0000 0009",
    policy: { notice: 0, advance: 30, buffer: 0 },
    services: [
      { id: DEMO_IDS.otherServices.corte, name: "Corte", category: "Spa", description: "Servicio ficticio del segundo comercio.", durationMinutes: 40, priceAmount: "99000" },
      { id: DEMO_IDS.otherServices.masaje, name: "Masaje relajante", category: "Spa", description: "Servicio ficticio del segundo comercio.", durationMinutes: 60, priceAmount: "25000" },
    ],
    professionals: [
      {
        id: DEMO_IDS.otherProfessionals.irene,
        displayName: "Irene Lagos",
        specialty: "Spa",
        services: [DEMO_IDS.otherServices.corte, DEMO_IDS.otherServices.masaje],
        days: [0, 1, 2, 3, 4, 5, 6],
        startMinute: minutes("09:00"),
        endMinute: minutes("18:00"),
      },
    ],
  });

  const todayKey = toTenantDateKey(new Date(), TZ);
  const durations = new Map(demoServices.map((service) => [service.id, service]));
  let appointments = 0;

  for (const [index, appointment] of demoAppointments.entries()) {
    const service = durations.get(appointment.serviceId);
    const dateKey = addDaysToDateKey(todayKey, appointment.dayOffset);
    const startAt = tenantLocalDateTimeToUtc(dateKey, minutes(appointment.start), TZ);

    if (!service || !startAt) {
      throw new Error(`Invalid synthetic appointment #${index + 1}.`);
    }

    const customer = await prisma.customer.create({
      data: {
        tenantId: demo.id,
        firstName: "Cliente",
        lastName: `Sintético ${String(index + 1).padStart(2, "0")}`,
        phone: `+56 9 0000 00${String(index + 1).padStart(2, "0")}`,
        notes: "Dato ficticio de la demo.",
      },
    });

    await prisma.appointment.create({
      data: {
        tenantId: demo.id,
        customerId: customer.id,
        serviceId: service.id,
        professionalId: appointment.professionalId,
        startAt,
        endAt: new Date(startAt.getTime() + service.durationMinutes * 60 * 1000),
        durationMinutes: service.durationMinutes,
        priceAmount: service.priceAmount,
        currency: "CLP",
        status: "confirmed",
        notes: "Reserva sintética de la demo.",
      },
    });
    appointments += 1;
  }

  const counts = {
    tenants: await prisma.tenant.count(),
    services: await prisma.service.count(),
    professionals: await prisma.professional.count(),
    workingHours: await prisma.workingHour.count(),
    customers: await prisma.customer.count(),
    appointments: await prisma.appointment.count(),
  };

  console.log(`Seed day (tenant calendar): ${todayKey}. Synthetic appointments: ${appointments}.`);
  console.log(`DEMO_SEED_OK ${JSON.stringify(counts)}`);
}

main()
  .catch((error) => {
    console.error(error);
    process.exitCode = 1;
  })
  .finally(() => prisma.$disconnect());
