// ---------------------------------------------------------------------------
// Booking assistant — deterministic interpretation of a customer message
// ---------------------------------------------------------------------------
//
// Pure functions: no database, no network, no generative model. The message is
// read with fixed rules and matched against the catalogue of the tenant that
// the caller passes in. The result carries IDENTIFIERS taken from that
// catalogue, never free text to be executed.
//
// This is deliberate. Prices, durations, professionals and hours are answered
// from Booking Core data; a language model is not allowed to produce them. The
// only thing the rules decide is WHICH read-only query to run.
//
// Whatever these rules do not recognise is not guessed: it is handed to the
// documentary route, which answers with a cited source or abstains.
// ---------------------------------------------------------------------------

export type AssistantIntent =
  | "help"
  | "list_services"
  | "service_info"
  | "professionals"
  | "availability"
  | "choose_slot"
  | "mutation_request"
  | "none";

export type InterpretCatalog = {
  services: Array<{ id: string; name: string }>;
  professionals: Array<{ id: string; displayName: string }>;
};

export type Interpretation = {
  intent: AssistantIntent;
  asksPrice: boolean;
  asksDuration: boolean;
  serviceId: string | null;
  /** Several services fit the words equally well; none is chosen. */
  ambiguousServiceIds: string[];
  professionalId: string | null;
  /** Tenant-local calendar day, YYYY-MM-DD. */
  date: string | null;
  /** Inclusive lower bound of the start time, in minutes of the day. */
  fromMinute: number | null;
  /** Exclusive upper bound of the start time, in minutes of the day. */
  toMinute: number | null;
  /**
   * A specific time was named. More than one value when the words do not say
   * morning or afternoon ("las seis" → 06:00 and 18:00): the caller keeps the
   * one that really exists in the agenda.
   */
  exactMinutes: number[];
};

const MINUTES_PER_DAY = 24 * 60;

const HOUR_WORDS: Record<string, number> = {
  una: 1,
  dos: 2,
  tres: 3,
  cuatro: 4,
  cinco: 5,
  seis: 6,
  siete: 7,
  ocho: 8,
  nueve: 9,
  diez: 10,
  once: 11,
  doce: 12,
};

const WEEKDAYS: Record<string, number> = {
  domingo: 0,
  lunes: 1,
  martes: 2,
  miercoles: 3,
  jueves: 4,
  viernes: 5,
  sabado: 6,
};

const MONTHS: Record<string, number> = {
  enero: 1,
  febrero: 2,
  marzo: 3,
  abril: 4,
  mayo: 5,
  junio: 6,
  julio: 7,
  agosto: 8,
  septiembre: 9,
  setiembre: 9,
  octubre: 10,
  noviembre: 11,
  diciembre: 12,
};

/** Words of a service name that do not identify it on their own. */
const SERVICE_STOP_WORDS = new Set([
  "de",
  "del",
  "y",
  "con",
  "mas",
  "la",
  "el",
  "tradicional",
  "clasico",
  "clasica",
  "basico",
  "basica",
  "express",
  // Same word after the plural is trimmed by `singular`.
  "expres",
]);

/** Everyday words that name a service of the catalogue. */
const TOKEN_SYNONYMS: Record<string, string> = {
  pelo: "corte",
  cabello: "corte",
  cortar: "corte",
  cortarme: "corte",
  cortarse: "corte",
  afeitado: "barba",
  afeitar: "barba",
  afeitarme: "barba",
  cejas: "perfilado",
  ceja: "perfilado",
};

const pad2 = (value: number) => String(value).padStart(2, "0");

/** Lower case, no accents, only letters, digits and the separators of dates and times. */
export const normalizeText = (text: string): string =>
  text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9:/\-+ ]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

const singular = (token: string) =>
  token.length > 4 && token.endsWith("s") ? token.slice(0, -1) : token;

const tokenize = (normalized: string): string[] =>
  normalized
    .replace(/[+/\-:]/g, " ")
    .split(" ")
    .filter(Boolean)
    .map((token) => TOKEN_SYNONYMS[token] ?? token)
    .map(singular);

// ── Calendar helpers (pure, on YYYY-MM-DD keys) ─────────────────────────────

const parseKey = (dateKey: string) => {
  const [year, month, day] = dateKey.split("-").map(Number);
  return { year, month, day };
};

const toKey = (date: Date) =>
  [date.getUTCFullYear(), pad2(date.getUTCMonth() + 1), pad2(date.getUTCDate())].join("-");

const addDays = (dateKey: string, days: number) => {
  const { year, month, day } = parseKey(dateKey);
  return toKey(new Date(Date.UTC(year, month - 1, day + days)));
};

const weekdayOf = (dateKey: string) => {
  const { year, month, day } = parseKey(dateKey);
  return new Date(Date.UTC(year, month - 1, day)).getUTCDay();
};

