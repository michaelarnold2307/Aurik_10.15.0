"""Pins §P0-3-Fix (2026-12-25): request_cancel darf den Worker nicht töten.

Befund (Tiefenanalyse State-Threading B3): ``{"_command": "cancel"}`` fiel
durch den Kommando-Filter zum ``PipelineJob``-Parse — leeres Dict →
``TypeError`` → äußerer ``except`` → „Worker-Absturz“ → komplette Prozess-
Beendigung statt Abbruch nur des laufenden Auftrags.

Vertrag (Spec 08 / GUI-Worker-Protokoll §v10.14):
- ``cancel`` setzt nur den Abbruch-Schalter; der Worker bleibt am Leben.
- Unbekannte ``_command``-Dicts werden verworfen, nie als Auftrag geparst.
- Ein laufender Auftrag meldet danach „cancelled“, ein nächster Auftrag
  startet mit geleertem Schalter normal.
"""

from __future__ import annotations

import json
import multiprocessing as mp
import threading
from types import SimpleNamespace

import pytest

from Aurik10.ipc import pipeline_process as pp


class _FakeRing:
    """SharedAudioRing-Stub: nimmt Audio-Frames entgegen, tut nichts."""

    def write(self, audio, sr, phase_id) -> None:
        return None


class _FakeDenker:
    """AurikDenker-Stub: ruft optional den Progress-Callback auf."""

    def __init__(self, *, set_cancel_event: threading.Event | None = None) -> None:
        self.calls: list[dict] = []
        self._set_cancel_event = set_cancel_event

    def denke(self, **kwargs) -> SimpleNamespace:
        self.calls.append(kwargs)
        if self._set_cancel_event is not None:
            self._set_cancel_event.set()
        result = SimpleNamespace(
            audio=None,
            sr=48000,
            quality_estimate=0.9,
            metadata={"do_no_harm": {"reverted": False}, "mushra": {"mushra_score": 3.5}},
            warnings=[],
        )
        return result


def _recv_until_terminal(pipe) -> dict:
    """Liest Statusmeldungen bis zum Endzustand (completed/cancelled/failed)."""
    for _ in range(200):
        raw = pipe.recv()
        status = json.loads(raw)
        if status.get("state") in ("completed", "cancelled", "failed", "warning"):
            return status
    raise AssertionError("Kein Endzustand in der Output-Pipe")


def _make_job() -> pp.PipelineJob:
    return pp.PipelineJob(input_file="dummy.wav", output_file="out.wav")


# ── _classify_job_dict ────────────────────────────────────────────────


def test_classify_shutdown_ping_cancel_unknown_job() -> None:
    assert pp._classify_job_dict(None) == "shutdown"
    assert pp._classify_job_dict({"_command": "shutdown"}) == "shutdown"
    assert pp._classify_job_dict({"_command": "ping"}) == "ping"
    assert pp._classify_job_dict({"_command": "cancel"}) == "cancel"
    assert pp._classify_job_dict({"_command": "frobnicate"}) == "unknown"
    assert pp._classify_job_dict({"input_file": "x.wav"}) == "job"


# ── _run_restoration_job mit Abbruch-Schalter ──────────────────────────


def test_cancel_before_start_skips_denker(monkeypatch) -> None:
    monkeypatch.setattr(pp, "_load_audio_file", lambda path: (pp.np.ones(4800, dtype=pp.np.float32), 48000))
    denker = _FakeDenker()
    event = threading.Event()
    event.set()  # Abbruch bereits vor dem Start angefordert

    parent_pipe, child_pipe = mp.Pipe(duplex=False)
    pp._run_restoration_job(denker, _FakeRing(), _make_job(), child_pipe, cancel_event=event)

    status = _recv_until_terminal(parent_pipe)
    assert status["state"] == "cancelled"
    assert denker.calls == []


def test_cancel_during_run_reports_cancelled(monkeypatch) -> None:
    monkeypatch.setattr(pp, "_load_audio_file", lambda path: (pp.np.ones(4800, dtype=pp.np.float32), 48000))
    event = threading.Event()
    denker = _FakeDenker(set_cancel_event=event)  # Abbruch mitten im Lauf

    parent_pipe, child_pipe = mp.Pipe(duplex=False)
    pp._run_restoration_job(denker, _FakeRing(), _make_job(), child_pipe, cancel_event=event)

    status = _recv_until_terminal(parent_pipe)
    assert status["state"] == "cancelled"
    assert len(denker.calls) == 1


def test_no_cancel_reports_completed(monkeypatch) -> None:
    monkeypatch.setattr(pp, "_load_audio_file", lambda path: (pp.np.ones(4800, dtype=pp.np.float32), 48000))
    denker = _FakeDenker()
    event = threading.Event()

    parent_pipe, child_pipe = mp.Pipe(duplex=False)
    pp._run_restoration_job(denker, _FakeRing(), _make_job(), child_pipe, cancel_event=event)

    status = _recv_until_terminal(parent_pipe)
    assert status["state"] == "completed"
    assert len(denker.calls) == 1


def test_request_cancel_sends_command_dict(monkeypatch) -> None:
    """request_cancel sendet exakt {"_command": "cancel"} (Client-Vertrag)."""

    sent: list = []

    class _PipeStub:
        def send(self, obj) -> None:
            sent.append(obj)

    obj = pp.PipelineProcess.__new__(pp.PipelineProcess)
    obj._child_pipe = _PipeStub()  # type: ignore[attr-defined]
    obj.request_cancel()
    assert sent == [{"_command": "cancel"}]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
