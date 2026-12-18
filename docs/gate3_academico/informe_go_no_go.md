# Informe GO / NO-GO de la entrega del Gate 3

Fecha: 18/12/2026 · Plazo de entrega: 19/12/2026

## Dictamen

**GO técnico, condicionado a tres actos que no son técnicos.** El release se instala desde un clon limpio, la demostración de la película se repite con una orden y los verificadores originales del Gate 3 dan sobre el release el mismo resultado que sobre el candidato certificado. Falta lo que solo pueden hacer las personas responsables:

| Condición | Quién | Estado |
|---|---|---|
| Publicar la rama `release/gate3-academico` y la etiqueta `gate3-academico-1.0` | Nicolás Bello, con la revisión de Dirección Técnica | Pendiente al emitir este informe |
| Repetir la instalación desde GitHub una vez publicado | Quien publique | Pendiente: la certificación se hizo sobre un clon del repositorio local |
| Aceptar la película (imagen, voz, ritmo) | Nicolás Bello y Dirección Técnica | Pendiente |

## Criterio de cierre

| Quien evalúa debe poder… | Estado | Evidencia |
|---|---|---|
| Obtener el repositorio en una versión identificable | Listo para publicar | Etiqueta `gate3-academico-1.0`; aplicación en `665c992` |
| Instalar e iniciar la aplicación | Cumple | Clon limpio → todo sano en 115 s: [certificacion.md](certificacion.md) |
| Repetir la demostración | Cumple | `docker compose run --rm verificar`: 39 comprobaciones, 0 diferencias |
| Consultar las evidencias | Cumple | Esta carpeta |
| Ver una película que corresponde a esa versión | Cumple | Tomas grabadas sobre un clon limpio de `665c992`: [pelicula/informe_verificacion_audiovisual.md](pelicula/informe_verificacion_audiovisual.md) |
| Conocer las limitaciones | Cumple | En la película (cierre), en el README del release y en [certificacion.md](certificacion.md) |

## Resultados

| Medición | Resultado sobre el release |
|---|---|
| Suite del Capstone | 806 aprobadas, 92 subtests, 3 omisiones intencionales |
| Verificador del Gate 3, con la rúbrica original | 96,8 de 100 · APRUEBA (autoevaluación automática, no aprobación académica) |
| Validaciones del asistente | 56 de interpretación y 47 de integración, 0 fallas |
| Verificador de la demostración | 3 pasos del Capstone y 9 interacciones del asistente, todo coincide |
| Secretos y datos reales | Verificador certificado: pasa · gitleaks: 0 hallazgos |
| Película | 7:58 · sincronía de voz 0,01 s · subtítulos 0,033 s · 48 de 48 pruebas |

## Riesgos que quedan

| Riesgo | Qué se hizo | Qué queda |
|---|---|---|
| Plataformas no probadas (Windows, Linux nativo, x86-64) | Sin rutas ni shell del sistema, fin de línea LF forzado, imágenes base multiplataforma, guía de errores frecuentes | Solo se verificó macOS sobre Apple Silicon |
| La primera construcción necesita internet | Declarado en los requisitos | Sin red no se puede construir |
| «Mañana» depende del día de la carga de datos | Los dos profesionales trabajan los siete días; `docker compose run --rm datos` restaura | Si el stack queda levantado de un día para otro, hay que restaurar: lo dice el README |
| Límite oficial de duración del video | La película no supera los ocho minutos de la defensa en vivo | El límite del video no consta en el repositorio |
| NC-3 pide demostración en vivo | Documentado el cambio de modalidad: [cambio_de_modalidad.md](cambio_de_modalidad.md) | Lo decide quien evalúa |

## Pendientes académicos que no cambian

CA-07, CA-09 y DEC-7 siguen pendientes y LIM-03 sigue vigente. La cadena real con Gemini no se ejecutó ni se acredita. Nada de esto se resolvió ni se ocultó en esta entrega.

## Alternativa preservada

El candidato certificado `daa03b4` no se modificó y sigue publicado. Si el release no se publicara, la entrega académica puede hacerse con el candidato original, y la integración V3 quedaría como evidencia complementaria en video.
