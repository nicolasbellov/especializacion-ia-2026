# B35/L3 — Exposición HTTP de Booking Core AI

Actividad Skillnest 23513. Desde la raíz, usar entorno integrado independiente .local/venv-capstone (Python 3.12), instalar requirements-servicio.txt. Conserva requirements.txt histórico de Gate2, incluido Pydantic 2.14.0; añade FastAPI 0.143.0, Uvicorn 0.46.0 y httpx2 2.13.0. El laboratorio B35 conserva los cuatro pines oficiales. La compatibilidad integrada queda pendiente de pip check y pruebas Windows.

## Arranque local

`python -m servicio` (127.0.0.1:8000, sin access log crudo). Alternativa de desarrollo: `python -m uvicorn servicio.main:app --host 127.0.0.1 --port 8000 --reload --no-access-log`.

Abrir /docs, /redoc, /openapi.json y probar POST /consulta. Por defecto BOOKING_CORE_MODO=offline: recuperador acotado al documento ficticio 03_reprogramacion.md y generador_ensayo de Gate2; otras consultas se abstienen. No es búsqueda semántica ni Gemini real. La salida modo indica el backend; simulado queda reservado para agenda H4. GET /salud no comprueba dependencias remotas.

Modo real opt-in BOOKING_CORE_MODO=real: inicialización perezosa, lectura del índice académico ya existente, sin indexar. No activar durante esta validación; falta probar integración real y abstenciones semánticas. No se utiliza backend productivo.

## Verificación

`python verificar_servicio.py`: DOC-1/2, CA-01/02 y CA-03/04 offline, TEC-1/2/3. Las dos comprobaciones de contenido son deterministas y no prueban calidad de Gemini. El resto de CA queda pendiente según H3-H5, y la validación integral de logs no se acredita con estos casos. TestClient no usa TCP. Revisar también Swagger UI manualmente con pregunta de ejemplo y precio real desconocido.

El middleware restringe metadatos HTTP y sanitiza excepciones iniciales; usar el arranque documentado sin access log crudo. No se ha acreditado CA-08. El manejador 422 no reproduce input; en B36 se ampliará tratamiento de errores. El servicio no implementa autenticación productiva.

La agenda ficticia sigue en H4. No se agrega endpoint de envíos ni se cambia la ficha. No se modifica ni reindexa el vectorstore.
