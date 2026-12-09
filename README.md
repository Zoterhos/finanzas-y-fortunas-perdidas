# Finanzas y Fortunas Perdidas

Generador automático de videos para YouTube: tu locución + el elenco animado de
`personajes/` → un MP4 en 1080p con subtítulos.

## Cómo hacer un video

1. **Sube el audio** a `audios/` (MP3, hasta 25 MB si lo subes desde la web).
2. **Crea el guion** en `videos/`, por ejemplo `videos/video-02.md`. Puedes copiar
   `videos/video-01.md`. La cabecera dice qué audio usar:

   ```markdown
   ---
   titulo: "La caída del heredero"
   audio: "audios/AUDIO VIDEO NUMERO 2.mp3"
   subtitulos: si
   ---

   ## todos · normal
   Hoy vamos a conocer a siete personas y su relación con el dinero…

   ## heredero · euforia
   Recibió cuatro millones a los veinte años…

   ## heredero · panico @ 01:05
   Y en menos de dos años no le quedaba nada.
   ```

   - Cada `##` es una escena: **personaje · estado**.
   - Personajes: `todos`, `heredero`, `falso rico`, `estratega`, `nuevo rico`,
     `estafador`, `banquero`, `visionario`.
   - Estados: `normal`, `euforia`, `panico`.
   - Debajo va el texto que dices en esa parte. El tiempo se reparte según el
     número de palabras. Si una escena debe empezar en un segundo exacto, añade
     `@ mm:ss` (por ejemplo `@ 01:05`).
3. **Haz commit en `main`.** La Action *Generar video* arranca sola (también la
   puedes lanzar a mano en *Actions → Generar video → Run workflow*).
4. **Descarga el video** al terminar: *Actions → la ejecución → Artifacts →
   videos*. Trae el `.mp4` y el `.srt` de subtítulos para subir a YouTube.

Un video de 2 minutos tarda unos 10 minutos en generarse.

## En tu computadora (opcional)

```bash
pip install -r requirements.txt
python -m playwright install chromium
python scripts/generar_video.py videos/video-01.md   # deja el MP4 en salida/
```
