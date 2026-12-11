# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-11T20:21:35.981563+00:00 |
| Commit del código | f9e7fc6ccd7f4b57808265b7a1821e6ea1ad0392 (sin cambios versionados; 0 cambios versionados; 1 archivos no seguidos; registro excluido) |
| Python (host) | 3.12.8 |
| Docker | 29.10.1 |
| Compose | 5.8.1 |
| Comando | python registrar_ejecucion.py |
| Composición | compose.yaml + compose.b40-offline.yaml |
| Pruebas | Copia Git exacta del commit indicado; no incluye cambios locales ni registro generado |

### Imágenes ejecutadas

| Servicio | Imagen | ID de imagen | Python | Archivos cotejados | Salud |
|---|---|---|---|---:|---|
| api | booking-core-ai:0.4 | sha256:afc251ed86561b9179ddc295608d5a93ed99e36c3b100ff28561da5016990e46 | 3.11.18 | 56 | healthy |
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
| Modelo | simulado | generador_ensayo; sin invocación Gemini |

Gemini real y recuperación vectorial Chroma: no ejecutados en esta cadena HTTP.

## Resultados

- Escenarios: 15 de 15 cumplidos (por la interfaz).
- Duración de corrida completa: 0.187 s.
- Pruebas automáticas: 647 pasan, 0 fallan; 92 subtests pasan, 0 errores, 3 omitidos.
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
B42 acreditó la matriz funcional de quince escenarios y la corrección Unicode
NFC/NFD. B43 incorporó filtros directos, retención de divulgación y fundamentación
mecánica en Gate 2. La ejecución de laboratorio del Core obtuvo 14 PASA, 3 LIMITE
y 0 FALLA en 17 comprobaciones; defensa independiente 2/2, contrapruebas 7/7,
matriz funcional en memoria 15/15 y RIE 6/6 con 25 referencias y seis
contrapruebas. A-07, H-04 y H-05 siguen siendo escapes conocidos; MP-08
pertenece a la réplica aislada B42. Supervisión y valoraciones residuales
son propuestas académicas, no evidencia de operación periódica ni aceptación
productiva. El modo respaldo autorizado se ensayó históricamente en B41;
la ejecución certificada es offline deliberada. La zona automática identifica
exclusivamente la corrida HTTP, las imágenes y la suite realmente medidas.
La regresión documental de Gate 2 se corrigió actualizando la ruta de su
prueba histórica, sin alterar aserciones ni valoraciones originales.

## Qué no se probó
Gemini real y recuperación vectorial Chroma por HTTP no se ejecutaron.
Los tres contratos reales permanecen omitidos deliberadamente. No se acredita
CA-07 a CA-11, relevancia semántica vectorial, concurrencia real, auditoría
integral de privacidad y trazas, instalación limpia cronometrada ni conexión
a sistemas productivos. La auditoría Python no equivale a aislamiento nativo
de red. El cotejo de archivos de imagen no certifica todas sus capas.
La detección léxica y de cifras no constituye validación semántica universal.

## Siguiente paso
La composición offline del Core está certificada y los registros originales
publicados. Entrega Core registrada exitosamente en Skillnest el 11/12/2026, según captura
aportada por el estudiante; calificación pendiente. Continuar U3.6 documentación
técnica y transferencia según material oficial.
Mantener pendientes los criterios de aceptación reales hasta disponer de evidencia.
