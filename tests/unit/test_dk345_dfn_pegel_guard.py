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


def _fake_phase0_root(tmp_path, monkeypatch):
    import plugins.apollo_phase0_integration as phase0

    root = tmp_path / "root"
    for rel in phase0._PHASE0_MODEL_FILES:
        if rel.endswith(".pt"):
            continue
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(rel.encode())
    (root / "backend").mkdir()
    (root / "backend" / "stage.py").write_text("FAKTOR = 1\n")
    monkeypatch.setattr(phase0, "_PHASE0_ROOT", root)
    return root


def _fake_phase0_processor(cache_dir, monkeypatch):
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

    cache_dir.mkdir(exist_ok=True)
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
    processor._cache_dir = str(cache_dir)
    monkeypatch.setattr(
        "backend.core.plugin_lifecycle_manager.get_plugin_lifecycle_manager",
        lambda: SimpleNamespace(set_active=lambda *a: None, touch=lambda *a: None),
    )
    return processor


@pytest.mark.parametrize("case", ["miss", "hit", "tail", "rate", "chain"])
def test_phase0_observes_retained_stages_or_explicit_cache_aggregate(tmp_path, monkeypatch, case):
    _fake_phase0_root(tmp_path, monkeypatch)
    processor = _fake_phase0_processor(tmp_path / "cache", monkeypatch)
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
        assert result.metadata["model_render_binding"] == "bound_cache"
        np.testing.assert_array_equal(observations[0][1], original)
        np.testing.assert_array_equal(observations[0][2], result.audio)
    else:
        assert [entry[0] for entry in observations] == ["phase0/ear_vae", "phase0/apollo", "phase0/deepfilternet"]
        np.testing.assert_array_equal(observations[0][1], original)
        np.testing.assert_array_equal(observations[0][2], original * np.float32(0.9))
        np.testing.assert_array_equal(observations[1][1], observations[1][2])
        np.testing.assert_array_equal(observations[2][1], observations[1][2])
        np.testing.assert_array_equal(observations[2][2], result.audio)
    assert result.metadata["render_binding"]["schema"] == "aurik.phase0_render_binding/1"


@pytest.mark.parametrize(
    ("change", "hit"),
    [
        ("none", True),
        ("run_env", True),
        ("model", False),
        ("code", False),
        ("flag", False),
        ("device_env", False),
        ("tampered", False),
    ],
)
def test_phase0_cache_hit_requires_identical_render_binding(tmp_path, monkeypatch, change, hit):
    from backend.core import music_model_flags

    root = _fake_phase0_root(tmp_path, monkeypatch)
    cache_dir = tmp_path / "cache"
    processor = _fake_phase0_processor(cache_dir, monkeypatch)
    original = _music_mock(SR)
    first = processor.process(original.copy(), SR, "mp3_low")
    assert first.metadata["cache"] == "bound"

    if change == "run_env":
        monkeypatch.setenv("AURIK_LOG_FILE", str(tmp_path / "lauf.log"))
    elif change == "model":
        (root / "models/apollo/apollo_core.onnx").write_bytes(b"nachtrainierter Apollo-Kern")
    elif change == "code":
        (root / "backend" / "stage.py").write_text("FAKTOR = 22\n")
    elif change == "flag":
        monkeypatch.setattr(music_model_flags, "use_df_musik", not music_model_flags.use_df_musik)
    elif change == "device_env":
        monkeypatch.setenv("HIP_VISIBLE_DEVICES", "phase0-bindungstest")
    elif change == "tampered":
        (cached,) = cache_dir.glob("source-v3_*.npz")
        with np.load(cached) as stored:
            audio, stage_info = stored["audio"], stored["stage_info"]
        np.savez_compressed(cached, audio=audio, stage_info=stage_info, render_binding=np.array(["fremd"]))

    observations = []
    second = processor.process(
        original.copy(), SR, "mp3_low", stage_observer=lambda stage, *_: observations.append(stage)
    )
    np.testing.assert_array_equal(second.audio, first.audio)
    assert (observations == ["phase0/cache_output"]) is hit
    same_digest = second.metadata["render_binding"]["digest"] == first.metadata["render_binding"]["digest"]
    assert same_digest is (change in {"none", "run_env", "tampered"})


def test_phase0_cache_bypassed_without_local_apollo_core(tmp_path, monkeypatch):
    import plugins.apollo_phase0_integration as phase0

    root = _fake_phase0_root(tmp_path, monkeypatch)
    (root / phase0._PHASE0_LOCAL_REQUIRED).unlink()
    cache_dir = tmp_path / "cache"
    processor = _fake_phase0_processor(cache_dir, monkeypatch)
    original = _music_mock(SR)
    processor.process(original.copy(), SR, "mp3_low")
    observations = []
    second = processor.process(
        original.copy(), SR, "mp3_low", stage_observer=lambda stage, *_: observations.append(stage)
    )
    assert observations == ["phase0/ear_vae", "phase0/apollo", "phase0/deepfilternet"]
    assert second.metadata["cache"] == "bypassed_unbound"
    assert second.metadata["render_binding"] is None
    assert not any(cache_dir.iterdir())


def test_phase0_render_binding_follows_onnx_external_data(tmp_path, monkeypatch):
    onnx = pytest.importorskip("onnx")
    from onnx import TensorProto, helper, numpy_helper

    import plugins.apollo_phase0_integration as phase0

    root = _fake_phase0_root(tmp_path, monkeypatch)
    core = root / phase0._PHASE0_LOCAL_REQUIRED
    graph = helper.make_graph(
        [helper.make_node("Identity", ["w"], ["y"])],
        "phase0_kern",
        [],
        [helper.make_tensor_value_info("y", TensorProto.FLOAT, [64])],
        [numpy_helper.from_array(np.ones(64, dtype=np.float32), "w")],
    )
    onnx.save_model(
        helper.make_model(graph), str(core), save_as_external_data=True, location="kern.bin", size_threshold=0
    )
    first = phase0.phase0_render_binding()
    assert set(first["payload"]["models"][phase0._PHASE0_LOCAL_REQUIRED]["external"]) == {"kern.bin"}
    (core.parent / "kern.bin").write_bytes(np.full(65, 2.0, dtype=np.float32).tobytes())
    assert phase0.phase0_render_binding()["digest"] != first["digest"]


def test_phase0_binding_covers_every_stage_model_file():
    import os
    from pathlib import Path

    import plugins.apollo_phase0_integration as phase0
    from backend.core.music_model_flags import MUSIC_MODEL_PATHS
    from plugins import deepfilternet_v3_ii_plugin, ear_vae_plugin
    from plugins.apollo_plugin import ApolloPlugin

    def rel(path):
        return Path(os.path.normpath(os.path.abspath(path))).relative_to(phase0._PHASE0_ROOT).as_posix()

    expected = {
        rel(ear_vae_plugin._ENCODER_ONNX),
        rel(ear_vae_plugin._DECODER_ONNX),
        rel(ApolloPlugin.MODELS_DIR / "apollo_core.onnx"),
        rel(ApolloPlugin.MODELS_DIR / ApolloPlugin._MODEL_FILENAME),
    }
    for directory in (Path(deepfilternet_v3_ii_plugin._DIR), MUSIC_MODEL_PATHS["dfn_enc"].parent):
        expected |= {rel(directory / name) for name in ("enc.onnx", "dec.onnx", "erb_dec.onnx")}
    assert expected <= set(phase0._PHASE0_MODEL_FILES)
