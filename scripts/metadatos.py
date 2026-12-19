"""Títulos, descripción con capítulos, hashtags y palabras de la miniatura, por reglas.

Sin APIs: se sacan del propio guion (frases gancho, cifras, arquetipos y emoción
dominante). Si la cabecera del .txt trae "titulo:" o "miniatura:", mandan esos.
"""
from __future__ import annotations

import re

import director as d

TEMA = {
    "en": {"heredero": "Inherited Fortunes", "falso rico": "Fake Rich", "estratega": "Quiet Wealth",
           "nuevo rico": "Sudden Fortunes", "estafador": "Financial Scams", "banquero": "The Banking System",
           "visionario": "Visionary Founders"},
    "es": {"heredero": "las herencias millonarias", "falso rico": "los falsos ricos",
           "estratega": "la riqueza silenciosa", "nuevo rico": "las fortunas repentinas",
           "estafador": "las estafas financieras", "banquero": "el sistema bancario",
           "visionario": "los fundadores visionarios"},
}
MINIATURA = {
    "en": {"heredero": "HEIR'S CURSE", "falso rico": "FAKE RICH", "estratega": "QUIET WEALTH",
           "nuevo rico": "SUDDEN MONEY", "estafador": "SUIT SCAM", "banquero": "BANK TRAP",
           "visionario": "VISION TRAP"},
    "es": {"heredero": "HERENCIA MALDITA", "falso rico": "FALSO RICO", "estratega": "RIQUEZA SILENCIOSA",
           "nuevo rico": "DINERO FÁCIL", "estafador": "ESTAFA ELEGANTE", "banquero": "TRAMPA BANCARIA",
           "visionario": "FALSO GENIO"},
}
HASHTAG = {"heredero": "#Inheritance", "falso rico": "#FakeRich", "estratega": "#Investing",
           "nuevo rico": "#Lottery", "estafador": "#Scam", "banquero": "#Banking", "visionario": "#Startups"}
HASHTAG_ES = {"heredero": "#Herencia", "falso rico": "#FalsosRicos", "estratega": "#Inversion",
              "nuevo rico": "#Loteria", "estafador": "#Estafas", "banquero": "#Bancos", "visionario": "#Emprendimiento"}
CAPITULOS = {
    "en": {"inicio": "The Hook", "euforia": "The Rise", "panico": "The Fall", "normal": "The Pattern",
           "final": "The Lesson"},
    "es": {"inicio": "El gancho", "euforia": "El ascenso", "panico": "La caída", "normal": "El patrón",
           "final": "La lección"},
}


def _recorta(frase: str, maximo: int) -> str:
    frase = frase.strip().rstrip(".…")
    if len(frase) <= maximo:
        return frase
    palabras, out = frase.split(), ""
    for w in palabras:
        if len(out) + len(w) + 1 > maximo - 1:
            break
        out = (out + " " + w).strip()
    while out.split() and d._plano(out.split()[-1]).strip(",;:") in d.STOP["en"] | d.STOP["es"]:
        out = " ".join(out.split()[:-1])
    return out.rstrip(",;:—–-") + "…"


def _titulo_caso(s: str) -> str:
    menores = {"a", "an", "the", "and", "or", "but", "of", "to", "in", "on", "at", "for", "with", "vs"}
    s = re.sub(r"([—–])", r" \1 ", s)  # "Build—or Lose—afterward": cada parte con su mayúscula
    ws = s.split()
    return " ".join(w if (w.isupper() and len(w) > 1) or w.startswith("$") else
                    (w.lower() if 0 < i < len(ws) - 1 and w.lower() in menores else w[:1].upper() + w[1:])
                    for i, w in enumerate(ws)).replace(" — ", "—").replace(" – ", "–")


def titulos(g: d.Guion, res: dict) -> list[str]:
    tema = TEMA[g.idioma][res["arquetipos"][0]]
    cifra = max(res["cifras"], key=abs, default=None)
    out = []
    if g.cabecera.get("titulo"):
        out.append(g.cabecera["titulo"])
    pregunta = next((f for f in g.frases if re.match(r"^[¿]?(why|how|what|por qué|cómo|qué)\b", f, re.I)
                     and len(f) <= 80), None)
    if pregunta:
        out.append(pregunta.rstrip("."))
    gancho = g.frases[0]
    if len(gancho) <= 75:
        out.append(gancho.rstrip("."))
    if g.idioma == "en":
        if cifra:
            fig = d.corta(cifra)
            out.append(f"{fig} Gone: The Truth About {tema}" if res["mood"] == "panico"
                       else f"The {fig} Secret Behind {tema}")
        out.append(f"The Dark Psychology of {tema}" if res["mood"] == "panico"
                   else f"The Truth About {tema} Nobody Tells You")
        singular = res["arquetipos"][0] in ("banquero", "estratega")
        out.append(f"Why {tema} {'Fools' if singular else 'Fool'} Smart People"
                   if res["arquetipos"][0] in ("estafador", "falso rico", "banquero")
                   else f"What {tema} {'Teaches' if singular else 'Teach'} Us About Money")
        out.append(_recorta(gancho, 70))
    else:
        if cifra:
            fig = d.corta(cifra)
            out.append(f"{fig} esfumados: la verdad sobre {tema}" if res["mood"] == "panico"
                       else f"El secreto de {fig} detrás de {tema}")
        out.append(f"La verdad sobre {tema} que nadie te cuenta")
        out.append(f"La psicología oscura de {tema}")
        out.append(_recorta(gancho, 70))
    vistos, finales = set(), []
    for t in out:
        t = _titulo_caso(t) if g.idioma == "en" else t[:1].upper() + t[1:]
        if t.lower() not in vistos and len(t) <= 100:
            vistos.add(t.lower())
            finales.append(t)
    return finales[:3]


