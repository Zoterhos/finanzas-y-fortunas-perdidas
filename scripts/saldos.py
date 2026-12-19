"""Saldos sobre la cabeza de los personajes, coherentes con la historia.

Reglas:
1. Escala: el saldo inicial sale de la propia historia. Una cifra del guion manda;
   si no hay, el vocabulario dice de qué se habla (un sueldo no es una herencia).
2. Un saldo solo cambia cuando el guion cuenta un hecho con dinero: una cifra, un
   porcentaje, "doble"/"mitad", "lo perdió todo", o un verbo de subida o bajada en
   una escena que va de eso. Una escena de reflexión o la despedida no tocan nada.
3. Con apalancamiento (leverage, margin, borrowed...), una caída porcentual pesa
   el triple, y perderlo todo deja deuda (saldo negativo), no cero.
4. Lo que pierde la víctima de un estafador en la misma escena, lo gana él.
   El banquero (el sistema) no cambia salvo que el guion le dé una cifra.
5. La cara acompaña al número: si baja, pánico; si sube, euforia.

Cada cambio deja su motivo, que se escribe en escenas.md para poder revisarlo.
"""
from __future__ import annotations

import re
import unicodedata


def plano(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")

NUMEROS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
           "nine": 9, "ten": 10, "fifteen": 15, "twenty": 20, "twenty-five": 25, "thirty": 30,
           "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
           "uno": 1, "dos": 2, "tres": 3, "cinco": 5, "diez": 10, "veinte": 20, "treinta": 30,
           "cuarenta": 40, "cincuenta": 50}

# Escala de la historia: (raíces, saldo inicial del protagonista).
ESCALAS = [
    (r"salar|paycheck|raise|wage|income|earning|apartment|rent|budget|sueldo|salario|aumento|nomina|alquiler",
     85_000),
    (r"trader|trading|margin|leverag|position|apalanc", 400_000),
    (r"portfolio|real estate|stake|equity|collectible|apprais|cartera|inmueble", 3_200_000),
    (r"venture|startup|revenue|founder|company|business|empresa|negocio|socio|partner", 2_000_000),
    (r"lottery|jackpot|windfall|payout|loteria|premio", 1_000_000),
    (r"inherit|heir|fortune|dynast|empire|mansion|herencia|hereder|fortuna|imperio", 5_000_000),
]
BASE = {"heredero": 5_000_000, "falso rico": 120_000, "estratega": 400_000, "nuevo rico": 1_000_000,
        "estafador": 2_000_000, "banquero": 10_000_000, "visionario": 2_000_000}
# Saldo inicial de cada arquetipo respecto a la escala de la historia (el protagonista = 1).
RELATIVO = {"heredero": 1.5, "falso rico": .6, "estratega": 1.0, "nuevo rico": 1.0, "visionario": 1.0,
            "estafador": 3.0}
# Familia de escala que encaja con cada protagonista (desempata cuando el texto mezcla).
FAMILIA = {"heredero": 5, "nuevo rico": 4, "visionario": 3, "estratega": 1, "falso rico": 0}
APALANCAMIENTO = r"leverag|margin|borrow|on credit|apalanc|prestad|endeud"
DEUDA = APALANCAMIENTO + r"|debt|loan|deuda|prestamo"

SUBE = (r"\b(ris(e|es|ing)|rose|climb(s|ed|ing)?|soar\w*|gr[eo]w(s|n|ing)?|gain(s|ed)?|profit\w*|payouts?|"
        r"bonus\w*|raises?|won|win(s|ning)?|boom\w*|skyrocket\w*|sube|crece\w*|gana\w*|premio)\b")
BAJA = (r"\b(drop(s|ped)?|dip(s|ped)?|fall(s|ing)?|fell|crash\w*|shrink\w*|loss(es)?|los(e|es|t|ing)|"
        r"declin\w*|discount\w*|evaporat\w*|drain\w*|bleed\w*|fees?|penalt\w*|withholding|costs?|costly|"
        r"bills?|burn(s|ed|ing)?|caida|cae|pierde\w*|perdi\w*|comision\w*|multas?|gastos?)\b")
TODO = (r"\b(wipe[sd]? out|wiped|lost (it all|everything)|lose everything|bankrupt|ruined\b|"
        r"collaps|nothing left|down to zero|to zero\b|broke\b|is (already )?empty|quiebra|en la ruina|"
        r"lo perdio todo|en cero|esta vaci)")


def bonito(v: float) -> float:
    """Redondeo legible: $1,350,000 / $145,000 / $62,500."""
    a = abs(v)
    paso = 50_000 if a >= 1_000_000 else 5_000 if a >= 100_000 else 500 if a >= 10_000 else 50
    return round(v / paso) * paso


def escala(texto: str, cifras: list[float], protagonista: str) -> float:
    """Saldo inicial del protagonista: la primera cifra del guion o, si no hay, la
    familia de palabras que más aparece (sueldo, trading, cartera, negocio, premio, herencia)."""
    if cifras:
        return abs(cifras[0])
    t = plano(texto)
    cuenta = [len(re.findall(r"\b(?:" + raices + ")", t)) for raices, _ in ESCALAS]
    if protagonista in FAMILIA and cuenta[FAMILIA[protagonista]]:
        cuenta[FAMILIA[protagonista]] += 1
    if max(cuenta) == 0:
        return BASE.get(protagonista, 400_000) if protagonista not in ("banquero", "estafador") else 400_000
    return ESCALAS[cuenta.index(max(cuenta))][1]


def _negado(t: str, m: re.Match) -> bool:
    """'do not collapse', 'will not win', 'never lost': el hecho no ocurre."""
    antes = t[max(0, m.start() - 22):m.start()]
    return bool(re.search(r"\b(not|never|no|n't|nunca|sin)\b[\w' ]{0,12}$", antes))


