# Informe de verificación audiovisual — película del Gate 3

Película: `pelicula_gate3_final.mp4` · masterizada el 18/12/2026 · sha256 `8fb53ba9e6f9352afd5122b51d600286cfea3a09d5cd66a0d6e6de5cee1eca8e`

Todas las cifras de este informe están medidas sobre el archivo final y constan en `pelicula_gate3_final.json`. La aceptación visual y auditiva (naturalidad, ritmo, pronunciación) **está pendiente**: le corresponde a Nicolás Bello y a Dirección Técnica, y ninguna medición la reemplaza.

## 1. Resultado

| Comprobación | Medido | Exigido | Estado |
|---|---|---|---|
| Duración | 478,57 s (7:58) | 475 ± 25 s, y no más de 480 s | Cumple |
| Imagen | 1920×1080, 30 cuadros por segundo, H.264 | Lo mismo | Cumple |
| Sonido | AAC, 48 kHz, estéreo, normalizado a −16 LUFS | Lo mismo | Cumple |
| Sincronía de la voz | Peor desvío 0,01 s en 68 frases | 0,10 s | Cumple |
| Frases enteras en la pista final | Menor parecido 0,885; ningún corte | 0,80 | Cumple |
| Sincronía de los subtítulos con la voz | Peor desvío 0,033 s en 59 de 59 frases medidas | 0,15 s | Cumple |
| Subtítulos | 100, en `.srt` y `.vtt`; dicen exactamente el guion | — | Cumple |
| Pronunciación (reconocedor de voz local) | 98,7 % de las palabras; ninguna frase bajo 0,80 | 0,80 por frase | Cumple |
| Pruebas de la película | 48 de 48 | — | Cumple |
| Películas V1, V2 y V3 | Huellas idénticas a las certificadas | Sin cambios | Cumple |

Las tolerancias de sincronía son las certificadas para la película V2; no se relajaron.

## 2. A qué versión corresponde

| Dato | Valor |
|---|---|
| Rama | `release/gate3-academico` |
| Commit del clon grabado | `b4678f4aac8dabc74b459602562f5c9e1b987ab1` |
| Commit de la aplicación | `665c9922e11c9615a6f50f6a7a2e51f80ec27729` (el último que cambia `gate3_academico/`) |
| Estado del clon al empezar | Sin ningún archivo fuera de git |
| Plataforma | Docker Engine 29.5.2 sobre Linux (Ubuntu 24.04, arm64), Compose 5.8.1, Python 3.12.16, Chromium 160 sin ventana |

Los commits posteriores del release solo agregan documentación bajo `docs/`. Lo que se ejecuta en la película es lo que ejecuta quien clone la etiqueta `gate3-academico-1.0`.

## 3. Qué es real y qué agrega la postproducción

| En la película | Qué es |
|---|---|
| Terminal (repositorio, arranque, salud, cadena sin clave, pruebas, verificadores) | Cada orden se tecleó con eventos reales de teclado y **se ejecutó de verdad** en el clon. La salida es la del programa. Se ve en un visor de terminal propio, dentro del navegador que se graba: no es la aplicación Terminal del sistema. |
| Interfaz web del Capstone | La página real, manejada con el teclado. Petición y respuesta reales. |
| Agenda de Booking Core y asistente | La página real del release. Clics, rueda y tecleo con eventos reales; cada pregunta es una petición real. |
| Puntero sobre la agenda | **Dibujado en postproducción**, en las coordenadas reales del puntero automatizado. El navegador corre sin ventana y no tiene cursor del sistema. Se declara en la cabecera de la toma y en la ficha final. |
| Marcos, rótulos, títulos de paso, etiqueta de ruta, subtítulos | Postproducción. No tapan ni alteran la imagen de las aplicaciones. |
| Escenas de apertura, contexto, arquitectura, puente, resultados y cierre | Gráficas. Las cifras del release que muestran salen de la ficha de la toma, no están escritas en la escena. |
| Voz | Sintética, generada por IA en el equipo: `em_alex` de Kokoro-82M, es-419, velocidad 0,9. No imita a ninguna persona. Se declara en la ficha final. |

