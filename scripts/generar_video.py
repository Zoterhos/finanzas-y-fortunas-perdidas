#!/usr/bin/env python3
"""Genera un video para redes a partir de un guion (videos/*.md), la locución
y los personajes de personajes/elenco-*.html.

Cortes cada 2-3 segundos siguiendo la voz, movimientos de cámara, transiciones,
texto grande palabra por palabra, sellos, efectos de sonido y música opcional.

Uso:
    python scripts/generar_video.py videos/video-01.md [--salida salida/]
        [--desde S --hasta S]   # renderizar solo un tramo (pruebas)
        [--palabras tiempos.json]  # tiempos de cada palabra ya calculados
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import unicodedata
import wave
from dataclasses import dataclass, field
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import subtitulos as st  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
FPS = 30
FORMATOS = {"vertical": (1080, 1920), "horizontal": (1920, 1080)}

# Nombres que se pueden escribir en el guion -> id del personaje en el HTML.
PERSONAJES = {
    "heredero": "0",
    "falso": "1", "falso rico": "1", "falso millonario": "1",
    "estratega": "2",
    "nuevo rico": "3", "nuevo": "3",
    "estafador": "4",
    "banquero": "5", "sistema": "5",
    "visionario": "6",
}
TODOS = ["0", "1", "2", "3", "4", "5", "6"]
LUGARES = ["mansion", "tienda", "calle", "bolsa", "oficina", "ruina", "banco",
           "yate", "casino", "aeropuerto", "lounge"]
# Escenario propio de cada personaje, para sus primeros planos.
CASA = {"0": "mansion", "1": "tienda", "2": "oficina", "3": "calle",
        "4": "oficina", "5": "banco", "6": "bolsa"}
# Lo que hace un personaje en la escena. Sin indicarlo, se elige según la emoción.
ACCIONES = {"camina": "camina", "salta": "salta", "celebra": "salta", "tira": "tira",
            "llora": "llora", "suda": "suda", "abatido": "abatido", "tiembla": "tiembla"}
AUTO = {"win": ["salta", "tira", "camina"], "crash": ["tiembla", "llora", "suda", "abatido"],
        "neutral": ["camina", None]}
OBJETOS = ["movil", "tarjeta", "billetes"]
TRANSICIONES_ALIAS = {"persiana": "persiana", "whip": "whip", "barrido": "whip", "iris": "iris", "foco": "iris",
                      "parallax": "parallax", "empuje": "parallax", "sombra": "sombra", "flash": "flash",
                      "destello": "flash"}
UNIDADES = {"years", "year", "months", "month", "days", "times", "percent", "x", "años", "meses",
            "dias", "veces", "por", "million", "millones", "billion"}
ESTADOS = {
    "normal": "neutral", "pose": "neutral",
    "euforia": "win", "ganancia": "win",
    "panico": "crash", "pánico": "crash", "quiebra": "crash",
}
# Palabras que se resaltan en el texto en pantalla.
CLAVE = set("""fortuna fortunas dinero millon millones rojo quiebra riqueza capital
heredo herencia golpe deuda saldo impuestos panico euforia disciplina reglas infinito
suerte patrimonio abundancia perdida estructura habitos mentalidad""".split())
# Palabras que, dichas en un plano, ponen la cámara sobre ese personaje.
CLAVE_EN = set("""fortune fortunes money million millions red bankrupt wealth capital inherited
crash debt balance taxes panic euphoria discipline rules infinite luck windfall abundance loss
structure habits mindset""".split())
ALUDE_EN = {"heir": "0", "fake": "1", "logos": "1", "leased": "1", "coat": "2", "quiet": "2", "strateg": "2", "new": "3", "other": "3", "scammer": "4",
            "banker": "5", "visionar": "6"}
# Textos fijos del dibujo según el idioma del video.
TEXTOS = {"es": {"banco": "MI BANCO", "saldo": "SALDO", "rechazada": "RECHAZADA", "embargo": "EMBARGADO"},
          "en": {"banco": "MY BANK", "saldo": "BALANCE", "rechazada": "DECLINED", "embargo": "FORECLOSED",
                 "cinta": {"oro": "GOLD", "acciones": "STOCKS", "deuda": "DEBT"},
                 "etiquetas": {"ANUAL": "ANNUAL", "DEUDA": "DEBT", "COMISIÓN": "FEE"}}}
ALUDE = {"hered": "0", "falso": "1", "estrateg": "2", "nuevo": "3", "otro": "3",
         "consigui": "3", "estafad": "4", "banquer": "5", "visionari": "6"}
COLOR_CLAVE = {"win": "#4ade80", "crash": "#f87171", "neutral": "#60a5fa"}


@dataclass
class Escena:
    personajes: list[tuple]  # (id en el HTML, estado, saldo: (desde | None, hasta) | None)
    texto: str
    inicio: float | None = None  # segundos, si el guion lo fija con "@ mm:ss"
    sello: str | None = None     # texto grande al empezar la escena ("! QUIEBRA")
    lugar: str | None = None     # escenario de la escena ("[mansion]")
    objetos: list[dict] = field(default_factory=list)  # "> movil: ..." dentro del texto
    transicion: str | None = None  # "~ persiana" en la cabecera: transición de entrada
    destacados: list[dict] = field(default_factory=list)  # "* TEXTO" dentro del texto
    fin: float = 0.0
    palabras: list[dict] = field(default_factory=list)

    @property
    def mood(self) -> str:
        moods = [m for _, m, *_ in self.personajes]
        return max(set(moods), key=moods.count) if "crash" not in moods else "crash"


# ---------------------------------------------------------------- guion

def _sin_tildes(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _normaliza(s: str) -> str:
    return re.sub(r"^(el|la|los)\s+", "", s.strip().lower())


def _estado(texto: str) -> tuple[str | None, str | None]:
    """'panico llora' -> ('crash', 'llora'). Cualquiera de los dos puede faltar."""
    mood = accion = None
    for palabra in _normaliza(texto).split():
        if palabra in ESTADOS:
            mood = ESTADOS[palabra]
        elif palabra in ACCIONES:
            accion = ACCIONES[palabra]
        elif palabra != "billetes":
            sys.exit(f"No entiendo '{palabra}' en el guion. Estados: {', '.join(sorted(ESTADOS))}. "
                     f"Acciones: {', '.join(sorted(ACCIONES))}")
    return mood, accion


def _cifra(m: re.Match) -> float:
    numero = re.sub(r"[.,](?=\d{3}\b)", "", m.group(2)).replace(",", ".")
    valor = float(numero) * {"m": 1e6, "k": 1e3}.get((m.group(3) or "").lower(), 1)
    return -valor if m.group(1) else valor


def _saldo(texto: str) -> tuple[str, tuple[float | None, float] | None]:
    """Saca '$5.000.000', '-$250,000', '$5M' o '$5M > $3.8M' (de una cifra a otra)."""
    cifra = r"(-?)\$\s*(\d[\d.,]*\d|\d)\s*([mk](?![a-z]))?"
    m = re.search(cifra + r"(?:\s*>\s*" + cifra + ")?", texto, re.I)
    if not m:
        return texto, None
    if m.group(5):
        hasta = _cifra(re.match(cifra, texto[m.start(4):], re.I))
        par = (_cifra(m), hasta)
    else:
        par = (None, _cifra(m))
    return texto[:m.start()] + texto[m.end():], par


def _leer_personajes(cabecera: str) -> list[tuple]:
    """'heredero + nuevo rico · euforia $5.000.000' o
    'heredero: euforia $400.000 + estratega: normal'."""
    partes = re.split(r"[·|]", cabecera, maxsplit=1)
    resto, saldo_comun = _saldo(partes[1]) if len(partes) > 1 else ("", None)
    comun, accion_comun = _estado(resto)
    comun = comun or "neutral"
    resultado = []
    for item in re.split(r"\+|\by\b", partes[0]):
        if not item.strip():
            continue
        item, saldo = _saldo(item)
        saldo = saldo if saldo is not None else saldo_comun
        nombre, _, estado = item.partition(":")
        nombre = _normaliza(nombre)
        mood, accion = _estado(estado)
        mood, accion = mood or comun, accion or accion_comun
        if nombre in ("todos", "elenco"):
            resultado += [(i, mood, saldo, accion) for i in TODOS]
            continue
        if nombre not in PERSONAJES:
            sys.exit(f"Personaje desconocido en el guion: '{nombre}'. "
                     f"Opciones: todos, {', '.join(sorted(PERSONAJES))}")
        resultado.append((PERSONAJES[nombre], mood, saldo, accion))
    return resultado or [(i, comun, saldo_comun, accion_comun) for i in TODOS]


def _a_segundos(marca: str) -> float:
    total = 0.0
    for p in marca.strip().split(":"):
        total = total * 60 + float(p)
    return total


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
        lugar = None
        m_lugar = re.search(r"\[([^\]]+)\]", cabecera)
        if m_lugar:
            lugar = _sin_tildes(m_lugar.group(1).strip())
            cabecera = cabecera[:m_lugar.start()] + cabecera[m_lugar.end():]
            if lugar not in LUGARES:
                sys.exit(f"Escenario desconocido: '{lugar}'. Opciones: {', '.join(LUGARES)}")
        transicion = None
        m_tr = re.search(r"~\s*([a-zñ]+)", _sin_tildes(cabecera))
        if m_tr:
            transicion = TRANSICIONES_ALIAS.get(m_tr.group(1))
            if not transicion:
                sys.exit(f"Transición desconocida: '{m_tr.group(1)}'. Opciones: {', '.join(TRANSICIONES_ALIAS)}")
            cabecera = re.sub(r"~\s*\S+", "", cabecera)
        sello = None
        if "!" in cabecera:
            cabecera, sello = cabecera.split("!", 1)
            sello = sello.strip().upper() or None
        inicio = None
        if "@" in cabecera:
            cabecera, marca = cabecera.rsplit("@", 1)
            inicio = _a_segundos(marca)
        # Líneas "> movil: TEXTO $cifra" dentro del texto: objetos que aparecen en ese punto.
        texto, objetos, palabras_antes = [], [], 0
        destacados = []
        for linea in cuerpo.splitlines():
            m_dest = re.match(r"\s*\*\s*(.+)$", linea)
            if m_dest:
                destacados.append({"texto": m_dest.group(1).strip().upper(), "pos": palabras_antes})
                continue
            m_obj = re.match(r"\s*>\s*([^:\s]+)\s*:?\s*(.*)$", linea)
            if not m_obj:
                texto.append(linea)
                palabras_antes += len(_tokens(linea))
                continue
            tipo = _sin_tildes(m_obj.group(1))
            if tipo not in OBJETOS:
                sys.exit(f"Objeto desconocido: '{tipo}'. Opciones: {', '.join(OBJETOS)}")
            titulo, cifras = _saldo(m_obj.group(2))
            objetos.append({"tipo": tipo, "titulo": titulo.strip().upper() or None,
                            "desde": cifras[0] if cifras else None,
                            "valor": cifras[1] if cifras else None, "pos": palabras_antes})
        escenas.append(Escena(_leer_personajes(cabecera), "\n".join(texto).strip(), inicio, sello, lugar,
                              objetos, transicion, destacados))
    if not escenas:
        escenas.append(Escena([(i, "neutral", None, None) for i in TODOS], "", 0.0))
    return meta, escenas


# ---------------------------------------------------------------- voz y tiempos

def duracion_audio(audio: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "default=nw=1:nk=1", str(audio)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def transcribir(audio: Path, idioma: str = "es") -> list[dict] | None:
    """Palabras de la locución con su inicio y fin, transcritas con Whisper."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper no está instalado: los tiempos serán aproximados.")
        return None
    print("Transcribiendo el audio…")
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    segmentos, _ = modelo.transcribe(str(audio), language=idioma, vad_filter=True, word_timestamps=True)
    return [{"w": w.word.strip(), "inicio": w.start, "fin": w.end}
            for seg in segmentos for w in (seg.words or []) if w.word.strip()]


