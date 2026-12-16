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
