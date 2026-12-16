"""Alineación forzada del guion con la voz.

El texto lo pone SIEMPRE el guion. Aquí solo se decide en qué momento suena cada
palabra, en tres pasos:

1. Alineación forzada CTC (modelo MMS de torchaudio): recibe el audio y el texto
   exacto del guion y devuelve inicio y fin de cada palabra. No transcribe, así que
   no puede confundir "heir" con "air": solo ubica las palabras que ya conoce.
2. Silencios reales del mp3 (ffmpeg silencedetect): marcan las pausas de la voz
   para que los bloques de subtítulos solo se corten donde se respira.
3. Control cruzado con Whisper: transcribe aparte y se compara con el guion. Si la
   voz se saltó o añadió una frase, el informe lo dice y el render se detiene.

Las cifras se pasan a palabras SOLO para alinear ("$5,000,000" -> "five million
dollars"); en pantalla se quedan como están en el guion.
"""
from __future__ import annotations

import difflib
import re
import subprocess
import unicodedata

MUESTREO = 16000

UNIDADES_DINERO = {"en": ("dollars", "dollar"), "es": ("dólares", "dólar")}
SUFIJOS = {"k": 1e3, "m": 1e6, "mm": 1e6, "b": 1e9, "bn": 1e9, "t": 1e12}
SIMBOLOS = {"en": {"&": "and", "%": "percent", "+": "plus", "=": "equals", "@": "at", "#": "number"},
            "es": {"&": "y", "%": "por ciento", "+": "más", "=": "igual a", "@": "arroba", "#": "número"}}


# ---------------------------------------------------------------- texto -> palabras habladas

def _plano(s: str) -> str:
    """Minúsculas sin tildes, solo letras y apóstrofo (lo que entiende el modelo MMS)."""
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z' ]+", " ", s.replace("’", "'")).strip()


def _numero(valor: float, idioma: str, ano: bool = False) -> str:
    from num2words import num2words
    if ano and idioma == "en" and valor.is_integer() and 1100 <= valor <= 2099:
        return num2words(int(valor), lang="en", to="year")
    texto = num2words(int(valor) if valor.is_integer() else valor, lang=idioma)
    # En EE. UU. se dice "one hundred fifty", sin "and".
    return re.sub(r"\band\b", " ", texto) if idioma == "en" else texto


def verbalizar(palabra: str, idioma: str = "en") -> list[str]:
    """Cómo se dice una palabra del guion, en piezas que el modelo puede alinear.
    'heir' -> ['heir']; '$5,000,000' -> ['five', 'million', 'dollars']; '—' -> []."""
    w = palabra.strip().strip("\"“”«»()[]¿¡")
    for k, v in SIMBOLOS[idioma].items():
        if w == k:
            return v.split()
    piezas: list[str] = []
    # Guiones que unen palabras ("con-artist", "artist—from"): cada parte por separado.
    for parte in re.split(r"[—–]|(?<=[a-zA-Z])-(?=[a-zA-Z])|/", w):
        piezas += _verbalizar_parte(parte, idioma)
    return [p for p in piezas if p]


