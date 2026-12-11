# Cierre técnico B45/L1 — referencia API ejecutable

Fecha: 2026-12-11 (Chile). Repositorio: nicolasbellov/especializacion-ia-2026, rama feature/modulo-3-booking-core-ai.

Resumen documental de resultados observados en las salidas de consola aportadas por el estudiante; no sustituye los registros automáticos originales.

## Entregables y versiones

- Generador, peticiones y pruebas focales: cdd12f0ad8573cd3cf6f587beae1211a9aa73eba.
- Contrapruebas: 814a01631d8b39fc93e725e6a55bb951d8ca058d.
- Publicación del documento original y enlace README: e4eefc21913f2ee87e816a215b542326e404a9a7.
- Regla LF y certificación global final: 5a5d2dd1234c275357e5cba567743c43afed27de.
- Archivos: ejemplos_api.py, generar_api_md.py, docs/api.md, tests/parciales/test_api_md.py, verificar_contrapruebas_api_md.py, README.md y .gitattributes.

## Resultados observados

| Control | Resultado |
|---|---|
| OpenAPI | 0.4.0; GET /salud 200/500/503; POST /consulta 200/422/500/503 |
| Generación | 12 ejemplos ejecutados, exit 0; 0 intentos externos Python observados |
| Comprobación de vigencia | exit 0; 0 intentos externos Python observados |
| Focal | 12 passed en 11,42 s |
| M1 cambio de mensaje HTTP 404 | desfase exit 1; regeneración y comprobación exit 0 |
| M2 GET /version sin ejemplos | exit 1; documento conservado |
| M3 edición manual | desfase exit 1; regeneración byte a byte y comprobación exit 0 |
| Contrapruebas | 3/3; copias eliminadas; original y Git intactos |
| Integridad documento | 13480 bytes, 488 LF, 0 CRLF |
| SHA256 | d5f0a3e01bc84d3858ccfc0dcc3e60fad87944d78131c334e886c06522428ea4 |
| Blob HEAD, índice y archivo | 92049b43dc93fbc64db3ad0893cc29400f2361c2 |
| Contador | 11 fricciones, 9/9 secciones |
| README | 8/8; 10 secciones, 7 variables, 22 referencias de comandos, 34 rutas |
| Global offline | 674 passed, 3 skipped, 92 subtests passed en 92,52 s |
| JUnit | 677 casos, 0 fallos, 0 errores, 3 omitidos |
| Guardia Python | 0 intentos externos observados; exit pytest 0 |

## Incidencia de portabilidad

El checkout Windows convirtió LF a CRLF: 13968 bytes y SHA256 8ec109b641580b463b5892086d5a5ba6f2923eec7f75f2b1b90d15232b693774, aunque el blob Git se mantuvo correcto. Se agregó la regla /docs/api.md text eol=lf sin afectar otros archivos ni configuración global. checkout-index -f no modificó el archivo existente en esa ejecución. Se restauraron los bytes del objeto Git con Python verificando identidad antes de escribir; LF y SHA256 correctos. Git reportó M en docs/api.md sin diferencias de contenido; se verificó HEAD, índice y archivo sin filtros, y se ejecutó git add exclusivamente de ese archivo. El índice quedó igual a HEAD y el estado final no presentó cambios versionados. verificar_tuning.py sigue sin seguimiento. No se hizo commit local ni se intervino Docker.

## Alcance

Referencia de API principal con ejemplos ASGI TestClient; no proxy de interfaz, no HTTP externo real de Gemini/Chroma, no validación productiva. Se normaliza solo el sufijo UUID de trazas después de comprobar formato y correlación. Se documenta el 503 particular de salud, distinto del formato común de errores; no se cambia runtime. La guarda Python no equivale a aislamiento nativo. Tres omisiones reales declaradas; CA-07..11 y transferencia humana independiente pendientes. Tiempo efectivo no informado. Entrega institucional no confirmada. Siguiente lección B45/L2 (25359): prueba cruzada de transferencia con un compañero.
