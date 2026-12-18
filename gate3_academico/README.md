# Booking Core AI · Release académico del Gate 3

Todo lo que muestra la película del Gate 3 se levanta desde esta carpeta con **Docker Compose**, en cualquier equipo, sin claves y sin conexión a servicios de producción:

- el **Capstone certificado** (servicio FastAPI con RAG y su interfaz web), sin cambios respecto del candidato `daa03b4`;
- la **integración experimental V3**: la agenda pública de Booking Core con el asistente integrado, sobre datos sintéticos.

Todo corre en **modo offline**: la recuperación es léxica y las respuestas documentales son extractos del documento citado. No interviene Gemini ni ningún modelo generativo, y no se consume ningún servicio de pago. La configuración opcional de Gemini está documentada aparte, en [docs/gemini_opcional.md](docs/gemini_opcional.md).

## 1. Requisitos

| Requisito | Detalle |
|---|---|
| Git | Cualquier versión reciente. |
| Docker con Compose v2 | Docker Desktop en Windows o macOS; Docker Engine con el complemento Compose en Linux. Se comprueba con `docker compose version`. |
| Internet durante la primera construcción | Para descargar imágenes base (Docker Hub), paquetes de Python (PyPI) y de Node (npm), y las tipografías de la agenda (Google Fonts). Después no se usa. |
| Puertos libres en `127.0.0.1` | 8900, 8910, 8911 y 8980. Se pueden cambiar: ver [errores frecuentes](docs/errores_frecuentes.md). |
| Espacio | Unos 3 GB para las imágenes. |

No hace falta instalar Python, Node ni PostgreSQL: todo corre dentro de los contenedores. No se monta ninguna carpeta del equipo y no se necesita ningún archivo `.env`.

## 2. Arranque

Los comandos son los mismos en PowerShell (Windows), Terminal (macOS) y cualquier shell de Linux.

```
git clone https://github.com/nicolasbellov/especializacion-ia-2026.git
cd especializacion-ia-2026
git checkout gate3-academico-1.0
cd gate3_academico
docker compose up -d --build --wait
```

La primera vez construye tres imágenes y tarda algunos minutos. Termina cuando todos los servicios están sanos. Para ver su estado:

```
docker compose ps -a
```

Resultado esperado: `agenda`, `base-datos`, `documental`, `documental-sin-clave` e `interfaz` en estado *healthy*, y `datos` terminado con código 0 (es la tarea que crea las tablas y carga los datos sintéticos).

| Qué abrir | Dirección |
|---|---|
| Agenda con el asistente (integración V3) | <http://127.0.0.1:8900> |
| Interfaz web del Capstone | <http://127.0.0.1:8980> |
| API del Capstone: salud y documentación interactiva | <http://127.0.0.1:8910/salud> · <http://127.0.0.1:8910/docs> |
| El mismo servicio pidiendo la cadena real sin clave (responde 503) | <http://127.0.0.1:8911/salud> |

## 3. Repetir la demostración de la película

**Con el navegador:** el [guion de reproducción](reproduccion/guion_de_reproduccion.md) trae los tres pasos del Capstone y las nueve interacciones con el asistente, con las consultas exactas de la película y lo que debe verse en cada una.

**De forma automática:** el mismo guion, repetido por HTTP y comprobado resultado por resultado.

```
docker compose run --rm verificar
```

Resultado esperado, en la última línea: `DEMOSTRACION REPRODUCIDA: 3 pasos del Capstone y 9 interacciones del asistente, todo coincide`.

Tanto `verificar` como `pruebas` vuelven a cargar antes los datos sintéticos (Compose ejecuta otra vez la tarea `datos`, de la que dependen): siempre parten de datos recién restaurados.

## 4. Pruebas

```
docker compose run --rm pruebas
```

Ejecuta las dos validaciones del asistente: la interpretación de las preguntas (sin base de datos) y el asistente completo contra la base local (datos del negocio, aislamiento entre negocios, solo lectura, fallos declarados). Resultado esperado: `BOOKING_ASSISTANT_INTERPRETATION: 56 PASS, 0 FAIL` y `BOOKING_ASSISTANT: 47 PASS, 0 FAIL`.