Ninguna respuesta se interceptó, se pregrabó ni se editó. Si una comprobación fallaba al grabar, el grabador abortaba y no escribía ningún video.

## 4. Cortes declarados

Las tomas entran a velocidad real. Lo único que se omite son esperas, y cada omisión de 2 s o más se avisa en pantalla («Corte · se omiten N s de espera»):

| Dónde | Qué se omite |
|---|---|
| Suite del Capstone (6:40) | 12 s de la ejecución de la suite, entre su lanzamiento y el final de su salida |
| Verificador del Gate 3 (6:53) | 131 s de la ejecución del verificador, entre la orden tecleada y el final de su salida |

El arranque con Docker Compose (12 s) y las pruebas del asistente se ven enteros. La toma del asistente (132,8 s) entra entera, sin recortes.

## 5. Qué comprobó el grabador antes de que la voz lo afirmara

| Tramo | Comprobado |
|---|---|
| Versión | Commit de la aplicación `665c992`, rama del release, sin cambios locales |
| Arranque | `docker compose up` terminó con código 0; cinco servicios sanos; la carga de datos terminó con código 0 |
| Capstone | Salud «ok» con modelo simulado · consulta HTTP 200, RESPONDIDA, fuente `03_reprogramacion.md` y traza · copia sin clave: HTTP 503, «falta la clave de Gemini» |
| Asistente | 9 de 9 pasos; 0 peticiones de escritura; 0 peticiones fuera del equipo; 7 reservas antes y 7 después |
| Pruebas | 56 + 47 validaciones, 0 fallas · verificador: 39 comprobaciones, 0 diferencias · suite: 806 aprobadas, 92 subtests, 3 omitidas · Gate: 96,8 de 100, APRUEBA, pendientes DEC-7, CA-07 y CA-09 |

Si la suite, las validaciones o el Gate hubieran dado una cifra distinta de la que dice la voz, la grabación se abortaba.

## 6. Observaciones

1. **Orden de grabación.** La toma del release se grabó primero y la del asistente después, sobre el mismo stack en ejecución. En la película, el asistente aparece antes que las pruebas.
2. **Una grabación descartada.** El primer intento pasó todas las comprobaciones, pero el grabador lo abortó por un 404 del icono de página (`/favicon.ico`), que la interfaz certificada no trae. Se dejó como única respuesta con error tolerada, anotada en la ficha, y se regrabó sobre un clon nuevo. En la toma aceptada el navegador no llegó a pedirlo.
3. **NC-4 en la ficha.** El verificador del Gate imprime dos renglones para NC-4 («PASA» y «EVALUA», porque además lo confirma quien evalúa). La ficha de la toma guardó solo el último. En pantalla se ven los dos (7:02).
4. **115 s y 61,5 s.** La escena de resultados muestra 115 s para el release (stack completo, construcción sin caché, medido en la certificación del 18/12/2026) y 61,5 s para el candidato (solo el Capstone, con la imagen base en caché, cifra histórica). Miden cosas distintas y la pantalla lo dice.
5. **Rama y etiqueta.** La película muestra la rama `release/gate3-academico` y la etiqueta `gate3-academico-1.0`. Supone que se publican con esos nombres.
6. **Duración.** El encargo inicial pedía entre seis y siete minutos. El encargo definitivo agregó el repositorio, el arranque real y las pruebas ejecutadas; la película quedó en 7:58, bajo los ocho minutos de la defensa en vivo, que es el único límite escrito en el repositorio. El límite oficial del video no consta.
7. **Limitaciones en pantalla.** El encargo definitivo pide mostrar limitaciones y evolución futura y mantener explícitos CA-07, CA-09 y DEC-7. Eso reemplaza la corrección anterior que pedía no mostrarlos. El cierre los nombra, junto con LIM-03.
8. **Datos reales del negocio.** No se incorporaron (horario, estacionamiento, venta de bebidas). La película declara que todo es sintético; la pregunta por el estacionamiento es justamente la que demuestra la abstención.
