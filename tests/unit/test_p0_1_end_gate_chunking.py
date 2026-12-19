"""§P0-1 Song-Ebene-Analytik — Entscheidungsmatrix der End-Gate-Kaskade
+ Einladungs-Gate-Messung (Block b) + measure_all-Skip (Block a1).

Im Chunked-Pfad läuft die End-Gate-Recovery-Kaskade nur auf dem letzten
Chunk; die Stufe-2-Nachbehandlung (m1b) führt sie einmal auf dem
assemblierten Song aus. Außerhalb des Chunked-Pfads bleibt das Verhalten
bit-identisch zum bisherigen Stand.
"""

from __future__ import annotations

import sys
import types
from unittest.mock import Mock

import numpy as np
import pytest

from backend.core.goosebumps_quality_checker import GoosebumpsResult
from backend.core.unified_restorer_v3 import (
    MaterialType,
    RestorationResult,
    UnifiedRestorerV3,
    _measure_assembled_song_goosebumps,
    _should_run_end_gate_cascade,
)


class _FakeChecker:
    """Minimaler measure_all-Double — kein DSP, nur Zähl-Semantik."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def measure_all(
        self,
        audio,
        sample_rate,
        *,
        reference=None,
        material_type=None,
        panns_singing=0.0,
        pre_pipeline_reference=None,
    ):
        # Fake-Double synchron zur echten Signatur (musical_goals_metrics.py
        # Z. 4730: pre_pipeline_reference ist Produktions-Kwarg, §1.4.6).
        self.calls.append((len(audio), sample_rate, reference, material_type, panns_singing, pre_pipeline_reference))
        return {"brillanz": 0.5}


@pytest.mark.parametrize(
    ("violations", "tail_skip", "chunked_last", "expected"),
    [
        # Außerhalb des Chunked-Pfads: Verhalten unverändert
        ([], False, False, False),
        (["brillanz"], False, False, True),
        (["brillanz"], False, True, True),
        # Chunked-Pfad: Kaskade nur auf dem letzten Chunk
        ([], True, False, False),
        ([], True, True, False),
        (["brillanz"], True, False, False),  # mittlere Chunks: übersprungen
        (["brillanz"], True, True, True),  # letzter Chunk: Safety-Netz
        (["natuerlichkeit", "transient_energie"], True, False, False),
        (["natuerlichkeit", "transient_energie"], True, True, True),
    ],
)
def test_end_gate_cascade_decision_matrix(
    violations: list[str],
    tail_skip: bool,
    chunked_last: bool,
    expected: bool,
) -> None:
    assert _should_run_end_gate_cascade(violations, tail_skip, chunked_last) is expected


def test_measure_goals_for_tail_chunk_skip() -> None:
    """§P0-1 a1: Nicht-letzter Chunk überspringt measure_all; letzter misst."""
    checker = _FakeChecker()
    restorer = UnifiedRestorerV3.__new__(UnifiedRestorerV3)  # ohne schwere Init
    restorer._restoration_context = {}
    audio = [0.0] * 1000

    skipped = restorer._measure_goals_for_tail(
        checker,
        audio,
        48000,
        None,
        "vinyl",
        chunked_tail_skip=True,
        chunked_last=False,
    )
    assert skipped == {}
    assert checker.calls == []

    measured = restorer._measure_goals_for_tail(
        checker,
        audio,
        48000,
        None,
        "vinyl",
        chunked_tail_skip=True,
        chunked_last=True,
    )
    assert measured == {"brillanz": 0.5}
    assert len(checker.calls) == 1
    assert checker.calls[0][1] == 48000 and checker.calls[0][3] == "vinyl"


def test_measure_goals_for_tail_normal_path() -> None:
    """Außerhalb des Chunked-Pfads misst jeder Aufruf (Verhalten unverändert)."""
    checker = _FakeChecker()
    restorer = UnifiedRestorerV3.__new__(UnifiedRestorerV3)
    restorer._restoration_context = {}
    result = restorer._measure_goals_for_tail(checker, [0.0] * 100, 48000, None, "cd_digital")
    assert result == {"brillanz": 0.5}
    assert len(checker.calls) == 1


def test_inviting_gate_skip_returns_none() -> None:
    """§P0-1 (b): skip=True → keine Messung, kein Import-Aufwand."""
    restorer = UnifiedRestorerV3.__new__(UnifiedRestorerV3)
    restorer._restoration_context = {}
    assert restorer._run_inviting_gate_measure(np.zeros(100, dtype=np.float32), 48000, None, skip=True) is None


def test_inviting_gate_measure_stubbed(monkeypatch: pytest.MonkeyPatch) -> None:
    """§P0-1 (b): Messpfad liefert das Context-Dict (Modul-Stub) — und reicht
    die Pre-Referenz durch (Wiring-Guard: ohne dieses Durchreichen wäre das
    delta-basierte Pumpen-Kriterium der Hörordnung §6 eine Phantom-Norm;
    2026-11-08).
    """
    mod = types.ModuleType("backend.core.inviting_sound_gate")

    class _Res:
        passed = True
        max_asper_in_voice = 0.01
        sharpness_jump_max = 0.1
        details = {"sharpness_jump_raw_max": 0.2, "exempted_jumps": 3, "failures": []}
        max_vacil = 0.03
        max_vacil_input = 0.02
        fluctuation_regression = False
        fatigue_abort = False
        n_windows = 4

    _captured: dict = {}

    def _fake_check_inviting(*a: object, **k: object) -> _Res:  # type: ignore[valid-type]
        _captured.update(k)
        return _Res()

    mod.check_inviting_gate = _fake_check_inviting
    monkeypatch.setitem(sys.modules, "backend.core.inviting_sound_gate", mod)
    restorer = UnifiedRestorerV3.__new__(UnifiedRestorerV3)
    restorer._restoration_context = {"singing_mask": None}
    _ref = np.zeros(1000, dtype=np.float32)
    ctx = restorer._run_inviting_gate_measure(np.zeros(1000, dtype=np.float32), 48000, None, reference_audio=_ref)
    assert ctx is not None
    assert ctx["passed"] is True
    assert ctx["n_windows"] == 4
    assert ctx["exempted_jumps"] == 3
    assert ctx["max_vacil"] == 0.03
    assert ctx["fluctuation_regression"] is False
    # Wiring-Guard: die Referenz MUSS als reference_audio beim Gate ankommen.
    assert _captured.get("reference_audio") is _ref

    # Ohne Referenz: None durchreichen (diagnostischer Modus).
    _captured.clear()
    ctx2 = restorer._run_inviting_gate_measure(np.zeros(1000, dtype=np.float32), 48000, None)
    assert ctx2 is not None
    assert _captured.get("reference_audio") is None


# ============================================================
# WIRING-GUARD (2026-10-07) — Mechanik getestet, Verdrahtung nicht
# ============================================================
# Befund: Die Tests oben pruefen die ENTSCHEIDUNG
# (_should_run_end_gate_cascade) und die Mess-Helfer. Die VERDRAHTUNG — also
# dass der Chunked-Pfad die Flags ueberhaupt setzt und der song-globale Tail
# ihn wirklich aufruft — war ungeprueft: faellt
# `_chunk_kwargs["_chunked_tail_skip"]` weg, bleiben ALLE Tests gruen und die
# song-globale Analytik laeuft wieder je Chunk (genau der Zustand, den P0-1
# beheben soll). Diese beiden Tests pinnen die Verdrahtung.


def _uv3_source() -> str:
    from pathlib import Path as _P

    root = _P(__file__).resolve().parents[2]
    return (root / "backend" / "core" / "unified_restorer_v3.py").read_text(encoding="utf-8")


def test_restore_chunked_wires_the_deferral_flags() -> None:
    """Der Chunked-Pfad MUSS beide Deferral-Flags setzen (Konsum- und Setz-Seite)."""
    src = _uv3_source()
    # Konsum-Seite (restore()): beide Flags werden aus kwargs gelesen.
    assert 'kwargs.pop("_chunked_tail_skip", False)' in src
    assert 'kwargs.pop("_chunked_last", False)' in src
    # Setz-Seite (Chunked-Pfad): Skip fuer alle Chunks, „last" pro Chunk.
    assert '_chunk_kwargs["_chunked_tail_skip"] = True' in src
    assert '_chunk_kwargs["_chunked_last"] = False' in src
    assert '_chunk_kwargs["_chunked_last"] = i == len(chunks) - 1' in src
    assert '_chunk_kwargs["_p0_1_goosebumps_mdem_pullup"] = _pullup' in src
    assert '_pullup_requested = kwargs.pop("_p0_1_goosebumps_mdem_pullup", False)' in src
    assert "_defer_emotion = _chunked_tail_skip and _pullup_requested is True" in src
    assert "if not _defer_emotion:\n            try:\n                restored_audio, _goosebumps_result" in src
    assert "if _defer_emotion or (_chunked_tail_skip and not _chunked_last):" in src
    assert (
        "elif _is_bronze_post:" in src[src.index("_mdem_executed = False") : src.index("_mdem_instance = get_mdem()")]
    )


def test_song_level_tail_runs_in_the_chunked_assembly_path() -> None:
    """Der song-globale Tail MUSS im Rumpf von _restore_chunked aufgerufen werden."""
    src = _uv3_source()
    assert "def _restore_chunked" in src
    start = src.index("def _restore_chunked")
    rest = src[start + 1 :]
    end = rest.find("\n    def ")
    body = rest[: end if end > 0 else len(rest)]
    assert len(body) > 1000, "Rumpf nicht gefunden — Anker 'def _restore_chunked' pruefen"
    # Der End-Gate-Tail fuer den assemblierten Song MUSS dort stehen (sonst
    # waere P0-1 wieder inert, ohne dass ein Test fehlschlaegt).
    assert "_run_song_level_end_gate(" in body, (
        "Kein song-globaler End-Gate-Aufruf im Chunked-Pfad — P0-1 waere wieder inert"
    )
    assert "p0_1_song_end_gate_applied" in body
    assert "_measure_assembled_song_goosebumps(" in body
    assert '_meta["goosebumps_song_level"]' in body


def test_assembled_song_goosebumps_is_report_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """The assembly report measures once and does not mutate the restored audio."""
    fake_module = types.ModuleType("backend.core.goosebumps_quality_checker")
    fake_module._MAX_ANALYSIS_S = 60.0
    calls: list[tuple] = []

    def _measure(original, restored, sample_rate, *, musical_goal_scores=None):
        calls.append((original, restored, sample_rate, musical_goal_scores))
        return types.SimpleNamespace(
            goosebumps_score=0.82,
            transient_integrity=0.8,
            micro_dynamics=0.81,
            clarity=0.83,
            authenticity=0.84,
            artifact_penalty=0.01,
            details={},
        )

    fake_module.measure_goosebumps = _measure
    monkeypatch.setitem(sys.modules, "backend.core.goosebumps_quality_checker", fake_module)
    original = np.zeros(61 * 48000, dtype=np.float32)
    restored = np.full(61 * 48000, 0.1, dtype=np.float32)
    restored_before = restored.copy()

    report, score = _measure_assembled_song_goosebumps(original, restored, 48000, {"natuerlichkeit": 0.9})

    assert score == 0.82
    assert report["evidence_state"] == "measured"
    assert report["scope"] == "assembled_audio"
    assert report["analysis_window"] == "center_60s"
    assert report["audio_duration_seconds"] == 61.0
    assert report["analysis_duration_seconds"] == 60.0
    assert report["musical_goals_used"] is True
    assert len(calls) == 1
    np.testing.assert_array_equal(restored, restored_before)


def test_assembled_song_goosebumps_does_not_promote_skipped_measurement(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_module = types.ModuleType("backend.core.goosebumps_quality_checker")
    fake_module._MAX_ANALYSIS_S = 60.0
    fake_module.measure_goosebumps = lambda *args, **kwargs: types.SimpleNamespace(
        goosebumps_score=0.5,
        details={"skipped": True, "reason": "audio_too_short"},
    )
    monkeypatch.setitem(sys.modules, "backend.core.goosebumps_quality_checker", fake_module)

    report, score = _measure_assembled_song_goosebumps(
        np.zeros(100, dtype=np.float32),
        np.zeros(100, dtype=np.float32),
        48000,
        None,
    )

    assert score is None
    assert report["evidence_state"] == "unproven"
    assert report["reason"] == "audio_too_short"


@pytest.fixture
def chunk_tail(monkeypatch: pytest.MonkeyPatch):
    """Echte Overlap-Assembly und Song-Tail; keine Modell-/Phasenläufe."""
    from backend.core import chunked_streaming, unified_restorer_v3

    monkeypatch.delenv("AURIK_BRONZE_RESTORATION_PROFILE", raising=False)
    sr = 48000
    wave = np.sin(np.arange(4 * sr) * (2 * np.pi * 440 / sr)).astype(np.float32)
    audio = np.column_stack((0.20 * wave, 0.10 * wave))
    restorer = UnifiedRestorerV3.__new__(UnifiedRestorerV3)
    restorer.config = types.SimpleNamespace(mode=types.SimpleNamespace(value="restoration"))
    restorer._restoration_context = {}
    restorer._phase_metadata_accumulator = {}
    restorer.defect_scanner = Mock(scan=Mock(return_value=types.SimpleNamespace(scores={})))
    restorer.is_studio_mode = Mock(return_value=False)
    restorer._run_end_of_song_cleanup = Mock(return_value={})
    restorer._phase_hearing_snapshot = Mock(return_value={})
    restorer._run_inviting_gate_measure = Mock(return_value=None)
    restorer._wohlklang_zeuge_meta = Mock(return_value={})
    restorer._sii_zeuge_meta = Mock(return_value={})
    restorer._measure_goals_for_tail = Mock(return_value={"natuerlichkeit": 0.92})
    monkeypatch.setattr(unified_restorer_v3, "_build_vocal_scorer_if_gpu", lambda: None)
    monkeypatch.setattr(
        chunked_streaming.ChunkedPipeline,
        "compute_chunks",
        lambda self, audio, sr: [(0, 3 * sr), (sr, 4 * sr)],
    )
    for module in (
        "plugins.banquet_vinyl_plugin",
        "backend.core.plugin_lifecycle_manager",
        "backend.core.lyrics_guided_enhancement",
        "backend.core.song_structure_analyzer",
        "backend.core.vocal_ai_enhancement",
        "backend.core.musical_goals.musical_goals_metrics",
        "backend.core.musical_goals.adaptive_goals_system",
        "backend.core.musical_goals.vocal_quality_index",
        "backend.core.holistic_perceptual_gate",
        "backend.core.one_take_export",
        "backend.core.dsp.final_polish",
        "backend.api.bridge",
    ):
        monkeypatch.setitem(sys.modules, module, Mock())
    sys.modules[
        "backend.core.song_structure_analyzer"
    ].get_song_structure_analyzer().analyze_structure.return_value = []
    sys.modules["backend.core.lyrics_guided_enhancement"].get_lyrics_guided_enhancement().enhance.return_value = (
        audio,
        None,
    )
    sys.modules["backend.core.vocal_ai_enhancement"].GenderDetector().detect.return_value.gender.value = "unknown"
    checker = sys.modules["backend.core.musical_goals.musical_goals_metrics"].MusicalGoalsChecker()
    checker.thresholds = {}
    checker.measure_all.return_value = {"natuerlichkeit": 0.92}
    sys.modules["backend.core.musical_goals.vocal_quality_index"].compute_vqi.return_value = {"vqi": 1.0}
    sys.modules["backend.core.musical_goals.vocal_quality_index"].get_vqi_material_floor.return_value = 0.8
    sys.modules[
        "backend.core.holistic_perceptual_gate"
    ].get_holistic_gate().evaluate_restoration.return_value = types.SimpleNamespace(hpi=0.9, passed=True)
    sys.modules["backend.core.dsp.final_polish"].apply_final_polish.side_effect = lambda x, *a, **k: x
    sys.modules["backend.core.one_take_export"].OneTakeExport.prepare.side_effect = lambda x, *a, **k: (
        types.SimpleNamespace(audio=x, passed=True, retries=0, corrections=[])
    )
    events = []

    def chunk(x, rate, **kwargs):
        deferred = kwargs["_p0_1_goosebumps_mdem_pullup"]
        events.append(("chunk", kwargs["_chunked_last"], deferred))
        return RestorationResult(
            audio=x.T.copy(),
            config=restorer.config,
            material_type=MaterialType.UNKNOWN,
            defect_scores={},
            musical_goals={"natuerlichkeit": 0.11},
            goosebumps_score=None if deferred else 0.11,
            goosebumps_result=None if deferred else GoosebumpsResult(0.11, 0.8, 0.8, 0.9, 0.9, 0.0),
            metadata={
                "fail_reasons": [{"error_code": "PRIOR", "severity": "warning"}],
                "emotion_deferred": deferred,
                "mdem_executed": not deferred,
            },
        )

    restorer.restore = chunk
    restorer._detect_frisson_zones = Mock(return_value=[])

    def measure(original, restored, sr, *, musical_goal_scores):
        events.append(("goosebumps", restored.shape, musical_goal_scores))
        return GoosebumpsResult(0.86, 0.8, 0.8, 0.9, 0.9, 0.0)

    def morph(restored, original, sr, **kwargs):
        events.append(("mdem", restored.shape, kwargs["mode"]))
        return restored * 0.95

    def arc(original, restored, sr, **kwargs):
        events.append(("arc", restored.shape))
        return types.SimpleNamespace(skipped=True)

    monkeypatch.setattr("backend.core.goosebumps_quality_checker.measure_goosebumps", measure)
    monkeypatch.setattr(
        "backend.core.micro_dynamics_envelope_morphing.get_mdem", lambda: types.SimpleNamespace(morph=morph)
    )
    monkeypatch.setattr("backend.core.emotional_arc_preservation.measure_emotional_arc", arc)
    monkeypatch.setattr("backend.core.dsp.silence_mask.compute_silence_mask", lambda x, *a, **k: np.ones(x.shape[-1]))
    return restorer, audio, sr, events


def test_pullup_runs_once_after_assembly_and_default_stays_report_only(chunk_tail) -> None:
    restorer, audio, sr, events = chunk_tail
    baseline = restorer._restore_chunked(audio, sr)
    assert events[:2] == [("chunk", False, False), ("chunk", True, False)]
    assert [e[0] for e in events[2:]] == ["arc", "goosebumps"]
    assert baseline.goosebumps_score == 0.11
    assert baseline.metadata["chunk_emotion_runs"] == 2
    assert baseline.metadata["chunk_emotion_deferred"] == 0
    events.clear()
    result = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=True)
    assert events == [
        ("chunk", False, True),
        ("chunk", True, True),
        ("goosebumps", audio.T.shape, {"natuerlichkeit": 0.92}),
        ("mdem", audio.T.shape, "restoration"),
        ("arc", audio.T.shape),
    ]
    assert restorer._measure_goals_for_tail.call_count == 2
    assert result.goosebumps_score == result.goosebumps_result.goosebumps_score == 0.86
    assert result.metadata["goosebumps_song_level"]["score"] == result.metadata["goosebumps"]["score"] == 0.86
    assert result.metadata["mdem_executed"]
    assert result.metadata["chunk_emotion_deferred"] == 2
    assert result.metadata["chunk_emotion_runs"] == 0
    np.testing.assert_allclose(result.audio, baseline.audio * 0.95, atol=1e-7)
    events.clear()
    control = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=False)
    np.testing.assert_array_equal(control.audio, baseline.audio)
    assert [e[0] for e in events] == ["chunk", "chunk", "arc", "goosebumps"]


def test_pullup_missing_song_goals_never_uses_first_chunk(chunk_tail) -> None:
    restorer, audio, sr, events = chunk_tail
    restorer._measure_goals_for_tail.return_value = {}
    result = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=True)
    assert [e[0] for e in events] == ["chunk", "chunk", "arc"]
    assert result.goosebumps_score is result.goosebumps_result is None
    assert not result.musical_goals
    assert result.metadata["goosebumps_song_level"]["reason"] == "missing_song_goals"
    assert result.metadata["goosebumps_song_level"]["evidence_state"] == "unproven"
    assert not result.metadata["mdem_executed"]


@pytest.mark.parametrize("winner", [False, True])
def test_pullup_recovery_and_low_score_reach_export(chunk_tail, monkeypatch: pytest.MonkeyPatch, winner: bool) -> None:
    restorer, audio, sr, events = chunk_tail
    restorer._hpi_best_rollback_audio = np.zeros_like(audio.T)
    measurements = Mock(
        side_effect=[GoosebumpsResult(s, 0.8, 0.8, 0.9, 0.9, 0.0) for s in (0.4, 0.9 if winner else 0.4, 0.4, 0.4, 0.4)]
    )
    monkeypatch.setattr("backend.core.goosebumps_quality_checker.measure_goosebumps", measurements)
    result = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=True)
    assert measurements.call_count == 5  # Ausgang, Original, drei Blends; keine erneute Berichtsmessung
    assert [e[0] for e in events].count("mdem") == 1
    recovery = result.metadata["frisson_goosebumps_recovery"]
    assert recovery["best_candidate"] == ("original_audio" if winner else "current")
    assert result.goosebumps_score == recovery["final_score"] == (0.9 if winner else 0.4)
    codes = [reason["error_code"] for reason in result.metadata["fail_reasons"]]
    assert "PRIOR" in codes
    assert codes.count("GOOSEBUMPS_LOW") == (0 if winner else 1)


@pytest.mark.parametrize("failure", ["bronze", "skipped", "error", "mdem", "deferral"])
def test_failed_or_skipped_song_round_is_not_evidence(chunk_tail, monkeypatch, failure) -> None:
    restorer, audio, sr, events = chunk_tail
    if failure == "bronze":
        monkeypatch.setenv("AURIK_BRONZE_RESTORATION_PROFILE", "1")
    elif failure == "mdem":
        restorer._morph_assembled_song = Mock(side_effect=RuntimeError("MDEM failed"))
    elif failure == "deferral":
        restorer._chunk_emotion_state = Mock(side_effect=["deferred", "unproven"])
    else:
        invalid = GoosebumpsResult(0.5, 0.5, 0.5, 0.5, 0.5, 0.0, details={failure: True})
        monkeypatch.setattr("backend.core.goosebumps_quality_checker.measure_goosebumps", Mock(return_value=invalid))
    result = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=True)
    assert result.metadata["goosebumps_song_level"]["evidence_state"] == "unproven"
    assert not result.metadata["mdem_executed"]
    assert not any(e[0] == "mdem" for e in events)
    assert "frisson_goosebumps_recovery" not in result.metadata


@pytest.mark.parametrize("rollback", ["vqi", "post_mdem_guard", "drt10"])
def test_pullup_rollback_invalidates_song_selection(chunk_tail, rollback, monkeypatch) -> None:
    restorer, audio, sr, _ = chunk_tail
    baseline = restorer._restore_chunked(audio, sr)
    monkeypatch.setattr(
        "backend.core.goosebumps_quality_checker.measure_goosebumps",
        Mock(return_value=GoosebumpsResult(0.4, 0.8, 0.8, 0.9, 0.9, 0.0)),
    )
    vqi = sys.modules["backend.core.musical_goals.vocal_quality_index"].compute_vqi
    vqi.reset_mock()
    if rollback == "vqi":
        vqi.side_effect = [{"vqi": 0.3}, {"vqi": 0.95}]
    elif rollback == "post_mdem_guard":
        restorer._guard_post_mdem_warmth = Mock(side_effect=RuntimeError("guard failed"))
    else:
        restorer._drt10_verdict_in_metadata = Mock(return_value=True)
        restorer._drt10_rollback_zulaessig = Mock(return_value=True)
    result = restorer._restore_chunked(audio, sr, _p0_1_goosebumps_mdem_pullup=True)
    assert vqi.called
    np.testing.assert_array_equal(result.audio, audio if rollback == "drt10" else baseline.audio)
    assert result.goosebumps_score is result.goosebumps_result is None
    assert result.metadata["goosebumps_song_level"]["rollback"] == rollback
    assert result.metadata["goosebumps_song_level"]["evidence_state"] == "unproven"
    codes = [r["error_code"] for r in result.metadata["fail_reasons"]]
    assert "PRIOR" in codes and "GOOSEBUMPS_LOW" not in codes
    assert "frisson_goosebumps_recovery" not in result.metadata


def test_mdem_resamples_only_the_delta_for_stereo(chunk_tail, monkeypatch) -> None:
    restorer, audio, _, _ = chunk_tail
    stereo = audio.T[:, :44101].copy()
    morph = Mock(side_effect=lambda candidate, *args, **kwargs: candidate.copy())
    monkeypatch.setattr(
        "backend.core.micro_dynamics_envelope_morphing.get_mdem", lambda: types.SimpleNamespace(morph=morph)
    )
    result = restorer._morph_assembled_song(stereo, stereo, 44100, None, [])
    assert morph.call_args.args[2] == 48000
    assert morph.call_args.args[0].shape == morph.call_args.args[1].shape == (2, 48002)
    np.testing.assert_array_equal(result, stereo)
