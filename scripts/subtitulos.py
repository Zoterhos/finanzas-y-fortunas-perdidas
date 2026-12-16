"""Subtítulos a partir del guion aprobado, con los tiempos reales del audio.

El texto SIEMPRE sale del guion. La transcripción automática solo aporta en qué
momento suena cada palabra. Después se agrupan las palabras en bloques legibles
y un validador comprueba las reglas antes de renderizar.

Reglas (canal Behind The Dollar):
- bloques de 4 a 8 palabras, de al menos 1.2 s;
- como mucho 2 líneas equilibradas de hasta 42 caracteres;
- cortes solo en pausas naturales (puntuación o respiración de la voz);
- nunca una línea que termine en artículo, preposición o conjunción.
"""
from __future__ import annotations

import difflib
import re
import unicodedata
from dataclasses import dataclass, field

MIN_PALABRAS, MAX_PALABRAS = 4, 8
MIN_DURACION = 1.2
MAX_CARACTERES = 42
PAUSA = 0.25  # silencio entre palabras que cuenta como respiración

COLGANTES = {
    "en": set("""a an the of to in on at by for from with into onto over under about as and or but
nor so if than that this these those my your his her its our their is are was were be""".split()),
    "es": set("""el la los las un una unos unas de del a al en con por para sin sobre y o u e ni que
se su sus mi mis tu tus lo le les como más""".split()),
}
# Pares que una transcripción confunde a menudo. Solo sirven para el informe:
# el texto final es siempre el del guion.
HOMOFONOS = {
    "heir": {"air", "err", "ere"}, "nights": {"knights"}, "principal": {"principle"},
    "debt": {"det", "death"}, "net": {"nit"}, "asset": {"acid"}, "stake": {"steak"},
    "vault": {"volt"}, "due": {"do", "dew"}, "diligence": {"diligents"}, "wealth": {"welt"},
    "capital": {"capitol"}, "lien": {"lean"}, "broke": {"brook"}, "sell": {"cell"},
}