def palabras_aproximadas(escenas: list[Escena], duracion: float) -> list[dict]:
    """Sin transcripción: reparte las palabras del guion a lo largo del audio."""
    texto = " ".join(e.texto for e in escenas).split()
    paso = duracion / max(len(texto), 1)
    return [{"w": w, "inicio": i * paso, "fin": (i + 1) * paso - .05} for i, w in enumerate(texto)]


def _tokens(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9ñ]+", _sin_tildes(texto))


def calcular_tiempos(escenas: list[Escena], duracion: float) -> None:
    """Escenas sin inicio fijado se reparten el hueco entre marcas según sus palabras."""
    escenas[0].inicio = escenas[0].inicio or 0.0
    pesos = [max(len(e.texto.split()), 5) for e in escenas]
    anclas = [i for i, e in enumerate(escenas) if e.inicio is not None] + [len(escenas)]
    for a, b in zip(anclas, anclas[1:]):
        t0 = escenas[a].inicio
        t1 = escenas[b].inicio if b < len(escenas) else duracion
        if t1 <= t0:
            sys.exit(f"Las marcas de tiempo del guion no van en orden (escena {b + 1}).")
        t = t0
        for i in range(a, b):
            escenas[i].inicio = t
            t += (t1 - t0) * pesos[i] / sum(pesos[a:b])
    for e, sig in zip(escenas, escenas[1:] + [None]):
        e.fin = sig.inicio if sig else duracion


