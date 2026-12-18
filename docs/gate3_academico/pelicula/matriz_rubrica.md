# Matriz: escenas de la película ↔ pruebas ↔ criterios de la rúbrica

Película: `pelicula_gate3_final.mp4`, 7:58 (478.57 s). Corresponde al release académico, aplicación en el commit `665c992`. Los tiempos son los medidos en el archivo final.

La rúbrica es la original del Gate 3 (`rubrica_gate3.py`), sin modificar: ocho criterios que suman 100 % y cuatro no compensables. El puntaje que calcula el verificador es una autoevaluación automática, no una aprobación académica.

## 1. Por escena

| Escena | Minutos | Parte | Qué demuestra | Prueba, verificador u orden que lo respalda | Criterios |
|---|---|---|---|---|---|
| Apertura | 0:00 a 0:24 | Común | Qué es el proyecto y cómo se lee la película: dos partes con su color, ejecuciones reales grabadas, datos sintéticos. | — | C8 |
| Contexto y problema | 0:24 a 1:00 | Común | Quién es quién (Core Systems Lab, Booking Core, Aesthetic Barber), el problema y el requisito central: responder con su fuente o abstenerse. | `docs/ficha_diseno_funcional.md` (fuente `ficha` del verificador) | C1 |
| El repositorio y su arranque | 1:00 a 1:46 | Común | La versión entregada, el procedimiento del README y el arranque real con Docker Compose desde un clon limpio; los servicios quedan sanos. | `git log` y `git status` en el clon · `docker compose up -d --build --wait` · `docker compose ps` · certificación de instalación desde un clon limpio (115 s) · fuentes `readme`, `dockerfile`, `compose` y `frio` | C4, C7, C8 |
| Capstone certificado · Arquitectura | 1:46 a 2:34 | Capstone certificado | FastAPI con dos operaciones, dos contenedores, cuatro capas, RAG con cita; modo offline (extracto, sin modelo generativo) frente a la cadena real con ChromaDB y Gemini, implementada y no ejecutada. | Fuentes `servicio`, `ia`, `mitigaciones` y `decisiones` · `docs/api.md` · `docs/decisiones.md` | C1, C3, C4 |
| Capstone certificado · En ejecución | 2:34 a 2:58 | Capstone certificado | El Capstone corriendo: salud (modelo simulado), una consulta en su interfaz web con extracto, fuente y traza, y la copia en modo real sin clave que responde 503 en lugar de sustituir el modelo. | Pasos C1, C2 y C3 de `docker compose run --rm verificar` · fuentes `demo`, `stack`, `ejecucion` y `servicio` | C2, C4, C6, C8 |
| Integración experimental V3 | 2:58 a 3:22 | Integración experimental V3 | Dónde termina lo certificado y dónde empieza lo experimental: mismo servicio documental, sin cambios; no desplegada; fuera del candidato. | `git diff daa03b4` fuera de `gate3_academico/` y `docs/`: vacío | C1, C8 |
| Integración experimental V3 · La experiencia real | 3:22 a 5:35 | Integración experimental V3 | Nueve interacciones reales con el asistente dentro de la agenda: servicios, disponibilidad, precio, memoria, elección de hora, paso a la agenda sin reservar, respuesta documental con fuente, abstención y retención de una instrucción maliciosa, con traza. | Las 9 interacciones de `docker compose run --rm verificar` · `BOOKING_ASSISTANT` (47 validaciones) · `BOOKING_ASSISTANT_INTERPRETATION` (56 validaciones) · reservas antes y después de la toma: sin cambios | C2, C3, C6, C8 |
| Integración experimental V3 · Arquitectura y garantías | 5:35 a 6:11 | Integración experimental V3 | Intérprete de reglas sin modelo generativo, datos estructurados de solo lectura, preguntas documentales por FastAPI al RAG del Capstone; no crea ni modifica reservas, valida identificadores, no cruza datos entre negocios. | `BOOKING_ASSISTANT` (47 validaciones: solo lectura, aislamiento, identificadores, trazas) | C1, C3, C6 |
| Las pruebas, ejecutadas | 6:11 a 7:04 | Común | Las pruebas, ejecutadas en pantalla sobre el mismo stack: validaciones del asistente, verificador de la demostración, suite del Capstone y verificador del Gate 3. | `docker compose run --rm pruebas` (56 + 47, 0 fallas) · `docker compose run --rm verificar` (39 comprobaciones, 0 diferencias) · `verificar_suite_global.py` (806 aprobadas, 92 subtests, 3 omisiones) · `verificar_gate3.py --con-docker` (96,8 de 100, autoevaluación) | C2, C5, C6 |
| Resultados | 7:04 a 7:18 | Común | Lo medido sobre el release al lado de las cifras históricas del candidato, y la documentación que trae el repositorio. | Fichas de las tomas · `docs/gate3_academico/certificacion.md` · fuentes `pytest`, `matriz` y `readme` | C5, C7 |
| Cierre | 7:18 a 7:58 | Común | Limitaciones declaradas (modo offline, reglas, cadena real sin acreditar; CA-07, CA-09, DEC-7 y LIM-03 en pantalla), evolución futura, la decisión común y el aprendizaje. | Pendientes que imprime `verificar_gate3.py` · `docs/matriz_riesgos.md` · `docs/decisiones.md` | C1, C6, C8 |

