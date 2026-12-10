# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-10T00:51:19.295101+00:00 |
| Commit del código | ab406a1e479c6b6df0e4892d2a9552e85c5b6200 (sin cambios versionados; 0 cambios versionados; 1 archivos no seguidos; registro excluido) |
| Python (host) | 3.12.8 |
| Docker | 29.10.1 |
| Compose | 5.8.1 |
| Comando | python registrar_ejecucion.py |
| Composición | compose.yaml + compose.b40-offline.yaml; archivo de entorno académico B40 |
| Pruebas | Copia Git exacta del commit indicado; no incluye cambios locales ni registro generado |

### Imágenes ejecutadas

| Servicio | Imagen | ID de imagen | Python | Archivos cotejados | Salud |
|---|---|---|---|---:|---|
| api | booking-core-ai:0.3 | sha256:d1283f7852641af2159a047b26367d1b355ebd25856e0bdc1943494f9415e6cc | 3.11.18 | 53 | healthy |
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
| Modelo | simulado | generador_ensayo; sin invocación Gemini |
| Agenda | simulado | Fixture inmutable de solo lectura |
| Trazabilidad | real | Identificadores y eventos de aplicación |

Gemini real y recuperación vectorial Chroma: no ejecutados en esta cadena HTTP.

## Resultados

- Escenarios: 15 de 15 cumplidos (por la interfaz).
- Duración de corrida completa: 1.086 s.
- Pruebas automáticas: 564 pasan, 0 fallan; 92 subtests pasan, 0 errores, 0 omitidos.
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

En B40 se comprobó que un HTTP 200 y contenedores saludables no garantizan corrección funcional: el mutante de agenda publicó una franja ocupada y EJE-4 lo detectó. La recuperación offline depende de reglas léxicas y el acceso a la agenda exige una consulta ficticia explícita. Se preservaron los archivos originales después de los experimentos.

## Qué no se probó

Esta ejecución no acredita Gemini real, búsqueda semántica vectorial por HTTP, concurrencia, auditoría integral de privacidad y trazas, instalación limpia cronometrada ni conexión a sistemas productivos. La auditoría Python no equivale a una desconexión física.

## Siguiente paso

Revisar y declarar los componentes de respaldo según B41/L2, diferenciándolos de los simuladores de esta ejecución.
