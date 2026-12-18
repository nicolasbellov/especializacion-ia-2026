# Certificación del release académico del Gate 3

Este documento informa lo que se midió **sobre el release académico** (rama `release/gate3-academico`, aplicación en el commit `665c992`). No reutiliza las cifras del candidato certificado `daa03b4`: cuando una cifra coincide, es porque se volvió a medir y dio lo mismo. Los resultados históricos del candidato siguen en [../gate3.md](../gate3.md) y en el [README de la raíz](../../README.md), sin cambios.

Todo lo que sigue es una **autoevaluación automática del autor**. No es una aprobación académica: esa la decide quien evalúa.

## 1. Qué versión se certificó

| Dato | Valor |
|---|---|
| Repositorio | `github.com/nicolasbellov/especializacion-ia-2026` |
| Rama | `release/gate3-academico` |
| Etiqueta de la entrega | `gate3-academico-1.0` |
| Commit de la aplicación | `665c9922e11c9615a6f50f6a7a2e51f80ec27729`: el último que cambia algo fuera de `docs/` |
| Base | Candidato certificado `daa03b426d3d66f1a253c62424545157e42d234f`, sin modificar |
| Qué agrega la aplicación | Solo la carpeta `gate3_academico/`. Ningún archivo del Capstone cambia. |
| Commits posteriores | Solo documentación bajo `docs/`: el registro de ejecución regenerado y esta carpeta de evidencias. |

Se comprueba con `git diff --stat daa03b4 gate3-academico-1.0 -- . ':(exclude)gate3_academico' ':(exclude)docs'`, que no devuelve nada.

## 2. Instalación desde un clon limpio

Medida el 18/12/2026 sobre un clon nuevo de la rama, sin ningún archivo local fuera de git (`git status --porcelain --ignored` vacío) y sin archivo `.env`.

| Paso | Resultado |
|---|---|
| `docker compose build --no-cache` | 102 s. Tres imágenes construidas sin caché de construcción. |
| `docker compose up -d --wait` | 12 s hasta que los cinco servicios quedan sanos y la carga de datos termina con código 0. |
| **Desde el clon hasta todo sano** | **115 s** |
| `docker compose run --rm verificar` | `DEMOSTRACION REPRODUCIDA: 3 pasos del Capstone y 9 interacciones del asistente, todo coincide` |
| `docker compose run --rm pruebas` | `BOOKING_ASSISTANT_INTERPRETATION: 56 PASS, 0 FAIL` y `BOOKING_ASSISTANT: 47 PASS, 0 FAIL` |
| `docker compose run --rm datos` | `DEMO_SEED_OK`: 2 negocios, 8 servicios, 4 profesionales, 7 clientes y 7 reservas, todos sintéticos |
| Puertos publicados | Solo en `127.0.0.1`: 8900, 8910, 8911 y 8980 |
| Archivos nuevos en el clon al terminar | Ninguno |

Alcance de la medición, para no leer más de lo que dice:

- Las imágenes base (`node`, `postgres`, `python`) ya estaban descargadas en el equipo. Con descarga, el tiempo depende de la red.
- El clon se tomó del repositorio local, porque al certificar la rama todavía no estaba publicada. El contenido es el mismo que se publica; la comprobación desde GitHub queda como paso de la publicación.
- Los 61,5 s del candidato `daa03b4` miden otra cosa (solo el Capstone, dos servicios, con la imagen base en caché) y no se comparan con estos 115 s.

El registro completo está en [registros/clon_limpio.txt](registros/clon_limpio.txt).

## 3. Verificadores originales del Gate 3, sobre el release

Son los programas del Capstone, sin modificar, ejecutados sobre un clon del release.

| Verificador | Resultado sobre el release | Candidato `daa03b4` (histórico) |
|---|---|---|
| `verificar_suite_global.py` | 806 aprobadas, 3 omitidas, 92 subtests · `SUITE GLOBAL OFFLINE: APROBADA` | 806 · 3 · 92 |
| `registrar_ejecucion.py` | Registro regenerado sobre `665c992`: 15 de 15 escenarios | Registro sobre el candidato |
| `buscar_secretos.py` | SEC-1 a SEC-4 pasan | Pasan |
| `verificar_gate3.py --con-docker` | **96,8 de 100 · APRUEBA** (autoevaluación automática) | 96,8 de 100 · APRUEBA |

El informe que escribe el propio verificador sobre el release está en [gate3_release.md](gate3_release.md), y las salidas completas en [registros/](registros/). El informe histórico del candidato, [../gate3.md](../gate3.md), no se tocó.

La rúbrica no se modificó: mismos criterios, mismos pesos y mismos no compensables.

## 4. Pruebas propias del release

| Prueba | Qué comprueba | Resultado |
|---|---|---|
| Interpretación del asistente | Que el intérprete de reglas entiende cada tipo de pregunta | 56 de 56 |
| Integración del asistente | Rutas, memoria, aislamiento entre negocios, solo lectura, abstención, retención de instrucciones maliciosas y trazas | 47 de 47 |
| Verificador de la demostración | Las tres operaciones del Capstone y las nueve interacciones del asistente que muestra la película, con su resultado esperado | 39 comprobaciones, 0 diferencias |

Las preguntas exactas y lo que debe responder cada una están en el [guion de reproducción](../../gate3_academico/reproduccion/guion_de_reproduccion.md).

## 5. Pendientes y limitaciones que siguen vigentes

| Código | Qué es | Estado |
|---|---|---|
| CA-07 | Diez consultas con Gemini real y el índice cargado, en menos de 20 segundos | **Pendiente.** Exige consumir el proveedor; no se ejecutó. |
| CA-09 | Revisión humana de cada respuesta contra el corpus | **Pendiente.** |
| DEC-7 | Decisiones y limitaciones contrastadas con un lector independiente | **Pendiente.** La fuente `decisiones` queda en 6 de 7. |
| LIM-03 | El filtro de seguridad documental no detecta una instrucción escrita con guiones entre las letras | **Vigente.** |
| NC-3 | La rúbrica pide una demostración en vivo | Lo confirma quien evalúa. Ver [cambio_de_modalidad.md](cambio_de_modalidad.md). |
| C7 | Transferencia a un tercero (evaluación humana) | 0 de 1: por eso C7 suma 2,5 de 5. |

Además:

- Todo se ejecutó en **modo offline**. La cadena real del Capstone (ChromaDB para recuperar y Gemini para generar) está implementada, pero no se ejecutó ni se acredita en esta entrega.
- El asistente de la V3 entiende las preguntas con un **intérprete de reglas**, no con un modelo de lenguaje. Las respuestas documentales son **extractos** del documento citado, no texto generado.
- La integración V3 es experimental: no está desplegada y no forma parte del candidato certificado.

## 6. Plataformas

| Plataforma | Estado |
|---|---|
| macOS 27.3 en Apple Silicon · Docker Engine 29.5.2 sobre Linux (Ubuntu 24.04, arm64) · Compose 5.8.1 | **Verificada** |
| Linux nativo | No probada |
| Windows con Docker Desktop (WSL 2) | No probada |
| Procesadores x86-64 | No probada |

Los verificadores del Capstone corrieron con Python 3.12.16.
