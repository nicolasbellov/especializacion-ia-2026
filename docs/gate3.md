# Informe del Gate 3

Autoevaluacion automatica del autor con la evidencia del
repositorio. No es la aprobacion academica del Gate: esa la decide
quien evalua, en la defensa.

Fecha: 2026-12-15
Modo: con Docker
Commit evaluado: bb16a78da742334dd4174e4a7cfaf732adae30a9 (sin cambios versionados)
Huella de la evidencia: 3d7f73f05b74
Puntaje: 96.8 de 100 (umbral 60)
Nota: 6.8 (escala 1 a 7; 60 puntos dan 4.0)
Resultado automatico: APRUEBA (puntaje de al menos 60 y ningun no compensable falla; autoevaluacion automatica, no aprobacion academica)

## Criterios

| ID | Criterio | Peso | Puntos | Evidencia |
|----|----------|------|--------|-----------|
| C1 | Problema, requerimientos y arquitectura | 10 | 9.3 | ficha 1/1, decisiones 6/7 |
| C2 | Funcionamiento end-to-end | 25 | 25.0 | frio 5/5, demo 9/9, stack 7/7, ejecucion 5/5 |
| C3 | Integracion IA, orquestacion y RAG | 15 | 15.0 | mitigaciones 17/17, ia 53/53 |
| C4 | Backend FastAPI y Docker | 15 | 15.0 | servicio 9/9, api_md 1/1, dockerfile 7/7, compose 7/7 |
| C5 | QA, pruebas y evaluacion de calidad | 10 | 10.0 | pytest 806/806, matriz 6/6, parciales 5/5 |
| C6 | Seguridad, riesgos y trazabilidad | 10 | 10.0 | riesgos 6/6, secretos 5/5, registro 6/6 |
| C7 | Documentacion tecnica | 5 | 2.5 | readme 8/8, transferencia 0/1 (humana, pendiente) |
| C8 | Demo y defensa tecnica | 10 | 10.0 | guion 9/9, demo 9/9, respaldo 9/9 |

## No compensables

| ID | Criterio | Estado |
|----|----------|--------|
| NC-1 | La solucion se ejecuta de punta a punta en el entorno contenerizado | cumple |
| NC-2 | El servicio expone endpoints funcionales y validados | cumple |
| NC-3 | La demo se ejecuta en vivo sobre la solucion construida, no sobre material grabado | lo confirma el evaluador |
| NC-4 | Sin credenciales ni datos reales en el repositorio ni en el corpus | cumple |

## Lo que confirma el evaluador

| ID | Que confirma |
|----|--------------|
| NC-3 | Que la demostracion corra en vivo, en la defensa. |
| NC-4 | Que los datos del corpus sean simulados. |

## Fuentes

PASA y FALLA son fuentes que se ejecutaron. OMITIDA no se ejecuto
porque necesita Docker. HUMANA PENDIENTE no la decide un programa
y cuenta 0 de 1 hasta que exista la evidencia.

| Fuente | Estado | Cumple | Primera causa |
|--------|--------|--------|---------------|
| ficha | PASA | 1 de 1 | - |
| decisiones | FALLA | 6 de 7 | DEC-7 transferencia -> BLOQUEADA: B45/L2 diferida; sin lector independiente ni observaciones |
| frio | PASA | 5 de 5 | - |
| demo | PASA | 9 de 9 | - |
| respaldo | PASA | 9 de 9 | - |
| mitigaciones | PASA | 17 de 17 | - |
| ia | PASA | 53 de 53 | - |
| servicio | PASA | 9 de 9 | - |
| api_md | PASA | 1 de 1 | - |
| dockerfile | PASA | 7 de 7 | - |
| pytest | PASA | 806 de 806 | - |
| matriz | PASA | 6 de 6 | - |
| parciales | PASA | 5 de 5 | - |
| riesgos | PASA | 6 de 6 | - |
| secretos | PASA | 5 de 5 | - |
| readme | PASA | 8 de 8 | - |
| guion | PASA | 9 de 9 | - |
| stack | PASA | 7 de 7 | - |
| compose | PASA | 7 de 7 | - |
| ejecucion | PASA | 5 de 5 | - |
| registro | PASA | 6 de 6 | - |
| transferencia | HUMANA PENDIENTE | 0 de 1 | la transferencia a un tercero (B45/L2) no se realizo: no hay lector independiente ni observaciones que verificar |

## Evidencia pendiente

- transferencia (humana, cuenta 0 de 1): la transferencia a un tercero (B45/L2) no se realizo: no hay lector independiente ni observaciones que verificar.
- DEC-7: decisiones y limitaciones contrastadas con las observaciones de un lector independiente (bloqueada hasta B45/L2).
- CA-07: diez consultas con Gemini real e indice cargado en menos de 20 segundos (exige consumir el proveedor; no se ejecuto).
- CA-09: revision humana de cada respuesta frente al corpus original.

## Entregables

| Entregable | Archivos |
|------------|----------|
| Codigo y contenedor | Dockerfile, compose.yaml, servicio/main.py |
| README tecnico | README.md |
| Matrices de prueba y riesgo | docs/matriz_pruebas.md, docs/matriz_riesgos.md |
| Demo en vivo | ensayo_demo.py, docs/demo_respaldo.md |
| Presentacion ejecutiva | docs/defensa.md |

## Lo que este informe no demuestra

- Que el Gate este aprobado: es una autoevaluacion automatica del autor; la aprobacion academica la decide quien evalua.
- Que la presentacion se haya construido: solo se mide el guion.
- Que el tiempo de la demo sea el de una persona real: es una estimacion con 130 palabras por minuto.
- Que los criterios no compensables sean los definitivos: son una propuesta del equipo de diseno instruccional que el validador debe confirmar.
- Lo que solo confirma el evaluador (ver la seccion anterior).
- Lo que viva en los contenedores, si el modo fue sin Docker.
- La cadena real con Gemini y Chroma: toda la evidencia es del modo offline, sin clave y sin llamar a ningun proveedor.
- La evidencia pendiente (ver la seccion de ese nombre).