def _verbalizar_parte(w: str, idioma: str) -> list[str]:
    w = w.strip(".,;:!?…\"'“”")
    if not w:
        return []
    miles, decimal = (",", ".") if idioma == "en" else (".", ",")
    m = re.fullmatch(r"(-?)(\$?)(\d[\d.,]*)(%|[kKmMbBtT][mMnN]?|x|X)?(st|nd|rd|th|º|ª)?(s)?", w)
    if m:
        signo, dolar, cifra, sufijo, ordinal, plural = m.groups()
        # "5,000,000" / "5.000.000" / "1.5" / "2,5"
        for mi, de in ((miles, decimal), (decimal, miles)):  # el guion puede usar cualquiera
            if re.fullmatch(rf"\d{{1,3}}(\{mi}\d{{3}})+(\{de}\d+)?", cifra):
                cifra = cifra.replace(mi, "").replace(de, ".")
                break
        else:
            cifra = cifra.replace(decimal, ".").replace(",", ".")
        try:
            valor = float(cifra)
        except ValueError:
            return _plano(w).split()
        sufijo_l = (sufijo or "").lower()
        out: list[str] = []
        if signo:
            out.append("minus" if idioma == "en" else "menos")
        if ordinal and valor.is_integer():
            from num2words import num2words
            out += _plano(num2words(int(valor), lang=idioma, to="ordinal")).split()
            return out
        if sufijo_l in SUFIJOS:
            # "$5M" se dice "five million", no "five million" + "m".
            nombres = {"k": "thousand", "m": "million", "mm": "million", "b": "billion", "bn": "billion",
                       "t": "trillion"} if idioma == "en" else \
                      {"k": "mil", "m": "millones", "mm": "millones", "b": "mil millones", "bn": "mil millones",
                       "t": "billones"}
            out += _plano(_numero(valor, idioma)).split() + nombres[sufijo_l].split()
        else:
            out += _plano(_numero(valor, idioma, ano=not dolar and not sufijo)).split()
            if plural and not dolar:  # "1980s" -> "nineteen eighties"
                out[-1] = out[-1][:-1] + "ies" if out[-1].endswith("y") else out[-1] + "s"
        if sufijo_l == "%":
            out += SIMBOLOS[idioma]["%"].split()
        if sufijo_l == "x":
            out.append("x" if idioma == "en" else "veces")
        if dolar:
            out.append(_plano(UNIDADES_DINERO[idioma][0]))
        return out
    w = w.replace("&", f" {SIMBOLOS[idioma]['&']} ").replace("%", f" {SIMBOLOS[idioma]['%']}")
    return _plano(w).split()


# ---------------------------------------------------------------- audio

def cargar_audio(ruta):
    """mp3 -> onda mono a 16 kHz (float32), leída con ffmpeg."""
    import numpy as np
    crudo = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(ruta), "-ac", "1",
                            "-ar", str(MUESTREO), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(crudo, dtype="<f4").copy()


