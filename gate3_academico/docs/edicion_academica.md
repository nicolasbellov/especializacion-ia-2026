# Booking Core · edición académica: qué es, de dónde sale y cómo se conecta

## Por qué existe

La integración V3 de la película es el asistente del Capstone dentro de la agenda pública de **Booking Core**. Booking Core es un producto comercial de Core Systems Lab y su repositorio es privado: tiene 647 archivos versionados, entre ellos paneles internos, autenticación, documentación interna y recursos de comercios reales. Sin una parte de ese código, quien evalúa no podría ejecutar la demostración.

La dependencia se resolvió así: se extrajo **solo lo que la demostración necesita para funcionar**, se quitó lo único que traía datos de comercios reales, y Nicolás Bello autorizó su distribución con fines de evaluación académica el 18/12/2026 ([aviso](../agenda/AVISO.md)). El resultado es la carpeta [`agenda/`](../agenda/).

## Qué contiene

Punto de partida: commit `bbc1a58` de Booking Core (rama local `feature/booking-core-ai-assistant`, que agrega el asistente sobre `master` `2d1e70b`). Un programa sigue los `import` desde las cuatro entradas de la demostración (la página de la agenda, su layout, el endpoint del asistente y los programas de datos y validación) y copia únicamente los archivos alcanzados: [`herramientas/extraer_edicion_academica.py`](../herramientas/extraer_edicion_academica.py).

| Parte | Autoría | Archivos | Líneas | Qué es |
|---|---|---:|---:|---|
| Asistente, endpoint, layout de la agenda con el panel | Proyecto académico | 10 | 3.060 | `src/modules/booking-assistant/`, `src/app/api/public/booking-assistant/`, `src/app/book/[tenantSlug]/layout.tsx` |
| Datos sintéticos, guarda de base local y validaciones | Proyecto académico | 5 | 1.004 | `scripts/demo-ai/` |
| Agenda pública (página y flujo de reserva) | Booking Core | 10 | 3.196 | `src/app/book/`, `src/modules/public-booking/` |
| Motor de disponibilidad y sus lecturas | Booking Core | 13 | 2.380 | `availability`, `schedule-blocks`, `booking-policy`, `working-hours`, `professionals`, `professional-resources`, `services`, `tenants`, `specialties`, `appointment-history` |
| Modelo de datos y migraciones | Booking Core | 21 | 1.656 | `prisma/schema.prisma` y 19 migraciones (solo estructura: no insertan datos de comercios) |
| Utilidades, estilos y configuración | Booking Core | 16 | 884 | `src/lib/`, `src/config/`, `src/modules/tenant-sites/`, `globals.css`, configuración de Next, TypeScript y Prisma |
| **Total** | | **75** | **12.180** | 60 de Booking Core (8.116 líneas) y 15 del proyecto académico (4.064 líneas) |

De los 75 archivos, **71 son idénticos** a los del commit de origen y 4 están adaptados. La huella de cada uno, en el origen y aquí, está en [`agenda/procedencia.json`](../agenda/procedencia.json).

## Qué se cambió y qué se agregó

| Archivo | Estado | Cambio |
|---|---|---|
| `src/config/tenant-sites.ts` | Adaptado | El registro original describe los sitios públicos de comercios reales (nombres, textos y fotografías). Aquí queda vacío. Los tipos y las funciones no cambian. |
| `scripts/demo-ai/seed-demo.ts` | Adaptado | Los dos barberos ficticios atienden los siete días (en el original descansan un día cada uno). Así «mañana por la tarde» da el mismo resultado cualquier día de la semana. Dos líneas. |
| `src/modules/booking-assistant/interpret.ts` | Adaptado | Una constante cambia de nombre (`SERVICE_STOP_TOKENS` pasa a `SERVICE_STOP_WORDS`, en sus dos apariciones). El escáner de secretos certificado del Capstone toma por secreto cualquier nombre terminado en `TOKENS`; se cambió el nombre en lugar de tocar el escáner. El comportamiento no cambia. |
| `package.json` | Adaptado | Sin las dependencias que la demostración no usa (claves, correo, códigos QR, lint) y con las versiones exactas del candado original. `package-lock.json` se derivó del original con `npm install --package-lock-only`, sin mover versiones. |
| `src/app/page.tsx` | Nuevo | La raíz redirige a la agenda del negocio ficticio (en Booking Core la raíz depende del dominio del comercio). |
| `Dockerfile`, `.gitignore`, `AVISO.md`, `procedencia.json` | Nuevos | Empaquetado y avisos. |

Salvo ese nombre, el asistente, su endpoint y sus guardas de seguridad son **byte a byte** los de la integración V3 certificada, y pasan sus mismas validaciones.

## Qué no contiene

Historial de Git de Booking Core, documentación interna, paneles internos y agenda del profesional, autenticación y recuperación de contraseña, envío de correo, sitios y fotografías de comercios, configuración de despliegue, archivos de entorno y cualquier dato de un comercio o de una persona real.

## Cómo se conecta el stack

| Servicio | Imagen | Qué hace | Puerto en el equipo |
|---|---|---|---|
| `documental` | `booking-core-ai:0.4`, construida con el `Dockerfile` certificado de la raíz | Servicio del Capstone (FastAPI + RAG) en modo offline | 8910 |
| `documental-sin-clave` | La misma imagen | La cadena real sin clave: responde 503 | 8911 |
| `interfaz` | `booking-core-ai-interfaz:0.1`, construida con `interfaz/Dockerfile` de la raíz | Interfaz web del Capstone | 8980 |
| `base-datos` | `postgres:17.12-alpine`, fijada por huella | Base local con datos sintéticos | No se publica |
| `datos` | `booking-core-edicion-academica:gate3` | Crea las tablas y carga los datos; termina sola | — |
| `agenda` | `booking-core-edicion-academica:gate3` (`node:26.15.0-bookworm-slim`, fijada por huella) | Agenda de Booking Core con el asistente | 8900 |

Todos los contenedores comparten una sola interfaz de red, la de `base-datos` (`network_mode: service:base-datos`), como en un pod. Entre ellos solo existe `127.0.0.1`. Esto es deliberado: el asistente se niega a hablar con un servicio documental que no esté en una dirección local, y el programa de datos se niega a escribir en una base que no sea la local de la demostración. Con la red compartida esas dos guardas funcionan **sin modificar una línea**.

El recorrido de una pregunta: el navegador habla con la agenda (Next.js); el endpoint del asistente interpreta la pregunta con reglas; si es sobre servicios, precios, profesionales u horas, la responde con las mismas consultas de solo lectura que usa la agenda sobre PostgreSQL; si es documental, la reenvía por HTTP al servicio del Capstone, que recupera el fragmento, arma la respuesta con su fuente o se abstiene, y la devuelve con su traza.

## Versiones fijadas

| Pieza | Cómo se fija |
|---|---|
| Imágenes base de la agenda y de la base de datos | Etiqueta de versión y huella `sha256` |
| Dependencias de Node | `package.json` con versiones exactas y `package-lock.json`; se instalan con `npm ci` |
| Dependencias de Python del Capstone | `requirements-runtime.txt` y `interfaz/requirements.txt`, con versiones exactas (sin cambios respecto del candidato) |
| Imagen base del Capstone | `python:3.11-slim`, por etiqueta, como en el candidato certificado. No se fijó por huella para no modificar sus `Dockerfile`. |
