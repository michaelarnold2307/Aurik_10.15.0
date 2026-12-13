"""Vertragstests Clean-Region-Freeze-Blend (Tier-1-Welle D-K3-167, Mechanismus 1).

Pinnt: maske None/all-True ⇒ EXAKT die bearbeitete Variante (Default-AUS,
bit-identisch); außerhalb der Trigger-Regionen gilt der Eingang, innerhalb die
Bearbeitung; Kanten-Crossfade erzeugt keine Sprünge (§0a (copilot-instructions.md)).
"""

import numpy as np

from backend.core.dsp.freeze_blend import clean_region_freeze


def test_default_aus_bit_identisch():
    eingang = np.linspace(-0.5, 0.5, 48000, dtype=np.float32)
    bearbeitet = np.linspace(0.5, -0.5, 48000, dtype=np.float32)
    assert clean_region_freeze(eingang, bearbeitet, None) is bearbeitet
    m = np.ones(48000, dtype=bool)
    erg = clean_region_freeze(eingang, bearbeitet, m)
    assert np.array_equal(erg, bearbeitet)


def test_freeze_ausserhalb_region():
    eingang = np.zeros(1000, dtype=np.float32)
    bearbeitet = np.ones(1000, dtype=np.float32)
    maske = np.zeros(1000, dtype=bool)
    maske[400:600] = True
    erg = clean_region_freeze(eingang, bearbeitet, maske, crossfade_s=0.0, sample_rate=1000)
    assert erg[0] == 0.0  # weit außerhalb: Eingang
    assert erg[500] == 1.0  # Region: Bearbeitung
    # Übergang monoton ohne Sprung > 1.0
    assert np.max(np.abs(np.diff(erg))) <= 1.0


def test_stereo_layout():
    eingang = np.zeros((2, 1000), dtype=np.float32)
    bearbeitet = np.ones((2, 1000), dtype=np.float32)
    maske = np.zeros(1000, dtype=bool)
    maske[400:600] = True
    erg = clean_region_freeze(eingang, bearbeitet, maske, crossfade_s=0.0, sample_rate=1000)
    assert erg.shape == (2, 1000)
    assert erg[0, 500] == 1.0 and erg[1, 0] == 0.0


def test_crossfade_glaettet_kante():
    eingang = np.zeros(1000, dtype=np.float32)
    bearbeitet = np.ones(1000, dtype=np.float32)
    maske = np.zeros(1000, dtype=bool)
    maske[500:] = True
    erg = clean_region_freeze(eingang, bearbeitet, maske, crossfade_s=0.05, sample_rate=1000)
    kante = erg[495:505]
    assert np.all(np.diff(kante) >= -1e-6)  # monoton steigend, kein Sprung
    assert erg[0] == 0.0 and erg[-1] == 1.0
