"""tests/unit/test_loudness_gate_evidenz.py — Loudness-Gate-Evidenz-Gerüst (Master-Finish/Lautheit, Disziplin OFFEN).

Vertragstests für das neue Gate-Gerüst `scripts/verify_lautheit_gate_evidenz.py`
und die Witness-Klassen-Registrierung „lautheit“ (backend/core/dsp/witness_detektor.py).
Modell-frei, CPU-frei, keine Messung, keine Läufe — nur reine Daten-Fixtures
und Quelltext-Pins. Beleg-Quellen: EBU R 128 v5 (2023-11), ITU-R BS.1770-4,
Salai 2026 (SOTA-Lautheits-Evidenz); Details im Report
.kun/research/w2-dynamik-master-kanal.md.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts import verify_lautheit_gate_evidenz as vlg


def _beleg(**ueberschreibungen: float | str) -> dict:
    """Konformer Referenz-Beleg (reine Daten-Fixture, keine Messung)."""
    beleg: dict = {
        "schema": vlg.SCHEMA,
        "datum": "2026-12-12",
        "titel": "test-titel",
        "bs1770_version": "BS.1770-4",
        "messweg": "pyloudnorm (Test-Fixture)",
        "ziel_lufs": -14.0,
        "eingang_integrated_lufs": -11.0,
        "ausgang_integrated_lufs": -14.0,
        "lautheits_delta_lu": -3.0,
        "ziel_abstand_lu": 0.0,
        "eingang_true_peak_dbtp": -0.2,
        "ausgang_true_peak_dbtp": -1.2,
        "eingang_lra_lu": 3.0,
        "ausgang_lra_lu": 3.5,
        "lra_delta_lu": 0.5,
    }
    beleg.update(ueberschreibungen)
    return beleg


def _schreibe_beleg(tmp_path: Path, beleg: dict) -> Path:
    pfad = tmp_path / "beleg.json"
    pfad.write_text(json.dumps(beleg, ensure_ascii=False), encoding="utf-8")
    return pfad


# --- Fail-closed-Grundverhalten ---


def test_gate_fail_closed_ohne_beleg() -> None:
    assert vlg.pruefe_beleg(None)["gate_bestanden"] is False
    assert vlg.main(["--beleg", "/fehlt/nirgendwo.json"]) == 1


def test_gate_besteht_mit_konformem_beleg(tmp_path: Path) -> None:
    pfad = _schreibe_beleg(tmp_path, _beleg())
    bericht = vlg.pruefe_beleg(vlg._lade_beleg(pfad))
    assert bericht["gate_bestanden"] is True
    assert vlg.main(["--beleg", str(pfad)]) == 0


def test_gate_verweigert_falsches_schema(tmp_path: Path) -> None:
    pfad = _schreibe_beleg(tmp_path, _beleg(schema="aurik.anders/9"))
    bericht = vlg.pruefe_beleg(vlg._lade_beleg(pfad))
    assert bericht["gate_bestanden"] is False
    assert vlg.SCHEMA in bericht["grund"]


def test_gate_verweigert_fehlendes_pflichtfeld(tmp_path: Path) -> None:
    beleg = _beleg()
    beleg.pop("ausgang_true_peak_dbtp")
    bericht = vlg.pruefe_beleg(beleg)
    assert bericht["gate_bestanden"] is False
    assert "ausgang_true_peak_dbtp" in bericht["grund"]


def test_gate_verweigert_inkonsistente_deltas() -> None:
    bericht = vlg.pruefe_beleg(_beleg(lautheits_delta_lu=0.0))  # ≠ −3,0
    assert bericht["gate_bestanden"] is False
    assert "inkonsistent" in bericht["grund"]


# --- Schwellen-Arme (je ein Arm verletzt ⇒ NEIN) ---


def test_gate_verweigert_zielverfehlung() -> None:
    bericht = vlg.pruefe_beleg(_beleg(ausgang_integrated_lufs=-12.0, lautheits_delta_lu=-1.0, ziel_abstand_lu=2.0))
    assert bericht["gate_bestanden"] is False
    assert "Zielband" in bericht["grund"]


def test_gate_verweigert_true_peak_ueberschreitung() -> None:
    bericht = vlg.pruefe_beleg(_beleg(ausgang_true_peak_dbtp=-0.5))
    assert bericht["gate_bestanden"] is False
    assert "True Peak" in bericht["grund"]


def test_gate_verweigert_lra_verlust() -> None:
    bericht = vlg.pruefe_beleg(_beleg(ausgang_lra_lu=2.5, lra_delta_lu=-0.5))
    assert bericht["gate_bestanden"] is False
    assert "Dynamik-Boden" in bericht["grund"]


# --- --vorpruefung: Gerüst-Selbsttest ohne Messung ---


def test_vorpruefung_infrastruktur_ok_gate_offen() -> None:
    bericht = vlg.vorpruefung()
    assert bericht["infrastruktur_ok"] is True
    assert bericht["pins"] == []
    assert bericht["gate_bestanden"] is False
    assert bericht["messung_durchgefuehrt"] is False
    assert bericht["disziplin_status"] == "OFFEN"
    # Fail-closed: ohne bestandenen Beleg verlässt auch der Vorprüfungsmodus mit 1.
    assert vlg.main(["--vorpruefung"]) == 1


def test_vorpruefung_mit_bestandenem_beleg_bewertet(tmp_path: Path) -> None:
    pfad = _schreibe_beleg(tmp_path, _beleg())
    assert vlg.main(["--vorpruefung", "--beleg", str(pfad)]) == 0


def test_gate_skript_ohne_mess_und_flag_importe() -> None:
    """Quelltext-Pin: kein Audio-I/O, kein torch/numpy, kein Flag-Import, kein CUDA."""
    src = Path(vlg.__file__).read_text(encoding="utf-8")
    for muster in ("import torch", "import numpy", "import pyloudnorm", "import soundfile", "import librosa"):
        assert muster not in src
    assert "music_model_flags" not in src
    assert "cuda()" not in src


# --- Schwellen-Pin (SOTA-Beleg: EBU R 128 / BS.1770-4 / Salai 2026) ---


def test_schwellen_sota_gepinnt() -> None:
    assert vlg.SCHEMA == "aurik.loudness_gate_evidenz/1"
    assert vlg.TP_MAX_DPT == -1.0
    assert vlg.LU_TOLERANZ == 1.0
    assert vlg.LRA_NW_TOLERANZ_LU == 0.0
    assert vlg.LUFS_ZIEL_STREAMING == -14.0
    assert vlg.LUFS_ZIEL_R128 == -23.0
    assert vlg.GATE_ABS_LUFS == -70.0
    assert vlg.GATE_REL_LU == -10.0


# --- Witness-Klassen-Registrierung „lautheit“ (fail-closed ohne Checkpoint) ---


def test_witness_klasse_lautheit_registriert_fail_closed(monkeypatch, tmp_path: Path) -> None:
    import backend.core.dsp.witness_detektor as wd

    assert wd.WITNESS_CHECKPOINT_PFADE["lautheit"] == "models/witness_lautheit/witness.pt"
    # Checkpoint steht aus: der Kanal muss 0.0 liefern (Zeuge, kein Richter, §V6 (copilot-instructions.md)).
    monkeypatch.setattr(wd, "_ROOT", tmp_path)
    audio = np.zeros(16000, dtype=np.float32)
    assert wd.witness_schaden_kanal(audio, 16000, "lautheit") == 0.0
    assert wd.witness_kanal_verfuegbar("lautheit") is False


def test_trainer_defaults_ohne_lautheit_kein_automatisches_training() -> None:
    """Pin: Die Registrierung löst KEIN Training aus — die Default-Liste bleibt Erstbeleg-Klassen.

    Sobald data/klassen_paare Paare für „lautheit“ enthält und ein Training
    beauftragt wird, ist dieser Pin bewusst anzupassen (Trainings-Freigabe ist
    ein eigener, belegter Schritt).
    """
    src = Path(__file__).resolve().parents[2] / "scripts" / "train_witness_detektor.py"
    assert '"lautheit"' not in src.read_text(encoding="utf-8")
