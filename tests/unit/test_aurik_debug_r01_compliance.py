"""R01-Compliance + Silent-Loss-Schutz für cli/aurik_debug.py (Batch-Release-Tool).

Historie (Defizit-Register 2026-12-29): `compliance_check.py --errors-only` meldete
**17 R01-Errors** in `cli/aurik_debug.py` (``print()`` verboten, §Teil-A Logging) —
CI-Gate FAILED. Zusätzlich liefen Ausgaben über ``logger.info`` bei
``basicConfig(level=logging.WARNING)`` und blieben damit *unsichtbar* (stiller
Informationsverlust); das JSON-Summary-Maschinen-Interface (``--summary-json``)
musste als reines JSON auf stdout landen (für Scripting).

Reparatur (konstruktive Ordnungs-Konformität, Hörordnung §5a): ``print()`` →
``_cli_out()``/``_cli_err()`` (direkte stdout-/stderr-Streams); Fortschritts-
Ausgaben über ``_cli_err`` (stderr, verunreinigt das stdout-Interface nicht);
``--summary-json`` gibt ausschließlich JSON über ``_cli_out(json.dumps(...))``
aus und kehrt danach zurück. Keine Funktion entfernt (User-Vorgabe 2026-10-28).

Diese Tests sind statisch (kein subprocess, keine Pipeline) und pinnen die
Reparatur-Invarianten gegen Regression.
"""

from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _ROOT / "cli" / "aurik_debug.py"


def _source() -> str:
    return _SCRIPT.read_text(encoding="utf-8")


def test_keine_print_aufrufe_r01() -> None:
    """R01: kein ``print()`` in Production-Code (§Teil-A Logging)."""
    hits = re.findall(r"\bprint\s*\(", _source())
    assert hits == [], f"R01-Verstoß: {len(hits)} print()-Aufrufe in cli/aurik_debug.py"


def test_kein_logger_info_stiller_verlust() -> None:
    """Silent-Loss-Schutz: keine ``logger.info()``-Ausgaben (bei WARNING-Level unsichtbar)."""
    hits = re.findall(r"logger\.info\s*\(", _source())
    assert hits == [], f"Stiller Verlust: {len(hits)} logger.info()-Ausgaben in cli/aurik_debug.py"


def test_summary_json_gibt_reines_json_auf_stdout() -> None:
    """Maschinen-Interface: ``--summary-json`` schreibt JSON via ``_cli_out`` und kehrt zurück."""
    src = _source()
    assert re.search(r"args\.summary_json:[\s\S]{0,400}?_cli_out\(json\.dumps", src), (
        "--summary-json nutzt nicht den _cli_out(json.dumps(...))-Pfad"
    )
    assert re.search(r"args\.summary_json:[\s\S]{0,600}?\breturn\b", src), (
        "--summary-json kehrt nicht zurück (Berichts-Prosa würde das JSON-Interface verunreinigen)"
    )


def test_fortschrittsausgaben_ueber_streams_nicht_logger() -> None:
    """Sichtbarkeit: Fortschritts-Ausgaben laufen über ``_cli_out``/``_cli_err``, nicht über ``logger``."""
    src = _source()
    assert "_cli_out" in src and "_cli_err" in src, "Stream-Helper _cli_out/_cli_err fehlen"
    seg = src[src.find("def _run_restore") : src.find("def _print_header")]
    assert "logger.info" not in seg, "_run_restore nutzt noch logger.info (unsichtbar bei WARNING-Level)"
