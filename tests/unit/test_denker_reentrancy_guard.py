"""Pins §P0-1/P0-2-Fix (2026-12-25): Denker-Reentrancy-Schutz.

Befund (Tiefenanalyse State-Threading B1/B2): Der AurikDenker-Singleton hält
prozessweiten Song-Zustand (_song_resets_v8, §V8/§G1 (copilot-instructions.md)).
Batch-ThreadPool (Default 4 Threads) und GUI-Batch ∥ KMV-Thread konnten ihn
parallel betreten — Lauf A resettete den Zustand mitten in Lauf B
(Nicht-Determinismus, §G5 (copilot-instructions.md)).

Vertrag:
- ``restauriere()`` nutzt einen nicht-blockierenden Reentrancy-Lock.
- Paralleler Einstieg → sofortiger RuntimeError mit §V6-Warnung
  (copilot-instructions.md) — kein stilles Nebeneinander, kein Warten.
- ``batch_processor`` serialisiert die Restaurierung über einen eigenen Lock
  (Voranalyse bleibt parallel).
"""

from __future__ import annotations

import threading

import numpy as np
import pytest


def test_denker_guard_raises_when_busy() -> None:
    from denker import aurik_denker

    denker = aurik_denker.AurikDenker.__new__(aurik_denker.AurikDenker)

    assert aurik_denker._REENTRANCY_LOCK.acquire(blocking=False)
    try:
        with pytest.raises(RuntimeError, match="bereits aktiv"):
            denker.restauriere(np.zeros(4800, dtype=np.float32), 48_000)
    finally:
        aurik_denker._REENTRANCY_LOCK.release()


def test_denker_guard_releases_after_run(monkeypatch) -> None:
    from denker import aurik_denker

    denker = aurik_denker.AurikDenker.__new__(aurik_denker.AurikDenker)

    def _stub(self, audio, sr, **kwargs):
        return {"ok": True}

    monkeypatch.setattr(aurik_denker.AurikDenker, "_restauriere_impl", _stub)
    denker.restauriere(np.zeros(4800, dtype=np.float32), 48_000)

    # Lock muss wieder frei sein (try-finally im Wrapper)
    assert aurik_denker._REENTRANCY_LOCK.acquire(blocking=False)
    aurik_denker._REENTRANCY_LOCK.release()


def test_denker_guard_releases_on_impl_error(monkeypatch) -> None:
    from denker import aurik_denker

    denker = aurik_denker.AurikDenker.__new__(aurik_denker.AurikDenker)

    def _boom(self, audio, sr, **kwargs):
        raise ValueError("künstlicher Fehler")

    monkeypatch.setattr(aurik_denker.AurikDenker, "_restauriere_impl", _boom)
    with pytest.raises(ValueError):
        denker.restauriere(np.zeros(4800, dtype=np.float32), 48_000)

    assert aurik_denker._REENTRANCY_LOCK.acquire(blocking=False)
    aurik_denker._REENTRANCY_LOCK.release()


def test_batch_processor_serial_lock_exists() -> None:
    import batch_processor

    assert isinstance(batch_processor._DENKE_SERIAL_LOCK, type(threading.Lock()))


def test_batch_processor_serial_lock_used_in_denke_call() -> None:
    """Der denke()-Aufruf im Batch muss unter dem Serial-Lock stehen."""
    from pathlib import Path

    import batch_processor

    src = Path(batch_processor.__file__).read_text(encoding="utf-8")
    assert "_DENKE_SERIAL_LOCK" in src
    assert "with _DENKE_SERIAL_LOCK:" in src
    assert "denker.denke(" in src


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
