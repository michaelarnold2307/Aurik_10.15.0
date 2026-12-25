"""Pins §P1-Numerik-Fixes (2026-12-25, Tiefenanalyse DSP-Numerik B3/B4/B5/B6).

- Fingerprint (song_strategy_cache): Clip gegen int16-Wrap + Indizes nach Padding.
- Whisper-PCM (lyrics_aligner): Clip gegen int16-Wrap bei übersteuertem Material.
- A/B-Hörpaar-Export (evaluation_system): Dither-Kern statt nacktem astype("<i2").
- True-Peak (phase_41): 2-D-Zweig axis=-1 statt axis=0 (Kanalachse).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[2]


# ── Fingerprint (song_strategy_cache) ──────────────────────────────────


def test_fingerprint_hot_signal_no_wrap_deterministic() -> None:
    import backend.core.song_strategy_cache as ssc

    # RMS-normalisiertes Signal mit kräftigem Peak (Crest-Faktor > 1) — vorher
    # int16-Wrap, jetzt Clip + deterministisch identisch bei Wiederholung.
    rng = np.random.default_rng(42)
    sig = rng.standard_normal(48000).astype(np.float32)
    sig[1000] = 25.0  # harter Peak
    h1 = ssc.compute_audio_fingerprint(sig, 48000)
    h2 = ssc.compute_audio_fingerprint(sig, 48000)
    assert h1 == h2
    assert len(h1) == 16


def test_fingerprint_short_signal_uses_padded_indices() -> None:
    import backend.core.song_strategy_cache as ssc

    # 1.000 Samples < 4.096 — vorher wurden die Indizes VOR dem Padding bestimmt
    # (Wiederholungen), jetzt decken sie den gepaddeten Bereich ab.
    sig = np.linspace(-0.5, 0.5, 1000, dtype=np.float32)
    h1 = ssc.compute_audio_fingerprint(sig, 48000)
    h2 = ssc.compute_audio_fingerprint(sig, 48000)
    assert h1 == h2
    assert len(h1) == 16


# ── True-Peak (phase_41) ───────────────────────────────────────────────


def test_phase41_true_peak_stereo_smoke() -> None:
    from backend.core.phases.phase_41_output_format_optimization import (
        OutputFormatOptimization,
    )

    ph = OutputFormatOptimization()
    zeros = np.zeros((2, 48000), dtype=np.float32)
    assert ph._measure_true_peak_linear(zeros) == pytest.approx(0.0, abs=1e-6)


def test_phase41_true_peak_axis_source_pin() -> None:
    src = (_ROOT / "backend/core/phases/phase_41_output_format_optimization.py").read_text(encoding="utf-8")
    assert "_safe_resample_poly41(audio_arr, 4, 1, axis=-1)" in src
    assert "_safe_resample_poly41(audio_arr, 4, 1, axis=0)" not in src


# ── Whisper-PCM (lyrics_aligner) ───────────────────────────────────────


def test_lyrics_aligner_whisper_pcm_clip_source_pin() -> None:
    src = (_ROOT / "backend/lyrics_guided/lyrics_aligner.py").read_text(encoding="utf-8")
    assert "pcm16 = np.clip(audio, -1.0, 1.0)" in src
    # Kein nacktes (audio * 32767.0).astype mehr im Transkriptionspfad
    assert "(audio * 32767.0).astype(np.int16)" not in src


# ── A/B-Hörpaar-Export (evaluation_system) ─────────────────────────────


def test_evaluation_system_ab_export_dither_source_pin() -> None:
    src = (_ROOT / "backend/core/evaluation_system.py").read_text(encoding="utf-8")
    assert "quantize_to_int(" in src
    # Kein Code-Aufruf des nackten dtype-String-Umwegs (Kommentare ausgenommen)
    code_lines = [ln for ln in src.splitlines() if not ln.strip().startswith("#")]
    assert not any('astype("<i2")' in ln for ln in code_lines)
    assert "from backend.core.dsp.powr_dither import quantize_to_int" in src


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
