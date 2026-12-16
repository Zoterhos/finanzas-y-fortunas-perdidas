#!/usr/bin/env python3
"""Pone nombres uniformes a lo que se sube a entrada/.

"video 5.mp3 el banquero.mp3" -> "video-05.mp3", "video 5 .txt" -> "video-05.txt",
"Video_12.TXT" -> "video-12.txt". Así el audio y el guion del mismo video se
emparejan aunque se suban con nombres distintos. Usa git mv para que el cambio
quede en el historial. Imprime cada cambio; no toca nada si el destino ya existe.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ENTRADA = Path(__file__).resolve().parent.parent / "entrada"
EXTENSIONES = {".mp3", ".wav", ".m4a", ".txt", ".md"}
CORRECTO = re.compile(r"^video-\d{2,}\.(mp3|wav|m4a|txt|md)$")


def main() -> int:
    cambios = 0
    for f in sorted(ENTRADA.iterdir()):
        ext = f.suffix.lower()
        if not f.is_file() or ext not in EXTENSIONES or f.name == "README.md" or CORRECTO.match(f.name):
            continue
        m = re.search(r"video\D{0,3}?(\d+)", f.name, re.I) or re.match(r"^\s*(\d+)\b", f.name)
        if not m:
            print(f"::warning::No sé a qué video corresponde «{f.name}»: llámalo video-NN{ext}")
            continue
        destino = ENTRADA / f"video-{int(m.group(1)):02d}{ext}"
        if destino.exists():
            print(f"::warning::«{f.name}» no se renombra: ya existe {destino.name}")
            continue
        subprocess.run(["git", "mv", str(f), str(destino)], check=True)
        print(f"{f.name} -> {destino.name}")
        cambios += 1
    return cambios


if __name__ == "__main__":
    n = main()
    sys.exit(0 if n >= 0 else 1)
