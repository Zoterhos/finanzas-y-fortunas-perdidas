"""Director por reglas: convierte un guion en texto plano (entrada/video-NN.txt) en
el guion de escenas que entiende generar_video.py (salida/video-NN/escenas.md).

Todo sale de palabras clave del propio texto, sin APIs ni claves:
- reparte las frases en escenas de 10 a 28 palabras;
- elige de los 7 arquetipos los que nombra o sugiere cada escena;
- emoción (euforia / pánico / normal) y escenario según el vocabulario;
- da a cada personaje un saldo explícito que sube o baja con la historia;
- objetos (móvil, tarjeta, billetes), sellos y gráficos editoriales con moderación.

El texto de las frases se copia tal cual: los subtítulos salen literalmente de él.
El escenas.md resultante se puede editar a mano y volver a renderizar.

Cabecera opcional al principio del .txt (una por línea, antes del texto):
    titulo: The suit-and-tie robbery
    miniatura: ROBBED IN A SUIT
    idioma: en
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

import saldos

CLAVES_CABECERA = {"titulo": "titulo", "título": "titulo", "title": "titulo",
                   "miniatura": "miniatura", "thumbnail": "miniatura",
                   "pregunta": "pregunta", "question": "pregunta",
                   "idioma": "idioma", "language": "idioma", "hashtags": "hashtags"}

# Palabras que delatan a cada arquetipo. "x*" = empieza por x; si no, palabra exacta o frase.
ARQUETIPOS = {
    "heredero": "heir heirs inherit* inheritance legacy dynast* grandfather* grandmother* "
                "trust-fund family-fortune old-money heredero* herencia* hered* dinast* abuelo*",
    "falso rico": "fake* flex* logo* designer leased lease rented show-off instagram influencer* "
                  "appearance* impress* lambo* rolex gucci status-symbol* falso* aparent* presum* "
                  "postureo marcas impuls* spender* splurg* derroch* caprich*",
    "estratega": "quiet* invest* index compound* discipline* patien* strateg* budget* saving* "
                 "frugal* diversif* long-term ahorr* inviert* inversi* disciplin* paciencia estrateg* "
                 "rule rules lesson* truth remember subscribe* regla* lección leccion verdad recuerd* "
                 "suscr*",
    "nuevo rico": "lottery jackpot windfall* sudden* overnight new-money winner* won bonus athlete* "
                  "loter* premio* de-repente nuevo-rico nuevos-ricos",
    "estafador": "scam* con-artist* conman fraud* ponzi* promis* guarantee* scheme* pitch* swindl* "
                 "madoff bait trick* robber* robbed steal* stole thief thieves heist estaf* fraude* engañ* "
                 "promet* garantiz* timo* robo* ladr*",
    "banquero": "bank banks banker* interest loan* debt* credit* fee fees mortgage* tax taxes irs "
                "the-system banco* banquer* deuda* préstamo* prestamo* crédito* credito* impuesto* "
                "hipoteca* intereses",
    "visionario": "founder* startup* visionar* vision* future innovat* entrepreneur* tech* "
                  "algorithm* fundador* emprend* futuro innova*",
}
# Escenario propio de cada arquetipo (igual que CASA en generar_video.py).
CASA = {"heredero": "mansion", "falso rico": "tienda", "estratega": "oficina", "nuevo rico": "calle",
        "estafador": "oficina", "banquero": "banco", "visionario": "bolsa"}
SALDO_INICIAL = {"heredero": 5_000_000, "falso rico": 80_000, "estratega": 400_000,
                 "nuevo rico": 1_000_000, "estafador": 2_000_000, "banquero": 10_000_000,
                 "visionario": 750_000}
LUGARES = {
    "yate": "yacht* boat* sail* yate* barco*",
    "casino": "casino* bet* bets gambl* poker blackjack roulette apuesta* apost* ruleta",
    "banco": "bank banks vault* loan* mortgage* account* banco* bóveda* hipoteca* cuenta*",
    "bolsa": "stock* market* shares wall-street crypto* trading trader* nasdaq bolsa* acciones mercado*",
    "oficina": "office* company* business* contract* deal* boardroom* ceo meeting* oficina* empresa* "
               "negocio* contrato*",
    "mansion": "mansion* house* estate* home homes villa* mansión* mansion* casa* hogar",
    "tienda": "shop* store* boutique* buy* bought spend* luxur* brand* watch* tienda* compr* lujo* marca*",
    "calle": "street* city* sidewalk* neighbor* neighbour* calle* ciudad* vecino* barrio*",
    "aeropuerto": "airport* jet* jets flight* plane* travel* aeropuerto* avión* avion* vuelo* viaj*",
    "lounge": "dinner* restaurant* club* party parties bar lounge* champagne* gala cena* fiesta* restaurante*",
    "ruina": "ruin* bankrupt* broke evict* foreclos* homeless* ruina* quiebra* desahuci* embarg*",
}
PANICO = ("lost lose loses losing broke bankrupt* crash* collaps* vanish* gone ruin* panic* prison jail "
          "declin* frozen empty nothing zero evict* foreclos* fear* debt* sued lawsuit* arrest* caught "
          "disappear* burn* destroy* worst trap* drain* perd* quiebra* ruina* pánico panico cárcel "
          "carcel vací* vaci* nada cero desaparec* miedo deuda* demand* trampa* arrest* detenid*")
EUFORIA = ("million* millionaire* rich richer wealth* won win* winning profit* gain* luxur* celebrat* "
           "bought success* soar* boom* jackpot payout* return* fortune* grow* skyrocket* lucky "
           "millon* millonari* rico* riqueza* gan* lujo* éxito exito celebr* fortuna* suerte")
SELLOS = {"en": {"bankrupt": "BANKRUPT", "broke": "BROKE", "scam": "SCAM", "fraud": "FRAUD",
                 "foreclos": "FORECLOSED", "gone": "GONE", "vanish": "GONE", "ponzi": "PONZI",
                 "jackpot": "JACKPOT", "evict": "EVICTED"},
          "es": {"quiebra": "QUIEBRA", "bancarrota": "QUIEBRA", "estaf": "ESTAFA", "fraude": "FRAUDE",
                 "embarg": "EMBARGADO", "desaparec": "ESFUMADO", "ruina": "RUINA", "premio": "PREMIO"}}
OBJETOS = {
    "tarjeta": ("declin* rejected frozen maxed denied card* rechaz* congel* tarjeta* denegad*",
                {"en": "DECLINED", "es": "RECHAZADA"}),
    "movil": ("notification* text texted app apps transfer* deposit* balance alert* wire* phone* "
              "notific* transfer* depósit* deposit* saldo alerta* móvil movil teléfono telefono",
              {"en": "ALERT", "es": "AVISO"}),
    "billetes": ("spent spend* cash blew burn* paid pay* splurg* wasted gast* efectivo derroch* pag* "
                 "dinero-vol*", {}),
}
STOP = {"en": set("the a an and or but of to in on at for with is are was were be been it this that "
                  "they you we he she his her their your our not no".split()),
        "es": set("el la los las un una y o pero de del a al en con por para es son fue era ser lo "
                  "que se su sus tu tus no".split())}


def _plano(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _lexico(lista: str) -> tuple[set, list, list]:
    """'heir inherit* family-fortune' -> (exactas, prefijos, frases)."""
    exactas, prefijos, frases = set(), [], []
    for item in lista.split():
        item = _plano(item)
        if "-" in item and not item.endswith("*"):
            frases.append(item.replace("-", " "))
        elif "-" in item:
            frases.append(item[:-1].replace("-", " "))
        elif item.endswith("*"):
            prefijos.append(item[:-1])
        else:
            exactas.add(item)
    return exactas, prefijos, frases


_LEX = {k: _lexico(v) for k, v in ARQUETIPOS.items()}
_LUG = {k: _lexico(v) for k, v in LUGARES.items()}
_PAN, _EUF = _lexico(PANICO), _lexico(EUFORIA)
_OBJ = {k: _lexico(v[0]) for k, v in OBJETOS.items()}


def _toks(texto: str) -> list[str]:
    return re.findall(r"[a-zñ0-9']+", _plano(texto))


def puntuar(texto: str, lex: tuple[set, list, list]) -> int:
    exactas, prefijos, frases = lex
    ts = _toks(texto)
    plano = " " + " ".join(ts) + " "
    n = sum(1 for t in ts if t in exactas or any(t.startswith(p) for p in prefijos))
    return n + sum(plano.count(" " + f) for f in frases)


# ---------------------------------------------------------------- cifras

CIFRA = re.compile(r"(-?)\$\s?(\d[\d,.]*)\s*(k|m|b|bn|million|millions|billion|billions|thousand|"
                   r"millones|millón|millon|mil millones|mil)?\b", re.I)


def cifras(texto: str) -> list[float]:
    out = []
    for m in CIFRA.finditer(texto):
        num = m.group(2).rstrip(".,")
        if re.fullmatch(r"\d{1,3}([.,]\d{3})+", num):
            num = re.sub(r"[.,]", "", num)
        else:
            num = num.replace(",", ".")
        try:
            v = float(num)
        except ValueError:
            continue
        suf = (m.group(3) or "").lower()
        v *= {"k": 1e3, "thousand": 1e3, "mil": 1e3, "m": 1e6, "million": 1e6, "millions": 1e6,
              "millones": 1e6, "millón": 1e6, "millon": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9,
              "billions": 1e9, "mil millones": 1e9}.get(suf, 1)
        out.append(-v if m.group(1) else v)
    return out


def dinero(v: float) -> str:
    """Cifra en la sintaxis del guion: '$5,000,000', '-$150,000'."""
    v = round(v, -3) if abs(v) >= 10_000 else round(v)
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def corta(v: float) -> str:
    """'$5M', '$250K' para la miniatura."""
    a = abs(v)
    for lim, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if a >= lim:
            x = a / lim
            return ("-" if v < 0 else "") + "$" + (f"{x:.1f}".rstrip("0").rstrip(".")) + suf
    return dinero(v)


# ---------------------------------------------------------------- texto

@dataclass
class Guion:
    cabecera: dict
    frases: list[str]
    idioma: str


@dataclass
class EscenaPlan:
    frases: list[str]
    personajes: list[str] = field(default_factory=list)
    mood: str = "normal"
    lugar: str = "calle"
    saldos: dict = field(default_factory=dict)  # personaje -> (antes, después)
    estados: dict = field(default_factory=dict)  # personaje -> estado
    sello: str | None = None
    objeto: tuple | None = None  # (índice de frase tras la que aparece, línea "> ...")
    editoriales: dict = field(default_factory=dict)  # índice de frase -> "* TEXTO"
    motivos: list = field(default_factory=list)  # por qué cambia cada saldo

    @property
    def texto(self) -> str:
        return " ".join(self.frases)


def detectar_idioma(texto: str) -> str:
    ts = _toks(texto)
    en = sum(t in STOP["en"] for t in ts)
    es = sum(t in STOP["es"] for t in ts) + 2 * sum(bool(re.search("[ñáéíóú¿¡]", t)) for t in texto.split())
    return "es" if es > en else "en"


def leer_txt(contenido: str) -> Guion:
    contenido = contenido.replace("\r\n", "\n").lstrip("﻿")
    cabecera: dict = {}
    lineas = contenido.split("\n")
    while lineas:
        m = re.match(r"^\s*([A-Za-zíú]+)\s*:\s*(.+?)\s*$", lineas[0])
        if not lineas[0].strip() and cabecera:
            lineas.pop(0)
            continue
        if not m or _plano(m.group(1)) not in {_plano(k) for k in CLAVES_CABECERA}:
            break
        clave = next(v for k, v in CLAVES_CABECERA.items() if _plano(k) == _plano(m.group(1)))
        cabecera[clave] = m.group(2).strip().strip('"')
        lineas.pop(0)
    cuerpo = "\n".join(lineas)
    cuerpo = re.sub(r"^\s*#.*$", "", cuerpo, flags=re.M)  # títulos markdown fuera
    texto = re.sub(r"\s+", " ", cuerpo).strip()
    if not texto:
        raise SystemExit("El guion está vacío.")
    # Frases: corte tras . ! ? … (con comillas de cierre) cuando sigue mayúscula, comilla o signo de apertura.
    frases = re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"”»)']))\s+(?=[\"“«¿¡(A-ZÁÉÍÓÚÑ0-9$])", texto)
    frases = [f.strip() for f in frases if f.strip()]
    idioma = str(cabecera.get("idioma") or detectar_idioma(texto)).lower()[:2]
    return Guion(cabecera, frases, "es" if idioma == "es" else "en")


def agrupar_frases(frases: list[str], minimo: int = 10, maximo: int = 28) -> list[list[str]]:
    """Escenas de 10 a 28 palabras; una frase larga va sola. Se corta antes cuando la
    frase siguiente cambia de emoción (de euforia a pánico o al revés)."""
    escenas, actual = [], []
    for f in frases:
        n_act = sum(len(x.split()) for x in actual)
        n = len(f.split())
        cambio = actual and _mood(" ".join(actual)) != _mood(f) and "normal" not in (_mood(" ".join(actual)), _mood(f))
        if actual and (n_act + n > maximo or (n_act >= minimo and cambio)):
            escenas.append(actual)
            actual = []
        actual.append(f)
        if sum(len(x.split()) for x in actual) >= maximo:
            escenas.append(actual)
            actual = []
    if actual:
        if escenas and sum(len(x.split()) for x in actual) < 6 and \
                sum(len(x.split()) for x in escenas[-1]) + len(" ".join(actual).split()) <= maximo + 6:
            escenas[-1] += actual
        else:
            escenas.append(actual)
    return escenas


def _mood(texto: str) -> str:
    p, e = puntuar(texto, _PAN), puntuar(texto, _EUF)
    if p > e and p >= 1:
        return "panico"
    if e > p and e >= 1:
        return "euforia"
    return "normal"


# ---------------------------------------------------------------- dirección

def dirigir(g: Guion) -> list[EscenaPlan]:
    planes = [EscenaPlan(fs) for fs in agrupar_frases(g.frases)]
    total = {k: puntuar(" ".join(g.frases), lex) for k, lex in _LEX.items()}
    protagonista = max(total, key=total.get) if max(total.values()) > 0 else "estratega"
    secundario = sorted((k for k in total if k != protagonista), key=lambda k: -total[k])[0] \
        if sorted(total.values())[-2] > 0 else ("estafador" if protagonista != "estafador" else "nuevo rico")

    libro = saldos.Libro(" ".join(g.frases), cifras(" ".join(g.frases)), protagonista)
    lugares_previos: list[str] = []
    sellos_usados, ultimo_sello, ultimo_objeto = 0, -9, -9
    for n, e in enumerate(planes):
        texto = e.texto
        e.mood = _mood(texto)
        # Personajes: los que nombra la escena (máx. 2); si no nombra ninguno, se sigue
        # con el de antes y cada tres escenas se vuelve al protagonista o al secundario.
        puntos = {k: puntuar(texto, lex) for k, lex in _LEX.items()}
        # El protagonista entra con una sola mención; los demás necesitan dos, para que
        # una palabra suelta ("budget") no robe la escena a quien protagoniza la historia.
        nombrados = [k for k in sorted(puntos, key=lambda k: -puntos[k])
                     if puntos[k] >= (1 if k == protagonista else 2)][:2]
        if nombrados:
            e.personajes = nombrados
        elif n % 4 == 3:
            e.personajes = [secundario]
        else:
            e.personajes = [protagonista]
        if n == 0 and protagonista not in e.personajes:
            e.personajes = [protagonista] + e.personajes[:1]
        # Si la escena va de caída y solo están los que nunca pierden (banquero, estafador),
        # entra quien paga las consecuencias.
        if set(e.personajes) <= {"banquero", "estafador"} and \
                (e.mood == "panico" or saldos._hay(saldos.BAJA, saldos.plano(texto))):
            candidatas = (["falso rico"] if total["falso rico"] else []) + \
                         (["nuevo rico"] if total["nuevo rico"] else []) + [secundario, "estratega"]
            victima = next(k for k in candidatas if k not in ("banquero", "estafador"))
            e.personajes = e.personajes[:1] + [victima]

        # Emoción por personaje: el estafador celebra cuando los demás caen; el banquero no se inmuta.
        for p in e.personajes:
            estado = e.mood
            caido = re.search(r"\b(prison|jail|arrest|caught|sentenc|cárcel|carcel|arrest|detenid|conden)",
                              _plano(texto))
            if p == "estafador" and not caido:
                estado = "euforia" if e.mood == "panico" or puntuar(texto, _LEX["estafador"]) else estado
            if e.mood == "panico" and p == "banquero":
                estado = "normal"
            e.estados[p] = estado

        # Saldos: toda figura lleva cifra explícita, y solo cambia por un hecho del guion
        # (ver saldos.py). La cara acompaña al número.
        e.saldos, e.motivos = libro.escena(texto, e.personajes, e.mood, cifras(texto))
        for p, (antes, despues) in e.saldos.items():
            if despues < antes and p != "estafador":
                e.estados[p] = "panico"
            elif despues > antes:
                e.estados[p] = "euforia"
            elif p not in ("estafador", "banquero"):
                # Sin cambio en esta escena, la cara no puede contradecir al número:
                # pánico solo si ya perdió algo, euforia solo si no está por debajo de su máximo.
                abajo = despues < libro.pico[p]
                if (e.estados[p] == "panico" and not abajo) or (e.estados[p] == "euforia" and abajo):
                    e.estados[p] = "normal"

        # Escenario: el que pide el texto; si no, la casa del personaje sin repetir tres veces.
        lp = {k: puntuar(texto, lex) for k, lex in _LUG.items()}
        if e.mood == "panico":
            lp["ruina"] = lp.get("ruina", 0) + .5 * (puntuar(texto, _LUG["ruina"]) > 0)
        mejor = max(lp, key=lp.get)
        if lp[mejor] > 0:
            e.lugar = mejor
        else:
            opciones = [CASA[e.personajes[0]], "lounge", "calle", "oficina", "bolsa"]
            e.lugar = next(o for o in opciones if lugares_previos[-2:].count(o) < 2 and
                           (not lugares_previos or o != lugares_previos[-1] or len(opciones) == 1))
        lugares_previos.append(e.lugar)

        # Sello: giros fuertes, como mucho 3 por video y separados.
        if sellos_usados < 3 and n - ultimo_sello >= 4 and n:
            for raiz, palabra in SELLOS[g.idioma].items():
                if any(t.startswith(raiz) for t in _toks(texto)):
                    e.sello = palabra
                    sellos_usados += 1
                    ultimo_sello = n
                    break

        # Objeto: uno por escena como mucho, con aire entre ellos.
        if n - ultimo_objeto >= 2 and not e.sello:
            for tipo, lex in _OBJ.items():
                for i, f in enumerate(e.frases):
                    if puntuar(f, lex):
                        p0 = e.personajes[0]
                        antes, despues = e.saldos[p0]
                        if tipo == "tarjeta":
                            linea = f"> tarjeta: {OBJETOS['tarjeta'][1][g.idioma]}"
                        elif tipo == "movil":
                            cf = cifras(f)
                            linea = f"> movil: {OBJETOS['movil'][1][g.idioma]}" + (f" {dinero(cf[0])}" if cf else "")
                        else:
                            if despues == antes:
                                continue
                            linea = f"> billetes: {dinero(antes)} > {dinero(despues)}"
                        e.objeto = (i, linea)
                        ultimo_objeto = n
                        break
                if e.objeto:
                    break

        # Gráficos editoriales: frases entre comillas cortas (las cifras y MAYÚSCULAS ya las
        # saca solo generar_video.py) y el nombre del canal en la despedida.
        for i, f in enumerate(e.frases):
            m = re.search(r"[\"“«]([^\"”»]{3,40})[\"”»]", f)
            if m and len(m.group(1).split()) <= 5:
                e.editoriales[i] = f'* "{m.group(1).strip().upper()}"'
            elif re.search(r"behind the dollar", f, re.I):
                e.editoriales[i] = "* BEHIND THE DOLLAR"
    return planes


def escribir_md(g: Guion, planes: list[EscenaPlan], audio: str) -> str:
    titulo = g.cabecera.get("titulo") or ""
    out = ["---", f"titulo: {titulo!r}" if titulo else 'titulo: ""', f'audio: "{audio}"',
           f"idioma: {g.idioma}", "formato: vertical", "---", "",
           "<!--",
           "Escenas generadas por scripts/director.py a partir del .txt. Puedes editarlas y",
           "volver a subir este archivo: el video se renderiza otra vez con tus cambios.",
           "El texto de las frases es el del guion y es el que sale en los subtítulos.",
           "-->", ""]
    estado_nombre = {"euforia": "euforia", "panico": "panico", "normal": "normal"}
    for e in planes:
        partes = []
        for p in e.personajes:
            antes, despues = e.saldos[p]
            saldo = dinero(despues) if antes == despues else f"{dinero(antes)} > {dinero(despues)}"
            partes.append(f"{p}: {estado_nombre[e.estados[p]]} {saldo}")
        cab = "## " + " + ".join(partes) + f" [{e.lugar}]"
        if e.sello:
            cab += f" ! {e.sello}"
        out.append(cab)
        if e.motivos:
            out.append("<!-- saldo: " + "; ".join(e.motivos) + " -->")
        for i, f in enumerate(e.frases):
            if i in e.editoriales:
                out.append(e.editoriales[i])
            out.append(f)
            if e.objeto and e.objeto[0] == i:
                out.append(e.objeto[1])
        out.append("")
    return "\n".join(out)


def resumen(g: Guion, moods: list[str]) -> dict:
    """Datos para títulos, descripción y miniatura. moods: euforia / panico / normal por escena."""
    texto = " ".join(g.frases)
    total = {k: puntuar(texto, lex) for k, lex in _LEX.items()}
    orden = sorted(total, key=lambda k: -total[k])
    return {"arquetipos": [k for k in orden if total[k] > 0][:2] or ["estratega"],
            "mood": "panico" if moods.count("panico") >= max(2, moods.count("euforia")) else
                    ("euforia" if moods.count("euforia") > moods.count("normal") else "normal"),
            "cifras": cifras(texto)}
