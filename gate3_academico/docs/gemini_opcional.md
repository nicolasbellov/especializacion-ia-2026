# Configuración opcional de Gemini (cadena real)

**No hace falta para evaluar este release.** La película, el guion de reproducción y todas las pruebas corren en modo offline, sin clave y sin costo. Este documento existe para dejar separado y declarado qué haría falta para la cadena real, y qué no está acreditado.

## Qué está implementado

El servicio del Capstone (`servicio/`, en la raíz del repositorio) tiene dos cadenas:

| Cadena | Recuperación | Generación | Estado |
|---|---|---|---|
| Offline (por omisión) | Léxica, sobre el corpus ficticio | Simulada: un extracto del documento citado | Es la que se ejecuta y se certifica. |
| Real (opcional) | ChromaDB, con el índice vectorial académico | Gemini, por `langchain_google_genai` | Implementada. **No se ejecutó para este release y no está acreditada de extremo a extremo por HTTP.** |

El asistente de la agenda (integración V3) no usa ningún modelo en ninguno de los dos casos: interpreta las preguntas con reglas y solo reenvía las documentales al servicio del Capstone.

## Qué exige la cadena real

Según el código del servicio (`servicio/respaldo.py`, `servicio/logica.py`) y el README de la raíz:

1. `BOOKING_CORE_MODO=real`.
2. `GEMINI_API_KEY` con una clave propia, entregada solo por el entorno del proceso. Nunca se versiona. Su uso tiene costo según la tarifa del proveedor.
3. Un índice vectorial académico en `vectorstore/` (con `chroma.sqlite3` y `manifiesto_b24_l3.json`), creado con `python indexar_corpus.py`, que también usa la clave.
4. Opcional: `GEMINI_MODEL` para elegir el modelo.

Si falta la clave o el índice, el servicio **no sustituye el modelo**: responde HTTP 503 y explica el motivo, salvo que se autorice el respaldo en desarrollo (`PERMITIR_RESPALDO=1`). Eso es lo que muestra el servicio `documental-sin-clave` de este release, en <http://127.0.0.1:8911/salud>.

## Límite de este release

Las imágenes Docker no incluyen ningún índice vectorial (por diseño: `.dockerignore` lo excluye) y `compose.yaml` fija la clave vacía. Por eso, **dentro de este stack la cadena real no puede activarse solo con una clave**. Para ensayarla hay que seguir el procedimiento sin Docker del README de la raíz, con un entorno Python propio, y es responsabilidad de quien lo haga el consumo del proveedor.

## Pendientes que dependen de esto

- **CA-07:** diez consultas con Gemini real e índice cargado en menos de 20 segundos. Exige consumir el proveedor; no se ejecutó.
- **CA-09:** revisión humana de cada respuesta frente al corpus original.

Ambos siguen pendientes y así se declaran en `docs/gate3.md` y en la película.
