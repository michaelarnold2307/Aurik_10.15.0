"""Vertragstests StallWatchdog (Lehre 2026-12-13: Hänger-Diagnostik in Langläufern).

Pinnt: Budget überschritten ⇒ Thread-Dump wird ausgelöst; rechtzeitiger
Abschluss ⇒ kein Dump. faulthandler.dump_traceback wird monkeypatcht
(modellfrei, kein echter Crash-Dump).
"""

import time

from backend.core.watchdog import StallWatchdog


def test_kein_dump_bei_rechtzeitigem_abschluss(monkeypatch):
    aufrufe = []

    monkeypatch.setattr("backend.core.watchdog.faulthandler.dump_traceback", lambda **_: aufrufe.append(1))

    with StallWatchdog(budget_s=2.0, name="test-schnell"):
        time.sleep(0.1)
    assert not aufrufe


def test_dump_bei_budgetueberschreitung(monkeypatch):
    aufrufe = []

    monkeypatch.setattr("backend.core.watchdog.faulthandler.dump_traceback", lambda **_: aufrufe.append(1))

    with StallWatchdog(budget_s=0.3, name="test-langsam"):
        time.sleep(0.8)
    assert len(aufrufe) == 1


def test_dump_all_threads_flag(monkeypatch):
    kw = {}

    monkeypatch.setattr("backend.core.watchdog.faulthandler.dump_traceback", lambda **k: kw.update(k))

    with StallWatchdog(budget_s=0.2, name="test-threads", all_threads=True):
        time.sleep(0.6)
    assert kw.get("all_threads") is True
