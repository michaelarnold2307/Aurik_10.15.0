"""Vertragstests für die Ganzsong-/Chunked-Paritätsmessung (D-K3-150, modell-frei).

Pins für `scripts/paritaet_ganzsong_chunked.py`:
- der §v10.720-Dispatch (`_should_use_chunked_path`) ist der gemessene Vertrag
  (Audio > 120 s → Chunked; `whole_song=True`/`in_chunked` → Ganzsong),
- Fenster-Arithmetik, PCM-Identität, Vergleichs-Logik und Metrik-Helfer.
Die eigentlichen Messläufe sind GPU-/CPU-schwer und laufen nach dem
Systemnachweis-Sweep (Parallel-Last-Verbot).
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np
import pytest
import soundfile as sf

from backend.core.unified_restorer_v3 import _should_use_chunked_path
from scripts import paritaet_ganzsong_chunked as paritaet


def test_dispatch_ueber_120s_ist_chunked() -> None:
    assert _should_use_chunked_path(121 * 48000, 48000, in_chunked=False, whole_song=False) is True


def test_dispatch_unter_120s_ist_ganzsong() -> None:
    assert _should_use_chunked_path(119 * 48000, 48000, in_chunked=False, whole_song=False) is False


def test_dispatch_whole_song_erzwingt_ganzsong() -> None:
    assert _should_use_chunked_path(600 * 48000, 48000, in_chunked=False, whole_song=True) is False


def test_dispatch_im_chunk_kontext_kein_verschachteltes_chunking() -> None:
    assert _should_use_chunked_path(600 * 48000, 48000, in_chunked=True, whole_song=False) is False


def test_fenster_aus_mitte_klemmt_an_den_raendern() -> None:
    sr = 48000
    start, end = paritaet._fenster_aus_mitte(sr * 30, sr, 0.0, 10.0)
    assert (start, end) == (0, sr * 10)
    start, end = paritaet._fenster_aus_mitte(sr * 30, sr, 29.9, 10.0)
    assert end == sr * 30 and end - start < sr * 10  # am Ende gekürzt (Design)
    start, end = paritaet._fenster_aus_mitte(sr * 30, sr, 15.0, 10.0)
    assert end - start == sr * 10  # in der Mitte: volle Fensterbreite


def test_sha256_pcm_ist_stabil_und_inhaltsabhaengig() -> None:
    a = np.zeros(48000, dtype=np.float32)
    b = np.zeros(48000, dtype=np.float32)
    b[1000] = 0.5
    assert paritaet._sha256_pcm(a) == paritaet._sha256_pcm(a)
    assert paritaet._sha256_pcm(a) != paritaet._sha256_pcm(b)


def test_vergleiche_identischer_audios() -> None:
    a = np.zeros((1, 48000), dtype=np.float32)
    vergleich = paritaet.vergleiche(
        {"phases_executed": ["phase_01", "phase_09"]},
        {"phases_executed": ["phase_01", "phase_09"]},
        a,
        a,
    )
    assert vergleich["abweichende_samples"] == 0
    assert vergleich["max_abs_delta"] == 0.0
    assert vergleich["phasen_gleich"] is True


def test_vergleiche_erkennt_phasen_differenz() -> None:
    a = np.zeros((1, 100), dtype=np.float32)
    b = np.zeros((1, 100), dtype=np.float32)
    vergleich = paritaet.vergleiche(
        {"phases_executed": ["phase_01", "phase_09"]},
        {"phases_executed": ["phase_01", "phase_63"]},
        a,
        b,
    )
    assert vergleich["phasen_gleich"] is False
    assert vergleich["nur_in_a"] == ["phase_09"]
    assert vergleich["nur_in_b"] == ["phase_63"]


def test_vergleiche_erkennt_laengen_differenz() -> None:
    a = np.zeros((1, 100), dtype=np.float32)
    b = np.zeros((1, 90), dtype=np.float32)
    vergleich = paritaet.vergleiche({"phases_executed": []}, {"phases_executed": []}, a, b)
    assert vergleich["frames_gleich"] is False
    assert vergleich["frames_a"] == 100
    assert vergleich["frames_b"] == 90


@pytest.mark.parametrize(
    "failure", [None, "child", "fallback", "incomplete", "rollback", "missing", "pcm", "plan_only", "input_drift"]
)
def test_paritaet_requires_two_verified_float_renders(tmp_path, monkeypatch, failure) -> None:
    import psutil

    from backend.api import bridge

    monkeypatch.setattr(psutil, "virtual_memory", lambda: SimpleNamespace(total=64 * 1024**3))
    sr = 44100 if failure is None else 48000
    x = (0.2 * np.sin(2 * np.pi * 173.3 * np.arange(121 * sr) / sr)).astype(np.float32)
    source = tmp_path / "test.wav"
    target = tmp_path / "beleg.json"
    sf.write(source, np.stack((x, x * 0.4), axis=1), sr, subtype="FLOAT")

    def analyse(**kwargs):
        assert kwargs["sr_native"] == sr and kwargs["audio_native"].shape == (121 * sr, 2)
        assert kwargs["audio_48k"].shape == (121 * 48000, 2)

    monkeypatch.setattr(bridge, "run_pre_analysis", analyse)

    def run(path, directory, mode):
        if failure == "child":
            return {"fehler": "Exit 1"}
        chunked = mode == "chunked"
        phases = [] if failure == "plan_only" else ["phase_63_intermodulation_reduction"]
        meta = {"chunked_streaming": chunked or failure == "fallback", "uv3_phases_executed": phases}
        if chunked:
            meta.update(chunks_completed=1 if failure == "incomplete" else 2, chunks_total=2)

        def denke(audio, **kwargs):
            assert kwargs["sr"] == 48000 and audio.shape == (121 * 48000, 2)
            if not chunked:
                audio[111, 1] = np.nextafter(audio[111, 1], np.float32(1))
            return SimpleNamespace(
                audio=audio.T,
                metadata=meta,
                phases_executed=["strategie_plan", *phases],
                rollback_triggered=failure == "rollback",
                degradation_status="ok",
            )

        monkeypatch.setattr(bridge, "get_aurik_denker_instance", lambda: SimpleNamespace(denke=denke))
        output, receipt = directory / f"{mode}.wav", directory / f"{mode}.json"
        paritaet._render(path, output, receipt)
        if failure == "missing":
            output.unlink()
        elif failure == "pcm":
            sf.write(output, np.zeros((len(x), 2)), sr, subtype="FLOAT")
        payload = json.loads(receipt.read_text())
        if failure == "input_drift" and not chunked:
            payload["denker_pcm_sha256"] = "fremdes PCM"
        return {**payload, "modus": mode, "audio_pfad": str(output)}

    monkeypatch.setattr(paritaet, "_inner_lauf", run)
    code = paritaet.main(["--datei", str(source), "--f0", "173.3", "--fenster", "60", "--ausgang", str(target)])
    if failure:
        assert code == 3
        assert not target.exists()
    else:
        assert code == 0
        report = json.loads(target.read_text())
        assert report["eingabe"]["sr"] == 44100 and report["denker_eingabe"]["sr"] == 48000
        assert report["metriken"]["fenster_60.0s"]["samples"] == [55 * 48000, 65 * 48000]
        assert report["lauf_chunked"]["phases_executed"] == ["phase_63_intermodulation_reduction"]
        assert report["vergleich"]["abweichende_samples"] == 1
        assert 0 < report["vergleich"]["max_abs_delta"] < 1e-7


def test_paritaet_rejects_automatic_pitch_and_empty_evidence() -> None:
    silence = np.zeros((1, 48000), dtype=np.float32)
    for pitch in (0.0, 40.0, np.nan, 173.3):
        with pytest.raises(ValueError, match="Fest-F0"):
            paritaet.messe_metriken(silence, 48000, (0, 48000), pitch)


def test_messe_metriken_liefert_endliche_werte() -> None:
    sr = 48000
    t = np.arange(sr) / sr
    ton = (0.3 * np.sin(2 * np.pi * 173.3 * t)).astype(np.float32)
    werte = paritaet.messe_metriken(ton[np.newaxis, :], sr, (0, sr), 173.3)
    assert np.isfinite(werte["hnr_db"])
    assert np.isfinite(werte["h5h1"])
    assert np.isfinite(werte["h3h1"])
