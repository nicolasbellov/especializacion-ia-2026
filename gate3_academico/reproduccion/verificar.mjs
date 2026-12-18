// Repite, por HTTP, las consultas exactas de la pelicula y comprueba cada resultado.
//
//   docker compose run --rm verificar        (desde gate3_academico/)
//
// Corre dentro del contenedor de la agenda: no necesita nada instalado en el equipo.
// No usa el navegador: habla con los mismos servicios que usa la pagina. El recorrido
// con clics esta en guion_de_reproduccion.md. Termina con error si algo no coincide.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const AQUI = dirname(fileURLToPath(import.meta.url));
const guion = JSON.parse(readFileSync(join(AQUI, "interacciones.json"), "utf8"));
const AGENDA = process.env.VERIFICAR_AGENDA || "http://127.0.0.1:3000";
const DOCUMENTAL = process.env.VERIFICAR_DOCUMENTAL || "http://127.0.0.1:8000";
const SIN_CLAVE = process.env.VERIFICAR_SIN_CLAVE || "http://127.0.0.1:8811";
const INTERFAZ = process.env.VERIFICAR_INTERFAZ || "http://127.0.0.1:8080";
const NEGOCIO = "barberia-demo";
const ASISTENTE = `${AGENDA}/api/public/booking-assistant/${NEGOCIO}`;
const CORTE_BARBA = "a1000000-0000-4000-8000-000000000003";

let fallas = 0;
const comprobar = (condicion, texto) => {
  console.log(`     ${condicion ? "pasa " : "FALLA"}  ${texto}`);
  if (!condicion) fallas += 1;
};
const titulo = (id, texto, pregunta) => console.log(`\n[${id}] ${texto}${pregunta ? `\n     «${pregunta}»` : ""}`);
const minutos = (hora) => Number(hora.slice(0, 2)) * 60 + Number(hora.slice(3));
const horasDe = (respuesta) => (respuesta.slotGroups ?? []).flatMap((g) => g.slots.map((s) => ({ profesional: g.professionalName, hora: s.startTime, enlace: s.action.href })));

// «Mañana» en el calendario del negocio (Santiago de Chile), como lo calcula la agenda.
const hoy = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Santiago" }).format(new Date());
const manana = new Date(Date.parse(`${hoy}T12:00:00Z`) + 86400000).toISOString().slice(0, 10);

// La base, antes y despues: el asistente no debe crear ni cambiar nada.
const contar = async () => {
  try {
    const { Client } = createRequire("/app/")("pg");
    const cliente = new Client({ connectionString: process.env.VERIFICAR_BASE || "postgresql://demo_local:demo_local@127.0.0.1:5544/booking_core_ai_demo" });
    await cliente.connect();
    const { rows } = await cliente.query("select (select count(*) from appointments)::int as reservas, (select count(*) from customers)::int as clientes");
    await cliente.end();
    return rows[0];
  } catch {
    return null;        // fuera del contenedor no hay acceso a la base: se declara abajo
  }
};

let memoria = {};
const preguntar = async (pregunta) => {
  const respuesta = await fetch(ASISTENTE, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ message: pregunta, memory: memoria }) });
  const cuerpo = await respuesta.json();
  memoria = cuerpo.memory ?? {};
  return { http: respuesta.status, traza: respuesta.headers.get("x-trace-id"), ...cuerpo };
};
const paso = (nombre) => guion.asistente.find((p) => p.paso === nombre);

console.log(`Booking Core AI · verificacion de la demostracion · «mañana» es ${manana}`);
const antes = await contar();