Las pruebas del Capstone (806 aprobadas, 92 subtests, 3 omisiones intencionales en el candidato `daa03b4`) y sus verificadores se ejecutan como indica el [README de la raíz](../README.md). Los resultados obtenidos sobre este release están en [la certificación](../docs/gate3_academico/certificacion.md).

## 5. Restaurar los datos de demostración

```
docker compose run --rm datos
```

Vacía la base local y vuelve a cargar los datos sintéticos. Antes de repetir la demostración con el navegador hay que hacerlo si se envió a mano el formulario de reserva, o si el stack lleva levantado desde un día anterior: «mañana» se calcula respecto del día de la última carga, en el calendario de Santiago de Chile. La tarea se niega a correr contra cualquier base que no sea la local de esta demostración.

Los datos son ficticios: dos negocios inventados (Barbería Demo y Spa Demo), ocho servicios, cuatro profesionales y siete reservas a nombre de «Cliente Sintético NN». No hay nombres, teléfonos ni correos de personas reales. El corpus documental es el del Capstone, también ficticio.

## 6. Detener

```
docker compose down          # detiene y elimina los contenedores; conserva los datos
docker compose down -v       # además borra el volumen de datos
```

Solo afecta al proyecto Compose `booking-core-ai-gate3`.

## 7. Qué hay en esta carpeta

| Ruta | Contenido |
|---|---|
| [compose.yaml](compose.yaml) | El stack completo: seis servicios, puertos solo en `127.0.0.1`, imágenes base fijadas por versión y huella. |
| [agenda/](agenda/) | Booking Core · edición académica: el subconjunto de Booking Core que la demostración necesita, con el asistente. Ver [docs/edicion_academica.md](docs/edicion_academica.md) y [agenda/AVISO.md](agenda/AVISO.md). |
| [reproduccion/](reproduccion/) | Guion de reproducción, su fuente (`interacciones.json`) y el verificador automático. |
| [docs/](docs/) | Cómo está armado el release, errores frecuentes y Gemini opcional. |
| [../docs/gate3_academico/](../docs/gate3_academico/) | Evidencias de esta entrega: certificación, auditoría de publicación, cambio de modalidad, informe GO/NO-GO y la película (guion definitivo, subtítulos, registro de medición, matriz de la rúbrica e informe de verificación audiovisual). |
| [herramientas/](herramientas/) | Cómo se armó la edición académica. No hace falta para evaluar. |

El resto del repositorio es el Capstone certificado: esta carpeta no modifica ninguno de sus archivos.

## 8. Plataformas

| Plataforma | Estado |
|---|---|
| macOS 27.3 en Apple Silicon, con Docker Engine 29.5.2 sobre una máquina virtual Linux (Ubuntu 24.04, arm64) y Compose 5.8.1 | **Verificada**: instalación desde un clon limpio, arranque, pruebas, verificación y restauración. |
| Linux nativo | No probada. El motor Docker de la verificación es Linux arm64, pero administrado desde macOS. |
| Windows con Docker Desktop (WSL 2) | No probada. Los comandos no usan shell ni rutas del sistema, y los archivos de esta carpeta se entregan siempre con fin de línea LF (`.gitattributes`). |
| Procesadores x86-64 (Intel o AMD) | No probada. Las imágenes base fijadas son multiplataforma. |

## 9. Lo que este release no es

- No es Booking Core: es un subconjunto para evaluación académica, sin paneles internos, autenticación, correo ni datos de comercios.
- No está desplegado ni conectado a producción. Aesthetic Barber es un negocio real que usa Booking Core, pero aquí no hay ningún dato suyo.
- El asistente entiende las preguntas con un **intérprete de reglas**, no con un modelo de lenguaje. Las respuestas documentales en modo offline son **extractos**, no texto generado.
- La cadena real del Capstone (ChromaDB y Gemini) está implementada, pero no se ejecutó ni se acredita aquí. Siguen pendientes CA-07, CA-09 y DEC-7, y sigue vigente LIM-03: ver [la certificación](../docs/gate3_academico/certificacion.md).