const isRealDate = (year: number, month: number, day: number) => {
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year && date.getUTCMonth() + 1 === month && date.getUTCDate() === day;
};

/** Day and month without a year: this year, or the next one if it already passed. */
const resolveDayAndMonth = (day: number, month: number, todayKey: string): string | null => {
  const { year } = parseKey(todayKey);

  for (const candidateYear of [year, year + 1]) {
    if (isRealDate(candidateYear, month, day)) {
      const key = `${candidateYear}-${pad2(month)}-${pad2(day)}`;

      if (key >= todayKey) {
        return key;
      }
    }
  }

  return null;
};

// ── Times ──────────────────────────────────────────────────────────────────

type TimeRelation = "from" | "to" | "exact";

type ParsedTime = {
  relation: TimeRelation;
  /** One value, or two when morning/afternoon is not stated. */
  minutes: number[];
};

const HOUR_TOKEN = `(?:\\d{1,2}(?::\\d{2})?|${Object.keys(HOUR_WORDS).join("|")})`;

const TIME_PATTERN = new RegExp(
  [
    "(?:\\b(despues de|luego de|pasadas|pasada|a partir de|desde|antes de|hasta)\\s+)?",
    "(?:\\b(?:a|de|para)\\s+)?",
    "\\b(?:la|las)\\s+",
    `(${HOUR_TOKEN})`,
    "(?:\\s+y\\s+(media|cuarto|\\d{1,2}))?",
    "(?:\\s*(?:hrs|horas|hr|h)\\b)?",
    "(?:\\s+(?:de|en|por)\\s+la\\s+(manana|tarde|noche)\\b|\\s*(am|pm)\\b)?",
  ].join(""),
  "g",
);

/** A time written with a colon and no article: "17:30", "desde 17:30". */
const CLOCK_PATTERN =
  /(?:\b(despues de|luego de|a partir de|desde|antes de|hasta)\s+)?\b(\d{1,2}):(\d{2})\b(?:\s*(?:hrs|horas|hr|h)\b)?(?:\s*(am|pm)\b)?/g;

const relationOf = (word: string | undefined): TimeRelation => {
  if (!word) {
    return "exact";
  }

  return word === "antes de" || word === "hasta" ? "to" : "from";
};

const resolveHour = (
  hour: number,
  minute: number,
  qualifier: string | undefined,
  relation: TimeRelation,
): number[] => {
  if (hour > 23 || minute > 59) {
    return [];
  }

  const at = (value: number) => value * 60 + minute;

  if (qualifier === "tarde" || qualifier === "noche" || qualifier === "pm") {
    return [at(hour < 12 ? hour + 12 : hour)];
  }

  if (qualifier === "manana" || qualifier === "am") {
    return [at(hour === 12 && qualifier === "am" ? 0 : hour)];
  }

  if (hour === 0 || hour >= 12) {
    return [at(hour)];
  }

  // Morning or afternoon not stated. A bound ("después de las cinco") is read
  // with opening-hours sense; an exact time keeps both readings for the caller.
  if (relation !== "exact") {
    return [at(hour <= 7 ? hour + 12 : hour)];
  }

  return [at(hour), at(hour + 12)];
};

const extractTimes = (text: string): { times: ParsedTime[]; rest: string } => {
  const times: ParsedTime[] = [];

  let rest = text.replace(
    TIME_PATTERN,
    (_match, relationWord: string | undefined, hourToken: string, extra: string | undefined, dayPart: string | undefined, meridiem: string | undefined) => {
      const [hourText, minuteText] = hourToken.split(":");
      const hour = HOUR_WORDS[hourText] ?? Number(hourText);
      let minute = minuteText ? Number(minuteText) : 0;

      if (extra === "media") {
        minute = 30;
      } else if (extra === "cuarto") {
        minute = 15;
      } else if (extra) {
        minute = Number(extra);
      }

      const relation = relationOf(relationWord);
      const minutes = resolveHour(hour, minute, dayPart ?? meridiem, relation);

      if (minutes.length > 0) {
        times.push({ relation, minutes });
      }

      return " | ";
    },
  );

  rest = rest.replace(
    CLOCK_PATTERN,
    (_match, relationWord: string | undefined, hourText: string, minuteText: string, meridiem: string | undefined) => {
      const relation = relationOf(relationWord);
      const minutes = resolveHour(Number(hourText), Number(minuteText), meridiem, relation);

      if (minutes.length > 0) {
        times.push({ relation, minutes });
      }

      return " | ";
    },
  );

  return { times, rest };
};