def _sin_tildes(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def tokens(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9ñ]+", _sin_tildes(texto))


@dataclass
class Palabra:
    texto: str          # tal cual en el guion
    inicio: float = 0.0
    fin: float = 0.0
    oida: str | None = None  # lo que entendió la transcripción, si difiere
    cuadrada: bool = False   # tiempo sacado del audio (no interpolado)
    escena: int = 0
    pausa: bool = False      # después de esta palabra hay un silencio real en el mp3


@dataclass
class Bloque:
    palabras: list[Palabra]
    lineas: list[list[int]]  # índices de palabras por línea
    inicio: float = 0.0
    fin: float = 0.0

    @property
    def texto_lineas(self) -> list[str]:
        return [" ".join(self.palabras[i].texto for i in ln) for ln in self.lineas]


@dataclass
class Informe:
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    correcciones: list[str] = field(default_factory=list)
    datos: dict = field(default_factory=dict)

    def markdown(self) -> str:
        out = ["# Informe de subtítulos", ""]
        for k, v in self.datos.items():
            out.append(f"- {k}: {v}")
        out += ["", f"## Errores ({len(self.errores)})"] + [f"- {e}" for e in self.errores]
        out += ["", f"## Avisos ({len(self.avisos)})"] + [f"- {a}" for a in self.avisos]
        out += ["", f"## Palabras que la transcripción oyó distinto y se dejaron como en el guion "
                f"({len(self.correcciones)})"] + [f"- {c}" for c in self.correcciones]
        return "\n".join(out) + "\n"


# ---------------------------------------------------------------- alinear

def alinear(textos_escenas: list[str], voz: list[dict], duracion: float,
            informe: Informe) -> list[Palabra]:
    """Da a cada palabra del guion el tiempo en que la voz la dice."""
    palabras: list[Palabra] = []
    tok_guion: list[tuple[str, int]] = []  # (token, índice de palabra)
    for n, texto in enumerate(textos_escenas):
        for w in texto.split():
            palabras.append(Palabra(w, escena=n))
            for t in tokens(w):  # un signo suelto ("—") no se busca en el audio
                tok_guion.append((t, len(palabras) - 1))

    tok_voz: list[tuple[str, float, float, str]] = []
    for p in voz:
        ts = tokens(p["w"])
        for k, t in enumerate(ts):
            # Reparte la duración de la palabra oída entre sus piezas ("5,000" -> 5 / 000).
            d = (p["fin"] - p["inicio"]) / len(ts)
            tok_voz.append((t, p["inicio"] + k * d, p["inicio"] + (k + 1) * d, p["w"].strip()))

    sm = difflib.SequenceMatcher(None, [t for t, _ in tok_guion], [t for t, *_ in tok_voz], autojunk=False)
    tiempos: dict[int, list[tuple[float, float]]] = {}
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "equal":
            for k in range(a2 - a1):
                _, i = tok_guion[a1 + k]
                _, ini, fin, _ = tok_voz[b1 + k]
                tiempos.setdefault(i, []).append((ini, fin))
        elif op == "replace" and (a2 - a1) == (b2 - b1):
            # Mismo número de piezas: la voz dijo esto mismo pero se transcribió distinto.
            for k in range(a2 - a1):
                tg, i = tok_guion[a1 + k]
                tv, ini, fin, oida = tok_voz[b1 + k]
                tiempos.setdefault(i, []).append((ini, fin))
                palabras[i].oida = oida
                if tv in HOMOFONOS.get(tg, set()) or tg in HOMOFONOS.get(tv, set()):
                    informe.correcciones.append(f"«{oida}» → «{palabras[i].texto}» (homófono)")
                else:
                    informe.correcciones.append(f"«{oida}» → «{palabras[i].texto}»")

    for i, ts in tiempos.items():
        palabras[i].inicio, palabras[i].fin = min(a for a, _ in ts), max(b for _, b in ts)
        palabras[i].cuadrada = True
    # Signos sueltos: el tiempo de la palabra anterior, sin contar como fallo.
    for i, p in enumerate(palabras):
        if not tokens(p.texto) and i > 0 and palabras[i - 1].cuadrada:
            p.inicio = p.fin = palabras[i - 1].fin
            p.cuadrada = True

    # Las que no se encontraron en el audio: entre sus vecinas, según su longitud.
    i = 0
    while i < len(palabras):
        if palabras[i].cuadrada:
            i += 1
            continue
        j = i
        while j < len(palabras) and not palabras[j].cuadrada:
            j += 1
        t0 = palabras[i - 1].fin if i > 0 else 0.0
        t1 = palabras[j].inicio if j < len(palabras) else duracion
        pesos = [len(p.texto) + 1 for p in palabras[i:j]]
        t = t0
        for p, w in zip(palabras[i:j], pesos):
            d = (t1 - t0) * w / sum(pesos)
            p.inicio, p.fin = t, t + d * .9
            t += d
        informe.avisos.append(
            f"Sin cuadrar con el audio (tiempo estimado): «{' '.join(p.texto for p in palabras[i:j])}» "
            f"hacia {t0:.1f} s")
        i = j

    cuadradas = sum(p.cuadrada for p in palabras)
    informe.datos["Palabras del guion"] = len(palabras)
    informe.datos["Cuadradas con el audio"] = f"{cuadradas} ({100 * cuadradas / max(len(palabras), 1):.0f} %)"
    if palabras and cuadradas / len(palabras) < .85:
        informe.errores.append("Menos del 85 % del guion coincide con el audio: "
                               "¿es el guion de este audio?")
    return palabras


# ---------------------------------------------------------------- bloques

def _fin_de_frase(p: Palabra) -> bool:
    return bool(re.search(r"[.!?…]['\")]?$", p.texto))


def _pausa_natural(p: Palabra, sig: Palabra | None) -> bool:
    if sig is None or sig.escena != p.escena:
        return True
    return bool(re.search(r"[,;:.!?…—–-]['\")]?$", p.texto)) or sig.inicio - p.fin >= PAUSA \
        or p.pausa or sig.texto.startswith(("—", "–"))


def _colgante(p: Palabra, idioma: str) -> bool:
    return (tokens(p.texto) or [""])[-1] in COLGANTES[idioma] and not re.search(r"[,;:.!?…]$", p.texto)


def partir_lineas(ws: list[Palabra], idioma: str) -> list[list[int]] | None:
    """Una o dos líneas equilibradas de <= 42 caracteres, sin palabras colgando."""
    texto = " ".join(w.texto for w in ws)
    if len(texto) <= 24:
        return [list(range(len(ws)))]
    mejor, coste = None, None
    for k in range(1, len(ws)):
        l1 = " ".join(w.texto for w in ws[:k])
        l2 = " ".join(w.texto for w in ws[k:])
        if len(l1) > MAX_CARACTERES or len(l2) > MAX_CARACTERES or _colgante(ws[k - 1], idioma):
            continue
        c = abs(len(l1) - len(l2)) - (4 if re.search(r"[,;:—–]$", ws[k - 1].texto) else 0)
        c += 8 if min(len(l1), len(l2)) < 12 else 0
        c -= 3 if (tokens(ws[k].texto) or [""])[0] in COLGANTES[idioma] else 0  # la línea 2 abre frase
        c -= 6 if _fin_de_frase(ws[k - 1]) else 0
        if coste is None or c < coste:
            mejor, coste = [list(range(k)), list(range(k, len(ws)))], c
    if mejor is None and len(texto) <= MAX_CARACTERES:
        return [list(range(len(ws)))]
    return mejor


def agrupar(palabras: list[Palabra], idioma: str) -> list[Bloque]:
    """Elige los cortes con programación dinámica: bloques de 4 a 8 palabras que
    acaben en pausas naturales, duren >= 1.2 s y quepan en dos líneas."""
    n = len(palabras)
    INF = float("inf")
    mejor = [INF] * (n + 1)
    previo = [-1] * (n + 1)
    mejor[0] = 0.0
    for j in range(1, n + 1):
        for i in range(max(0, j - MAX_PALABRAS), j):
            if mejor[i] == INF:
                continue
            ws = palabras[i:j]
            if any(w.escena != ws[0].escena for w in ws):
                continue
            sig = palabras[j] if j < n else None
            c = 0.0
            k = len(ws)
            if k < MIN_PALABRAS:
                c += 40 * (MIN_PALABRAS - k)  # solo si no hay otra forma
            if not _pausa_natural(ws[-1], sig):
                # Si hay que cortar sin pausa, mejor justo antes de que empiece un sintagma.
                abre = sig is not None and (tokens(sig.texto) or [""])[0] in COLGANTES[idioma]
                c += 15 if abre else 30
            c += 10 * sum(_fin_de_frase(w) for w in ws[:-1])  # una frase que acaba dentro del bloque
            if _colgante(ws[-1], idioma):
                c += 200
            dur = (sig.inicio if sig else ws[-1].fin) - ws[0].inicio
            if dur < MIN_DURACION:
                c += 60
            if not _fin_de_frase(ws[-1]) and _pausa_natural(ws[-1], sig):
                c += 2  # mejor cortar en punto que en coma
            c += abs(k - 6) * 1.5
            if partir_lineas(ws, idioma) is None:
                c += 300
            if mejor[i] + c < mejor[j]:
                mejor[j], previo[j] = mejor[i] + c, i
    cortes, j = [], n
    while j > 0:
        cortes.append((previo[j], j))
        j = previo[j]
    bloques = []
    for i, j in reversed(cortes):
        ws = palabras[i:j]
        bloques.append(Bloque(ws, partir_lineas(ws, idioma) or [list(range(len(ws)))]))

    # Tiempos: cada bloque entra cuando suena su primera palabra y se queda hasta
    # el siguiente si el hueco es corto (así no parpadea), con 1.2 s como mínimo.
    for k, b in enumerate(bloques):
        sig = bloques[k + 1] if k + 1 < len(bloques) else None
        b.inicio = max(b.palabras[0].inicio, bloques[k - 1].fin + .02 if k else 0.0)
        b.fin = b.palabras[-1].fin + .25
        if sig and sig.palabras[0].inicio - b.fin < .6:
            b.fin = sig.palabras[0].inicio - .02
        b.fin = max(b.fin, b.inicio + MIN_DURACION)
    return bloques


def marcar_pausas(palabras: list[Palabra], silencios: list[tuple[float, float]],
                  minimo: float = PAUSA) -> int:
    """Marca las palabras tras las que el mp3 tiene un silencio real de >= 0.25 s."""
    n = 0
    for p, sig in zip(palabras, palabras[1:]):
        for a, b in silencios:
            hueco = min(b, sig.inicio + .05) - max(a, p.fin - .05)
            if b - a >= minimo and hueco >= minimo * .8:
                p.pausa = True
                n += 1
                break
    return n


def ajustar_a_cuadros(bloques: list[Bloque], duracion: float, fps: int = 30) -> None:
    """Redondea cada bloque a la rejilla de cuadros del video y lo encaja dentro de la
    duración real del mp3. Los tiempos son absolutos (medidos en el audio), así que
    redondear no acumula desfase."""
    ultimo = int(duracion * fps) / fps
    previo = 0.0
    for b in bloques:
        b.inicio = max(round(b.inicio * fps) / fps, previo)
        b.fin = min(round(b.fin * fps) / fps, ultimo)
        if b.fin - b.inicio < MIN_DURACION and b is not bloques[-1]:
            b.fin = b.inicio + MIN_DURACION
        previo = b.fin + 1 / fps
    # El último no puede pasarse del audio: si queda corto, empieza un poco antes.
    if bloques and bloques[-1].fin - bloques[-1].inicio < MIN_DURACION:
        b = bloques[-1]
        b.inicio = max(b.fin - MIN_DURACION, bloques[-2].fin + 1 / fps if len(bloques) > 1 else 0.0)


# ---------------------------------------------------------------- validar

def validar(bloques: list[Bloque], palabras: list[Palabra], duracion: float,
            idioma: str, informe: Informe) -> None:
    textos = [w.texto for b in bloques for w in b.palabras]
    if textos != [p.texto for p in palabras]:
        informe.errores.append("Los subtítulos no reproducen el guion palabra por palabra.")
    for k, b in enumerate(bloques, 1):
        n = len(b.palabras)
        lineas = b.texto_lineas
        etiqueta = f"Bloque {k} ({b.inicio:.1f} s): «{' / '.join(lineas)}»"
        if not MIN_PALABRAS <= n <= MAX_PALABRAS:
            frase_corta = n < MIN_PALABRAS and _pausa_natural(b.palabras[-1], None)
            (informe.avisos if frase_corta else informe.errores).append(
                f"{etiqueta}: {n} palabras" + (" (la frase del guion es así de corta)" if frase_corta else ""))
        if b.fin - b.inicio < MIN_DURACION - 1e-6:
            informe.errores.append(f"{etiqueta}: dura {b.fin - b.inicio:.2f} s")
        if len(lineas) > 2 or any(len(l) > MAX_CARACTERES for l in lineas):
            informe.errores.append(f"{etiqueta}: líneas demasiado largas")
        for ln in b.lineas[:-1] + [b.lineas[-1]]:
            if _colgante(b.palabras[ln[-1]], idioma):
                informe.errores.append(f"{etiqueta}: línea que acaba en «{b.palabras[ln[-1]].texto}»")
        if k > 1 and b.inicio < bloques[k - 2].fin:
            informe.errores.append(f"{etiqueta}: se solapa con el anterior")
        desfase = abs(b.inicio - b.palabras[0].inicio)
        if desfase > .5:
            informe.avisos.append(f"{etiqueta}: entra {desfase:.2f} s después de que suene")
    if bloques:
        ultimo = bloques[-1]
        informe.datos["Bloques"] = len(bloques)
        informe.datos["Duración del audio"] = f"{duracion:.2f} s"
        informe.datos["Fin del último bloque"] = f"{ultimo.fin:.2f} s"
        informe.datos["Desfase máximo inicio de bloque / voz"] = \
            f"{max(abs(b.inicio - b.palabras[0].inicio) for b in bloques):.2f} s"
        if ultimo.fin > duracion + .05:
            ultimo.fin = duracion
        if ultimo.palabras[-1].fin > duracion + .3:
            informe.errores.append("El guion termina después que el audio: desfase acumulado.")


def srt(bloques: list[Bloque]) -> str:
    def ts(s: float) -> str:
        ms = int(round(s * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    return "\n".join(f"{k}\n{ts(b.inicio)} --> {ts(b.fin)}\n" + "\n".join(b.texto_lineas) + "\n"
                     for k, b in enumerate(bloques, 1))