# ---------------------------------------------------------------- montaje

def _momento(e: Escena, pos_tokens: int) -> float:
    """Segundo en que la voz llega a la palabra número pos_tokens (en piezas) de la escena."""
    cuenta = 0
    for p in e.palabras:
        if cuenta >= pos_tokens:
            return p["inicio"]
        cuenta += len(_tokens(p["w"])) or 1
    return e.palabras[-1]["inicio"] if e.palabras else e.inicio


def _destacados(e: Escena) -> list[dict]:
    """Cifras, cantidades con unidad y conceptos en MAYÚSCULAS del guion, más los
    marcados con '* TEXTO', para mostrarlos como gráfico editorial."""
    out = [{"texto": d["texto"], "inicio": _momento(e, d["pos"])} for d in e.destacados]
    ws = e.palabras
    k = 0
    while k < len(ws):
        w = re.sub(r"[.,;:!?…]+$", "", ws[k]["w"])
        sig = re.sub(r"[.,;:!?…]+$", "", ws[k + 1]["w"]).lower() if k + 1 < len(ws) else ""
        if re.match(r"^-?\$\d", w):
            texto = w + (" " + sig.upper() if sig in ("million", "billion", "millones") else "")
            out.append({"texto": texto, "inicio": ws[k]["inicio"]})
        elif re.match(r"^\d[\d,.]*%?$", w) and sig in UNIDADES:
            out.append({"texto": f"{w} {sig.upper()}", "inicio": ws[k]["inicio"]})
        elif len(w) > 1 and w.isupper() and re.search("[A-Z]", w):
            grupo = [w]
            while k + 1 < len(ws) and re.sub(r"[.,;:!?…]+$", "", ws[k + 1]["w"]).isupper():
                k += 1
                grupo.append(re.sub(r"[.,;:!?…]+$", "", ws[k]["w"]))
            out.append({"texto": " ".join(grupo), "inicio": ws[k - len(grupo) + 1]["inicio"]})
        k += 1
    for d in out:
        d["fin"] = min(d["inicio"] + 1.9, e.fin)
        d["color"] = "#F87171" if e.mood == "crash" or d["texto"].startswith("-") else None
    return out