def _hay(patron: str, t: str) -> bool:
    return any(not _negado(t, m) for m in re.finditer(patron, t))


def _porcentaje(t: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%|(\d+(?:\.\d+)?)[ -]?(?:percent|por ciento)|"
                  r"\b(" + "|".join(sorted(NUMEROS, key=len, reverse=True)) + r")[ -]percent", t)
    if not m:
        return None
    if m.group(1) or m.group(2):
        return float(m.group(1) or m.group(2))
    return float(NUMEROS[m.group(3)])


class Libro:
    """Lleva el saldo de cada personaje a lo largo de las escenas."""

    def __init__(self, texto_total: str, cifras_total: list[float], protagonista: str):
        self.texto_total = plano(texto_total)
        inicial = escala(texto_total, cifras_total, protagonista)
        self.saldo = {k: bonito(inicial * r) for k, r in RELATIVO.items()}
        self.saldo["banquero"] = max(BASE["banquero"], bonito(inicial * 20))  # el sistema siempre es mayor
        if protagonista in RELATIVO:
            self.saldo[protagonista] = bonito(inicial)
        self.pico = dict(self.saldo)
        self.apalancado = bool(re.search(APALANCAMIENTO, self.texto_total))
        self.con_deuda = bool(re.search(DEUDA, self.texto_total))

    def escena(self, texto: str, personajes: list[str], mood: str, cifras: list[float]) -> tuple[dict, list[str]]:
        """Devuelve ({personaje: (antes, después)}, motivos) y deja los saldos al día."""
        t = plano(texto)
        cambios, motivos = {}, []
        afectados = [p for p in personajes if p not in ("banquero", "estafador")] or \
                    [p for p in personajes if p == "estafador"]
        for p in personajes:
            cambios[p] = (self.saldo[p], self.saldo[p])
        if not afectados or re.search(r"subscribe|stay tuned|suscr", t) and mood != "panico":
            return cambios, motivos
        quien = afectados[0]
        antes = self.saldo[quien]
        nuevo, motivo = self._hecho(t, mood, antes, cifras, quien)
        if nuevo is None:
            return cambios, motivos
        nuevo = bonito(nuevo)
        if nuevo == antes:
            return cambios, motivos
        self.saldo[quien] = nuevo
        self.pico[quien] = max(self.pico[quien], nuevo)
        cambios[quien] = (antes, nuevo)
        motivos.append(f"{quien}: {motivo}")
        # Lo que pierde la víctima lo gana el estafador que está en la escena.
        if "estafador" in personajes and quien != "estafador" and nuevo < antes:
            e0 = self.saldo["estafador"]
            self.saldo["estafador"] = bonito(e0 + (antes - nuevo))
            cambios["estafador"] = (e0, self.saldo["estafador"])
            motivos.append("estafador: se queda lo que pierde la víctima")
        return cambios, motivos

    def _hecho(self, t: str, mood: str, antes: float, cifras: list[float], quien: str) -> tuple[float | None, str]:
        # 1. Cifras del guion.
        if len(cifras) >= 2 and re.search(r"\bfrom\b.*\bto\b|\bde\b.*\ba\b", t):
            return cifras[-1], f"el guion dice de {cifras[0]:,.0f} a {cifras[-1]:,.0f}"
        if cifras:
            c = abs(cifras[0])
            if _hay(BAJA, t) and c < abs(antes):
                return antes - c, f"pierde {c:,.0f}, como dice el guion"
            if _hay(SUBE, t) and c < abs(antes) * .5:
                return antes + c, f"gana {c:,.0f}, como dice el guion"
            return cifras[0], f"cifra del guion: {cifras[0]:,.0f}"
        # 2. Porcentajes.
        pct = _porcentaje(t)
        if pct is not None:
            if _hay(BAJA, t):
                mult = 3 if self.apalancado else 1
                caida = min(pct * mult, 100)
                extra = f" (×{mult} por el apalancamiento)" if mult > 1 else ""
                return antes * (1 - caida / 100), f"cae {pct:g} %{extra}: -{caida:g} %"
            if _hay(SUBE, t):
                return antes * (1 + pct / 100), f"sube {pct:g} %"
        # 3. Multiplicadores.
        if _hay(r"\b(doubl(e|es|ed|ing)\b(?![- ]edged| down)|duplic)", t):
            return antes * 2, "se duplica"
        if _hay(r"\btripl", t):
            return antes * 3, "se triplica"
        if _hay(r"\bhalf\b|\bhalve|\bla mitad", t):
            return antes * .5, "se queda en la mitad"
        # 4. Lo pierde todo.
        if mood == "panico" and _hay(TODO, t):
            if self.con_deuda:
                deuda = -bonito(max(self.pico[quien], abs(antes)) * .15) or -25_000
                return deuda, "lo pierde todo y queda debiendo (la historia va de deuda)"
            return antes * .05, "lo pierde casi todo"
        # 5. Subidas y bajadas sin cifra, solo si la escena va de eso. Si hay de las dos
        #    ("a large payout ... until fees and penalties take their share"), manda la última.
        if mood == "normal":
            return None, ""
        ultima = {"baja": max((m.start() for m in re.finditer(BAJA, t) if not _negado(t, m)), default=-1),
                  "sube": max((m.start() for m in re.finditer(SUBE, t) if not _negado(t, m)), default=-1)}
        if ultima["baja"] > ultima["sube"]:
            return antes * .8, "baja un 20 % (la escena cuenta una pérdida)"
        if ultima["sube"] > ultima["baja"]:
            return antes * 1.25, "sube un 25 % (la escena cuenta una ganancia)"
        return None, ""
