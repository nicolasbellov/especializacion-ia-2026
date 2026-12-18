// ---------------------------------------------------------------------------
// Booking Core AI demo — local database guard
// ---------------------------------------------------------------------------
//
// Every demo script that WRITES (seed, reset) calls this first. It refuses to
// continue unless DATABASE_URL points at the disposable local database of the
// demo: loopback host, the demo port and the demo database name. A production
// or preview connection string can never pass, whatever else is configured.
// ---------------------------------------------------------------------------

export const DEMO_DATABASE_NAME = "booking_core_ai_demo";
export const DEMO_DATABASE_PORT = "5544";
const LOOPBACK_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]", "::1"]);

export type LocalDemoDatabase = {
  host: string;
  port: string;
  database: string;
};

export const describeLocalDemoDatabase = (connectionString: string | undefined): LocalDemoDatabase => {
  if (!connectionString) {
    throw new Error("DATABASE_URL is not defined. The demo scripts only run against the local demo database.");
  }

  let url: URL;

  try {
    url = new URL(connectionString);
  } catch {
    throw new Error("DATABASE_URL is not a valid connection string.");
  }

  const host = url.hostname;
  const port = url.port || "5432";
  const database = decodeURIComponent(url.pathname.replace(/^\//, ""));

  if (!LOOPBACK_HOSTS.has(host)) {
    throw new Error(`Refusing to run: the database host is not local (${host}).`);
  }

  if (port !== DEMO_DATABASE_PORT) {
    throw new Error(`Refusing to run: the database port is ${port}, not the demo port ${DEMO_DATABASE_PORT}.`);
  }

  if (database !== DEMO_DATABASE_NAME) {
    throw new Error(`Refusing to run: the database is "${database}", not "${DEMO_DATABASE_NAME}".`);
  }

  if (url.searchParams.has("host") || url.searchParams.has("sslmode")) {
    throw new Error("Refusing to run: the connection string carries host or sslmode overrides.");
  }

  return { host, port, database };
};

export const assertLocalDemoDatabase = (): LocalDemoDatabase =>
  describeLocalDemoDatabase(process.env.DATABASE_URL);