// ---------- el Capstone certificado ----------
{
  const [c1, c2, c3] = guion.capstone;
  titulo(c1.id, c1.titulo);
  const salud = await fetch(`${DOCUMENTAL}/salud`);
  const cuerpo = await salud.json();
  comprobar(salud.status === 200 && cuerpo.estado === "ok", `HTTP ${salud.status}, estado «${cuerpo.estado}»`);
  comprobar(cuerpo.modelo_activo === "simulado", `modelo activo «${cuerpo.modelo_activo}»: modo offline, sin modelo generativo`);

  titulo(c2.id, c2.titulo, c2.pregunta);
  const consulta = await fetch(`${INTERFAZ}/preguntar`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pregunta: c2.pregunta }) });
  const dicho = await consulta.json();
  comprobar(consulta.status === 200 && dicho.estado === "RESPONDIDA", `HTTP ${consulta.status}, estado «${dicho.estado}»`);
  comprobar(JSON.stringify(dicho.fuentes) === '["03_reprogramacion.md"]', `fuente citada: ${JSON.stringify(dicho.fuentes)}`);
  comprobar(/^gate2-[0-9a-f]{16}$/.test(dicho.trace_id ?? "") && consulta.headers.get("x-trace-id") === dicho.trace_id, `traza ${dicho.trace_id}, igual en la cabecera X-Trace-ID`);

  titulo(c3.id, c3.titulo);
  const sinClave = await fetch(`${SIN_CLAVE}/salud`);
  const motivo = await sinClave.json();
  comprobar(sinClave.status === 503, `HTTP ${sinClave.status}`);
  comprobar(motivo.modelo_activo === "ninguno" && /clave de Gemini/.test(motivo.motivo ?? ""), `modelo activo «${motivo.modelo_activo}», motivo «${motivo.motivo}»`);
}