ORDEN_RESERVA = ["sombra", "parallax", "persiana", "whip", "iris", "flash"]


def dirigir_transiciones(planos: list[dict], escenas: list[Escena], objetos: list[dict], sonidos: list) -> None:
    """Elige la transición de cada corte según lo que pasa en la historia, sin repetir
    nunca la misma dos veces seguidas."""
    anterior = None
    intra = ["sombra", "parallax", "whip", "persiana"]
    for n, pl in enumerate(planos[1:], 1):
        prev = planos[n - 1]
        e, ep = escenas[pl["escena"]], escenas[prev["escena"]]
        if pl["primero"]:
            ids, ids_prev = {f["id"] for f in pl["personajes"]}, {f["id"] for f in prev["personajes"]}
            if e.transicion:
                tipo = e.transicion
            elif e.sello or (e.mood == "crash" and ep.mood == "crash"):
                tipo = "flash"            # giro dramático
            elif e.mood != ep.mood and "crash" in (e.mood, ep.mood):
                tipo = "whip"             # causa -> consecuencia
            elif ids != ids_prev:
                tipo = "persiana"         # cambio de perspectiva / revelación
            else:
                tipo = "parallax"         # misma historia, nuevo lugar
            dur = .7
        else:
            # Un objeto que se acaba de ver: la luz se cierra sobre él.
            if any(prev["inicio"] <= o["inicio"] < prev["fin"] for o in objetos):
                tipo = "iris"
            else:
                tipo = intra[n % len(intra)]
            dur = .45
        if tipo == anterior:
            tipo = next(t for t in ORDEN_RESERVA[n % 6:] + ORDEN_RESERVA if t != anterior)
        if tipo == "iris":
            dur = .8
        pl["transicion"] = {"tipo": tipo, "dur": min(dur, (pl["fin"] - pl["inicio"]) * .5),
                            "dir": 1 if n % 2 else -1, "foco": [.5, .36]}
        sonidos.append({"whip": ("whoosh", pl["inicio"]), "sombra": ("whoosh", pl["inicio"]),
                        "persiana": ("whoosh", pl["inicio"]), "parallax": ("whoosh", pl["inicio"]),
                        "iris": ("brillo", pl["inicio"] + .3),
                        "flash": ("golpe" if e.mood == "crash" else "brillo", pl["inicio"] + .1)}[tipo])
        anterior = tipo


MOVIMIENTOS = ["acercar", "izquierda", "alejar", "derecha", "subir"]


