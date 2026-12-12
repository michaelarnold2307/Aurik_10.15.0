"""§W3-Echtzeit (2026-12-12): Live-Snapshot-Pfad — der 30-Hz-Poll darf den
Snapshot-Guard nur EINMAL pro Phase rechnen.

Vorher rechneten _update_waveform_live UND _poll_audio_ring den
Volltrack-Guard (_match_playback_loudness_to_reference + Kurzzeit-Analyse)
auf demselben Phasen-Audio — doppelte Volltrack-Pässe je 30-Hz-Tick auf dem
GUI-Thread. Jetzt reicht der Poll sein normalisiertes Array in
_update_waveform_live hinein und übernimmt den gespeicherten Snapshot per
Objekt-Identität; nur der Stereo-View-Sonderfall (mono Phase bei
Stereo-Quelle) rechnet den Legacy-Guard nach. Bit-Identität: der gespeicherte
Snapshot stammt in jedem Zweig exakt aus der Legacy-Berechnung (§G5 (copilot-instructions.md)). Modell-frei, CPU, deterministisch.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("PyQt5")

from Aurik10.ui import modern_window
from Aurik10.ui.modern_window import ModernMainWindow

SR = 48000


class _FakeRing:
    """Minimaler SharedAudioRing-Ersatz: liefert pro poll() genau einen Frame."""

    def __init__(self, frames: list):
        self._frames = frames

    def poll(self):
        return list(self._frames)


def _frame(audio: np.ndarray, phase_id: str = "phase_01_denoise", sample_rate: int = SR) -> SimpleNamespace:
    return SimpleNamespace(audio=audio, sample_rate=sample_rate, phase_id=phase_id)


class _FakeWindow:
    """Minimaler ModernMainWindow-Ersatz: trägt nur die Attribute und
    Methoden-Bindungen, die _poll_audio_ring/_update_waveform_live im
    Snapshot-Pfad ansprechen (self._update_waveform_live, _preview_ref_gated_rms_db,
    _orig_audio, _rest_audio). Ein bare SimpleNamespace würde den
    Instanz-Attribut-Lookup (self.<Methode>) still scheitern lassen — der
    Guard lief dann nie (Befund der Iteration 2: 0 Aufrufe)."""

    _update_waveform_live = ModernMainWindow._update_waveform_live
    _preview_ref_gated_rms_db = ModernMainWindow._preview_ref_gated_rms_db

    def __init__(self, orig_audio: np.ndarray | None, ring: _FakeRing) -> None:
        self._orig_audio = orig_audio
        self._audio_ring = ring
        self._rest_audio = None
        self._live_preview_audio: np.ndarray | None = None
        self._live_preview_sr: int = SR
        self._live_preview_guard_input: np.ndarray | None = None


def _make_fake_window(orig_audio: np.ndarray | None, ring: _FakeRing) -> _FakeWindow:
    return _FakeWindow(orig_audio, ring)


def _guard_counter(monkeypatch: pytest.MonkeyPatch):
    """Zählt _guard_preview_short_term_loudness-Aufrufe, delegiert an das Original."""
    calls = {"n": 0}
    orig = modern_window._guard_preview_short_term_loudness

    def _counting(*args, **kwargs):
        calls["n"] += 1
        return orig(*args, **kwargs)

    monkeypatch.setattr(modern_window, "_guard_preview_short_term_loudness", _counting)
    return calls, orig


@pytest.mark.unit
def test_poll_snapshot_guard_runs_once_and_is_bit_identical(monkeypatch: pytest.MonkeyPatch) -> None:
    """Mono-Quelle + Mono-Phase: Guard läuft genau 1× je Poll (im
    _update_waveform_live), der gespeicherte Snapshot ist bit-identisch zur
    Legacy-Berechnung."""
    rng = np.random.default_rng(20261212)
    orig_audio = (0.4 * rng.standard_normal(SR)).astype(np.float32)
    phase_audio = (0.5 * rng.standard_normal(SR)).astype(np.float32)
    ring = _FakeRing([_frame(phase_audio)])
    fake = _make_fake_window(orig_audio, ring)
    calls, orig_guard = _guard_counter(monkeypatch)

    ModernMainWindow._poll_audio_ring(fake)

    assert calls["n"] == 1, "Snapshot-Guard wurde mehr als einmal pro Poll gerechnet"
    expected = orig_guard(modern_window._normalize_audio(phase_audio), orig_audio, SR)
    assert isinstance(fake._live_preview_audio, np.ndarray)
    assert np.array_equal(fake._live_preview_audio, expected)
    assert fake._live_preview_sr == SR

    # Zweiter Poll mit identischem Frame: weiterhin genau 1 Guard je Tick.
    ModernMainWindow._poll_audio_ring(fake)
    assert calls["n"] == 2


@pytest.mark.unit
def test_poll_stereo_view_fallback_recomputes_like_legacy(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stereo-Quelle + Mono-Phase (Stereo-View-Zweig): der Poll rechnet den
    Guard nach (2 Aufrufe) und überschreibt den Snapshot exakt wie der
    Legacy-Pfad — keine Verhaltensänderung im Sonderfall."""
    rng = np.random.default_rng(7)
    orig_stereo = (0.4 * rng.standard_normal((SR, 2))).astype(np.float32)
    phase_mono = (0.5 * rng.standard_normal(SR)).astype(np.float32)
    ring = _FakeRing([_frame(phase_mono)])
    fake = _make_fake_window(orig_stereo, ring)
    calls, orig_guard = _guard_counter(monkeypatch)

    ModernMainWindow._poll_audio_ring(fake)

    assert calls["n"] == 2, "Stereo-View-Sonderfall muss den Legacy-Guard nachrechnen"
    expected = orig_guard(modern_window._normalize_audio(phase_mono), orig_stereo, SR)
    assert isinstance(fake._live_preview_audio, np.ndarray)
    assert np.array_equal(fake._live_preview_audio, expected)
    assert fake._live_preview_sr == SR