const DAY_PARTS: Array<{ pattern: RegExp; from: number; to: number }> = [
  { pattern: /\b(?:por|en|de|a|durante)\s+la\s+manana\b|\btemprano\b/g, from: 0, to: 12 * 60 },
  { pattern: /\b(?:por|en|de|a|durante)\s+la\s+tarde\b/g, from: 12 * 60, to: 20 * 60 },
  { pattern: /\b(?:por|en|de|a|durante)\s+la\s+noche\b/g, from: 19 * 60, to: MINUTES_PER_DAY },
];

const extractDayPart = (text: string): { range: { from: number; to: number } | null; rest: string } => {
  let range: { from: number; to: number } | null = null;
  let rest = text;

  for (const part of DAY_PARTS) {
    if (part.pattern.test(rest)) {
      range = range ?? { from: part.from, to: part.to };
    }

    part.pattern.lastIndex = 0;
    rest = rest.replace(part.pattern, " | ");
  }

  return { range, rest };
};

// ── Dates ──────────────────────────────────────────────────────────────────

const extractDate = (text: string, todayKey: string): string | null => {
  const iso = text.match(/\b(\d{4})-(\d{2})-(\d{2})\b/);

  if (iso && isRealDate(Number(iso[1]), Number(iso[2]), Number(iso[3]))) {
    return `${iso[1]}-${iso[2]}-${iso[3]}`;
  }

  const dayMonth = text.match(new RegExp(`\\b(\\d{1,2})\\s+de\\s+(${Object.keys(MONTHS).join("|")})\\b`));

  if (dayMonth) {
    return resolveDayAndMonth(Number(dayMonth[1]), MONTHS[dayMonth[2]], todayKey);
  }

  const slashed = text.match(/\b(\d{1,2})\/(\d{1,2})\b/);

  if (slashed) {
    return resolveDayAndMonth(Number(slashed[1]), Number(slashed[2]), todayKey);
  }

  if (/\bpasado\s+manana\b/.test(text)) {
    return addDays(todayKey, 2);
  }

  if (/\bmanana\b/.test(text)) {
    return addDays(todayKey, 1);
  }

  if (/\b(hoy|ahora|esta tarde|esta noche)\b/.test(text)) {
    return todayKey;
  }

  for (const [name, weekday] of Object.entries(WEEKDAYS)) {
    if (new RegExp(`\\b${name}\\b`).test(text)) {
      const distance = (weekday - weekdayOf(todayKey) + 7) % 7;
      // "el próximo viernes" asked on a Friday means next week.
      const next = /\b(proximo|siguiente)\b/.test(text) && distance === 0 ? 7 : distance;

      return addDays(todayKey, next);
    }
  }

  return null;
};

// ── Catalogue matching ─────────────────────────────────────────────────────

const matchService = (
  tokens: Set<string>,
  services: InterpretCatalog["services"],
): { serviceId: string | null; ambiguous: string[] } => {
  let best: Array<{ id: string; required: number; total: number }> = [];

  for (const service of services) {
    const nameTokens = tokenize(normalizeText(service.name));
    const required = nameTokens.filter((token) => !SERVICE_STOP_WORDS.has(token));

    if (required.length === 0 || !required.every((token) => tokens.has(token))) {
      continue;
    }

    const candidate = {
      id: service.id,
      required: required.length,
      total: nameTokens.filter((token) => tokens.has(token)).length,
    };

    if (
      best.length === 0 ||
      candidate.required > best[0].required ||
      (candidate.required === best[0].required && candidate.total > best[0].total)
    ) {
      best = [candidate];
    } else if (candidate.required === best[0].required && candidate.total === best[0].total) {
      best.push(candidate);
    }
  }

  if (best.length === 1) {
    return { serviceId: best[0].id, ambiguous: [] };
  }

  return { serviceId: null, ambiguous: best.map((candidate) => candidate.id) };
};

const matchProfessional = (
  normalized: string,
  tokens: Set<string>,
  professionals: InterpretCatalog["professionals"],
): string | null => {
  const matches = professionals.filter((professional) => {
    const name = normalizeText(professional.displayName);
    const [firstName] = name.split(" ");

    return (
      (name.length >= 3 && normalized.includes(name)) ||
      (firstName !== undefined && firstName.length >= 3 && tokens.has(firstName))
    );
  });

  return matches.length === 1 ? matches[0].id : null;
};

// ── Intent ─────────────────────────────────────────────────────────────────

const MUTATION =
  /\b(reservame|agendame|confirmame|cancelame|anulame|reagendame|reprogramame)\b|\b(confirma|cancela|anula|elimina|borra|reagenda|reprograma|cambia|modifica|mueve)\s+(la|mi|esa|esta|mis|las)\s+(reserva|hora|cita|reservas|horas|citas)\b|\b(haz|hazme|toma|tomame|crea|creame|reserva|agenda)\s+(la|una|mi|esa|esta)\s+(reserva|hora|cita)\b|\b(quiero|necesito|puedes|podrias|ayudame a)\s+(cancelar|anular|cambiar|modificar|mover|reagendar|reprogramar|confirmar|eliminar)\s+(la|mi|una|esa|esta)\s+(reserva|hora|cita)\b/;
