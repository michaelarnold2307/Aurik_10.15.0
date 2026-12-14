"""§v10.720 (2026-09-08, Lücke-4 Stufe 1): Ganzsong-Modus — Unit-Gate-Tests.

Verifiziert die reine Chunk-vs-Ganzsong-Entscheidung
(`_should_use_chunked_path`) und die Verdrahtung des Feature-Flags
(`whole_song=True` / `AURIK_WHOLE_SONG=1`) im restore()-Gate.
Der Chunked-Pfad (RAM O(1)) bleibt Default und Fallback.
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from backend.core.unified_restorer_v3 import (
    RestorationConfig,
    RestorationResult,
    UnifiedRestorerV3,
    _should_use_chunked_path,
)

_SR = 48000


def test_short_audio_never_chunked() -> None:
    """≤120 s läuft immer direkt durch (auch ohne Ganzsong-Flag)."""
    assert not _should_use_chunked_path(60 * _SR, _SR, in_chunked=False, whole_song=False)


def test_long_audio_chunked_by_default() -> None:
    """>120 s ohne Flag → Chunked-Pfad (RAM O(1) bleibt Default)."""
    assert _should_use_chunked_path(121 * _SR, _SR, in_chunked=False, whole_song=False)


def test_whole_song_disables_chunking_for_long_audio() -> None:
    """>120 s mit Ganzsong-Flag → EIN Pass auf dem ganzen Song."""
    assert not _should_use_chunked_path(121 * _SR, _SR, in_chunked=False, whole_song=True)


def test_in_chunked_guard_blocks_recursion() -> None:
    """Im Chunk-Kontext wird nie erneut gechunked (Rekursions-Guard §v10.452)."""
    assert not _should_use_chunked_path(121 * _SR, _SR, in_chunked=True, whole_song=False)


def test_restore_gate_wires_env_flag_and_helper() -> None:
    """restore() nutzt den Helper UND den Env-Flag AURIK_WHOLE_SONG (Quellen-Vertrag)."""
    _src = (Path(__file__).resolve().parents[2] / "backend" / "core" / "unified_restorer_v3.py").read_text(
        encoding="utf-8"
    )
    assert 'os.environ.get("AURIK_WHOLE_SONG", "") == "1"' in _src
    assert "_should_use_chunked_path(" in _src
    assert 'kwargs.pop("whole_song", False)' in _src


@pytest.fixture
def restorer(monkeypatch: pytest.MonkeyPatch) -> UnifiedRestorerV3:
    monkeypatch.delenv("AURIK_WHOLE_SONG", raising=False)
    instance = UnifiedRestorerV3.__new__(UnifiedRestorerV3)
    instance.config = RestorationConfig()
    instance._graceful_stop_event = threading.Event()
    instance._restoration_context = {}
    instance._active_defekt_hint = None
    return instance


class _StopBeforeAnalysis(BaseException):
    """Stoppt am Callback auch durch nichtblockierende Exception-Handler."""


def test_next_song_does_not_report_previous_repairs(restorer: UnifiedRestorerV3) -> None:
    observed = []

    def capture(pct, message, elapsed, payload):
        observed.append(payload)
        raise _StopBeforeAnalysis

    for previous_defect in ("hiss", "vinyl_crackle", "hiss"):
        restorer._resolved_defects_accumulator = {previous_defect: 0.01}
        restorer._resolved_defect_counts_acc = {previous_defect: 12}
        restorer._phase_deltas = {"Initialisierung…": {"hpi_live": 0.93}}
        restorer._panns_singing = 0.81
        restorer._phase_hearing_events = [{"phase_id": "previous_song"}]
        with pytest.raises(_StopBeforeAnalysis):
            restorer.restore(np.zeros(100, dtype=np.float32), _SR, progress_callback=capture)
        assert restorer._phase_hearing_events == []

    assert len(observed) == 3
    for payload in observed:
        assert payload["resolved"] == []
        assert payload["defect_progress"]["resolved_counts"] == {}
        assert payload["hpi"] == 0.0
        assert payload["vqi"] == 0.0


def test_phase_hearing_checks_actual_retained_audio_without_stale_vqi(restorer, monkeypatch):
    from backend.core.dsp import level_1_invariants_guard as lig

    audio = np.linspace(-0.2, 0.2, 1024, dtype=np.float32)
    result = SimpleNamespace(audio=audio * 0.5, metadata={})
    restorer._restoration_context = {"vqi_result": {"singer_identity_cosine": 0.1}}
    calls = []

    def measure(pre, post, sr, context=None):
        assert context is None
        np.testing.assert_array_equal(pre, audio)
        calls.append(post.copy())
        return lig.Level1Result(
            consonant_clarity=0.5 if len(calls) == 1 else 0.75,
            blend_factor=0.5,
            violated_invariants=["consonant_clarity"],
        )

    monkeypatch.setattr(lig, "check_level_1_invariants", measure)
    restorer._apply_phase_hearing_guard("phase_test", audio, result, _SR)
    assert len(calls) == 2
    np.testing.assert_allclose(calls[1], audio * 0.75, atol=1e-8)
    np.testing.assert_array_equal(result.audio, calls[1])
    report = result.metadata["level_1_evidence"]
    assert report["candidate"]["consonant_clarity"] == 0.5
    assert report["retained"]["consonant_clarity"] == 0.75
    assert report["retained"]["violated_invariants"] == ["consonant_clarity"]
    assert report["retained"]["evidence_complete"] is False
    assert restorer._phase_hearing_events == [report]


def test_phase_hearing_measurement_error_stays_unproven(restorer, monkeypatch, caplog):
    from backend.core.dsp import level_1_invariants_guard as lig

    def fail(*args, **kwargs):
        raise RuntimeError("Testmesskern nicht verfügbar")

    monkeypatch.setattr(lig, "check_level_1_invariants", fail)
    audio = np.linspace(-0.2, 0.2, 1024, dtype=np.float32)
    result = SimpleNamespace(audio=audio.copy(), metadata={})
    restorer._apply_phase_hearing_guard("phase_test", audio, result, _SR)
    np.testing.assert_array_equal(audio, result.audio)
    assert result.metadata["level_1_singer_identity"] is None
    assert not result.metadata["level_1_evidence"]["retained"]["evidence_complete"]
    assert "unbewiesen" in caplog.text


def test_final_phase_observer_cannot_change_audio_after_controller_updates(restorer, monkeypatch):
    from backend.core.dsp import level_1_invariants_guard as lig

    monkeypatch.setattr(
        lig,
        "check_level_1_invariants",
        lambda *a, **kw: lig.Level1Result(
            consonant_clarity=0.4, blend_factor=0.1, violated_invariants=["consonant_clarity"]
        ),
    )
    audio = np.linspace(-0.2, 0.2, 1024, dtype=np.float32)
    out = audio * 0.4
    result = SimpleNamespace(audio=out, metadata={})
    restorer._apply_phase_hearing_guard("phase_test", audio, result, _SR, report_only=True)
    assert result.audio is out
    np.testing.assert_array_equal(result.audio, audio * 0.4)
    report = result.metadata["level_1_evidence"]
    assert report["applied_blend_factor"] == 1.0
    assert report["retained"]["violated_invariants"] == ["consonant_clarity"]
    assert report["stage"] == "phase_output_observation"


def test_phase_hearing_runs_after_other_audio_guards():
    import ast
    import inspect
    import textwrap

    method = ast.parse(textwrap.dedent(inspect.getsource(UnifiedRestorerV3._profiled_phase_call))).body[0]
    call = method.body[-2].value
    assert isinstance(call, ast.Call)
    assert call.func.attr == "_apply_phase_hearing_guard"
    assert any(kw.arg == "report_only" and kw.value.value is True for kw in call.keywords)
    assert isinstance(method.body[-1], ast.Return)


@pytest.mark.parametrize("result_object", [False, True])
def test_registered_phase_observer_preserves_signature_result_and_inplace_input(restorer, monkeypatch, result_object):
    import inspect

    from backend.core.dsp import level_1_invariants_guard as lig

    measured = []

    def measure(pre, post, sr, context=None):
        measured.append((pre.copy(), post.copy(), sr))
        return lig.Level1Result()

    class Phase:
        def process(self, audio, sample_rate=44100, *, strength=0.5):
            audio *= strength
            self.result = SimpleNamespace(audio=audio, metadata={}) if result_object else audio
            return self.result

    restorer._phase_cache = {}
    restorer._phase_cache_lock = threading.Lock()
    restorer.phase_metadata = {"phase_test": {"class": Phase}}
    monkeypatch.setattr(lig, "check_level_1_invariants", measure)
    signature = inspect.signature(Phase().process)
    phase = restorer._get_phase("phase_test")
    assert restorer._get_phase("phase_test") is phase
    assert inspect.signature(phase.process) == signature

    original = np.linspace(-0.2, 0.2, 1024, dtype=np.float32)
    for _ in range(2):
        work = original.copy()
        result = phase.process(work, 44100, strength=0.5)
        assert result is phase.result
        np.testing.assert_array_equal(work, original * 0.5)
    assert len(measured) == 2
    for before, after, sr in measured:
        np.testing.assert_array_equal(before, original)
        np.testing.assert_array_equal(after, original * 0.5)
        assert sr == 44100
    assert len(restorer._phase_hearing_events) == 2
    assert all(report["path"] == "registered_phase_process" for report in restorer._phase_hearing_events)


def test_registered_parallel_observations_have_stable_snapshot(restorer, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    from backend.core.dsp import level_1_invariants_guard as lig

    class Phase:
        def process(self, audio, sr):
            return audio * 0.5

    monkeypatch.setattr(
        lig,
        "check_level_1_invariants",
        lambda pre, post, sr: lig.Level1Result(consonant_clarity=float(np.mean(pre))),
    )
    phase = Phase()
    restorer._attach_phase_hearing_observer(phase, "phase_test")
    snapshots = []
    for levels in ((0.2, 0.3, 0.4), (0.4, 0.2, 0.3)):
        restorer._phase_hearing_events = []
        inputs = [np.full(1024, level, dtype=np.float32) for level in levels]
        with ThreadPoolExecutor(max_workers=3) as executor:
            outputs = list(executor.map(lambda audio: phase.process(audio, _SR), inputs))
        for before, after in zip(inputs, outputs, strict=True):
            np.testing.assert_array_equal(after, before * 0.5)
        assert len(restorer._phase_hearing_events) == 3
        snapshots.append(restorer._phase_hearing_snapshot())
    assert snapshots[0] == snapshots[1]


@pytest.mark.parametrize("continuation", [None, "chunk", "retry"])
def test_song_hints_are_scoped_but_continuations_keep_them(restorer, continuation):
    hint = {"defect_types": ["vinyl_crackle"], "surgical_defect_types": ["vinyl_crackle"]}
    context = {"surgical_defect_types": ["vinyl_crackle"], "phase0_redundant_phases": ["phase_03_denoise"]}
    restorer._active_defekt_hint = hint
    restorer._crackle_severity_denker = 0.61
    restorer._wohlklang_strength_multiplier = 0.5
    restorer._restoration_context = context.copy()
    restorer._in_chunked = continuation == "chunk"
    observed = {}

    def capture(*args):
        observed["hint"] = restorer._active_defekt_hint
        observed["crackle"] = restorer._crackle_severity_denker
        observed["context"] = dict(restorer._restoration_context)
        observed["strength"] = restorer._wohlklang_strength_multiplier
        raise _StopBeforeAnalysis

    with pytest.raises(_StopBeforeAnalysis):
        restorer.restore(
            np.zeros(100, dtype=np.float32),
            _SR,
            progress_callback=capture,
            _song_continuation=continuation == "retry",
        )

    if continuation:
        assert observed == {"hint": hint, "crackle": 0.61, "context": context, "strength": 0.5}
    else:
        assert observed == {"hint": None, "crackle": 0.0, "context": {}, "strength": 1.0}


@pytest.mark.parametrize("channels_first", [False, True])
def test_restore_chunk_dispatch_uses_time_axis_and_preserves_channels(restorer, monkeypatch, channels_first):
    from backend.core.chunked_streaming import ChunkedPipeline
    from backend.core.defect_scanner import MaterialType

    # Niedrige Testrate: realer 121-s-Dispatch ohne großen Puffer oder DSP.
    sr = 100
    frames = 121 * sr
    samples_first = np.column_stack(
        [np.linspace(-0.5, 0.5, frames, dtype=np.float32), np.full(frames, 0.25, dtype=np.float32)]
    )
    audio = samples_first.T if channels_first else samples_first
    observed = {}

    def chunked(chunk_audio, sample_rate, progress_callback=None, **kwargs):
        observed["shape"] = chunk_audio.shape
        observed["chunks"] = ChunkedPipeline(chunk_duration_s=60.0).compute_chunks(chunk_audio, sample_rate)
        return RestorationResult(
            audio=chunk_audio.copy(),
            config=restorer.config,
            material_type=MaterialType.UNKNOWN,
            defect_scores={},
            phases_executed=[],
            phases_skipped=[],
            total_time_seconds=0.0,
            rt_factor=0.0,
            quality_estimate=0.5,
        )

    def stop_if_dispatch_missed(*args):
        raise _StopBeforeAnalysis

    monkeypatch.setattr(restorer, "_restore_chunked", chunked)
    result = restorer.restore(audio, sr, progress_callback=stop_if_dispatch_missed)
    assert observed["shape"] == (frames, 2)
    assert observed["chunks"][0][0] == 0
    assert observed["chunks"][-1][1] == frames
    np.testing.assert_array_equal(result.audio, audio)


@pytest.mark.parametrize("sample_rate,frames", [(48000, 3000), (96000, 6000), (44100, 4409)])
@pytest.mark.parametrize("layout", ["mono", "channels_first", "samples_first"])
def test_short_signal_guard_counts_frames_at_native_rate(restorer, monkeypatch, sample_rate, frames, layout):
    def stop_before_heavy_processing():
        raise _StopBeforeAnalysis

    monkeypatch.delenv("AURIK_SAFE_VALIDATION_PROFILE", raising=False)
    monkeypatch.setitem(
        sys.modules,
        "backend.core.adaptive_resource_manager",
        SimpleNamespace(adaptive_resource_manager=SimpleNamespace(start_monitoring=stop_before_heavy_processing)),
    )
    mono = np.linspace(-0.5, 0.5, frames, dtype=np.float32)
    audio = mono if layout == "mono" else np.stack([mono, -mono])
    if layout == "samples_first":
        audio = audio.T

    result = restorer.restore(audio, sample_rate)
    assert result.metadata["skip_reason"] == "signal_too_short"
    assert result.metadata["audio_samples"] == frames
    assert result.metadata["min_samples"] == round(sample_rate * 0.1)
    np.testing.assert_array_equal(result.audio, audio)


@pytest.mark.parametrize("sample_rate", [44100, 48000, 96000])
def test_signal_at_100ms_is_not_rejected(restorer, monkeypatch, sample_rate):
    def stop_before_heavy_processing():
        raise _StopBeforeAnalysis

    monkeypatch.delenv("AURIK_SAFE_VALIDATION_PROFILE", raising=False)
    monkeypatch.setitem(
        sys.modules,
        "backend.core.adaptive_resource_manager",
        SimpleNamespace(adaptive_resource_manager=SimpleNamespace(start_monitoring=stop_before_heavy_processing)),
    )
    with pytest.raises(_StopBeforeAnalysis):
        restorer.restore(np.zeros(round(sample_rate * 0.1), dtype=np.float32), sample_rate)