def silencios(ruta, umbral_db: float = -35.0, minimo: float = 0.2) -> list[tuple[float, float]]:
    """Tramos de silencio reales del mp3 (inicio, fin) en segundos."""
    log = subprocess.run(["ffmpeg", "-nostdin", "-i", str(ruta), "-af",
                          f"silencedetect=noise={umbral_db}dB:d={minimo}", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    inicios = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    fines = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    return [(max(a, 0.0), b) for a, b in zip(inicios, fines)]


# ---------------------------------------------------------------- alineación forzada

def _emisiones(modelo, onda, ventana: float = 20.0, contexto: float = 1.0):
    """Probabilidades del modelo por tramos de 20 s (con 1 s de contexto a cada lado),
    para no disparar la memoria con locuciones largas."""
    import torch
    n = len(onda)
    paso, ctx = int(ventana * MUESTREO), int(contexto * MUESTREO)
    trozos = []
    for ini in range(0, n, paso):
        fin = min(ini + paso, n)
        a, b = max(0, ini - ctx), min(n, fin + ctx)
        x = torch.from_numpy(onda[a:b]).unsqueeze(0)
        with torch.inference_mode():
            em, _ = modelo(x)
        em = em[0]
        por_muestra = em.shape[0] / (b - a)
        i0 = round((ini - a) * por_muestra)
        i1 = i0 + round((fin - ini) * por_muestra)
        trozos.append(em[i0:i1])
    return torch.cat(trozos)


def alinear_forzado(ruta_audio, palabras_guion: list[str], idioma: str = "en") -> tuple[list[dict], float]:
    """Inicio, fin y confianza de cada palabra del guion dentro del audio.
    Devuelve ([{w, inicio, fin, conf}], duración)."""
    import torch
    import torchaudio

    onda = cargar_audio(ruta_audio)
    duracion = len(onda) / MUESTREO
    paquete = torchaudio.pipelines.MMS_FA
    modelo = paquete.get_model(with_star=False)
    modelo.eval()
    emision = _emisiones(modelo, onda)

    piezas_por_palabra = [verbalizar(w, idioma) for w in palabras_guion]
    habladas = [p for ps in piezas_por_palabra for p in ps]
    # Letras fuera del diccionario del modelo (no debería quedar ninguna tras _plano).
    dic = paquete.get_dict(star=None)
    habladas = ["".join(c for c in p if c in dic) or "a" for p in habladas]
    tokenizador, alineador = paquete.get_tokenizer(), paquete.get_aligner()
    tramos = alineador(emision, tokenizador(habladas))
    seg_por_cuadro = duracion / emision.shape[0]

    resultado, k = [], 0
    ultimo_fin = 0.0
    for w, ps in zip(palabras_guion, piezas_por_palabra):
        if not ps:  # signo suelto ("—"): va pegado a la palabra anterior
            resultado.append({"w": w, "inicio": ultimo_fin, "fin": ultimo_fin, "conf": 1.0, "sin_voz": True})
            continue
        spans = [s for pieza in tramos[k:k + len(ps)] for s in pieza]
        k += len(ps)
        ini, fin = spans[0].start * seg_por_cuadro, spans[-1].end * seg_por_cuadro
        largo = sum(len(s) for s in spans) or 1
        conf = sum(s.score * len(s) for s in spans) / largo
        resultado.append({"w": w, "inicio": round(ini, 3), "fin": round(fin, 3), "conf": round(float(conf), 3)})
        ultimo_fin = fin
    return resultado, duracion


# ---------------------------------------------------------------- control cruzado

def transcribir(ruta_audio, idioma: str = "en", modelo: str = "base") -> list[dict]:
    from faster_whisper import WhisperModel
    m = WhisperModel(modelo + (".en" if idioma == "en" and "." not in modelo else ""), device="cpu",
                     compute_type="int8")
    segs, _ = m.transcribe(str(ruta_audio), language=idioma, vad_filter=True, word_timestamps=True,
                           beam_size=1)
    return [{"w": w.word.strip(), "inicio": w.start, "fin": w.end}
            for s in segs for w in (s.words or []) if w.word.strip()]


def comparar(palabras_guion: list[dict], oidas: list[dict], idioma: str, homofonos: dict) -> dict:
    """Compara el guion con lo que oyó Whisper. Solo informa: el texto final es el del guion.
    Devuelve {'errores': [...], 'avisos': [...], 'correcciones': [...]}."""
    g = [(t, i) for i, p in enumerate(palabras_guion) for t in verbalizar(p["w"], idioma)]
    o = [(t, j) for j, p in enumerate(oidas) for t in verbalizar(p["w"], idioma)]
    sm = difflib.SequenceMatcher(None, [t for t, _ in g], [t for t, _ in o], autojunk=False)
    out = {"errores": [], "avisos": [], "correcciones": []}

    def frase(i0, i1):
        idx = sorted({g[k][1] for k in range(i0, i1)})
        return " ".join(palabras_guion[i]["w"] for i in idx), palabras_guion[idx[0]]["inicio"]

    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            continue
        oido = " ".join(t for t, _ in o[b1:b2])
        if op == "replace" and (a2 - a1) == (b2 - b1) <= 3:
            for k in range(a2 - a1):
                tg, to = g[a1 + k][0], o[b1 + k][0]
                tipo = " (homófono)" if to in homofonos.get(tg, set()) or tg in homofonos.get(to, set()) else ""
                out["correcciones"].append(f"«{to}» → «{tg}»{tipo}")
            continue
        if op in ("delete", "replace") and a2 - a1 >= 4:
            texto, t = frase(a1, a2)
            confs = [palabras_guion[i]["conf"] for i in {g[k][1] for k in range(a1, a2)}
                     if palabras_guion[i].get("conf") is not None]
            dudosa = confs and sum(confs) / len(confs) < 0.35
            msg = f"Hacia {t:.1f} s la voz no parece decir «{texto}»" + (f" (se oye «{oido}»)" if oido else "")
            (out["errores"] if dudosa else out["avisos"]).append(msg)
        elif op == "insert" and b2 - b1 >= 4:
            t = oidas[o[b1][1]]["inicio"]
            out["avisos"].append(f"Hacia {t:.1f} s la voz dice «{oido}», que no está en el guion")
        elif a2 > a1:
            texto, t = frase(a1, a2)
            out["correcciones"].append(f"«{oido or '—'}» → «{texto}»")
    return out
