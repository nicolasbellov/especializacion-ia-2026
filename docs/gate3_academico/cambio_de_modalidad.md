# Cambio de modalidad de la evaluación del Gate 3

## Qué cambió

El Gate 3 se preparó para una **defensa en vivo** de ocho minutos: así lo describen [../defensa.md](../defensa.md), [../demo_respaldo.md](../demo_respaldo.md) y el no compensable NC-3 de la rúbrica.

Nicolás Bello informó que los profesores confirmaron que **no habrá defensa en vivo**: la evaluación se hace con un **video que demuestre que el repositorio funciona**. La fecha límite de entrega es el 19 de diciembre de 2026.

La fuente de este cambio es esa comunicación de los profesores, informada por el autor. No hay en el repositorio un documento del curso que la respalde ni que fije una duración máxima para el video.

## Qué no cambió

- **La rúbrica.** `rubrica_gate3.py` y `verificar_gate3.py` se ejecutaron sin modificar: mismos ocho criterios, mismos pesos, mismos cuatro no compensables. No se ajustó nada para subir el puntaje.
- **Los documentos de la defensa.** `docs/defensa.md` y `docs/demo_respaldo.md` siguen como estaban; describen la modalidad anterior.
- **El candidato certificado `daa03b4`** y sus resultados históricos.

## Efecto sobre el no compensable NC-3

NC-3 dice: «La demo se ejecuta en vivo sobre la solución construida, no sobre material grabado». El verificador nunca lo calificó por sí mismo: lo deja a quien evalúa («lo confirma el evaluador»), y así sigue.

Con la modalidad nueva, la demostración llega grabada. Para que quien evalúa pueda confirmar lo que NC-3 protege (que lo que se ve es la solución construida, y que funciona), la entrega incluye:

| Lo que NC-3 protege | Cómo se puede comprobar |
|---|---|
| Que la demostración corre sobre la solución construida | La película se grabó sobre un clon limpio del release, en la versión `665c992`. Cada tramo anota la orden ejecutada, su código de salida y lo que se comprobó: [pelicula/pelicula_gate3_final.json](pelicula/pelicula_gate3_final.json). |
| Que no es material fabricado | Ninguna respuesta se interceptó ni se pregrabó. La película declara en pantalla lo que agrega la postproducción: marcos, rótulos, avisos de corte, subtítulos y el puntero dibujado en las coordenadas reales del puntero automatizado. |
| Que funciona fuera del equipo del autor | Quien evalúa puede repetirlo: tres comandos levantan todo, y `docker compose run --rm verificar` repite las mismas consultas de la película y compara cada resultado. Ver el [README del release](../../gate3_academico/README.md). |

Esto no convierte la grabación en una demostración en vivo. NC-3 queda, como antes, en manos de quien evalúa.

## Efecto sobre la duración

El único límite escrito en el repositorio son los ocho minutos de la defensa en vivo. La película dura menos de ocho minutos. Si el curso fijó otra duración para el video, debe confirmarse en su fuente.
