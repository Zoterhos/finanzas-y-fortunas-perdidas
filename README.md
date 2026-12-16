# Finanzas y Fortunas Perdidas

Generador automático de videos verticales (9:16) para Shorts, TikTok y Reels: tu
locución + los personajes de `personajes/` → un MP4 con cortes cada 2-3 segundos,
escenarios, texto animado palabra por palabra y efectos de sonido.

## Cómo hacer un video

1. **Sube el audio** a `audios/` (MP3, hasta 25 MB si lo subes desde la web).
2. **Crea el guion** en `videos/`, por ejemplo `videos/video-02.md`. Puedes copiar
   `videos/video-01.md`. La cabecera dice qué audio usar:

   ```markdown
   ---
   titulo: "La caída del heredero"
   audio: "audios/AUDIO VIDEO NUMERO 2.mp3"
   formato: vertical          # o horizontal
   musica: "musica/pista.mp3" # opcional
   ---

   ## heredero + nuevo rico · euforia [banco]
   Dos hombres reciben exactamente la misma fortuna…

   ## heredero + nuevo rico · panico [bolsa] ! EN ROJO
   Menos de un minuto después… sus cuentas están en rojo.

   ## heredero: euforia + nuevo rico: euforia + estratega: normal
   Mientras unos celebran el ruido de gastar, el estratega observa…
   ```

   - Cada `##` es una escena con uno o varios personajes (`+` entre ellos) y su
     estado. Si cada uno va con un estado distinto, ponlo tras `:`.
   - Personajes: `todos`, `heredero`, `falso rico`, `estratega`, `nuevo rico`,
     `estafador`, `banquero`, `visionario`.
   - Estados: `normal`, `euforia`, `panico`.
   - Debajo va el texto **tal como lo dices** en el audio. El generador
     transcribe tu voz y cambia de escena justo cuando empiezas a decir ese
     texto. Para un cambio de emoción a mitad de una escena, pártela en dos `##`.
   - Escenario entre corchetes: `[mansion]`, `[tienda]`, `[calle]`, `[bolsa]`,
     `[oficina]`, `[ruina]`, `[banco]`. Sin él, cada personaje sale en el suyo.
   - `! TEXTO` pone un sello grande al empezar la escena.
   - Si quieres forzar un momento exacto, añade `@ mm:ss` a la línea `##`.
3. **Haz commit en `main`.** La Action *Generar video* arranca sola (también la
   puedes lanzar a mano en *Actions → Generar video → Run workflow*).
4. **Descarga el video** al terminar: *Actions → la ejecución → Artifacts →
   videos*. Trae el `.mp4` y el `.srt` de subtítulos.

Un video de 2 minutos tarda unos 10 minutos en generarse.

## En tu computadora (opcional)

```bash
pip install -r requirements.txt
python -m playwright install chromium
python scripts/generar_video.py videos/video-01.md   # deja el MP4 en salida/
```
