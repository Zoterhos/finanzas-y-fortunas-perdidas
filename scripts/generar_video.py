#!/usr/bin/env python3
"""Genera un video MP4 a partir de un guion (videos/*.md), el audio de la
locución y el elenco animado de personajes/elenco-*.html.

Uso:
    python scripts/generar_video.py videos/video-01.md [--salida salida/] [--sin-transcribir]
"""
from __future__ import annotations

import argparse
import base64
import difflib
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
FPS = 30
ANCHO, ALTO = 1920, 1080

# Nombres que se pueden escribir en el guion -> id del personaje en el HTML.
PERSONAJES = {
    "todos": "all", "elenco": "all",
    "heredero": "0",
    "falso": "1", "falso rico": "1", "falso millonario": "1",
    "estratega": "2",
    "nuevo rico": "3", "nuevo": "3",
    "estafador": "4",
    "banquero": "5", "sistema": "5",
    "visionario": "6",
}
ESTADOS = {
    "normal": "neutral", "pose": "neutral",
    "euforia": "win", "ganancia": "win",
    "panico": "crash", "pánico": "crash", "quiebra": "crash",
}


@dataclass
class Escena:
    # Lista de (id del personaje en el HTML, estado). ("all", estado) = elenco completo.
    personajes: list[tuple[str, str]]
    texto: str
    inicio: float | None = None  # segundos, si el guion lo fija con "@ mm:ss"


def _normaliza(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"^(el|la|los)\s+", "", s)
    return s


def _a_segundos(marca: str) -> float:
    partes = [float(p) for p in marca.strip().split(":")]
    total = 0.0
    for p in partes:
        total = total * 60 + p
    return total


def _estado(nombre: str) -> str:
    nombre = _normaliza(nombre)
    if nombre not in ESTADOS:
        sys.exit(f"Estado desconocido en el guion: '{nombre}'. "
                 f"Opciones: {', '.join(sorted(ESTADOS))}")
    return ESTADOS[nombre]


def _leer_personajes(cabecera: str) -> list[tuple[str, str]]:
    """'heredero + nuevo rico · euforia' o 'heredero: euforia + estratega: normal'."""
    partes = re.split(r"[·|]", cabecera, maxsplit=1)
    quien = partes[0]
    comun = _estado(partes[1]) if len(partes) > 1 and partes[1].strip() else "neutral"
    resultado = []
    for item in re.split(r"[+,]|\by\b", quien):
        if not item.strip():
            continue
        nombre, _, estado = item.partition(":")
        nombre = _normaliza(nombre)
        if nombre not in PERSONAJES:
            sys.exit(f"Personaje desconocido en el guion: '{nombre}'. "
                     f"Opciones: {', '.join(sorted(PERSONAJES))}")
        resultado.append((PERSONAJES[nombre], _estado(estado) if estado.strip() else comun))
    if not resultado:
        resultado = [("all", comun)]
    if any(p == "all" for p, _ in resultado) and len(resultado) > 1:
        sys.exit("'todos' no se puede combinar con otros personajes en la misma escena.")
    return resultado


def leer_guion(ruta: Path) -> tuple[dict, list[Escena]]:
    contenido = ruta.read_text(encoding="utf-8")
    meta: dict = {}
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", contenido, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        contenido = contenido[m.end():]
    contenido = re.sub(r"<!--.*?-->", "", contenido, flags=re.S)  # las notas no son escenas

    escenas: list[Escena] = []
    for bloque in re.split(r"^##\s+", contenido, flags=re.M)[1:]:
        cabecera, _, cuerpo = bloque.partition("\n")
        inicio = None
        if "@" in cabecera:
            cabecera, marca = cabecera.rsplit("@", 1)
            inicio = _a_segundos(marca)
        escenas.append(Escena(_leer_personajes(cabecera), cuerpo.strip(), inicio))

    if not escenas:
        escenas.append(Escena([("all", "neutral")], "", 0.0))
    return meta, escenas


def calcular_tiempos(escenas: list[Escena], duracion: float) -> list[tuple[float, float]]:
    """Las escenas con '@ mm:ss' empiezan ahí; las demás se reparten el tiempo
    que queda entre marcas según la cantidad de palabras de su texto."""
    escenas[0].inicio = escenas[0].inicio or 0.0
    pesos = [max(len(e.texto.split()), 5) for e in escenas]
    anclas = [i for i, e in enumerate(escenas) if e.inicio is not None] + [len(escenas)]
    inicios = [0.0] * len(escenas)
    for a, b in zip(anclas, anclas[1:]):
        t0 = escenas[a].inicio
        t1 = escenas[b].inicio if b < len(escenas) else duracion
        if t1 <= t0:
            sys.exit(f"Las marcas de tiempo del guion no van en orden (escena {b + 1}).")
        total = sum(pesos[a:b])
        t = t0
        for i in range(a, b):
            inicios[i] = t
            t += (t1 - t0) * pesos[i] / total
    finales = inicios[1:] + [duracion]
    return list(zip(inicios, finales))


