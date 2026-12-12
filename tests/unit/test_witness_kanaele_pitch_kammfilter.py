"""Vertragstests der Kanal-Gerüste pitch_drift + kammfilter (OFFEN-Disziplinen, 2026-12-12).

Vorbereitung der Disziplinen Pitch/Speed und Phasen/Kammfilter
(WETTBEWERBS_PARITAET.md) auf den SOTA-2026-Stand — Kanalaufbau ohne Training,
ohne Modell, ohne Flag-Flip. Geprüft wird nur die Gerüst-Semantik:

* Klassen-Registrierung (WITNESS_CHECKPOINT_PFADE, PRODUKTIONS_SEMANTIK),
* fail-closed-Verhalten des Produktions-DSP (None = Pass-Through, §V6 (VERBOTEN.md)),
* Gate-Gerüste (verify_pitch_speed_gate / verify_kammfilter_gate) mit
  --vorpruefung (Muster wohlklang_ordnungs_sweep) und fail-closed-Vollmodus
  (ABBRUCH mit Exit 2 VOR jeder Messung),
* Delegation an das kanonische Haus-Gate nur bei vollständigen Voraussetzungen
  (eine Quelle der Mess-Logik, §V25 (copilot-instructions.md)),
* Determinismus (§G5 (copilot-instructions.md)) und Quelltext-Vertrag
  (kein Flag-Import, kein CUDA, DRT-11-Kontext-Sperre-Tokens).
Modell-frei: kein Checkpoint nötig, keine GPU, keine Messkampagne.
"""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import backend.core.dsp.witness_detektor as wd
import backend.core.dsp.witness_kanal_geruest_kammfilter as kf
import backend.core.dsp.witness_kanal_geruest_pitch_drift as pd_
import scripts.verify_kammfilter_gate as kg
import scripts.verify_pitch_speed_gate as psg
import scripts.verify_witness_kopf_gate as haus_gate

KANAL_MODULE = {
    "pitch_drift": ("witness_kanal_geruest_pitch_drift", "witness_kopf_pitch_drift"),
    "kammfilter": ("witness_kanal_geruest_kammfilter", "witness_kopf_kammfilter"),
}


# ---------------------------------------------------------------------------
# 1) Klassen-Registrierung (Witness-Registry + Gate-Produktions-Semantik)
# ---------------------------------------------------------------------------


def test_klassen_in_witness_checkpoint_registry() -> None:
    """Beide OFFEN-Disziplin-Klassen tragen kanonische Checkpoint-Pfade."""
    assert wd.WITNESS_CHECKPOINT_PFADE["pitch_drift"] == "models/witness_pitch_drift/witness.pt"
    assert wd.WITNESS_CHECKPOINT_PFADE["kammfilter"] == "models/witness_kammfilter/witness.pt"