@pytest.mark.unit
def test_poll_full_stereo_frame_reuses_snapshot(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stereo-Quelle + Stereo-Phase (Voll-Update-Zweig): Snapshot-Wiederverwendung
    greift — 1 Guard je Poll, bit-identisch zur Legacy-Berechnung."""
    rng = np.random.default_rng(11)
    orig_stereo = (0.4 * rng.standard_normal((SR, 2))).astype(np.float32)
    phase_stereo = (0.5 * rng.standard_normal((SR, 2))).astype(np.float32)
    ring = _FakeRing([_frame(phase_stereo)])
    fake = _make_fake_window(orig_stereo, ring)
    calls, orig_guard = _guard_counter(monkeypatch)

    ModernMainWindow._poll_audio_ring(fake)

    assert calls["n"] == 1
    expected = orig_guard(modern_window._normalize_audio(phase_stereo), orig_stereo, SR)
    assert isinstance(fake._live_preview_audio, np.ndarray)
    assert np.array_equal(fake._live_preview_audio, expected)
    assert fake._live_preview_sr == SR


@pytest.mark.unit
def test_preview_ref_gated_rms_db_cache_and_invalidation(monkeypatch: pytest.MonkeyPatch) -> None:
    """Identitäts-Cache: gleiche Referenz ⇒ 1 Berechnung; neue Referenz ⇒
    Neuberechnung; None ⇒ None ohne Berechnung. Kein Stale-Hit nach
    Objekt-Austausch (starke Referenz verhindert id()-Wiederverwendung)."""
    rng = np.random.default_rng(3)
    ref1 = (0.3 * rng.standard_normal(24000)).astype(np.float32)
    ref2 = (0.8 * rng.standard_normal(24000)).astype(np.float32)
    fake = SimpleNamespace(_orig_audio=ref1)

    calls = {"n": 0}
    orig_fn = modern_window._playback_gated_rms_db

    def _counting(audio):
        calls["n"] += 1
        return orig_fn(audio)

    monkeypatch.setattr(modern_window, "_playback_gated_rms_db", _counting)

    v1 = ModernMainWindow._preview_ref_gated_rms_db(fake)
    v2 = ModernMainWindow._preview_ref_gated_rms_db(fake)
    assert calls["n"] == 1, "Identische Referenz muss den Cache treffen"
    assert v1 == v2 == orig_fn(ref1)

    fake._orig_audio = ref2
    v3 = ModernMainWindow._preview_ref_gated_rms_db(fake)
    assert calls["n"] == 2, "Neues Referenz-Objekt muss neu rechnen"
    assert v3 == orig_fn(ref2)

    fake._orig_audio = None
    assert ModernMainWindow._preview_ref_gated_rms_db(fake) is None
    assert calls["n"] == 2, "None-Referenz darf nicht rechnen"


@pytest.mark.unit
def test_match_playback_loudness_cached_ref_gated_db_is_bit_identical() -> None:
    """Vorgerechneter Referenz-Gated-RMS ≡ Neuberechnung — bit-exakt."""
    rng = np.random.default_rng(21)
    ref = (0.4 * rng.standard_normal(SR * 2)).astype(np.float32)
    audio = (0.6 * rng.standard_normal(SR * 2)).astype(np.float32)

    a1, g1 = modern_window._match_playback_loudness_to_reference(audio, ref)
    a2, g2 = modern_window._match_playback_loudness_to_reference(
        audio, ref, ref_gated_db=modern_window._playback_gated_rms_db(ref)
    )
    assert np.array_equal(a1, a2)
    assert g1 == g2

    # reference=None: beide Varianten liefern identisch das normalisierte Audio.
    a3, g3 = modern_window._match_playback_loudness_to_reference(audio, None)
    a4, g4 = modern_window._match_playback_loudness_to_reference(audio, None, ref_gated_db=123.0)
    assert np.array_equal(a3, a4)
    assert g3 == g4 == 0.0

    # Leeres Audio: identischer Early-Return.
    a5, g5 = modern_window._match_playback_loudness_to_reference(np.zeros(0, dtype=np.float32), ref)
    a6, g6 = modern_window._match_playback_loudness_to_reference(
        np.zeros(0, dtype=np.float32), ref, ref_gated_db=modern_window._playback_gated_rms_db(ref)
    )
    assert np.array_equal(a5, a6)
    assert g5 == g6


@pytest.mark.unit
def test_guard_cached_ref_gated_db_is_bit_identical() -> None:
    """Der komplette Kurzzeit-Guard ist bit-identisch, egal ob der
    Referenz-Gated-RMS neu gerechnet oder gecacht übergeben wird."""
    rng = np.random.default_rng(42)
    ref = (0.4 * rng.standard_normal(SR * 3)).astype(np.float32)
    audio = (0.9 * rng.standard_normal(SR * 3)).astype(np.float32)

    g1 = modern_window._guard_preview_short_term_loudness(audio, ref, SR)
    g2 = modern_window._guard_preview_short_term_loudness(
        audio, ref, SR, ref_gated_db=modern_window._playback_gated_rms_db(ref)
    )
    assert np.array_equal(g1, g2)

    # reference=None: identisch in beiden Varianten.
    g3 = modern_window._guard_preview_short_term_loudness(audio, None, SR)
    g4 = modern_window._guard_preview_short_term_loudness(audio, None, SR, ref_gated_db=123.0)
    assert np.array_equal(g3, g4)
