"""D-K3-45: DFN-Pegel-Neutralität im Phase-0-Wrapper (Quality-Guard-Wurzel).

Produktionsbefund 2026-10-07: `DeepFilterNet Quality-Guard: Degradation →
Rollback. RMS=-5.5dB Crest=0.086 HF=-9.1dB` — das DFN-Modell liefert
systematisch leiser (−5,5 dB RMS), der Guard (rms_delta < −3 dB) verwarf damit
die LEGITIME Entrauschung per Rollback. Gleiches Muster wie D-K3-44: Pegel ≠
Form. Fix: `_level_match` gleicht den Clean-Pass-Output vor den Form-Guards an
den Eingangspegel an (±10 dB begrenzt, 0,995-Headroom, <0,1 dB No-Op).
"""

from __future__ import annotations

import numpy as np
import pytest

from plugins.apollo_phase0_integration import _level_match, _quality_delta

SR = 48_000


def _music_mock(n: int, seed: int = 42) -> np.ndarray:
    t = np.arange(n) / SR
    x = (
        0.30 * np.sin(2 * np.pi * 110.0 * t)
        + 0.15 * np.sin(2 * np.pi * 440.0 * t)
        + 0.05 * np.sin(2 * np.pi * 3000.0 * t)
    )
    rng = np.random.default_rng(seed)
    return (x + 0.01 * rng.standard_normal(n)).astype(np.float32)


def test_level_match_neutralizes_dfn_level_drop() -> None:
    x = _music_mock(SR)
    y = (x * 10 ** (-5.5 / 20.0)).astype(np.float32)  # DFN-Modellpegel −5,5 dB
    q = _quality_delta(x, y, SR)
    assert q["rms_delta_db"] < -3.0, "Fixture-Vertrag: unkompensiert muss der Guard-Trigger bestehen"

    y2 = _level_match(x, y)
    q2 = _quality_delta(x, y2, SR)
    assert abs(q2["rms_delta_db"]) < 0.1, f"Pegel-Angleich wirkungslos: {q2['rms_delta_db']} dB"
    assert q2["hf_delta_db"] > -8.0, "HF-Trigger muss nach Angleich verschwinden"


def test_level_match_respects_gain_limit() -> None:
    x = _music_mock(SR)
    y = (x * 10 ** (-30.0 / 20.0)).astype(np.float32)  # −30 dB: außerhalb der Grenze
    y2 = _level_match(x, y, max_gain_db=10.0)

    def _rms(a: np.ndarray) -> float:
        return float(np.sqrt(np.mean(np.asarray(a, dtype=np.float64) ** 2)) + 1e-12)

    gain_db = 20.0 * np.log10(_rms(y2) / _rms(y))
    assert 9.0 < gain_db < 11.0, f"Gain-Begrenzung verletzt: {gain_db:.1f} dB"


def test_level_match_noop_within_tolerance() -> None:
    x = _music_mock(SR)
    y = (x * 10 ** (0.05 / 20.0)).astype(np.float32)  # +0,05 dB
    y2 = _level_match(x, y)
    assert np.array_equal(np.asarray(y2), np.asarray(y)), "No-Op-Fenster (0,1 dB) verletzt"


def test_level_match_respects_headroom() -> None:
    x = _music_mock(SR)
    y = (x * 1e-4).astype(np.float32)  # extrem leise → Gain begrenzt + Headroom
    y2 = _level_match(x, y)
    assert float(np.max(np.abs(y2))) <= 0.996, "Headroom-Grenze (0,995) verletzt"


@pytest.mark.parametrize("case", ["miss", "hit", "tail", "rate", "chain"])
def test_phase0_observes_retained_stages_or_explicit_cache_aggregate(tmp_path, monkeypatch, case):
    from types import SimpleNamespace

    from plugins.apollo_phase0_integration import ApolloResult, ChainedPhase0Preprocessor

    class Stage:
        def __init__(self, factor):
            self.factor = factor

        def process(self, audio, sr):
            audio *= self.factor
            return audio, True

        def unload(self):
            pass

    processor = ChainedPhase0Preprocessor.__new__(ChainedPhase0Preprocessor)
    processor._ear_vae = Stage(0.9)
    processor._deepfilter = Stage(0.8)
    processor._apollo = SimpleNamespace(
        process=lambda audio, sr, material: ApolloResult(audio=audio, applied=False, material="mp3_low"),
        unload=lambda: None,
    )
    processor._ear_vae_failed = False
    processor._apollo_failed_materials = set()
    processor._dfn_failed_materials = set()
    processor._cache_dir = str(tmp_path)
    monkeypatch.setattr(
        "backend.core.plugin_lifecycle_manager.get_plugin_lifecycle_manager",
        lambda: SimpleNamespace(set_active=lambda *a: None, touch=lambda *a: None),
    )
    original = _music_mock(SR * 3)
    observations = []

    def observe(stage, before, after, sr):
        observations.append((stage, before.copy(), after.copy(), sr))

    if case != "miss":
        processor.process(original.copy(), SR, "mp3_low")
    if case == "tail":
        original[-SR:] *= 0.5
    sample_rate = 44100 if case == "rate" else SR
    chain = ["vinyl", "mp3_low"] if case == "chain" else None
    result = processor.process(
        original.copy(),
        sample_rate,
        "mp3_low",
        transfer_chain=chain,
        stage_observer=observe,
    )
    np.testing.assert_array_equal(result.audio, (original * np.float32(0.9)) * np.float32(0.8))
    assert all(entry[3] == sample_rate for entry in observations)
    if case == "hit":
        assert [entry[0] for entry in observations] == ["phase0/cache_output"]
        assert result.metadata["hearing_scope"] == "cached_output_only"
        assert result.metadata["model_render_binding"] == "unverified_cache"
        np.testing.assert_array_equal(observations[0][1], original)
        np.testing.assert_array_equal(observations[0][2], result.audio)
    else:
        assert [entry[0] for entry in observations] == ["phase0/ear_vae", "phase0/apollo", "phase0/deepfilternet"]
        np.testing.assert_array_equal(observations[0][1], original)
        np.testing.assert_array_equal(observations[0][2], original * np.float32(0.9))
        np.testing.assert_array_equal(observations[1][1], observations[1][2])
        np.testing.assert_array_equal(observations[2][1], observations[1][2])
        np.testing.assert_array_equal(observations[2][2], result.audio)
