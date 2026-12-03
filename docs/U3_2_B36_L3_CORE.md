# U3.2 — Core B36/L3: pruebas válidas e inválidas

Consigna Skillnest 23516. Mismos 15 casos de B36/L2 (4 V, 11 I), descripciones enlazadas con CA-01/02/03/04, sin cambiar expectativas ni ejecutar_caso. API 0.2.0, modo offline. No hay recurso con identificador todavía: 404 de ruta, 405 de método y 422 de datos. CA-03/04 solo offline. No se crea agenda ni se llama Gemini.

Manifiesto integrado requirements-servicio.txt incluye requirements.txt histórico (Pydantic 2.14.0 ya validado) y FastAPI 0.143.0, Uvicorn 0.46.0, HTTPX2 2.13.0, pytest 9.1.1. Adaptación deliberada del requisito del curso (Pydantic 2.13.3 y cinco pines en requirements.txt): no alterar el entorno histórico de Gate2; pin exacto de pytest en el manifiesto integrado, compatible por rango con el raíz. Verificar instalación y pip check. Usar .local/venv-capstone.

Desde raíz, modo offline:
- python -m pytest -q tests/test_api.py (solo suite Core; otros tests históricos viven en raíz).
- python verificar_core_negativo.py (cobertura incompleta bloqueada antes de red/escritura; pytest mutado aislado detecta I-02/I-03 con exit 1, 13/15; no modifica API).
- python -m uvicorn servicio.main:app --host 127.0.0.1 --port 8001 --no-access-log (en otra terminal, previa verificación de puerto; no matar procesos ajenos).
- python cliente_externo.py http://127.0.0.1:8001
- python verificar_cliente_negativo.py (misma regresión sintética compartida con pytest y conexión rechazada).
- python registrar_pruebas.py http://127.0.0.1:8001 (cobertura, preflight salud/versión, ejecución TCP, registro real en docs/registro_pruebas.md, una fila por caso).
- Revisar /docs y Try it out, repetir curl.exe para salud/consulta válida/vacía con la API 0.2.0.
- Revisar registro generado, fecha local con offset, revisión de suite y SHA-256 de casos.py, 15 filas PASA. No editar resultados a mano. Si falla, resolver y regenerar. Commit explícito del registro verificado y push a rama académica, entregar enlace del commit según plataforma.

No contar la ejecución de la misma matriz desde dos transportes como 30 escenarios únicos. Los controles negativos usan middleware de prueba común aislado; no retirar la validación Pydantic/Gate2 real. El registro no se crea hasta que exista ejecución local real; preflight no garantiza backend offline, iniciar explícitamente en ese modo. No incluir cuerpos de respuesta ni credenciales. El registro se sobrescribe tras ejecución completa, incluso si hay fallos; ante fallo previo no sustituye el registro existente. No entregar un registro anterior tras un fallo. No se acredita Gate 3 ni CA-08/10 integral.
