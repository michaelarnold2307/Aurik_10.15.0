"""Zentrale Rezept→Maßnahmen-Steuerung der Tier-1-Welle (D-K3-167, R-1 Minimal-Eingriff).

Verträge:
- Default = heutiger Zustand: leere Tabellen ⇒ [] bzw. 1,0 (bit-identisch).
- Fail-closed: unbekannte Rezepte, kaputte Einträge und NaN/Inf/≤0-Skalare
  wirken NIE aggressiver als heute (§V6 (copilot-instructions.md)).
- Reine Funktionen (§G5 (copilot-instructions.md)): kein Zustand, kein Wurf.
"""

import enum
import math
import types

import pytest

from backend.core import music_model_flags as mf
from backend.core import song_calibration_profile as scp
from backend.core import unified_restorer_v3 as uv3


@pytest.fixture()
def tabellen(monkeypatch):
    """Isolierte Tabellen-Zustände; Original wird danach wiederhergestellt."""
    original_phasen = dict(mf.REZEPT_PHASEN_AUSLASSEN)
    original_scalar = dict(mf.REZEPT_GLOBAL_SCALAR)
    yield mf
    mf.REZEPT_PHASEN_AUSLASSEN.clear()
    mf.REZEPT_PHASEN_AUSLASSEN.update(original_phasen)
    mf.REZEPT_GLOBAL_SCALAR.clear()
    mf.REZEPT_GLOBAL_SCALAR.update(original_scalar)


def test_default_ist_bit_identisch_bestand(tabellen):
    """Leere Tabellen ⇒ keine Auslassung, Skalar 1,0 — der Pin der Tier-1-Welle."""
    assert tabellen.REZEPT_PHASEN_AUSLASSEN == {}
    assert tabellen.REZEPT_GLOBAL_SCALAR == {}
    assert tabellen.rezept_phasen_auslassungen("kammfilter") == []
    assert tabellen.rezept_phasen_auslassungen(None) == []
    assert tabellen.rezept_global_scalar("kammfilter") == 1.0
    assert tabellen.rezept_global_scalar(None) == 1.0


def test_rezept_phasen_auslassungen_zentral(tabellen):
    tabellen.REZEPT_PHASEN_AUSLASSEN["kammfilter"] = ["phase_07_declipper", " phase_19_de_esser "]
    assert tabellen.rezept_phasen_auslassungen("kammfilter") == ["phase_07_declipper", "phase_19_de_esser"]
    assert tabellen.rezept_phasen_auslassungen("unbekannt") == []
    assert tabellen.rezept_phasen_auslassungen(None) == []
    tabellen.REZEPT_PHASEN_AUSLASSEN["leer"] = []
    assert tabellen.rezept_phasen_auslassungen("leer") == []


def test_rezept_global_scalar_clamp_und_fail_closed(tabellen, caplog):
    assert tabellen.rezept_global_scalar("fehlt") == 1.0
    tabellen.REZEPT_GLOBAL_SCALAR["kammfilter"] = 0.5
    assert tabellen.rezept_global_scalar("kammfilter") == 0.5
    tabellen.REZEPT_GLOBAL_SCALAR["zu_klein"] = 0.001
    assert tabellen.rezept_global_scalar("zu_klein") == 0.05  # Clamp-Untergrenze
    tabellen.REZEPT_GLOBAL_SCALAR["zu_gross"] = 9.0
    assert tabellen.rezept_global_scalar("zu_gross") == 1.05  # Clamp-Obergrenze
    for wert in (math.nan, math.inf, 0.0, -0.5, "kaputt", None):
        tabellen.REZEPT_GLOBAL_SCALAR["boese"] = wert
        assert tabellen.rezept_global_scalar("boese") == 1.0
    assert "REZEPT_GLOBAL_SCALAR" in caplog.text


def test_phase_auslassungen_anwenden_merge_env_und_tabelle(tabellen):
    phasen = ["phase_01", "phase_07_declipper", "phase_19_de_esser", "phase_40"]
    # neutral: beide leer
    assert uv3.phase_auslassungen_anwenden(phasen, "", rezept=None) == phasen
    # nur Rezept-Tabelle
    tabellen.REZEPT_PHASEN_AUSLASSEN["kammfilter"] = ["phase_19_de_esser"]
    ergebnis = uv3.phase_auslassungen_anwenden(phasen, "", rezept="kammfilter")
    assert ergebnis == ["phase_01", "phase_07_declipper", "phase_40"]
    # Env + Tabelle gleichzeitig; Reihenfolge bleibt erhalten
    tabellen.REZEPT_PHASEN_AUSLASSEN["kammfilter"] = ["phase_19_de_esser", "phase_07_declipper"]
    ergebnis = uv3.phase_auslassungen_anwenden(phasen, "phase_01,phase_99", rezept="kammfilter")
    assert ergebnis == ["phase_40"]
    # unbekanntes Rezept ⇒ nur Env-Wirkung
    assert uv3.phase_auslassungen_anwenden(phasen, "phase_01", rezept="unbekannt") == phasen[1:]


def test_dominantes_rezept_aus_defect_result():
    class FakeScore:
        def __init__(self, severity):
            self.severity = severity

    class FakeType(enum.Enum):
        KAMMFILTER = "kammfilter"
        MP3_128 = "mp3_128"

    class FakeResult:
        scores = {}

    # Enum-Keys: Wert des schwersten Scores
    res = FakeResult()
    res.scores = {FakeType.MP3_128: FakeScore(0.3), FakeType.KAMMFILTER: FakeScore(0.9)}
    assert uv3._dominantes_rezept(res) == "kammfilter"
    # leere Scores
    res.scores = {}
    assert uv3._dominantes_rezept(res) is None
    # None / Form ohne scores
    assert uv3._dominantes_rezept(None) is None
    assert uv3._dominantes_rezept(types.SimpleNamespace()) is None
    # String-Keys als Fallback
    res.scores = {"mp3_128": FakeScore(0.8), "raum": FakeScore(0.1)}
    assert uv3._dominantes_rezept(res) == "mp3_128"
    # Numerische Score-Werte (dict[str, float], wie in der Profil-Signatur)
    assert mf.dominantes_rezept({"raum": 0.2, "kammfilter": 0.7}) == "kammfilter"
    assert mf.dominantes_rezept({}) is None
    assert mf.dominantes_rezept(None) is None


def test_profil_rezept_faktor_default_neutral(tabellen):
    """Mechanismus 3 am Verbraucher: leere Tabelle ⇒ global_scalar exakt wie bisher."""
    scores = {"kammfilter": 0.9, "raum": 0.1}
    basis = scp._compute_global_scalar(60.0, 20.0, 0.9)
    profil = scp.build_calibration_profile(
        material_type="vinyl",
        restorability_score=60.0,
        input_snr_db=20.0,
        max_defect_severity=0.9,
        defect_scores=scores,
    )
    assert profil.global_scalar == pytest.approx(basis)


def test_profil_rezept_faktor_wirkt_zentral(tabellen):
    tabellen.REZEPT_GLOBAL_SCALAR["kammfilter"] = 0.5
    scores = {"kammfilter": 0.9, "raum": 0.1}
    basis = scp._compute_global_scalar(60.0, 20.0, 0.9)
    profil = scp.build_calibration_profile(
        material_type="vinyl",
        restorability_score=60.0,
        input_snr_db=20.0,
        max_defect_severity=0.9,
        defect_scores=scores,
    )
    assert profil.global_scalar == pytest.approx(basis * 0.5)
