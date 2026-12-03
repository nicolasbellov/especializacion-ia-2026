# B36/L1 — Validación y errores comunes

Adaptación de Skillnest 23514 a Booking Core AI. No se agrega agenda, envíos ni dependencias.
API 0.2.0: cambio de contrato de error respecto a 0.1.0. Las respuestas exitosas conservan sus campos.
Pregunta estrictamente textual, normalizada por recorte antes de comprobar 1–2000 caracteres; se prohíben campos adicionales. El límite deriva de ServicioRAG, no del ejemplo de 500 caracteres. No es límite de bytes de transporte.

Formato: codigo, mensaje y campos (solo cuando corresponde). Los nombres y problemas de validación se obtienen de listas permitidas; no se copian input, ctx, msg, detail ni nombres de campos arbitrarios. 404 se prueba con ruta inexistente; no existe recurso con ID en esta versión. 405 conserva Allow. 200 SIN_EVIDENCIA sigue siendo resultado funcional. 500 genérico, tipo de excepción en registro seguro. /consulta documenta 200/422/500 y /salud 200/500; 404/405 de enrutamiento se explican globalmente.

La consigna muestra que un handler Exception por sí solo permite a Starlette relanzar la excepción a Uvicorn. Se conserva el middleware existente como frontera que convierte excepciones antes de enviar respuesta (no streaming). El handler genérico es respaldo; no se promete cobertura para fallos fuera del ciclo HTTP, streaming, startup ni logs de proveedores. Usar arranque sin access log crudo: python -m servicio.

Desde la raíz, .local/venv-capstone:
- python verificar_servicio.py (9 regresiones B35, adaptadas al contrato).
- python verificar_arranque_http.py (regresión de arranque).
- python verificar_errores.py (10 comprobaciones B36 TestClient).
- python verificar_errores_http.py (una comprobación integrada con Uvicorn TCP, 500 inyectado, 422/404/405, logs capturados y fixture efímero; no crea scripts temporales en el repositorio ni llama Gemini).

Abrir /docs para revisar ErrorRespuesta, campos y ejemplos. La prueba TCP acredita únicamente casos controlados de esta lección, no CA-08/10 completo. H4 y evaluación real pendientes.
