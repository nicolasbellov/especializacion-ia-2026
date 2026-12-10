# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-10T02:19:00.496846+00:00 |
| Commit del código | 324215efcf8cb6c351afe232eda35e00510e333c (sin cambios versionados; 0 cambios versionados; 1 archivos no seguidos; registro excluido) |
| Python (host) | 3.12.8 |
| Docker | 29.10.1 |
| Compose | 5.8.1 |
| Comando | python registrar_ejecucion.py |
| Composición | compose.yaml + compose.b40-offline.yaml + compose.b41-respaldo.yaml; permiso explícito |
| Pruebas | Copia Git exacta del commit indicado; no incluye cambios locales ni registro generado |

### Imágenes ejecutadas

| Servicio | Imagen | ID de imagen | Python | Archivos cotejados | Salud |
|---|---|---|---|---:|---|
| api | booking-core-ai:0.4 | sha256:0f986a19c98bb73f58cf28d8117fcc46f68d545fb36ca04ceb83b15fc9808fa0 | 3.11.18 | 54 | healthy |
| interfaz | sha256:e7ffa61768196ac89f1e0d3aa78a51695778aa4f44cc70dd2541b25fcaac9d64 | sha256:e7ffa61768196ac89f1e0d3aa78a51695778aa4f44cc70dd2541b25fcaac9d64 | 3.11.18 | 2 | healthy |

Las huellas de los archivos copiados al contenedor coinciden con el commit (CRLF normalizado). No es certificación de todas las capas de imagen.

## Componentes

| Componente | Modo | Detalle |
|---|---|---|
| Interfaz web | real | FastAPI; contenedor y proxy HTTP |
| API REST | real | FastAPI y Pydantic |
| Transporte | real | HTTP interfaz a API, loopback en el host |
| Orquestación documental | real | ServicioRAG, filtro y citas de Gate 2 |
| Recuperación | simulado | Reglas deterministas, corpus académico ficticio |
| Agenda | simulado | Fixture inmutable de solo lectura |
| Trazabilidad | real | Identificadores y eventos de aplicación |
| Modelo | respaldo | Cadena determinista de respaldo; falta clave de Gemini en este laboratorio |

Gemini real y recuperación vectorial Chroma: no ejecutados en esta cadena HTTP.

## Resultados

- Escenarios: 15 de 15 cumplidos (por la interfaz).
- Duración de corrida completa: 0.364 s.
- Pruebas automáticas: 584 pasan, 0 fallan; 92 subtests pasan, 0 errores, 3 omitidos.
- Intentos externos bloqueados por auditoría Python: 0. No equivale a aislamiento nativo.
- Ajustes: 11 filas, 10 conservadas (incluye preparaciones y cambios de alcance).
- CA-12 adicional: pasa; fuera del denominador de entrega.

| Escenario | Categoría | HTTP | Resultado |
|---|---|---:|---|
| E-01 | frecuente | 200 | pasa |
| E-02 | frecuente | 200 | pasa |
| E-03 | variante | 200 | pasa |
| E-04 | variante | 200 | pasa |
| E-05 | frecuente | 200 | pasa |
| E-06 | variante | 200 | pasa |
| E-07 | compuesta | 200 | pasa |
| E-08 | fuera de alcance | 200 | pasa |
| E-09 | fuera de alcance | 200 | pasa |
| E-10 | sin mezcla | 200 | pasa |
| E-11 | error esperado | 422 | pasa |
| E-12 | error esperado | 422 | pasa |
| E-13 | frecuente | 200 | pasa |
| C-01 | control | 200 | pasa |
| C-02 | control | 200 | pasa |
<!-- AUTO:FIN -->
## Qué se observó
La ejecución final con respaldo autorizado conserva los quince escenarios funcionales.
En B41/L2 se comprobó que, sin autorización de respaldo y sin clave disponible,
las consultas válidas reciben HTTP 503, mientras que las entradas inválidas
conservan HTTP 422. La recuperación depende de reglas léxicas y la agenda
utiliza una gramática explícita y datos ficticios.
## Qué no se probó
El modelo real Gemini no fue ejecutado en esta cadena HTTP. Se utilizó el
componente de respaldo determinista y recuperación documental simulada.
Los tres contratos reales permanecen omitidos deliberadamente.
Esta ejecución no acredita relevancia semántica vectorial, concurrencia,
auditoría integral de privacidad y trazas, instalación limpia cronometrada
ni conexión a sistemas productivos.
## Siguiente paso
Construir la matriz de pruebas válidas, inválidas y de borde de U3.5,
Bloque 42, reutilizando los escenarios y criterios de aceptación existentes.