def palabras_miniatura(g: d.Guion, res: dict) -> list[str]:
    """2 o 3 palabras como máximo, partidas en dos líneas (la segunda va en dorado)."""
    titulo = g.cabecera.get("titulo", "")
    if g.cabecera.get("miniatura"):
        ws = g.cabecera["miniatura"].upper().split()[:3]
    elif titulo and len(titulo.split()) <= 3:
        # Un título corto ya es el mejor gancho: "The Leverage Trap" -> THE LEVERAGE / TRAP
        ws = titulo.upper().split()
        if len(ws) == 3 and ws[0] in ("THE", "A", "EL", "LA", "LOS", "LAS"):
            ws = ws[1:]  # "THE LEVERAGE TRAP" -> LEVERAGE / TRAP: el artículo resta tamaño
    else:
        cifra = max(res["cifras"], key=abs, default=None)
        if cifra and res["mood"] == "panico":
            ws = [d.corta(cifra), "GONE" if g.idioma == "en" else "ESFUMADOS"]
        else:
            ws = MINIATURA[g.idioma][res["arquetipos"][0]].split()
    if len(ws) == 1:
        return ws
    corte = 1 if len(ws) == 2 else (2 if len(" ".join(ws[:2])) <= len(ws[2]) + 4 else 1)
    return [" ".join(ws[:corte]), " ".join(ws[corte:])]


def _marca(seg: float) -> str:
    seg = int(seg)
    return f"{seg // 60}:{seg % 60:02d}"


def capitulos(g: d.Guion, escenas: list[tuple[float, str]], duracion: float) -> list[tuple]:
    """Capítulos de YouTube: el primero en 0:00, al menos 3 y de 10 s o más cada uno.
    escenas: [(inicio, mood euforia/panico/normal)]."""
    nombres = CAPITULOS[g.idioma]
    if duracion < 30 or not escenas:
        return []
    objetivo = max(3, min(6, int(duracion // 25)))
    largo = duracion / objetivo
    caps = [(0.0, nombres["inicio"])]
    for t, mood in escenas[1:]:
        if t - caps[-1][0] >= max(10.0, largo * .8) and duracion - t >= 10.0:
            caps.append((t, nombres[mood]))
    if len(caps) >= 3:
        caps[-1] = (caps[-1][0], nombres["final"])
    else:
        return []
    # Sin dos capítulos seguidos con el mismo nombre.
    out, n = [], {}
    for t, nombre in caps:
        n[nombre] = n.get(nombre, 0) + 1
        out.append((t, nombre + (f" {'II' if n[nombre] == 2 else 'III'}" if n[nombre] > 1 else "")))
    return out


def descripcion(g: d.Guion, res: dict, caps: list[tuple]) -> str:
    gancho = " ".join(g.frases[:2])
    tags = ["#BehindTheDollar"] if g.idioma == "en" else ["#DetrasDelDinero"]
    for a in res["arquetipos"]:
        tags.append((HASHTAG if g.idioma == "en" else HASHTAG_ES)[a])
    tags += ["#MoneyPsychology", "#Wealth", "#PersonalFinance", "#Shorts"] if g.idioma == "en" \
        else ["#Dinero", "#FinanzasPersonales", "#Riqueza", "#Shorts"]
    if g.cabecera.get("hashtags"):
        tags = g.cabecera["hashtags"].split() + tags
    tags = list(dict.fromkeys(tags))[:8]
    out = [gancho, ""]
    if caps:
        out += [("Chapters:" if g.idioma == "en" else "Capítulos:")] + [f"{_marca(t)} {n}" for t, n in caps] + [""]
    out += ["Subscribe to Behind The Dollar for more stories from the shadows of finance."
            if g.idioma == "en" else "Suscríbete para más historias del lado oscuro del dinero.", "",
            " ".join(tags)]
    return "\n".join(out) + "\n"