const PROCEDURAL =
  /\b(como|procedimiento|procedimientos|condiciones|politica|politicas|requisitos|reglas|que pasa si|que se exige|que exige|que verificaciones|privacidad)\b/;
const PRICE =
  /\b(cuanto (cuesta|cuestan|vale|valen|sale|salen|cobran|es|seria)|precio|precios|valor|valores|tarifa|tarifas|cuesta|cuestan)\b/;
const DURATION =
  /\b(cuanto (dura|duran|demora|demoran|se demora|se demoran|tarda|tardan|tiempo)|duracion|dura|duran|demora|minutos)\b/;
const SERVICES = /\b(servicio|servicios|catalogo|que ofrecen|que hacen)\b/;
const PROFESSIONALS =
  /\b(quien|quienes|profesional|profesionales|barbero|barberos|barbera|atenderme|atender|atiende|atienden)\b/;
const AVAILABILITY =
  /\b(hora|horas|horario|horarios|disponibilidad|disponible|disponibles|cupo|cupos|hay algo|tienen algo)\b/;
const WANT = /\b(quiero|quisiera|necesito|busco|me gustaria|prefiero|elijo|me quedo|tomo)\b/;
const HELP =
  /^(hola|buenas|buenos dias|buenas tardes|buenas noches|hey|que tal|ayuda|que puedes hacer|que sabes hacer|en que me ayudas)\b/;

/**
 * Reads a message against the catalogue of one tenant.
 *
 * @param todayKey Today in the tenant's calendar (YYYY-MM-DD).
 */
export const interpretMessage = (
  message: string,
  catalog: InterpretCatalog,
  todayKey: string,
): Interpretation => {
  const normalized = normalizeText(message);
  const tokens = new Set(tokenize(normalized));

  const { times, rest: withoutTimes } = extractTimes(normalized);
  const { range, rest: withoutDayParts } = extractDayPart(withoutTimes);
  const date = extractDate(withoutDayParts, todayKey);

  let fromMinute: number | null = range?.from ?? null;
  let toMinute: number | null = range?.to ?? null;
  let exactMinutes: number[] = [];

  for (const time of times) {
    if (time.relation === "from") {
      fromMinute = time.minutes[0];
      toMinute = range && range.to > time.minutes[0] ? range.to : null;
    } else if (time.relation === "to") {
      toMinute = time.minutes[0];
      fromMinute = range && range.from < time.minutes[0] ? range.from : null;
    } else if (exactMinutes.length === 0) {
      exactMinutes = range
        ? time.minutes.filter((minute) => minute >= range.from && minute < range.to)
        : time.minutes;

      if (exactMinutes.length === 0) {
        exactMinutes = time.minutes;
      }
    }
  }

  const service = matchService(tokens, catalog.services);
  const professionalId = matchProfessional(normalized, tokens, catalog.professionals);

  const asksPrice = PRICE.test(normalized);
  const asksDuration = DURATION.test(normalized);
  const hasTime = exactMinutes.length > 0 || fromMinute !== null || toMinute !== null;
  const hasDate = date !== null;
  const namesService = service.serviceId !== null || service.ambiguous.length > 0;

  let intent: AssistantIntent = "none";

  if (MUTATION.test(normalized)) {
    intent = "mutation_request";
  } else if (asksPrice || asksDuration) {
    intent = "service_info";
  } else if (PROCEDURAL.test(normalized) && !hasDate && !hasTime) {
    intent = "none";
  } else if (exactMinutes.length > 0) {
    intent = "choose_slot";
  } else if (PROFESSIONALS.test(normalized)) {
    intent = "professionals";
  } else if (SERVICES.test(normalized) && !hasDate && !hasTime) {
    intent = "list_services";
  } else if (AVAILABILITY.test(normalized) || hasDate || hasTime) {
    intent = "availability";
  } else if (namesService && WANT.test(normalized)) {
    intent = "availability";
  } else if (namesService && tokens.size <= 6) {
    intent = "service_info";
  } else if (professionalId !== null && tokens.size <= 6) {
    // A short follow-up that only names a professional ("con Bruno").
    intent = "availability";
  } else if (HELP.test(normalized) && tokens.size <= 6) {
    intent = "help";
  }

  return {
    intent,
    asksPrice,
    asksDuration,
    serviceId: service.serviceId,
    ambiguousServiceIds: service.ambiguous,
    professionalId,
    date,
    fromMinute,
    toMinute,
    exactMinutes,
  };
};

export const formatMinutes = (minute: number) => `${pad2(Math.floor(minute / 60))}:${pad2(minute % 60)}`;
