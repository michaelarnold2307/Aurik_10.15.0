from __future__ import annotations

import sys
import types

import numpy as np
import pytest


def test_crepe_uses_guarded_session_factory(monkeypatch, tmp_path):
    import onnxruntime as ort

    from backend.core import gpu_model_registry, ml_memory_budget, plugin_lifecycle_manager
    from plugins import crepe_plugin as cp

    batches = []

    class Session:
        def run(self, outputs, feeds):
            frames = feeds["input"]
            batches.append(frames.copy())
            salience = np.zeros((len(frames), 360), dtype=np.float32)
            salience[:, 150] = 0.9
            salience[:, 300] = 0.08
            return [salience]

    path = tmp_path / "crepe.onnx"
    path.touch()
    monkeypatch.setattr(cp, "_CREPE_ONNX_PATH", path)
    monkeypatch.setattr(cp, "_PITCH_GPU_ENABLED", False)
    monkeypatch.setattr(ort, "InferenceSession", lambda *args, **kwargs: Session())
    monkeypatch.setattr(ml_memory_budget, "try_allocate", lambda *args, **kwargs: True)
    monkeypatch.setattr(gpu_model_registry, "get_onnx_providers", lambda path: ["CPUExecutionProvider"])
    monkeypatch.setattr(plugin_lifecycle_manager, "register_plugin", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        plugin_lifecycle_manager,
        "get_plugin_lifecycle_manager",
        lambda: types.SimpleNamespace(set_active=lambda *args: None),
    )
    plugin = cp.CrepePlugin()
    result = plugin.analyze(np.sin(np.arange(1600) * 0.1).astype(np.float32), 16000)
    assert result.model_used == "crepe_onnx"
    assert [b.shape for b in batches] == [(1, 1024), (10, 1024)]
    np.testing.assert_allclose(batches[-1].std(axis=1), 1.0, atol=1e-6)
    np.testing.assert_allclose(result.f0_hz, 10.0 * 2 ** (cp._CENTS_MAPPING[150] / 1200), rtol=1e-6)
    assert result.f0_hz.shape == (10,)
    assert np.all(np.isfinite(result.f0_hz))


@pytest.mark.parametrize("channels_first", [True, False])
def test_crepe_preserves_sample_axis_for_stereo(monkeypatch, tmp_path, channels_first):
    from plugins import crepe_plugin as cp

    monkeypatch.setattr(cp, "_CREPE_ONNX_PATH", tmp_path / "missing.onnx")
    monkeypatch.setattr(cp.CrepePlugin, "_load_model", lambda self: None)
    plugin = cp.CrepePlugin()
    seen = []

    def capture(audio, sr):
        seen.append(audio.copy())
        return types.SimpleNamespace(model_used="test")

    monkeypatch.setattr(plugin, "_analyze_pyin", capture)
    stereo = np.stack((np.linspace(-0.5, 0.5, 1600), np.linspace(0.2, 0.8, 1600))).astype(np.float32)
    plugin.analyze(stereo if channels_first else stereo.T, 16000)
    np.testing.assert_array_equal(seen[0], stereo.mean(axis=0))


