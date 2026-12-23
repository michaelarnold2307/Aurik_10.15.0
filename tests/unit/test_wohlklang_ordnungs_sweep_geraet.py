"""Vertragstests Geräte-Regel des Wohlklang-Sweeps (GPU-Stall-Regel 32b9469f, 2026-12-23).

Modell-frei: reine Schalter-Funktion, Default gpu, Messzeilen tragen `geraet`,
Resume-Hash bleibt bewusst OHNE Gerät (CPU-Fallback setzt offene Titel fort).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.wohlklang_ordnungs_sweep import _geraet_anwenden


def test_geraet_gpu_entfernt_cpu_stopp(monkeypatch: pytest.MonkeyPatch) -> None:
    import os

    monkeypatch.setenv("AURIK_FORCE_CPU", "1")  # geerbter CPU-Stopp darf nicht leaken
    assert _geraet_anwenden("gpu") == ""
    assert os.environ.get("AURIK_FORCE_CPU", "") == ""


def test_geraet_cpu_setzt_stopp(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AURIK_FORCE_CPU", raising=False)
    assert _geraet_anwenden("cpu") == "1"
    import os

    assert os.environ.get("AURIK_FORCE_CPU") == "1"
    _geraet_anwenden("gpu")  # Aufräumen, kein Leck in Folgetests


def test_quelltext_pins() -> None:
    quelltext = (PROJECT_ROOT / "scripts" / "wohlklang_ordnungs_sweep.py").read_text(encoding="utf-8")
    # Default ist gpu (GPU je Vorgang über den gpu_model_registry, §III.9)
    assert 'default="gpu"' in quelltext
    # Messzeilen tragen das Gerät
    assert '"geraet": args.geraet' in quelltext
    # Resume-Hash ohne Gerät: Fallback setzt offene Titel fort
    assert "OHNE Gerät" in quelltext
