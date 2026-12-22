"""Vertragstests für das UTMOS-F8-DRT-Korrelations-Gate (D-K4-4, 2026-12-22).

Modell-frei: Konstanten-Pins, Quelltext-Pin (kein Flag-Import), reine
Korrelations-/Gate-Funktionen auf synthetischen Arrays. Die GPU-Messung
selbst läuft als Beleg-Lauf (`scripts/verify_utmos_musik_gate.py`).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.verify_utmos_musik_gate import (
    DELTA_MIN,
    GEWICHT_F8_DEFAULT,
    GEWICHT_SPRACH_DEFAULT,
    KORR_MIN,
    SCHEMA,
    SPRACH_DATASET_FIX,
    _gate_entscheid,
    _pearson_r,
)


def test_sprach_dataset_fix_pin() -> None:
    # Sprach-Checkpoint = 10-Dataset-Kopf; d konstant auf "sarulab" (Index 1) —
    # konstanter fc-Offset ändert Pearson r nicht (Befund 2026-12-22).
    assert SPRACH_DATASET_FIX == "sarulab"


def test_gate_schwellen_unantastbar() -> None:
    # D-K4-4: „Korrelation mit MUSHRA ≥ +0,15 vs. Sprach-Original“
    assert KORR_MIN == 0.15
    assert DELTA_MIN == 0.15


def test_schema_pin() -> None:
    assert SCHEMA == "aurik.utmos_f8_drt_gate/1"


def test_checkpoint_defaults() -> None:
    assert GEWICHT_F8_DEFAULT.endswith("models/fusion_stage3_wo_somos/fold0_s42_best_model.pth")
    assert GEWICHT_SPRACH_DEFAULT.endswith("models/utmosv2/fold0_s42_best_model.pth")


def test_skript_importiert_keine_flags() -> None:
    quelltext = (PROJECT_ROOT / "scripts" / "verify_utmos_musik_gate.py").read_text(encoding="utf-8")
    assert "music_model_flags" not in quelltext


def test_pearson_perfekt_und_sonderfaelle() -> None:
    assert _pearson_r(np.array([1.0, 2.0, 3.0]), np.array([2.0, 4.0, 6.0])) == pytest.approx(1.0)
    assert _pearson_r(np.array([1.0]), np.array([2.0])) is None
    assert _pearson_r(np.array([1.0, 2.0]), np.array([3.0, 4.0, 5.0])) is None
    assert _pearson_r(np.array([1.0, np.nan]), np.array([1.0, 2.0])) is None
    assert _pearson_r(np.array([1.0, 1.0]), np.array([2.0, 2.0])) == 0.0


def test_gate_entscheid_schwellen() -> None:
    assert _gate_entscheid(0.30, 0.10) is True  # r ≥ 0,15 und Vorsprung ≥ 0,15
    assert _gate_entscheid(0.20, 0.10) is False  # Vorsprung nur 0,10
    assert _gate_entscheid(0.10, -0.05) is False  # Korrelation unter 0,15
    assert _gate_entscheid(None, 0.0) is False