## 2. Por criterio

| Criterio | Nombre | Peso | Escenas que lo muestran | Fuentes del verificador |
|---|---|---|---|---|
| C1 | Problema, requerimientos y arquitectura | 10 % | Contexto y problema · Capstone certificado · Arquitectura · Integración experimental V3 · Integración experimental V3 · Arquitectura y garantías · Cierre | `ficha`, `decisiones` |
| C2 | Funcionamiento end-to-end | 25 % | Capstone certificado · En ejecución · Integración experimental V3 · La experiencia real · Las pruebas, ejecutadas | `frio`, `demo`, `stack`, `ejecucion` |
| C3 | Integracion IA, orquestacion y RAG | 15 % | Capstone certificado · Arquitectura · Integración experimental V3 · La experiencia real · Integración experimental V3 · Arquitectura y garantías | `mitigaciones`, `ia` |
| C4 | Backend FastAPI y Docker | 15 % | El repositorio y su arranque · Capstone certificado · Arquitectura · Capstone certificado · En ejecución | `servicio`, `api_md`, `dockerfile`, `compose` |
| C5 | QA, pruebas y evaluacion de calidad | 10 % | Las pruebas, ejecutadas · Resultados | `pytest`, `matriz`, `parciales` |
| C6 | Seguridad, riesgos y trazabilidad | 10 % | Capstone certificado · En ejecución · Integración experimental V3 · La experiencia real · Integración experimental V3 · Arquitectura y garantías · Las pruebas, ejecutadas · Cierre | `riesgos`, `secretos`, `registro` |
| C7 | Documentacion tecnica | 5 % | El repositorio y su arranque · Resultados | `readme`, `transferencia` |
| C8 | Demo y defensa tecnica | 10 % | Apertura · El repositorio y su arranque · Capstone certificado · En ejecución · Integración experimental V3 · Integración experimental V3 · La experiencia real · Cierre | `guion`, `demo`, `respaldo` |

## 3. No compensables

| ID | Qué exige | Dónde se ve |
|---|---|---|
| NC-1 | La solucion se ejecuta de punta a punta en el entorno contenerizado | El repositorio y su arranque · Capstone certificado · En ejecución · Las pruebas, ejecutadas |
| NC-2 | El servicio expone endpoints funcionales y validados | Capstone certificado · En ejecución (salud y consulta, HTTP 200; sin clave, HTTP 503) |
| NC-3 | La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado | Lo confirma quien evalúa. La entrega pasó de defensa en vivo a video: ver `docs/gate3_academico/cambio_de_modalidad.md`. La película es una grabación de ejecuciones reales y se puede repetir con `docker compose run --rm verificar`. |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | Contexto y problema · Cierre (datos sintéticos, sin datos de Aesthetic Barber). El verificador `buscar_secretos.py` pasa; que el corpus sea simulado lo confirma quien evalúa. |

## 4. Lo que la película no acredita

| Código | Qué es | Estado |
|---|---|---|
| CA-07 | Diez consultas con Gemini real y el índice cargado, en menos de 20 segundos | Pendiente: no se ejecutó |
| CA-09 | Revisión humana de cada respuesta contra el corpus | Pendiente |
| DEC-7 | Decisiones y limitaciones contrastadas con un lector independiente | Pendiente |
| LIM-03 | El filtro documental no detecta una instrucción escrita con guiones entre las letras | Vigente |

La película los nombra en el cierre, y el verificador del Gate los imprime como pendientes en la escena de las pruebas.
