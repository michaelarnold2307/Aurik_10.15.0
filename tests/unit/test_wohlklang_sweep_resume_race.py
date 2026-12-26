"""Vertragstests für den race-festen Sweep-Messzeilen-Append (2026-12-26).

Befund: Zwei parallel gestartete Sweep-Läufe (Wachhund-Restart) hängten
denselben Titel doppelt an den Beleg — der Wohlklang-System-Gate-Hook meldete
„Titel nicht ausgewählt oder mehrfach gemessen". Fix: `_haenge_messzeile_an`
mit flock + Re-Check unter dem Lock. Diese Tests pinnen das Verhalten.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts.wohlklang_ordnungs_sweep import _haenge_messzeile_an
from scripts.wohlklang_system_gate import SWEEP_SCHEMA, read_sweep_evidence


def _hex64(seed: str) -> str:
    import hashlib

    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _manifest() -> dict:
    titel = [f"t{i}.wav" for i in range(10)]
    sources = {t: _hex64(f"s-{t}") for t in titel}
    source_evidence = {
        t: {
            "stamm": t[:-4],
            "source_sample_rate": 48000,
            "source_frames": 1000,
            "sample_rate": 48000,
            "frames": 1000,
            "channels": 1,
            "source_start_frame": 0,
            "source_sha256": _hex64(f"src-{t}"),
            "clean_pcm_sha256": _hex64(f"pcm-{t}"),
            "schaden_sha256": sources[t],
        }
        for t in titel
    }
    return {
        "schema": SWEEP_SCHEMA,
        "titles": titel,
        "requested_pairs": len(titel),
        "recording_titles": [t[:-4] for t in titel],
        "sources": sources,
        "source_evidence": source_evidence,
        "corpus_sha256": _hex64("korpus"),
        "window_seconds": 0,
        "seed": 42,
        "aurik_version": "test",
    }


def _messzeile(stamm: str) -> dict:
    return {
        "stamm": stamm,
        "rezept": "vinyl",
        "material": "vinyl",
        "goals_passed": 8,
        "rollback_triggered": False,
        "wohlklang_ordnung": {"status": "PASS", "violations": []},
        "wohlklang_ordnung_enforcement": {},
        "violiert": False,
        "voll_rollback": False,
        "geraet": "gpu",
        "input_frames": 1000,
        "input_channels": 1,
    }


def _anlegen(pfad: Path) -> None:
    pfad.write_text(json.dumps(_manifest(), ensure_ascii=False) + "\n", encoding="utf-8")


def test_haengt_zeile_an_und_meldet_true(tmp_path: Path) -> None:
    beleg = tmp_path / "sweep.jsonl"
    _anlegen(beleg)
    fertig: set[str] = set()
    assert _haenge_messzeile_an(beleg, _messzeile("t0.wav"), "t0.wav", fertig) is True
    assert fertig == {"t0.wav"}
    _, rows = read_sweep_evidence(beleg)
    assert set(rows) == {"t0.wav"}
    zeilen = beleg.read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 2


def test_race_fremder_prozess_schreibt_keine_zweite_zeile(tmp_path: Path) -> None:
    """Der fertig-Set des eigenen Prozesses ist veraltet — die Datei zählt."""
    beleg = tmp_path / "sweep.jsonl"
    _anlegen(beleg)
    # fremder Prozess hat t0.wav bereits gemessen
    with beleg.open("a", encoding="utf-8") as f:
        f.write(json.dumps(_messzeile("t0.wav"), ensure_ascii=False) + "\n")
    fertig: set[str] = set()  # frisch gestarteter Prozess kennt die Zeile nicht
    assert _haenge_messzeile_an(beleg, _messzeile("t0.wav"), "t0.wav", fertig) is False
    zeilen = beleg.read_text(encoding="utf-8").splitlines()
    assert len(zeilen) == 2  # Manifest + EINE Messzeile, keine Duplikate
    _, rows = read_sweep_evidence(beleg)
    assert set(rows) == {"t0.wav"}


@pytest.mark.parametrize("stamm", ["t3.wav", "t9.wav"])
def test_andere_staemme_bleiben_schreibbar(tmp_path: Path, stamm: str) -> None:
    beleg = tmp_path / "sweep.jsonl"
    _anlegen(beleg)
    fertig: set[str] = set()
    assert _haenge_messzeile_an(beleg, _messzeile(stamm), stamm, fertig) is True
    _, rows = read_sweep_evidence(beleg)
    assert set(rows) == {stamm}