def construir_montaje(escenas: list[Escena], palabras: list[dict], bloques: list, ancho: int, alto: int) -> dict:
    for p in palabras:
        for e in escenas:
            if e.inicio <= p["inicio"] < e.fin:
                e.palabras.append(p)
                break

    planos, sellos, subtitulos, sonidos, objetos, editoriales = [], [], [], [], [], []
    saldos: dict[str, float] = {}  # último saldo mostrado de cada personaje
    n_plano = 0
    mood_anterior = None
    for e in escenas:
        # Cortes: en pausas de la frase a partir de 1.6 s, o a la fuerza a los 3 s.
        cortes = [e.inicio]
        for p, sig in zip(e.palabras, e.palabras[1:]):
            dur = sig["inicio"] - cortes[-1]
            if (dur >= 1.6 and re.search(r"[.,;:?!…]$", p["w"])) or dur >= 3.0:
                cortes.append(sig["inicio"] - 0.05)
        if e.fin - cortes[-1] < 0.9 and len(cortes) > 1:
            cortes.pop()
        cortes.append(e.fin)

        varios = len(e.personajes) > 1
        figuras = []
        for i, m, saldo, accion_fija in e.personajes:
            antes = saldos.get(i, 0.0)
            if saldo is not None:
                antes = saldo[0] if saldo[0] is not None else antes
                saldo = saldo[1]
                saldos[i] = saldo
            figuras.append({"id": i, "mood": m, "saldo": saldos.get(i), "fija": accion_fija,
                            "antes": antes if saldo is not None else saldos.get(i)})
            if saldo is not None and saldo != antes:
                sonidos.append(("caja" if saldo > antes else "golpe", e.inicio + .2))
        tipos = (["grupo", "primer", "primer", "grupo", "medio", "medio"] if varios
                 else ["medio", "primer", "medio", "primer"])
        ultimo_aludido = None
        for j, (ini, fin) in enumerate(zip(cortes, cortes[1:])):
            tipo = tipos[j % len(tipos)]
            foco = sum(1 for k in range(j) if tipos[k % len(tipos)] != "grupo") if varios else 0
            # Si la frase nombra a un personaje del grupo, el primer plano es suyo.
            dichas = [tok for p in e.palabras if ini <= p["inicio"] < fin for tok in _tokens(p["w"])]
            ids = [i for i, *_ in e.personajes]
            for tok in dichas:
                aludido = next((v for k, v in ALUDE.items() if tok.startswith(k)), None)
                if aludido in ids:
                    ultimo_aludido = aludido
                    break
            # Sin nombre en la frase, seguimos con el último personaje mencionado.
            if varios and tipo != "grupo" and ultimo_aludido in ids:
                foco = ids.index(ultimo_aludido)
            if not varios:  # alterna el escenario de la escena con el del personaje
                casa = CASA[e.personajes[0][0]]
                lugar = (e.lugar or casa) if j % 3 != 2 else casa
            elif tipo == "grupo":
                lugar = e.lugar or CASA[e.personajes[0][0]]
            else:  # primer plano de uno del grupo: en su propio escenario
                lugar = CASA[e.personajes[foco % len(e.personajes)][0]]
            planos.append({
                "lugar": lugar, "escena_inicio": e.inicio,
                "inicio": ini, "fin": fin, "mood": e.mood,
                "personajes": [dict(f, accion=f["fija"] or AUTO[f["mood"]][(n_plano + k) % len(AUTO[f["mood"]])])
                               for k, f in enumerate(figuras)],
                "tipo": tipo, "foco": foco,
                "mov": MOVIMIENTOS[n_plano % len(MOVIMIENTOS)], "escena": escenas.index(e), "primero": j == 0,
                "dir": 1 if n_plano % 2 else -1, "semilla": n_plano * 17 + 3,
            })
            n_plano += 1
        for ob in e.objetos:
            ini = _momento(e, ob["pos"])
            dur = 2.6 if ob["tipo"] == "billetes" else 2.0
            objetos.append(dict(ob, inicio=ini, fin=min(ini + dur, e.fin),
                                saldo=saldos.get(e.personajes[0][0]),
                                desde=ob["desde"] if ob["desde"] is not None else 0))
            sonidos.append({"movil": ("brillo", ini + .3), "tarjeta": ("golpe", ini + .5),
                            "billetes": ("caja", ini + .2)}[ob["tipo"]])
        if e.sello:
            sellos.append({"inicio": e.inicio + .1, "fin": min(e.inicio + 1.6, e.fin), "texto": e.sello,
                           "color": "#ef4444" if e.mood == "crash" else "#facc15"})
            sonidos.append(("golpe" if e.mood == "crash" else "caja", e.inicio + .1))
        mood_anterior = e.mood
        editoriales += _destacados(e)

    dirigir_transiciones(planos, escenas, objetos, sonidos)
    # Gráficos editoriales: no encima de un objeto o un sello, y con aire entre ellos.
    ocupado = [(o["inicio"], o["fin"]) for o in objetos] + [(x["inicio"], x["fin"]) for x in sellos]
    elegidos = []
    for ed in sorted(editoriales, key=lambda x: x["inicio"]):
        if any(a - .2 < ed["inicio"] < b + .2 for a, b in ocupado):
            continue
        if elegidos and ed["inicio"] - elegidos[-1]["inicio"] < 2.4:
            continue
        elegidos.append(ed)
        sonidos.append(("brillo", ed["inicio"]))
    editoriales = elegidos

    # Texto en pantalla: los mismos bloques del SRT, con la palabra que suena resaltada.
    for b in bloques:
        mood = next((e.mood for e in escenas if e.inicio <= b.palabras[0].inicio < e.fin), "neutral")
        lineas = []
        for ln in b.lineas:
            fila = []
            for i in ln:
                w = b.palabras[i]
                clave = COLOR_CLAVE[mood] if (_tokens(w.texto) and _tokens(w.texto)[0] in CLAVE) \
                    or re.search(r"\d", w.texto) else None
                fila.append({"w": w.texto, "inicio": w.inicio, "fin": w.fin, "clave": clave})
            lineas.append(fila)
        subtitulos.append({"inicio": b.inicio, "fin": b.fin, "lineas": lineas})

    return {"ancho": ancho, "alto": alto, "planos": planos, "sellos": sellos,
            "subtitulos": subtitulos, "sonidos": sonidos, "objetos": objetos,
            "editoriales": editoriales}


