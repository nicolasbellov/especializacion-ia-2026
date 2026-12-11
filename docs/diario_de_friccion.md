# Diario de fricción del caso modelo — B44/L2

Fecha: 11/12/2026, Chile. Proyecto seguido: asistente-ajeno-b44, commit local 4b48634 (README mínimo); preparación de Booking Core AI en 19168ecc8655867c9835b9d89ba9f11a72129e16.
Fuente: salida PowerShell aportada por el estudiante. Tabla consolidada a partir de dicha salida y de la inspección del README mínimo y del código de la réplica; las necesidades del lector son inferencias documentales, no testimonios de una revisión ciega. Se usó una réplica B42, no el ZIP oficial, con recorrido guiado.

| Nº | Qué pasó | Qué faltaba | Sección |
|---|---|---|---|
| 1 | El listado mostró modelo_soporte.py, dos archivos de requisitos, test_soporte.py y archivos Docker sin guía en el README. | Identificar componentes y finalidad de cada archivo. | Estructura |
| 2 | El README solo indicaba docker compose up y la URL de Swagger; el laboratorio requirió Python 3.12.8 y un puerto loopback disponible. | Prerrequisitos, versiones y puertos, distinguiendo Python de Docker. | Requisitos |
| 3 | Tras crear un venv nuevo e instalar requirements.txt, pytest no existía; exit 1. | Comandos de instalación para desarrollo desde la raíz. | Instalación |
| 4 | Tras instalar pytest, la colección falló por falta de httpx2; exit 2. requirements-dev.txt resolvió ambas dependencias. | Diferenciar requisitos runtime y desarrollo; indicar el archivo correcto. | Instalación |
| 5 | El arranque Python se obtuvo del CMD del Dockerfile: uvicorn modelo_soporte:crear_app --factory; se usó loopback y puerto aislado. | Comando de arranque sin Docker y parámetros necesarios. | Cómo arrancar |
| 6 | GET /salud devolvió HTTP 200 con estado ok; el README solo nombraba /docs, no la comprobación ni el resultado esperado. | Comprobación de salud y significado del resultado. | Cómo comprobar |
| 7 | OpenAPI permitió descubrir /consultas; question produjo 422 y omitir Content-Type JSON también produjo 422. Con pregunta y JSON se obtuvo 200 y manual.pdf. | Operaciones y ejemplo copiable de petición válida con cabecera y campo. | Descripción |
| 8 | GET /envios/1001 devolvió 422; GET /envios/PED-1001 devolvió 200 con estado transito. | Formato del identificador y ejemplo válido. | Descripción |
| 9 | MP-08: preguntar cómo envío una reclamación devolvió HTTP 200 con plazo de envío y fuente manual.pdf. | Declarar la limitación de recuperación léxica y enlazar su evidencia. | Limitaciones |
| 10 | El README no explica por qué la réplica devuelve frases del manual; el código usa coincidencias léxicas sin modelo externo. | Decisión, justificación y costo de la simulación determinista. | Decisiones |
| 11 | Al reservar un puerto de prueba, el arranque Uvicorn falló con WinError 10048 y exit 1. | Diagnóstico de puerto ocupado y recuperación sin detener procesos ajenos. | Problemas frecuentes |

## Evidencia y alcance

- Windows, Python 3.12.8; entorno virtual nuevo, instalación con caché parcial y descarga de dependencias. No se ejecutó Docker ni la cadena Gemini.
- Tras instalar requirements-dev.txt: pip check sin dependencias rotas; 2 passed, 1 warning en 0,50 s. Advertencia deprecación de OpenTelemetry, no fallo.
- HTTP real en loopback: salud 200, OpenAPI 200, campo incorrecto 422, tipo de contenido incorrecto 422, consulta correcta 200, pedido inválido 422, pedido válido 200, MP-08 200 con respuesta impertinente. Conflicto de puerto aislado exit 1; procesos propios cerrados.
- La réplica no tiene .env.example ni lee variables de entorno; /salud solo devuelve estado ok. No se cuenta la fricción de configuración del ejemplo oficial. Tampoco se afirma haber observado el estado sin clave. Se conserva MP-08 de la réplica, no del Capstone.
- Configuración sigue siendo una sección requerida para Booking Core AI según B44/L1, aunque no se contabilice en este diario.
- Recuento confirmado en Windows sobre ae53d518b1c46d5ffa5add99e219b0deaba91195: 11 fricciones en 9 secciones; contador exit 0 (el bloque continuó tras comprobar el código). Control negativo sobre ../asistente-ajeno-b44/README.md: las nueve secciones faltantes identificadas y exit 1 observado. No se modifica todavía el README principal.
- El caso modelo quedó limpio; el proyecto original conservó su HEAD y únicamente verificar_tuning.py sin seguimiento. Las dos pruebas pertenecen al laboratorio hermano, no a la suite global de Booking Core AI.
- Los primeros intentos de contar el diario produjeron FileNotFoundError porque el documento todavía no se había consolidado; no constituyen el control negativo oficial. El error de pegado ite-Host no afectó el laboratorio.