def test_witness_kanal_fail_closed_ohne_checkpoint(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ohne Checkpoint: verfuegbar=False und P=0.0 statt Traceback (§V6 (VERBOTEN.md))."""
    monkeypatch.setattr(wd, "_ROOT", Path("/gibt/es/nicht"))
    wd._cache.clear()
    for klasse in ("pitch_drift", "kammfilter"):
        assert wd.witness_kanal_verfuegbar(klasse) is False
        assert wd.witness_schaden_kanal(np.zeros(4096, dtype=np.float32), 44100, klasse) == 0.0


def test_produktions_semantik_registriert_und_verifiziert() -> None:
    """Das Haus-Gate kennt beide Klassen und verifiziert die exakten DSP-Funktionen."""
    for klasse, (modul_name, funktions_name) in KANAL_MODULE.items():
        assert haus_gate.PRODUKTIONS_SEMANTIK[klasse] == (modul_name, funktions_name)
        modul = importlib.import_module(f"backend.core.dsp.{modul_name}")
        name, modul_fn, status = haus_gate._lade_produktions_semantik(
            klasse,
            Path(modul._KOPF_CKPT),
            Path(modul._WITNESS_CKPT),
        )
        assert name == modul_name
        assert modul_fn is getattr(modul, funktions_name)
        assert status == "verifiziert"


# ---------------------------------------------------------------------------
# 2) Fail-closed-DSP-Gerüste (Muster witness_kopf_wow, ohne trainierten Kopf)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("modul,funktion", [(pd_, "witness_kopf_pitch_drift"), (kf, "witness_kopf_kammfilter")])
def test_dsp_modul_fail_closed_ohne_checkpoint(monkeypatch: pytest.MonkeyPatch, modul, funktion) -> None:
    """Fehlender Kopf-Checkpoint ⇒ None + Warnung — kein Audio-Eingriff."""
    monkeypatch.setattr(modul, "_KOPF_CKPT", Path("/fehlt/nirgendwo.pt"))
    audio = np.zeros(44100, dtype=np.float32)
    assert getattr(modul, funktion)(audio, 44100) is None


@pytest.mark.parametrize("modul,funktion", [(pd_, "witness_kopf_pitch_drift"), (kf, "witness_kopf_kammfilter")])
def test_dsp_modul_ungueltige_sr_fail_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, modul, funktion) -> None:
    """Ungültige Abtastrate ⇒ None (erst nach bestandenen Checkpoint-Checks)."""
    dummy = tmp_path / "dummy.pt"
    dummy.write_bytes(b"geruest")
    monkeypatch.setattr(modul, "_KOPF_CKPT", dummy)
    monkeypatch.setattr(modul, "_WITNESS_CKPT", dummy)
    fn = getattr(modul, funktion)
    assert fn(np.zeros(64, dtype=np.float32), 0) is None


@pytest.mark.parametrize("modul", [pd_, kf])
def test_dsp_quelltext_vertrag_drt11_kein_flag_kein_cuda(modul) -> None:
    """DRT-11-Tokens, Pass-Through-Semantik, kein Flag-Import, kein CUDA."""
    quelltext = Path(modul.__file__).read_text(encoding="utf-8")
    assert "_MAX_TRIGGER_ANTEIL" in quelltext
    assert "anteil_trigger" in quelltext
    assert "Kontext-Sperre" in quelltext
    assert "Pass-Through" in quelltext
    assert "logger.warning" in quelltext
    assert "music_model_flags" not in quelltext
    assert "cuda()" not in quelltext


# ---------------------------------------------------------------------------
# 3) Gate-Gerüste: Konstanten, --vorpruefung, fail-closed-Vollmodus, Delegation
# ---------------------------------------------------------------------------


def test_gate_konstanten_pin() -> None:
    assert psg.KLASSE == "pitch_drift"
    assert psg.SCHEMA == "aurik.pitch_speed_gate/1"
    assert psg.SEED == 42
    assert psg.MIN_TITEL == 2
    assert kg.KLASSE == "kammfilter"
    assert kg.SCHEMA == "aurik.kammfilter_gate/1"
    assert kg.SEED == 42
    assert kg.MIN_TITEL == 2


def _mini_manifest(tmp_path: Path, klasse: str, n_titel: int = 2, n_regionen_je_titel: int = 2) -> Path:
    """Synthetisches Manifest im Haus-Schema (klasse/titel/start/end/schaden/clean/restauriert)."""
    from scipy.io import wavfile

    sr = 44100
    t = np.arange(sr) / sr
    ton = (0.1 * np.sin(2 * np.pi * 440.0 * t)).astype(np.float32)
    manifest = tmp_path / "manifest.jsonl"
    zeilen = []
    for i in range(n_titel):
        titel = f"Titel{i}"
        for j in range(n_regionen_je_titel):
            wav = tmp_path / f"{klasse}_{i}_{j}.wav"
            wavfile.write(str(wav), sr, ton)
            zeilen.append(
                {
                    "klasse": klasse,
                    "titel": titel,
                    "start": 0,
                    "end": sr,
                    "schaden": str(wav),
                    "restauriert": str(wav),
                    "clean": str(wav),
                }
            )
    manifest.write_text("\n".join(json.dumps(z) for z in zeilen) + "\n", encoding="utf-8")
    return manifest


def test_vorpruefung_bereit_mit_mini_manifest(tmp_path: Path) -> None:
    """Alle Voraussetzungen erfüllt (synthetisch) ⇒ bereit=True, Zählung exakt."""
    manifest = _mini_manifest(tmp_path, "pitch_drift")
    kopf = tmp_path / "kopf.pt"
    kopf.write_bytes(b"geruest")
    witness = tmp_path / "witness.pt"
    witness.write_bytes(b"geruest")
    pruefung = psg._vorpruefung(manifest, kopf, witness)
    assert pruefung["bereit"] is True
    assert pruefung["manifest_regionen"]["detail"] == "n_regionen=4 (≥ 1 erforderlich)"
    assert pruefung["manifest_titel"]["detail"] == "n_titel=2 (≥ 2 für Holdout-Leak-Schutz)"
    assert pruefung["kopf_checkpoint"]["ok"] is True
    assert pruefung["witness_checkpoint"]["ok"] is True
    assert pruefung["determinismus"]["ok"] is True


def test_vorpruefung_fail_closed_leeres_manifest(tmp_path: Path) -> None:
    """Keine Manifest-Regionen ⇒ nicht bereit (Datenpfad fehlt, kein stiller Fallback)."""
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("", encoding="utf-8")
    kopf = tmp_path / "kopf.pt"
    kopf.write_bytes(b"geruest")
    witness = tmp_path / "witness.pt"
    witness.write_bytes(b"geruest")
    pruefung = psg._vorpruefung(manifest, kopf, witness)
    assert pruefung["manifest_regionen"]["ok"] is False
    assert pruefung["manifest_titel"]["ok"] is False
    assert pruefung["bereit"] is False


def test_vorpruefung_meldet_fehlt_wenn_clean_fehlt(tmp_path: Path) -> None:
    """Manifest-Schema fail-closed: clean=None (Haus-Konvention der Erstbeleg-Skripte)
    macht die Klasse für den Witness-Zyklus nicht messbar."""
    from scipy.io import wavfile

    sr = 44100
    ton = (0.1 * np.sin(2 * np.pi * 440.0 * np.arange(sr) / sr)).astype(np.float32)
    wav = tmp_path / "r.wav"
    wavfile.write(str(wav), sr, ton)
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "klasse": "kammfilter",
                "titel": "Titel0",
                "start": 0,
                "end": sr,
                "schaden": str(wav),
                "restauriert": str(wav),
                "clean": None,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    kopf = tmp_path / "kopf.pt"
    kopf.write_bytes(b"geruest")
    witness = tmp_path / "witness.pt"
    witness.write_bytes(b"geruest")
    pruefung = kg._vorpruefung(manifest, kopf, witness)
    assert pruefung["manifest_schema"]["ok"] is False
    assert "clean" in pruefung["manifest_schema"]["detail"]
    assert pruefung["bereit"] is False


def test_vorpruefung_cli_schreibt_beleg_und_exit_1(tmp_path: Path) -> None:
    """--vorpruefung ohne Daten: Beleg wird geschrieben, Exit 1 (nicht bereit)."""
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text("", encoding="utf-8")
    ausgang = tmp_path / "beleg.json"
    rc = psg.main(
        [
            "--vorpruefung",
            "--manifest",
            str(manifest),
            "--checkpoint",
            str(tmp_path / "kopf.pt"),
            "--ausgang",
            str(ausgang),
        ]
    )
    assert rc == 1
    beleg = json.loads(ausgang.read_text(encoding="utf-8"))
    assert beleg["schema"] == "aurik.pitch_speed_gate/1"
    assert beleg["klasse"] == "pitch_drift"
    assert beleg["vorpruefung"]["bereit"] is False


@pytest.mark.parametrize("gate", [psg, kg])
def test_vollmodus_abort_vor_jeder_messung(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, gate) -> None:
    """Vollmodus fail-closed: fehlende Voraussetzung ⇒ Exit 2, Haus-Gate startet NIE."""
    monkeypatch.setattr(
        gate,
        "_vorpruefung",
        lambda manifest, kopf, witness: {
            "bereit": False,
            "kopf_checkpoint": {"ok": False, "detail": "fehlt"},
        },
    )

    def unerlaubt(argv):  # pragma: no cover - Darf nicht aufgerufen werden
        raise AssertionError("Messung darf ohne vollständige Vorprüfung nicht starten")

    monkeypatch.setattr("scripts.verify_witness_kopf_gate.main", unerlaubt)
    rc = gate.main(["--checkpoint", str(tmp_path / "kopf.pt")])
    assert rc == 2


@pytest.mark.parametrize(
    "gate,klasse",
    [(psg, "pitch_drift"), (kg, "kammfilter")],
)
def test_vollmodus_delegiert_nur_bei_vollstaendigen_voraussetzungen(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, gate, klasse
) -> None:
    """Voraussetzungen vollständig ⇒ Delegation an das kanonische Haus-Gate
    mit Klasse und Checkpoint — Exit-Code wird durchgereicht (eine Quelle, §V25)."""
    monkeypatch.setattr(gate, "_vorpruefung", lambda manifest, kopf, witness: {"bereit": True})
    aufrufe: list[list[str]] = []
    monkeypatch.setattr("scripts.verify_witness_kopf_gate.main", lambda argv: (aufrufe.append(argv), 0)[1])
    kopf = tmp_path / "kopf.pt"
    rc = gate.main(["--checkpoint", str(kopf), "--hoerbeleg", str(tmp_path / "hoer.json")])
    assert rc == 0
    assert aufrufe == [["--klasse", klasse, "--checkpoint", str(kopf), "--hoerbeleg", str(tmp_path / "hoer.json")]]


@pytest.mark.parametrize("gate", [psg, kg])
def test_gate_quelltext_vertrag_kein_flag_kein_cuda_vorpruefung(gate) -> None:
    """Gerüst-Vertrag: kein Flag-Import/-Flip, kein CUDA, --vorpruefung vorhanden."""
    quelltext = Path(gate.__file__).read_text(encoding="utf-8")
    assert "--vorpruefung" in quelltext
    assert "music_model_flags" not in quelltext
    assert "flippe_flag" not in quelltext
    assert "cuda()" not in quelltext