# ---------------------------------------------------------------- imagen

def renderizar_imagen(html: Path, montaje: dict, desde: float, hasta: float, destino: Path,
                      cuadros: int | None = None, etiqueta: str = "") -> None:
    from playwright.sync_api import sync_playwright

    total = cuadros if cuadros is not None else int((hasta - desde) * FPS)
    ffmpeg = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
         "-c:v", "mjpeg", "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "19", "-pix_fmt", "yuv420p", str(destino)],
        stdin=subprocess.PIPE)
    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None)
        pagina = navegador.new_page(viewport={"width": 1280, "height": 900})
        pagina.add_init_script("window.requestAnimationFrame = () => 0;")
        pagina.goto(html.resolve().as_uri())
        pagina.evaluate("document.fonts.ready")
        for js in ("escenarios.js", "transiciones.js", "rostros.js", "motor.js"):
            pagina.evaluate((Path(__file__).parent / js).read_text(encoding="utf-8"))
        pagina.evaluate("tl => __configurar(tl)", montaje)
        for cuadro in range(total):
            t = desde + cuadro / FPS  # cada cuadro depende solo de t: se puede renderizar por trozos
            datos = pagina.evaluate(
                "t => { __cuadro(t); return document.getElementById('stage').toDataURL('image/jpeg', 0.9); }", t)
            ffmpeg.stdin.write(base64.b64decode(datos.split(",", 1)[1]))
            if cuadro % (FPS * 10) == 0:
                print(f"  {etiqueta}cuadro {cuadro}/{total}", flush=True)
        navegador.close()
    ffmpeg.stdin.close()
    if ffmpeg.wait() != 0:
        sys.exit("ffmpeg falló al codificar la imagen.")


# ---------------------------------------------------------------- sonido

def efectos_de_sonido(sonidos: list, duracion: float, destino: Path, tasa: int = 44100) -> None:
    """Sintetiza whoosh, golpes y brillos y los coloca en una pista aparte."""
    import numpy as np

    rng = np.random.default_rng(7)

    def env(n, ataque, caida):
        t = np.arange(n) / tasa
        return np.minimum(t / ataque, 1) * np.exp(-np.maximum(t - ataque, 0) / caida)

    def soplo(semilla: int, tono: float):
        """Transición suave: aire filtrado que sube y baja, con un acorde tenue
        debajo. Sin ataques bruscos ni agudos que cansen el oído."""
        r = np.random.default_rng(semilla)
        n = int(.75 * tasa)
        ruido = r.standard_normal(n)
        corte = .006 + .05 * np.sin(np.linspace(0, np.pi, n))  # el filtro se abre y se cierra
        out, y1, y2 = np.zeros(n), 0.0, 0.0
        for i in range(n):  # paso bajo de 2 polos: sin siseo agudo
            y1 += corte[i] * (ruido[i] - y1)
            y2 += corte[i] * (y1 - y2)
            out[i] = y2
        out /= np.abs(out).max() + 1e-9
        t = np.arange(n) / tasa
        acorde = sum(np.sin(2 * np.pi * f * tono * t) for f in (220, 277.2, 329.6)) / 3
        v = np.hanning(n) ** 1.5
        return (out * .32 + acorde * .07) * v

    def golpe():
        n = int(.8 * tasa)
        t = np.arange(n) / tasa
        frec = 72 * np.exp(-t * 3) + 44
        return np.sin(2 * np.pi * np.cumsum(frec) / tasa) * env(n, .018, .32) * .5

    def brillo():
        n = int(1.0 * tasa)
        t = np.arange(n) / tasa
        return sum(np.sin(2 * np.pi * f * t) for f in (880, 1108.7, 1318.5)) / 3 * env(n, .012, .35) * .3

    def caja():
        n = int(.7 * tasa)
        t = np.arange(n) / tasa
        cling = (np.sin(2 * np.pi * 1760 * t) + np.sin(2 * np.pi * 2217 * t)) / 2 * env(n, .006, .14)
        cling[int(.12 * tasa):] += cling[:n - int(.12 * tasa)] * .6
        return cling * .3

    soplos = [soplo(k, f) for k, f in enumerate((1.0, 1.122, .891))]
    banco = {"golpe": golpe(), "brillo": brillo(), "caja": caja()}
    pista = np.zeros(int((duracion + 2) * tasa))
    ultimo, n_soplo = -1.0, 0
    for nombre, t in sorted(sonidos, key=lambda x: x[1]):
        if t - ultimo < .3:  # dos efectos casi a la vez se pisan: suena solo el primero
            continue
        ultimo = t
        if nombre == "whoosh":
            s = soplos[n_soplo % len(soplos)]  # tres variantes para que no suene repetitivo
            n_soplo += 1
        else:
            s = banco[nombre]
        i = int(max(t - (.35 if nombre == "whoosh" else 0), 0) * tasa)
        pista[i:i + len(s)] += s[:len(pista) - i]
    pista = np.clip(pista, -1, 1)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(tasa)
        w.writeframes((pista * 32767).astype("<i2").tobytes())


