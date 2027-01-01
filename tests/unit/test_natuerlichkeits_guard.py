"""Pin-Tests fuer den Natuerlichkeits-Guard (DRT-20, D-K3-197).

Validiert dass der Guard:
1. minimale Reparaturen als natuerlich erkennt
2. Ueber-Restaurierung (Klangfarbe-Aenderung) als un-natuerlich erkennt
3. Identitaet korrekt als natuerlich bewertet
"""

from __future__ import annotations

import numpy as np
import pytest

from backend.core.natuerlichkeits_guard import (
    NatuerlichkeitsGuard,
    _band_energien,
    _spektraler_schwerpunkt,
    bewerte_natuerlichkeit,
)

SR = 48000
SEED = 42


def _musik(dauer_s: float = 2.0) -> np.ndarray:
    """Realistisches Testspektrum (Toene + Obertoene + leises Rauschen)."""
    t = np.arange(int(SR * dauer_s)) / SR
    rng = np.random.default_rng(SEED)
    return (
        0.2 * np.sin(2 * np.pi * 220 * t)
        + 0.15 * np.sin(2 * np.pi * 440 * t)
        + 0.1 * np.sin(2 * np.pi * 880 * t)
        + 0.05 * np.sin(2 * np.pi * 2000 * t)
        + 0.01 * rng.standard_normal(len(t))
    ).astype(np.float32)


def test_identitaet_ist_natuerlich() -> None:
    musik = _musik()
    v = bewerte_natuerlichkeit(musik, musik, SR, "identisch")
    assert v.natuerlich is True
    assert v.klangfarbe_drift == pytest.approx(0.0, abs=1e-6)
    assert v.ueberrestauriert is False


def test_minimale_reparatur_ist_natuerlich() -> None:
    musik = _musik()
    rng = np.random.default_rng(SEED)
    leicht = musik + 0.001 * rng.standard_normal(len(musik)).astype(np.float32)
    v = bewerte_natuerlichkeit(leicht, musik, SR, "minimal")
    assert v.natuerlich is True


def test_ueberrestaurierung_wird_erkannt() -> None:
    from scipy.signal import butter, lfilter

    musik = _musik()
    b, a = butter(2, 0.3, btype="high")
    ueber = musik + 0.8 * lfilter(b, a, musik)
    v = bewerte_natuerlichkeit(musik, ueber, SR, "ueber")
    assert v.natuerlich is False
    assert v.ueberrestauriert is True
    assert len(v.gruende) > 0


def test_guard_klasse_capture_evaluate() -> None:
    musik = _musik()
    g = NatuerlichkeitsGuard(material="test")
    g.capture_input(musik, SR)
    v = g.evaluate(musik)
    assert v.natuerlich is True


def test_schwellen_kalibriert() -> None:
    """Die Schwellen muessen zwischen minimal und ueber liegen."""
    musik = _musik()
    rng = np.random.default_rng(SEED)
    leicht = musik + 0.001 * rng.standard_normal(len(musik)).astype(np.float32)
    from scipy.signal import butter, lfilter

    b, a = butter(2, 0.3, btype="high")
    ueber = musik + 0.8 * lfilter(b, a, musik)
    v_min = bewerte_natuerlichkeit(leicht, musik, SR, "min")
    v_ueber = bewerte_natuerlichkeit(musik, ueber, SR, "ueber")
    # minimal < Schwellenwert < ueber
    assert v_min.klangfarbe_drift < 0.22
    assert v_ueber.klangfarbe_drift > 0.22
