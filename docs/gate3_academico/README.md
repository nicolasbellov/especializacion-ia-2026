# Evidencias del release académico del Gate 3

Esta carpeta reúne lo que respalda la entrega del Gate 3 de Booking Core AI. Para instalar y ejecutar la aplicación, el punto de partida es el [README del release](../../gate3_academico/README.md).

| Documento | Para qué sirve |
|---|---|
| [certificacion.md](certificacion.md) | Qué versión se entrega, la instalación desde un clon limpio y los resultados de los verificadores originales del Gate 3 sobre este release. Pendientes y limitaciones vigentes. |
| [gate3_release.md](gate3_release.md) | El informe que escribe `verificar_gate3.py` al ejecutarse sobre este release. El del candidato `daa03b4` sigue en [../gate3.md](../gate3.md). |
| [cambio_de_modalidad.md](cambio_de_modalidad.md) | La evaluación pasó de defensa en vivo a video: qué cambió, qué no, y cómo queda el no compensable NC-3. |
| [auditoria_publicacion.md](auditoria_publicacion.md) | Revisión de secretos, datos de clientes y código de Booking Core antes de publicar. |
| [fe_de_erratas.md](fe_de_erratas.md) | Agregado después de la etiqueta `gate3-academico-1.0`, sin moverla: una corrección a la auditoría de publicación y la verificación repetida desde GitHub. |
| [informe_go_no_go.md](informe_go_no_go.md) | Estado de la entrega frente a su criterio de cierre. |
| [registros/](registros/) | Salidas completas de la certificación y de los verificadores. |

## La película

La película (`pelicula_gate3_final.mp4`, 7:58) no se versiona por su tamaño; se entrega aparte. Aquí está todo lo que permite contrastarla:

| Archivo | Contenido |
|---|---|
| [pelicula/guion_gate3_final.md](pelicula/guion_gate3_final.md) | Guion definitivo, con el minuto de cada frase y lo que se ejecuta en cada tramo. |
| [pelicula/matriz_rubrica.md](pelicula/matriz_rubrica.md) | Escenas ↔ pruebas ↔ criterios de la rúbrica. |
| [pelicula/informe_verificacion_audiovisual.md](pelicula/informe_verificacion_audiovisual.md) | Mediciones del archivo final, qué es real y qué agrega la postproducción, cortes declarados. |
| [pelicula/pelicula_gate3_final.srt](pelicula/pelicula_gate3_final.srt) · [.vtt](pelicula/pelicula_gate3_final.vtt) | Subtítulos. |
| [pelicula/pelicula_gate3_final.json](pelicula/pelicula_gate3_final.json) | Registro de medición: huella del archivo, sincronía, tramos, órdenes ejecutadas y lo comprobado en cada una. |
| [pelicula/toma_release.json](pelicula/toma_release.json) · [pelicula/toma_asistente.json](pelicula/toma_asistente.json) | Fichas de las dos grabaciones: versión, plataforma, comprobaciones. |
| [pelicula/guion_gate3_final.json](pelicula/guion_gate3_final.json) · [pelicula/escucha_gate3_final.json](pelicula/escucha_gate3_final.json) | Fuente del guion y comprobación de la pronunciación. |

Para repetir lo que muestra la película: [guion de reproducción](../../gate3_academico/reproduccion/guion_de_reproduccion.md), o `docker compose run --rm verificar`.
