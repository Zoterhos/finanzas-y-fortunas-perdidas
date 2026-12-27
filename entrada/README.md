# Entrada del pipeline de video

Sube aquí **dos archivos con el mismo nombre** y GitHub hace el resto:

```
entrada/video-05.mp3   ← la voz de ElevenLabs
entrada/video-05.txt   ← el guion aprobado, en texto plano
```

En unos minutos la Action **Pipeline de video** deja:

- `salida/video-05/`: subtítulos `.srt`, `thumbnail-16x9.png` (1280x720, menos de 2 MB),
  `thumbnail-9x16.png` (1080x1920), `titulos.md`, `descripcion.md` (capítulos y hashtags),
  `escenas.md` e `informe.md`.
- Una **Release** llamada `video-05` (pestaña *Releases* del repo) con el MP4 vertical
  1080x1920 y todos los archivos anteriores para descargar.

## El guion (.txt)

Solo el texto que dice la voz, tal cual. Los subtítulos salen **literalmente** de este
archivo; el audio solo da los tiempos. Si quieres, puedes poner arriba estas líneas
(todas opcionales):

```
titulo: The suit-and-tie robbery
miniatura: ROBBED IN A SUIT
idioma: en
hashtags: #Ponzi #Madoff
```

- `titulo`: va como primera opción de título.
- `miniatura`: 2 o 3 palabras para la portada (si no, se eligen solas).
- `pregunta`: (opcional) letrero fijo arriba durante todo el video, p. ej. `Who wins: loyalty or logic?`
  (máx. unos 28 caracteres). Lo de antes de ":" sale en dorado.
- `idioma`: `en` o `es` (si no, se detecta).

## Ajustar un video

- **Cambiar escenas, personajes, saldos o escenarios:** edita `salida/video-05/escenas.md`
  y súbelo. El video se vuelve a renderizar con tus cambios (no se regeneran las escenas).
- **Cambiar el texto:** sube de nuevo `video-05.txt`. Las escenas se regeneran.
- **Dirigir tú todo el video:** sube `entrada/video-05.md` con la sintaxis de escenas;
  manda sobre lo automático.
- **Si el validador para el video** (por ejemplo, la voz se saltó una frase), el motivo
  está en `salida/video-05/informe.md`. Corrige el audio o el guion, o lanza la Action a
  mano desde la pestaña *Actions* con la casilla *forzar*.

## Cifras sobre la cabeza de los personajes

Las pone `scripts/saldos.py` y solo cambian cuando el guion cuenta algo con dinero:

- **Escala:** si el guion trae una cifra (`$5,000,000`), esa es la de partida. Si no, se
  deduce del tema: un sueldo (~$85,000), trading (~$400,000), un negocio (~$2M), una
  cartera de inmuebles (~$3.2M), una herencia (~$5M). El banquero siempre está muy por encima.
- **Cambios:** cifras del guion, porcentajes ("a ten-percent drop"; con apalancamiento pesa
  el triple), "doble" o "mitad", "lo perdió todo" (con deuda queda en negativo), o una
  subida o bajada que la escena cuenta. Las frases negadas ("do not collapse") no cuentan,
  y las de reflexión o la despedida no tocan nada.
- Lo que pierde la víctima de un estafador en la misma escena lo gana él.
- La cara acompaña al número: baja → pánico, sube → euforia.

Cada cambio deja su motivo como comentario en `escenas.md`, y el `informe.md` resume la
evolución de cada personaje. Para fijar una cifra a mano, edita la cabecera de la escena
en `escenas.md` (`heredero: panico $5,000,000 > $1,200,000`) y súbelo.