def mezclar(imagen: Path, audio: Path, sfx: Path, musica: Path | None, desde: float, hasta: float,
            final: Path) -> None:
    """Une la imagen con la voz, los efectos (y la música, si hay) en el MP4 final."""
    cmd = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(imagen),
           "-ss", str(desde), "-t", str(hasta - desde), "-i", str(audio),
           "-ss", str(desde), "-t", str(hasta - desde), "-i", str(sfx)]
    mezcla = "[1:a]volume=1.0[v];[2:a]volume=0.4,lowpass=f=6500[s];"
    if musica:
        cmd += ["-stream_loop", "-1", "-ss", str(desde), "-t", str(hasta - desde), "-i", str(musica)]
        # La música baja sola cuando hablas (sidechain).
        mezcla += ("[3:a]volume=0.35[m0];[v]asplit[v1][vk];[m0][vk]sidechaincompress=threshold=0.03:"
                   "ratio=8:attack=20:release=400[m];[v1][s][m]amix=inputs=3:normalize=0[a0]")
    else:
        mezcla += "[v][s]amix=inputs=2:normalize=0[a0]"
    # YouTube reproduce a unos -14 LUFS y no sube lo que llega bajo: se entrega ya a ese nivel.
    mezcla += ";[a0]loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]"
    cmd += ["-filter_complex", mezcla, "-map", "0:v", "-map", "[a]", "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True)


def _trozo(args: tuple) -> None:
    renderizar_imagen(*args)


def renderizar_paralelo(html: Path, montaje: dict, desde: float, hasta: float, destino: Path,
                        trozos: int = 0) -> None:
    """Reparte los cuadros en varios navegadores a la vez (uno por núcleo) y une los
    trozos sin recodificar. Cada cuadro depende solo de su tiempo, así que el
    resultado es idéntico al de un solo navegador."""
    import multiprocessing as mp
    trozos = trozos or max(1, min(os.cpu_count() or 1, 4))
    total = int(round((hasta - desde) * FPS))
    if trozos == 1 or total < FPS * 20:
        renderizar_imagen(html, montaje, desde, hasta, destino, total)
        return
    limites = [round(total * k / trozos) for k in range(trozos + 1)]
    partes = [destino.with_name(f"{destino.stem}.{k}.mp4") for k in range(trozos)]
    tareas = [(html, montaje, desde + limites[k] / FPS, desde + limites[k + 1] / FPS, partes[k],
               limites[k + 1] - limites[k], f"[{k + 1}/{trozos}] ") for k in range(trozos)]
    with mp.get_context("spawn").Pool(trozos) as pool:
        pool.map(_trozo, tareas)
    lista = destino.with_name(f"{destino.stem}.txt")
    lista.write_text("".join(f"file '{p.name}'\n" for p in partes), encoding="utf-8")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lista), "-c", "copy", str(destino)], check=True)
    for p in partes + [lista]:
        p.unlink()


