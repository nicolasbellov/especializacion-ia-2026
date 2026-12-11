# Registro de ejecución

<!-- AUTO:INICIO -->
## Ejecución

| Campo | Valor |
|---|---|
| Fecha (UTC) | 2026-12-11T19:29:43.440184+00:00 |
| Commit del código | 91afc3da0742b87737bdd2c356e076a4e5e929ad (sin cambios versionados; 0 cambios versionados; 2 archivos no seguidos; registro excluido) |
| Python (host) | 3.12.8 |
| Docker | 29.10.1 |
| Compose | 5.8.1 |
| Comando | python registrar_ejecucion.py |
| Composición | compose.yaml + compose.b40-offline.yaml |
| Pruebas | Copia Git exacta del commit indicado; no incluye cambios locales ni registro generado |

### Imágenes ejecutadas

| Servicio | Imagen | ID de imagen | Python | Archivos cotejados | Salud |
|---|---|---|---|---:|---|
| api | booking-core-ai:0.4 | sha256:9081ec1ec90a709c5976c29fa9317774c395cc3363c2f3b1c7a7df341098fe37 | 3.11.18 | 54 | healthy |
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
- Duración de corrida completa: 0.161 s.
- Pruebas automáticas: 604 pasan, 0 fallan; 92 subtests pasan, 0 errores, 3 omitidos.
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
La ejecución offline de B42/L3 conserva los quince escenarios de entrega, con
CA-12 adicional aprobado. La matriz propia pasó 15/15 también por HTTP local
en Docker. Se corrigió la equivalencia Unicode NFC/NFD en el recuperador
determinista; la regresión de abstención ante precio mixto se acreditó al nivel
de componente. Las tres mutaciones seleccionadas fueron detectadas y los
verificadores MAT, EJE y REG pasaron 6/6, 5/5 y 6/6 respectivamente.
En la ejecución histórica B41/L2 se utilizó respaldo autorizado; sin ese permiso
y sin prerrequisitos reales, las consultas válidas reciben HTTP 503 y las
entradas inválidas conservan HTTP 422. La ejecución actual es offline deliberada,
no respaldo. La recuperación sigue dependiendo de reglas léxicas y la agenda
utiliza una gramática explícita y datos ficticios.

## Qué no se probó
Gemini real y recuperación vectorial Chroma por HTTP no se ejecutaron.
Los tres contratos reales permanecen omitidos deliberadamente. Esta ejecución
no acredita CA-07 a CA-11, relevancia semántica vectorial, concurrencia real,
auditoría integral de privacidad y trazas, instalación limpia cronometrada ni
conexión a sistemas productivos. La auditoría Python no equivale a aislamiento
nativo de red. El cotejo de archivos de imagen no certifica todas sus capas.

## Siguiente paso
B43/L1: detectar y documentar alucinaciones sobre la solución académica;
continuar con las mitigaciones y la matriz de riesgos de U3.5 según el material
oficial. Mantener pendientes los criterios de aceptación reales y la entrega
institucional hasta disponer de evidencia.
