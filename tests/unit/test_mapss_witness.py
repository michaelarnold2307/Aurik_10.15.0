"""Vertragstests MAPSS-Witness (Kanon-Kandidat 4, modellfrei, 2026-12-12).

Geprüft wird das Gerüst, nicht die (spätere) PS/PM-Inferenz:
- Schema + fail-closed ohne Modell-Artefakte (Zeuge behauptet nie ein Urteil),
- Determinismus,
- Richtungszertifikat-Kern (Spearman) nach D-K4-9-Muster.

Modell-frei: keine GPU, kein Checkpoint, keine Messkampagne.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scripts.mapss_witness as mw


def test_mapss_witness_fail_closed_ohne_artefakte(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ohne Modell-Artefakte: available=False, ps=pm=0.0, kein Traceback (§V6 (VERBOTEN.md))."""
    monkeypatch.setattr(mw, "_MAPSS_DIR", Path("/gibt/es/nicht"))
    out = mw.mapss_witness(None, None, 48000)
    assert out["available"] is False
    assert out["ps"] == 0.0
    assert out["pm"] == 0.0
    assert out["schema_version"] == 1


def test_mapss_witness_ungueltige_sr_fail_closed() -> None:
    """Ungültige Abtastrate: fail-closed, kein Urteil."""
    for sr in (0, -1):
        out = mw.mapss_witness(None, None, sr)
        assert out["available"] is False


def test_mapss_witness_deterministisch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Zwei Aufrufe mit identischer Eingabe sind identisch (§G5 (copilot-instructions.md))."""
    monkeypatch.setattr(mw, "_MAPSS_DIR", Path("/gibt/es/nicht"))
    a = mw.mapss_witness(None, None, 44100)
    b = mw.mapss_witness(None, None, 44100)
    assert a == b


def test_richtungsspearman_perfekte_ordnung() -> None:
    """Perfekt monotone Scores → Spearman ≈ +1 (Richtungszertifikat-Kern)."""
    urteile = [1.0, 0.6, 0.2, -0.2, -1.0]
    scores = [0.95, 0.5, 0.1, -0.1, -0.9]
    assert mw.richtungsspearman(urteile, scores) == pytest.approx(1.0, abs=1e-9)


def test_richtungsspearman_invertiert() -> None:
    """Gegenläufige Scores → Spearman ≈ −1 (Zertifikat erkennt Falschrichtung)."""
    urteile = [1.0, 0.6, 0.2, -0.2, -1.0]
    scores = [-0.95, -0.5, -0.1, 0.1, 0.9]
    assert mw.richtungsspearman(urteile, scores) == pytest.approx(-1.0, abs=1e-9)


def test_richtungsspearman_bindungen_und_leere_fail_closed() -> None:
    """Bindungen werden gemittelt; leere/ungleiche Eingaben → 0,0 (kein Zertifikat)."""
    assert mw.richtungsspearman([1.0, 1.0, -1.0, -1.0], [1.0, 1.0, -1.0, -1.0]) == pytest.approx(1.0, abs=1e-9)
    assert mw.richtungsspearman([], []) == 0.0
    assert mw.richtungsspearman([1.0], [1.0]) == 0.0
    assert mw.richtungsspearman([1.0, 0.0], [1.0]) == 0.0
