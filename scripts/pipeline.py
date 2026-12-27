#!/usr/bin/env python3
"""Pipeline completo: de entrada/video-NN.mp3 + entrada/video-NN.txt a salida/video-NN/.

    python scripts/pipeline.py video-05 [--regenerar] [--forzar] [--trozos 4]

Pasos:
 1. Escenas: si el .txt es nuevo o cambió (--regenerar) o no hay escenas.md, el
    director por reglas las crea; si no, se respeta salida/video-NN/escenas.md
    (por si lo editaste a mano). Un entrada/video-NN.md manda sobre los dos.
 2. Subtítulos: alineación forzada del texto del guion con la voz, pausas reales
    del mp3, control cruzado con Whisper y validador. Si hay errores, se para.
 3. Video vertical 1080x1920 renderizado en paralelo + SRT.
 4. Miniaturas 16:9 (1280x720, < 2 MB) y 9:16 (1080x1920), 3 títulos y descripción
    con capítulos y hashtags.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import alineacion as al  # noqa: E402
import director as dr  # noqa: E402
import generar_video as gv  # noqa: E402
import metadatos as md  # noqa: E402
import subtitulos as st  # noqa: E402

RAIZ = gv.RAIZ
ENTRADA, SALIDA = RAIZ / "entrada", RAIZ / "salida"
AUDIOS = (".mp3", ".wav", ".m4a")
MOOD = {"win": "euforia", "crash": "panico", "neutral": "normal"}
MAX_MINIATURA = 2 * 1024 * 1024


def buscar_audio(nombre: str) -> Path:
    for ext in AUDIOS:
        p = ENTRADA / f"{nombre}{ext}"
        if p.exists():
            return p
    sys.exit(f"Falta el audio entrada/{nombre}.mp3")


class Cronometro:
    def __init__(self):
        self.tramos, self._t = [], time.time()

    def marca(self, nombre: str) -> None:
        ahora = time.time()
        self.tramos.append((nombre, ahora - self._t))
        print(f"== {nombre}: {ahora - self._t:.0f} s", flush=True)
        self._t = ahora


# ---------------------------------------------------------------- tiempos de la voz

def tiempos_de_la_voz(audio: Path, escenas, idioma: str, informe: st.Informe, verificar: bool,
                      palabras_json: Path | None) -> list[dict]:
    """[{w, inicio, fin, conf}] de cada palabra del guion, por alineación forzada."""
    palabras_guion = [w for e in escenas for w in e.texto.split()]
    if palabras_json:
        voz = json.loads(palabras_json.read_text(encoding="utf-8"))
        informe.datos["Tiempos"] = f"de {palabras_json.name}"
    else:
        try:
            voz, _ = al.alinear_forzado(audio, palabras_guion, idioma)
            informe.datos["Tiempos"] = "alineación forzada (MMS) del texto del guion"
        except ImportError as err:
            print(f"Sin alineación forzada ({err}); uso Whisper para los tiempos.")
            voz = gv.transcribir(audio, idioma) or []
            informe.avisos.append("No se pudo usar la alineación forzada: tiempos sacados de Whisper.")
            informe.datos["Tiempos"] = "Whisper (respaldo)"
            verificar = False
    bajas = [p for p in voz if p.get("conf") is not None and p["conf"] < .2 and not p.get("sin_voz")]
    for p in bajas[:15]:
        informe.avisos.append(f"Alineación con poca confianza ({p['conf']:.2f}) en «{p['w']}» hacia {p['inicio']:.1f} s")
    if voz and len(bajas) / len(voz) > .25:
        informe.errores.append(f"{len(bajas)} de {len(voz)} palabras se alinean mal: ¿este audio es de este guion?")
    if verificar and voz:
        try:
            oidas = al.transcribir(audio, idioma)
            r = al.comparar(voz, oidas, idioma, st.HOMOFONOS)
            informe.errores += r["errores"]
            informe.avisos += r["avisos"]
            informe.correcciones += r["correcciones"]
            informe.datos["Control cruzado"] = f"Whisper: {len(oidas)} palabras oídas"
        except Exception as err:  # el control es una ayuda, no bloquea si falla la descarga
            informe.avisos.append(f"No se pudo hacer el control cruzado con Whisper: {err}")
    return voz


# ---------------------------------------------------------------- comprobaciones del render

def transiciones_seguidas(montaje: dict) -> list[str]:
    tipos = [p["transicion"]["tipo"] for p in montaje["planos"] if p.get("transicion")]
    return [f"Transición «{a}» repetida dos veces seguidas" for a, b in zip(tipos, tipos[1:]) if a == b]


def planos_quietos(video: Path) -> list[str]:
    """Tramos de más de 1.5 s sin movimiento (ffmpeg freezedetect, a baja resolución)."""
    log = subprocess.run(["ffmpeg", "-nostdin", "-i", str(video), "-vf",
                          "scale=270:-2,freezedetect=n=0.002:d=1.5", "-map", "0:v", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return [f"Imagen quieta desde {float(t):.1f} s" for t in re.findall(r"freeze_start: ([\d.]+)", log)]


def trayectoria_saldos(escenas) -> str:
    """Cómo cambia la cifra de cada personaje a lo largo del video, para revisarla de un vistazo.
    Los motivos de cada cambio están como comentario en escenas.md."""
    nombres = {v: k for k, v in reversed(list(gv.PERSONAJES.items()))}
    vistos: dict[str, list[str]] = {}
    ultimo: dict[str, float] = {}
    for n, e in enumerate(escenas, 1):
        for pid, _, saldo, _ in e.personajes:
            if saldo is None:
                continue
            desde, hasta = saldo
            previo = ultimo.get(pid)
            if previo is None and desde is not None and desde != hasta:
                vistos.setdefault(pid, []).append(f"${desde:,.0f}".replace("$-", "-$") + " (inicio)")
                previo = desde
            if previo is None or hasta != previo:
                txt = f"${hasta:,.0f}".replace("$-", "-$")
                vistos.setdefault(pid, []).append(f"{txt} (escena {n})")
            ultimo[pid] = hasta
    if not vistos:
        return ""
    lineas = [f"- {nombres.get(pid, pid)}: " + " → ".join(v) for pid, v in vistos.items()]
    return "\n## Saldos por personaje\n\n" + "\n".join(lineas) + "\n"


# ---------------------------------------------------------------- miniaturas

def miniaturas(html: Path, cfg: dict, carpeta: Path) -> list[str]:
    from playwright.sync_api import sync_playwright
    fuentes = {"BTD Serif": "playfair-display.woff2", "BTD Sans": "montserrat.woff2"}
    fuentes = {n: base64.b64encode((Path(__file__).parent / "fuentes" / f).read_bytes()).decode()
               for n, f in fuentes.items()}
    avisos = []
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        pg = nav.new_page(viewport={"width": 1280, "height": 900})
        pg.add_init_script("window.requestAnimationFrame = () => 0;")
        pg.goto(html.resolve().as_uri())
        pg.evaluate("document.fonts.ready")
        pg.evaluate("""async (fs) => { for (const [n, b64] of Object.entries(fs)) {
            const bin = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            const f = new FontFace(n, bin.buffer, {weight: '100 900'}); await f.load(); document.fonts.add(f); } }""",
                    fuentes)
        for js in ("escenarios.js", "transiciones.js", "rostros.js", "motor.js", "miniatura.js"):
            pg.evaluate((Path(__file__).parent / js).read_text(encoding="utf-8"))
        for nombre, (w, h) in {"thumbnail-16x9.png": (1280, 720), "thumbnail-9x16.png": (1080, 1920)}.items():
            datos = pg.evaluate("c => __miniatura_auto(c)", dict(cfg, ancho=w, alto=h))
            png = base64.b64decode(datos.split(",", 1)[1])
            if len(png) > MAX_MINIATURA:
                png = _comprimir_png(png)
            (carpeta / nombre).write_bytes(png)
            if len(png) > MAX_MINIATURA:
                avisos.append(f"{nombre} pesa {len(png) / 1e6:.1f} MB (YouTube pide menos de 2 MB)")
        nav.close()
    return avisos


def _comprimir_png(png: bytes) -> bytes:
    """Mismo tamaño y aspecto, paleta de 256 colores: baja mucho el peso."""
    from PIL import Image
    img = Image.open(io.BytesIO(png)).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT,
                                                                dither=Image.Dither.FLOYDSTEINBERG)
    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


# ---------------------------------------------------------------- principal

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("nombre", help="nombre del video, p. ej. video-05 (busca entrada/video-05.*)")
    ap.add_argument("--regenerar", action="store_true", help="volver a crear escenas.md desde el .txt")
    ap.add_argument("--forzar", action="store_true", help="renderizar aunque el validador encuentre errores")
    ap.add_argument("--sin-verificar", action="store_true", help="saltar el control cruzado con Whisper")
    ap.add_argument("--palabras", type=Path, help="JSON [{w, inicio, fin}] con los tiempos ya calculados")
    ap.add_argument("--trozos", type=int, default=0, help="navegadores en paralelo (0 = uno por núcleo)")
    ap.add_argument("--solo-textos", action="store_true", help="escenas, SRT y metadatos, sin video (pruebas)")
    args = ap.parse_args()

    nombre = Path(args.nombre).stem
    crono = Cronometro()
    txt = ENTRADA / f"{nombre}.txt"
    if not txt.exists():
        sys.exit(f"Falta el guion entrada/{nombre}.txt")
    audio = buscar_audio(nombre)
    carpeta = SALIDA / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    guion_txt = dr.leer_txt(txt.read_text(encoding="utf-8"))

    # 1. Escenas
    escenas_md = carpeta / "escenas.md"
    manual = ENTRADA / f"{nombre}.md"
    audio_rel = audio.relative_to(RAIZ).as_posix()
    if manual.exists():
        fuente_escenas = manual
    else:
        if args.regenerar or not escenas_md.exists():
            planes = dr.dirigir(guion_txt)
            escenas_md.write_text(dr.escribir_md(guion_txt, planes, audio_rel), encoding="utf-8")
            print(f"Escenas generadas: {len(planes)}")
        fuente_escenas = escenas_md
    meta, escenas = gv.leer_guion(fuente_escenas)
    idioma = str(meta.get("idioma") or guion_txt.idioma).lower()
    if idioma == "en":
        gv.CLAVE.update(gv.CLAVE_EN)
        gv.ALUDE.clear(); gv.ALUDE.update(gv.ALUDE_EN)
    musica = (RAIZ / meta["musica"]).resolve() if meta.get("musica") else None
    html = RAIZ / meta.get("personajes", "personajes/elenco-finanzas-neo-noir-v3.html")
    duracion = gv.duracion_audio(audio)
    crono.marca("escenas")

    # 2. Subtítulos
    informe = st.Informe()
    informe.datos["Video"] = nombre
    informe.datos["Escenas"] = f"{len(escenas)} (de {fuente_escenas.relative_to(RAIZ).as_posix()})"
    voz = tiempos_de_la_voz(audio, escenas, idioma, informe, not args.sin_verificar, args.palabras)
    (carpeta / "palabras.json").write_text(json.dumps(voz, ensure_ascii=False), encoding="utf-8")
    del_guion = st.alinear([e.texto for e in escenas], voz, duracion, informe)
    n_pausas = st.marcar_pausas(del_guion, al.silencios(audio))
    informe.datos["Pausas reales en el mp3"] = n_pausas
    for n, e in enumerate(escenas):
        primera = next((p for p in del_guion if p.escena == n), None)
        if n and e.inicio is None and primera and primera.cuadrada:
            e.inicio = max(primera.inicio - 0.12, 0.0)
    gv.calcular_tiempos(escenas, duracion)
    bloques = st.agrupar(del_guion, idioma)
    st.ajustar_a_cuadros(bloques, duracion, gv.FPS)
    st.validar(bloques, del_guion, duracion, idioma, informe)
    (carpeta / f"{nombre}.srt").write_text(st.srt(bloques), encoding="utf-8")
    crono.marca("subtítulos")

    # 4. Títulos, descripción y miniaturas (antes del video: tardan poco y sirven aunque falle el render)
    moods = [MOOD[e.mood] for e in escenas]
    res = dr.resumen(guion_txt, moods)
    ts = md.titulos(guion_txt, res)
    (carpeta / "titulos.md").write_text("# Títulos propuestos\n\n" + "".join(f"{k}. {t}\n" for k, t in enumerate(ts, 1)),
                                        encoding="utf-8")
    caps = md.capitulos(guion_txt, [(e.inicio, MOOD[e.mood]) for e in escenas], duracion)
    (carpeta / "descripcion.md").write_text(md.descripcion(guion_txt, res, caps), encoding="utf-8")
    cfg = {"lineas": md.palabras_miniatura(guion_txt, res),
           "personajes": [{"id": gv.PERSONAJES[a], "mood": {"panico": "crash", "euforia": "win"}.get(res["mood"], "neutral")}
                          for a in res["arquetipos"]],
           "tono": {"panico": "crash", "euforia": "win"}.get(res["mood"], "neutral")}
    if not args.solo_textos:
        informe.avisos += miniaturas(html, cfg, carpeta)
    informe.datos["Miniatura"] = " / ".join(cfg["lineas"])
    crono.marca("metadatos y miniaturas")

    def guardar_informe():
        informe.datos["Tiempos por paso"] = ", ".join(f"{n} {s:.0f} s" for n, s in crono.tramos)
        (carpeta / "informe.md").write_text(informe.markdown() + trayectoria_saldos(escenas), encoding="utf-8")

    print(f"Subtítulos: {len(bloques)} bloques, {len(informe.errores)} errores, {len(informe.avisos)} avisos")
    for err in informe.errores:
        print("  ERROR:", err)
    if informe.errores and not args.forzar:
        guardar_informe()
        sys.exit("Los subtítulos no pasan la validación (mira salida/%s/informe.md). "
                 "Corrige el guion o el audio, o vuelve a lanzar con forzar." % nombre)
    if args.solo_textos:
        guardar_informe()
        return

    # 3. Video
    palabras_guion = [{"w": p.texto, "inicio": p.inicio, "fin": p.fin} for p in del_guion]
    montaje = gv.construir_montaje(escenas, palabras_guion, bloques, *gv.FORMATOS["vertical"])
    montaje["textos"] = gv.TEXTOS[idioma]
    # Pregunta fija arriba durante todo el video ("Who wins: loyalty or logic?"); sin ella no sale nada.
    montaje["pregunta"] = str(meta.get("pregunta") or guion_txt.cabecera.get("pregunta") or "").strip()
    informe.errores += transiciones_seguidas(montaje)
    trabajo = carpeta / ".trabajo"
    trabajo.mkdir(exist_ok=True)
    imagen, sfx = trabajo / "imagen.mp4", trabajo / "efectos.wav"
    gv.renderizar_paralelo(html, montaje, 0.0, duracion, imagen, args.trozos)
    crono.marca("render")
    gv.efectos_de_sonido(montaje["sonidos"], duracion, sfx)
    final = carpeta / f"{nombre}.mp4"
    gv.mezclar(imagen, audio, sfx, musica, 0.0, duracion, final)
    for f in trabajo.iterdir():
        f.unlink()
    trabajo.rmdir()
    quietos = planos_quietos(final)
    informe.avisos += quietos
    informe.datos["Planos"] = len(montaje["planos"])
    tipos = [p["transicion"]["tipo"] for p in montaje["planos"] if p.get("transicion")]
    informe.datos["Transiciones usadas"] = ", ".join(f"{t} ×{tipos.count(t)}" for t in sorted(set(tipos)))
    informe.datos["Tramos quietos > 1.5 s"] = len(quietos)
    crono.marca("mezcla y comprobaciones")
    guardar_informe()
    print(f"Listo: {final}")


if __name__ == "__main__":
    main()