# ---------------------------------------------------------------- principal

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("guion", type=Path)
    parser.add_argument("--salida", type=Path, default=RAIZ / "salida")
    parser.add_argument("--desde", type=float, default=0.0)
    parser.add_argument("--hasta", type=float)
    parser.add_argument("--forzar", action="store_true", help="renderizar aunque el validador encuentre errores")
    parser.add_argument("--palabras", type=Path, help="JSON con [{w, inicio, fin}] en vez de transcribir")
    parser.add_argument("--trozos", type=int, default=0, help="navegadores en paralelo (0 = uno por núcleo, máx. 4)")
    args = parser.parse_args()

    meta, escenas = leer_guion(args.guion)
    if "audio" not in meta:
        sys.exit("El guion necesita 'audio: ruta/al/audio.mp3' en la cabecera.")
    audio = (RAIZ / meta["audio"]).resolve()
    if not audio.exists():
        if os.environ.get("OMITIR_SIN_AUDIO"):
            print(f"Aún no está el audio {meta['audio']}: me salto {args.guion}.")
            return
        sys.exit(f"No encuentro el audio: {meta['audio']}")
    musica = (RAIZ / meta["musica"]).resolve() if meta.get("musica") else None
    if musica and not musica.exists():
        sys.exit(f"No encuentro la música: {meta['musica']}")
    idioma = str(meta.get("idioma", "es")).lower()
    if idioma not in TEXTOS:
        sys.exit(f"Idioma no soportado: {idioma}. Opciones: {', '.join(TEXTOS)}")
    if idioma == "en":
        CLAVE.update(CLAVE_EN)
        ALUDE.clear(); ALUDE.update(ALUDE_EN)
    formato = str(meta.get("formato", "vertical")).lower()
    if formato not in FORMATOS:
        sys.exit(f"Formato desconocido: {formato}. Opciones: {', '.join(FORMATOS)}")
    html = RAIZ / meta.get("personajes", "personajes/elenco-finanzas-neo-noir-v3.html")

    duracion = duracion_audio(audio)
    nombre = args.guion.stem
    args.salida.mkdir(parents=True, exist_ok=True)

    if args.palabras:
        palabras = json.loads(args.palabras.read_text(encoding="utf-8"))
    else:
        palabras = transcribir(audio, idioma) or palabras_aproximadas(escenas, duracion)
        (args.salida / f"{nombre}.palabras.json").write_text(
            json.dumps(palabras, ensure_ascii=False), encoding="utf-8")
        if os.environ.get("MOSTRAR_PALABRAS"):
            print("PALABRAS " + json.dumps(palabras, ensure_ascii=False))
    # El texto manda el guion; la voz solo da los tiempos.
    informe = st.Informe()
    del_guion = st.alinear([e.texto for e in escenas], palabras, duracion, informe)
    for n, e in enumerate(escenas):
        primera = next((p for p in del_guion if p.escena == n), None)
        if n and e.inicio is None and primera and primera.cuadrada:
            e.inicio = max(primera.inicio - 0.12, 0.0)
    calcular_tiempos(escenas, duracion)
    bloques = st.agrupar(del_guion, idioma)
    st.validar(bloques, del_guion, duracion, idioma, informe)
    (args.salida / f"{nombre}.informe.md").write_text(informe.markdown(), encoding="utf-8")
    (args.salida / f"{nombre}.srt").write_text(st.srt(bloques), encoding="utf-8")
    print(f"Subtítulos: {len(bloques)} bloques, {len(informe.errores)} errores, {len(informe.avisos)} avisos "
          f"(ver {nombre}.informe.md)")
    for err in informe.errores:
        print("  ERROR:", err)
    if informe.errores and not args.forzar:
        sys.exit("Los subtítulos no pasan la validación. Corrige el guion o usa --forzar.")
    palabras_guion = [{"w": p.texto, "inicio": p.inicio, "fin": p.fin} for p in del_guion]
    montaje = construir_montaje(escenas, palabras_guion, bloques, *FORMATOS[formato])
    montaje["textos"] = TEXTOS[idioma]

    desde, hasta = args.desde, min(args.hasta or duracion, duracion)
    print(f"Audio: {audio.name} ({duracion:.1f} s), {len(escenas)} escenas, "
          f"{len(montaje['planos'])} planos, formato {formato}:")
    for e in escenas:
        print(f"  {e.inicio:6.1f}–{e.fin:6.1f} s  " + ", ".join(f"{p}={m}" + (f" ${s[1]:,.0f}" if s is not None else "") for p, m, s, _ in e.personajes))

    trabajo = args.salida / f".{nombre}"
    trabajo.mkdir(exist_ok=True)
    imagen, sfx = trabajo / "imagen.mp4", trabajo / "efectos.wav"
    renderizar_paralelo(html, montaje, desde, hasta, imagen, args.trozos)
    efectos_de_sonido(montaje["sonidos"], duracion, sfx)

    final = args.salida / f"{nombre}.mp4"
    mezclar(imagen, audio, sfx, musica, desde, hasta, final)
    for f in trabajo.iterdir():
        f.unlink()
    trabajo.rmdir()
    print(f"Listo: {final}")


if __name__ == "__main__":
    main()