@pytest.mark.unit
def test_crepe_falls_back_to_yin_when_pyin_fails(monkeypatch):
    from plugins.crepe_plugin import CrepePlugin

    def _pyin_fail(*_args, **_kwargs):
        raise RuntimeError("pyin failed")

    fake_librosa = types.SimpleNamespace(
        note_to_hz=lambda _note: 32.703195,
        pyin=_pyin_fail,
        yin=lambda audio, **_kwargs: np.full(max(1, len(audio) // 512), 220.0, dtype=np.float32),
    )
    monkeypatch.setitem(sys.modules, "librosa", fake_librosa)
    # §PERF-R14: pyin_compat scheitern lassen → Plugin fällt auf librosa.yin zurück.
    monkeypatch.setattr("backend.core.dsp.pyin_viterbi_fast.pyin_compat", _pyin_fail)

    plugin = CrepePlugin()
    plugin._session = None
    # §PERF-R14: Reload-Versuch im Fail-closed-Szenario unterbinden —
    # der Test simuliert den Zustand „Session-Fehler + Fallback-Kette".
    monkeypatch.setattr(CrepePlugin, "_load_model", lambda self: None)

    audio = np.random.randn(48_000).astype(np.float32) * 0.01
    result = plugin.analyze(audio, 48_000)

    assert result.model_used == "dsp_yin"
    assert result.f0_hz.size > 0
    assert np.all(result.f0_hz >= 0.0)
    assert np.all(np.isfinite(result.voiced_prob))


def test_crepe_returns_empty_result_when_yin_also_fails(monkeypatch):
    from plugins.crepe_plugin import CrepePlugin

    def _fail(*_args, **_kwargs):
        raise RuntimeError("fallback failed")

    fake_librosa = types.SimpleNamespace(
        note_to_hz=lambda _note: 32.703195,
        pyin=_fail,
        yin=_fail,
    )
    monkeypatch.setitem(sys.modules, "librosa", fake_librosa)
    # §PERF-R14: pyin_compat scheitern lassen → Gesamt-Fallback (leeres Ergebnis).
    monkeypatch.setattr("backend.core.dsp.pyin_viterbi_fast.pyin_compat", _fail)

    plugin = CrepePlugin()
    plugin._session = None
    # §PERF-R14: Reload-Versuch im Fail-closed-Szenario unterbinden.
    monkeypatch.setattr(CrepePlugin, "_load_model", lambda self: None)

    audio = np.random.randn(24_000).astype(np.float32) * 0.01
    result = plugin.analyze(audio, 48_000)

    assert result.model_used == "dsp_yin_failed"
    assert result.f0_hz.shape == (1,)
    assert np.all(result.f0_hz == 0.0)


def test_crepe_self_heals_after_plm_eviction(monkeypatch, tmp_path):
    """§PERF-R14: Nach PLM-Eviction (Session=None) lädt analyze() das Modell
    selbst wieder — statt dauerhaft auf dem langsamen pYIN-Pfad zu bleiben.
    """
    import plugins.crepe_plugin as crepe_mod
    from plugins.crepe_plugin import CrepePlugin

    _dummy_onnx = tmp_path / "crepe.onnx"
    _dummy_onnx.write_bytes(b"dummy")
    monkeypatch.setattr(crepe_mod, "_CREPE_ONNX_PATH", _dummy_onnx)

    _loads = {"n": 0}

    def _fake_load(self) -> None:
        _loads["n"] += 1
        self._session = types.SimpleNamespace(run=lambda *a, **k: [np.zeros((1, 8, 360), dtype=np.float32)])

    plugin = CrepePlugin()
    plugin._session = None
    monkeypatch.setattr(CrepePlugin, "_load_model", _fake_load)
    monkeypatch.setattr(plugin, "_analyze_onnx", lambda audio, sr: types.SimpleNamespace(model_used="crepe_onnx"))

    result = plugin.analyze(np.random.randn(48_000).astype(np.float32) * 0.01, 48_000)
    assert _loads["n"] == 1
    assert result.model_used == "crepe_onnx"


def test_crepe_flag_invertiert_nicht_mehr() -> None:
    """D-K4-22/L1: AURIK_PITCH_GPU durfte früher den Zweig invertieren
    (Flag ⇒ get_ort_providers ⇒ CPU, ohne Flag ⇒ Registry ⇒ GPU). Seit dem Fix
    entscheidet in beiden Zweigen die Registry — Quelltext-Pin gegen Rückfall."""
    from pathlib import Path

    text = Path("plugins/crepe_plugin.py").read_text(encoding="utf-8")
    assert 'get_ort_providers("CREPE")' not in text
    assert "get_onnx_providers(_CREPE_ONNX_PATH)" in text
    assert "Registry entscheidet unverändert" in text
