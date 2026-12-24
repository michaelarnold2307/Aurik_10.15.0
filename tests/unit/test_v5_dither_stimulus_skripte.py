"""Vertragstests §V5-Dither in den Stimulus-Generatoren (2026-12-24, Tiefenanalyse-Befund).

Pin: Keiner der fünf ehemaligen Verstoß-Orte darf wieder nacktes
``astype(np.int16)`` verwenden — die Int16-Ausgabe läuft ausschließlich über
``quantize_to_int`` (POW-r primär, TPDF-Fallback, deterministisch, §G5 (copilot-instructions.md)).
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

SKRIPTE = [
    "scripts/erstelle_bandlimit_paare.py",
    "scripts/erstelle_klassen_paare.py",
    "scripts/erstelle_hoerpaare_amtstraeger.py",
    "scripts/erstelle_rir_manifest_real.py",
]


def test_kein_nacktes_int16_astype() -> None:
    for pfad in SKRIPTE:
        quelltext = (PROJECT_ROOT / pfad).read_text(encoding="utf-8")
        assert "astype(np.int16)" not in quelltext, pfad
        assert "astype(np.int32)" not in quelltext, pfad


def test_quantize_to_int_verdrahtet() -> None:
    for pfad in SKRIPTE:
        quelltext = (PROJECT_ROOT / pfad).read_text(encoding="utf-8")
        assert "quantize_to_int" in quelltext, pfad
        assert "powr_dither" in quelltext, pfad