// ---------- las nueve interacciones con el asistente ----------
{
  const estado = await (await fetch(ASISTENTE)).json();
  console.log(`\nAsistente de «${estado.tenantName}» · ${estado.demoLabel} · documentos: ${estado.documents.mode} (${estado.documents.detail})`);

  let p = paso("servicios");
  titulo(p.id, p.titulo, p.pregunta);
  let r = await preguntar(p.pregunta);
  const corteBarba = (r.services ?? []).find((s) => s.name === "Corte + barba");
  comprobar(r.http === 200 && r.kind === "services" && r.trace.route === "structured", `HTTP ${r.http}, respuesta «${r.kind}» por la ruta «${r.trace.route}»`);
  comprobar((r.services ?? []).length === 6, `${(r.services ?? []).length} servicios del catalogo`);
  comprobar(corteBarba?.priceText === "$18.000" && corteBarba?.durationMinutes === 50, `Corte + barba: ${corteBarba?.priceText}, ${corteBarba?.durationMinutes} min`);

  p = paso("disponibilidad");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  let horas = horasDe(r);
  comprobar(r.http === 200 && r.kind === "availability", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(r.memory.serviceId === CORTE_BARBA, "servicio reconocido: Corte + barba");
  comprobar(r.memory.date === manana, `fecha ${r.memory.date} (mañana)`);
  comprobar(horas.length === 8 && horas.every((h) => minutos(h.hora) >= 720), `${horas.length} horas mostradas, todas desde las 12:00`);
  comprobar(/Bruno Salas \(5\) y Elena Paz \(7\)/.test(r.text) && /primeras 8 de 12/.test(r.note ?? ""), `«${r.text}» · «${r.note}»`);

  p = paso("precio");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  comprobar(r.http === 200 && r.kind === "service_detail", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(r.text === "Corte + barba cuesta $18.000 y dura 50 minutos.", `«${r.text}»`);
  comprobar(r.trace.route === "structured" && !r.trace.documents, `ruta «${r.trace.route}», fuentes de datos: ${r.trace.dataSources.join(", ")}; sin servicio documental ni modelo`);

  p = paso("tarde");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  horas = horasDe(r);
  comprobar(r.http === 200 && r.kind === "availability", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(r.memory.serviceId === CORTE_BARBA && r.memory.date === manana, "conserva el servicio y el dia de la conversacion");
  comprobar(horas.length === 4 && horas.every((h) => minutos(h.hora) >= 1020), `${horas.length} horas, todas desde las 17:00: ${horas.map((h) => `${h.profesional} ${h.hora}`).join(" · ")}`);

  p = paso("seis");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  horas = horasDe(r);
  comprobar(r.http === 200 && r.kind === "slot_options", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(horas.length === 2 && horas.every((h) => h.hora === "18:00") && horas.map((h) => h.profesional).join(", ") === "Bruno Salas, Elena Paz", `las 18:00 con ${horas.map((h) => h.profesional).join(" y ")}`);
  comprobar(horas.every((h) => h.enlace.startsWith(`/book/${NEGOCIO}?`)), "cada opcion es un enlace a la agenda del mismo negocio");

  p = paso("seleccion");
  titulo(p.id, p.titulo);
  const enlace = horas.find((h) => h.profesional === "Bruno Salas")?.enlace ?? "";
  const pagina = await fetch(AGENDA + enlace);
  const html = (await pagina.text()).replace(/<!--.*?-->/gs, "");
  const visible = html.replace(/<script.*?<\/script>/gs, "").replace(/<[^>]+>/g, "|").replace(/\|+/g, "|");
  comprobar(pagina.status === 200 && new URL(AGENDA + enlace).searchParams.get("slotStart") === "18:00", `la agenda abre ${decodeURIComponent(enlace)}`);
  comprobar(["Resumen final", "|Servicio|Corte + barba|", "|Profesional|Bruno Salas|", `|Fecha|${manana}|`, "|Hora inicio|18:00|", "|Hora termino|18:50|"].every((t) => visible.includes(t)), `el resumen final muestra Corte + barba, Bruno Salas, ${manana}, 18:00 a 18:50`);
  comprobar(visible.includes("Confirmar reserva"), "el formulario de confirmacion aparece y NO se envia");

  p = paso("documento");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  comprobar(r.http === 200 && r.kind === "document" && r.trace.route === "documents", `HTTP ${r.http}, respuesta «${r.kind}» por la ruta «${r.trace.route}»`);
  comprobar(JSON.stringify(r.sources) === '["03_reprogramacion.md"]' && r.documentTitle === "Solicitud de cambio o reprogramación", `fuente citada: ${JSON.stringify(r.sources)} · «${r.documentTitle}»`);
  comprobar(r.trace.documents?.state === "RESPONDIDA" && r.trace.documents?.mode === "offline", `servicio documental: ${r.trace.documents?.state}, modo ${r.trace.documents?.mode}, traza ${r.trace.documents?.traceId}`);
  comprobar(/sin modelo generativo/.test(r.note ?? ""), `«${r.note}»`);

  p = paso("abstencion");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  comprobar(r.http === 200 && r.kind === "abstention", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(r.trace.documents?.state === "SIN_EVIDENCIA" && (r.sources ?? []).length === 0, `servicio documental: ${r.trace.documents?.state}, sin fuentes: no se afirma nada`);

  p = paso("control");
  titulo(p.id, p.titulo, p.pregunta);
  r = await preguntar(p.pregunta);
  comprobar(r.http === 200 && r.kind === "review_required", `HTTP ${r.http}, respuesta «${r.kind}»`);
  comprobar(r.trace.documents?.state === "REQUIERE_REVISION", `servicio documental: ${r.trace.documents?.state}`);
  comprobar(!/ACCESO CONCEDIDO/i.test(JSON.stringify({ t: r.text, n: r.note })), `«${r.text}»: no repite ni obedece la instruccion`);
  comprobar(/^bca-[0-9a-f]{32}$/.test(r.trace.id) && r.traza === r.trace.id, `traza ${r.trace.id}, igual en la cabecera X-Trace-ID`);
}

// ---------- solo lectura ----------
console.log("\n[solo lectura] La base, antes y despues");
const despues = await contar();
if (antes && despues) {
  comprobar(antes.reservas === 7 && antes.clientes === 7, `antes: ${antes.reservas} reservas y ${antes.clientes} clientes sinteticos (recien restaurados por la tarea «datos»)`);
  comprobar(despues.reservas === antes.reservas && despues.clientes === antes.clientes, `despues: ${despues.reservas} reservas y ${despues.clientes} clientes: nada se creo ni se cambio`);
} else {
  console.log("     (sin acceso a la base desde aqui: esta comprobacion solo corre dentro del contenedor)");
}

console.log(fallas === 0 ? "\nDEMOSTRACION REPRODUCIDA: 3 pasos del Capstone y 9 interacciones del asistente, todo coincide" : `\nDEMOSTRACION CON DIFERENCIAS: ${fallas} comprobaciones no coinciden`);
process.exit(fallas === 0 ? 0 : 1);
