"""Vertragstests für den Studio-2026-Ablations-Treiber (D-K3-110, 2026-12-22).

Modell-frei: Matrix-Pin, Auslassungs-Listen-Konstruktion (ohne/nur),
Gesundheits-Check, Beleg-Schema, Quelltext-Pins (kein Flag-Import,
Env-Reset nach jedem Lauf). Die Messung selbst läuft als Beleg-Lauf
(`scripts/ablate_studio2026.py`, CPU, AURIK_FORCE_CPU=1).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.ablate_studio2026 import (
    AUSLASSUNG_ENV,
    MATRIX,
    SCHEMA,
    _auslassung,
    _fertige_aus_beleg,
    _geraet_aus_env,
    _gesund,
)

KATALOG = [
    "phase_01_click_removal",
    "phase_07_harmonic_restoration",
    "phase_21_exciter",
    "phase_35_multiband_compression",
    "phase_42_vocal_enhancement",
    "phase_47_truepeak_limiter",
]


def test_matrix_pin() -> None:
    # 8 Läufe: R0-Kontrast + A0 voll + A1..A3 je ohne + A4..A6 nur
    assert [z[0] for z in MATRIX] == ["R0", "A0", "A1", "A2", "A3", "A4", "A5", "A6"]
    assert MATRIX[0][1] == "Restoration"
    assert all(z[1] == "Studio 2026" for z in MATRIX[1:])
    assert MATRIX[1][2] is None and MATRIX[1][3] is None
    assert MATRIX[2][2] == "phase_21_exciter"
    assert MATRIX[3][2] == "phase_35_multiband_compression"
    assert MATRIX[4][2] == "phase_42_vocal_enhancement"
    assert MATRIX[5][3] == "phase_21_exciter"
    assert MATRIX[6][3] == "phase_35_multiband_compression"
    assert MATRIX[7][3] == "phase_42_vocal_enhancement"


def test_schema_und_env_pin() -> None:
    assert SCHEMA == "aurik.studio2026_ablation/1"
    assert AUSLASSUNG_ENV == "AURIK_PHASE_AUSLASSEN"


def test_auslassung_ohne_nur() -> None:
    assert _auslassung("phase_21_exciter", None) == "phase_21_exciter"
    assert _auslassung(None, None) == ""
    # nur phase_21: alles andere raus (inkl. der beiden anderen Studio-Phasen)
    nur_21 = _auslassung(None, "phase_21_exciter", KATALOG).split(",")
    assert "phase_21_exciter" not in nur_21
    assert "phase_35_multiband_compression" in nur_21
    assert "phase_42_vocal_enhancement" in nur_21
    assert set(nur_21) == set(KATALOG) - {"phase_21_exciter"}


def test_auslassung_verbotene_kombination() -> None:
    with pytest.raises(ValueError):
        _auslassung("phase_21_exciter", "phase_35_multiband_compression")


def test_gesund() -> None:
    gut = np.full(48000, 0.1, dtype=np.float32)
    assert _gesund(gut) is None
    heiss = np.full(48000, 1.2, dtype=np.float32)
    assert _gesund(heiss) is not None and "peak" in _gesund(heiss)
    kaputt = np.full(48000, np.nan, dtype=np.float32)
    assert _gesund(kaputt) is not None and "nicht-endlich" in _gesund(kaputt)
    kurz = np.zeros(0, dtype=np.float32)
    assert _gesund(kurz) is not None


def test_quelltext_pins() -> None:
    quelltext = (PROJECT_ROOT / "scripts" / "ablate_studio2026.py").read_text(encoding="utf-8")
    assert "music_model_flags" not in quelltext
    assert "environ.pop" in quelltext  # Env-Reset nach jedem Lauf (kein Leck)


def test_geraet_aus_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AURIK_FORCE_CPU", "1")
    assert _geraet_aus_env() == "cpu"
    monkeypatch.delenv("AURIK_FORCE_CPU")
    assert _geraet_aus_env() == "gpu"
    monkeypatch.setenv("AURIK_FORCE_CPU", "0")
    assert _geraet_aus_env() == "gpu"  # nur "1" ist der CPU-Stopp


def _beleg_zeile(lauf: str, titel: str, fehler: bool = False) -> dict:
    zeile = {
        "schema": SCHEMA,
        "datum": "2026-12-26",
        "lauf": lauf,
        "modus": "Restoration",
        "auslassung": None,
        "titel": titel,
        "stamm": titel,
        "material": "vinyl",
        "violiert": False,
        "voll_rollback": False,
        "geraet": "gpu",
        "paket": "/tmp/paket",
    }
    if fehler:
        zeile.pop("material")
        zeile["fehler"] = "ModuleNotFoundError: No module named 'backend'"
    return zeile


def test_fertige_aus_beleg_fehlende_datei(tmp_path: Path) -> None:
    assert _fertige_aus_beleg(tmp_path / "nix.jsonl") == set()


def test_fertige_aus_beleg_resume_und_fehler_ersatz(tmp_path: Path) -> None:
    beleg = tmp_path / "abl.jsonl"
    beleg.write_text(
        "\n".join(
            [
                json.dumps(_beleg_zeile("R0", "a.wav"), ensure_ascii=False),
                json.dumps(_beleg_zeile("R0", "b.wav", fehler=True), ensure_ascii=False),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    fertige = _fertige_aus_beleg(beleg)
    assert fertige == {("R0", "a.wav")}  # fehlerhafte Zelle zählt nicht fertig
    reste = [json.loads(l) for l in beleg.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(reste) == 1  # fehlerhafte Zeile wurde aus dem Beleg entfernt
    assert reste[0]["titel"] == "a.wav"


def test_fertige_aus_beleg_leere_datei(tmp_path: Path) -> None:
    beleg = tmp_path / "abl.jsonl"
    beleg.write_text("", encoding="utf-8")
    assert _fertige_aus_beleg(beleg) == set()