def duracion_audio(audio: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(audio)],
        check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def transcribir(audio: Path, destino_srt: Path) -> list[tuple[str, float]] | None:
    """Transcribe la locución con Whisper, escribe el .srt y devuelve las palabras
    con su segundo de inicio (para cuadrar las escenas con la voz)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper no está instalado: sin subtítulos y con tiempos aproximados.")
        return None
    print("Transcribiendo el audio…")
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    segmentos, _ = modelo.transcribe(str(audio), language="es", vad_filter=True,
                                     word_timestamps=True)

    def ts(s: float) -> str:
        ms = int(round(s * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

    lineas, palabras = [], []
    for n, seg in enumerate(segmentos, 1):
        lineas.append(f"{n}\n{ts(seg.start)} --> {ts(seg.end)}\n{seg.text.strip()}\n")
        palabras += [(w.word, w.start) for w in (seg.words or [])]
    destino_srt.write_text("\n".join(lineas), encoding="utf-8")
    return palabras


def _tokens(texto: str) -> list[str]:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9ñ]+", texto)


def cuadrar_con_voz(escenas: list[Escena], palabras: list[tuple[str, float]]) -> None:
    """Pone el inicio de cada escena (sin '@ mm:ss') en el momento en que la voz
    dice sus primeras palabras, comparando el guion con la transcripción."""
    guion, primera = [], []
    for e in escenas:
        primera.append(len(guion))
        guion += _tokens(e.texto)
    voz, tiempos_voz = [], []
    for w, t in palabras:
        for tok in _tokens(w):
            voz.append(tok)
            tiempos_voz.append(t)
    if not guion or not voz:
        return
    a_voz = {}
    for bloque in difflib.SequenceMatcher(None, guion, voz, autojunk=False).get_matching_blocks():
        for k in range(bloque.size):
            a_voz[bloque.a + k] = bloque.b + k
    ultimo = 0.0
    for i, e in enumerate(escenas):
        if i == 0 or e.inicio is not None:
            ultimo = e.inicio or ultimo
            continue
        fin = primera[i + 1] if i + 1 < len(escenas) else len(guion)
        # Primera palabra de la escena que aparece en la transcripción (miramos solo las 5 primeras).
        for k in range(primera[i], min(fin, primera[i] + 5)):
            if k in a_voz and tiempos_voz[a_voz[k]] > ultimo:
                e.inicio = max(tiempos_voz[a_voz[k]] - 0.15, ultimo + 0.1)
                ultimo = e.inicio
                break


# Se inyecta en el HTML del elenco. Con un personaje (o "todos") usa el dibujo
# original; con varios los pone en fila, cada uno con su propio estado.
JS_GRUPO = r"""
window.__dibujar = function () {
  const lista = window.__escena;
  if (lista.length === 1) {
    selectedChar = lista[0].id; currentMood = lista[0].mood; render(); return;
  }
  time += .016;
  const n = lista.length, escala = n === 2 ? 1.45 : n === 3 ? 1.3 : 1.12;
  const paso = 1920 / (n + 1);
  currentMood = lista[0].mood;
  drawBackground(CAST[Number(lista[0].id)].accent);
  lista.forEach((c, i) => {
    const ch = CAST[Number(c.id)], x = paso * (i + 1);
    currentMood = c.mood;
    drawCharacter(ch, x, 860, escala, true);
    ctx.save(); ctx.textAlign = 'center';
    ctx.fillStyle = ch.accent; ctx.font = `900 ${n === 2 ? 30 : 22}px "Cinzel", serif`;
    ctx.fillText(ch.name.toUpperCase(), x, 925);
    ctx.fillStyle = '#94a3b8'; ctx.font = '600 18px "Inter", sans-serif';
    ctx.fillText(ch.role.split('·')[0].trim(), x, 955);
    ctx.restore();
  });
  ctx.save(); ctx.globalAlpha = .45;
  ctx.fillStyle = ctx.createPattern(grainCanvas, 'repeat'); ctx.fillRect(0, 0, 1920, 1080);
  ctx.restore();
  const v = ctx.createRadialGradient(960, 540, 580, 960, 540, 1180);
  v.addColorStop(0, 'transparent'); v.addColorStop(1, 'rgba(0,0,0,.72)');
  ctx.fillStyle = v; ctx.fillRect(0, 0, 1920, 1080);
};
true;  // que Playwright no confunda el script con una función a ejecutar
"""


def renderizar_imagen(html: Path, escenas, tiempos, duracion: float, destino: Path) -> None:
    """Dibuja el elenco cuadro a cuadro en un Chrome sin pantalla y lo codifica."""
    from playwright.sync_api import sync_playwright

    total = int(duracion * FPS) + 1
    cambios = [(int(ini * FPS), e.personajes) for e, (ini, _) in zip(escenas, tiempos)]
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
         "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "20", "-pix_fmt", "yuv420p", str(destino)],
        stdin=subprocess.PIPE)

    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        pagina = navegador.new_page(viewport={"width": 1280, "height": 900})
        # Paramos el bucle de animación del HTML: avanzamos nosotros cuadro a cuadro.
        pagina.add_init_script("window.requestAnimationFrame = () => 0;")
        pagina.goto(html.resolve().as_uri())
        pagina.evaluate("document.fonts.ready")
        pagina.evaluate(JS_GRUPO)
        siguiente = 0
        for cuadro in range(total):
            while siguiente < len(cambios) and cambios[siguiente][0] <= cuadro:
                pagina.evaluate("lista => { window.__escena = lista; }",
                                [{"id": i, "mood": m} for i, m in cambios[siguiente][1]])
                siguiente += 1
            # El HTML avanza 0.016 por llamada (60 fps); a 30 fps dibujamos dos veces.
            datos = pagina.evaluate(
                "__dibujar(); __dibujar(); document.getElementById('stage').toDataURL('image/jpeg', 0.92)")
            ffmpeg.stdin.write(base64.b64decode(datos.split(",", 1)[1]))
            if cuadro % (FPS * 10) == 0:
                print(f"  cuadro {cuadro}/{total}")
        navegador.close()
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        sys.exit("ffmpeg falló al codificar la imagen.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("guion", type=Path)
    parser.add_argument("--salida", type=Path, default=RAIZ / "salida")
    parser.add_argument("--sin-transcribir", action="store_true",
                        help="no usar Whisper: sin subtítulos y tiempos repartidos por palabras")
    args = parser.parse_args()

    meta, escenas = leer_guion(args.guion)
    if "audio" not in meta:
        sys.exit("El guion necesita 'audio: ruta/al/audio.mp3' en la cabecera.")
    audio = (RAIZ / meta["audio"]).resolve()
    if not audio.exists():
        sys.exit(f"No encuentro el audio: {meta['audio']}")
    html = RAIZ / meta.get("personajes", "personajes/elenco-finanzas-neo-noir-v3.html")

    duracion = duracion_audio(audio)
    nombre = args.guion.stem
    args.salida.mkdir(parents=True, exist_ok=True)
    srt = args.salida / f"{nombre}.srt"
    palabras = None if args.sin_transcribir else transcribir(audio, srt)
    if palabras:
        cuadrar_con_voz(escenas, palabras)
    tiempos = calcular_tiempos(escenas, duracion)
    trabajo = args.salida / f".{nombre}"
    trabajo.mkdir(exist_ok=True)

    print(f"Audio: {audio.name} ({duracion:.1f} s), {len(escenas)} escenas:")
    for e, (a, b) in zip(escenas, tiempos):
        print(f"  {a:6.1f}–{b:6.1f} s  " + ", ".join(f"{p}={m}" for p, m in e.personajes))

    imagen = trabajo / "imagen.mp4"
    renderizar_imagen(html, escenas, tiempos, duracion, imagen)

    con_subs = bool(palabras) and meta.get("subtitulos", True) not in (False, "no")

    final = args.salida / f"{nombre}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(imagen), "-i", str(audio)]
    if con_subs:
        estilo = ("FontName=Inter,FontSize=13,Bold=1,PrimaryColour=&H00FFFFFF,"
                  "OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,MarginV=28")
        ruta_srt = str(srt).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        cmd += ["-vf", f"subtitles='{ruta_srt}':force_style='{estilo}'",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    else:
        cmd += ["-c:v", "copy"]
    cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True)
    shutil.rmtree(trabajo)
    print(f"Listo: {final}")


if __name__ == "__main__":
    main()
