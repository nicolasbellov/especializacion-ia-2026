# Registro de pruebas de la API

Fecha: 2026-12-02T22:49:45-03:00

Servicio probado: Booking Core AI 0.2.0 — http://127.0.0.1:8001 (cliente: httpx2, escenario offline)

Revision local de la suite: `fdfdc76397e685ef5643dd8bbb67c1f127cd5247`

SHA-256 de casos.py: `8bab935529aeb50d393811964d1c9b9ba8d0374cc447cec3f273b6507e60b23c`

Resultado: 15 de 15 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01/CA-03: consulta fundamentada offline | POST /consulta {"pregunta": "¿Qué verificaciones y conf... | 200 | 200 | PASA |
| V-02 | CA-04: precio sin evidencia offline | POST /consulta {"pregunta": "¿Cuál es el precio vigente... | 200 | 200 | PASA |
| V-03 | consulta con espacios exteriores | POST /consulta {"pregunta": "  ¿Qué verificaciones y co... | 200 | 200 | PASA |
| V-04 | salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta pregunta | POST /consulta {} | 422 | 422 | PASA |
| I-02 | CA-02: pregunta vacia | POST /consulta {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | Complemento CA-02: pregunta solo espacios | POST /consulta {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | 2001 caracteres | POST /consulta {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | tipo incorrecto | POST /consulta {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | JSON malformado | POST /consulta {"pregunta":  | 422 | 422 | PASA |
| I-07 | campo adicional | POST /consulta {"pregunta": "hola", "extra": "fixture"} | 422 | 422 | PASA |
| I-08 | cuerpo no objeto | POST /consulta ["hola"] | 422 | 422 | PASA |
| I-09 | metodo no permitido | GET /consulta | 405 | 405 | PASA |
| I-10 | ruta inexistente | GET /ruta-inexistente | 404 | 404 | PASA |
| I-11 | Content-Type de formulario | POST /consulta {"pregunta":"hola"} [application/x-www-form-urlencoded] | 422 | 422 | PASA |

Alcance: pruebas HTTP del contrato académico con datos ficticios. No acredita aceptación semántica con Gemini ni seguridad integral.
