"""Vertragstests Sweep-Resume-Watchdog — Fail-fast bei deterministischem Resume-Verweigerer.

Lehre 2026-12-16: Der Watchdog startete den Sweep 18-mal neu, obwohl dieser den
Resume deterministisch verweigerte („Sweep-Evidenz nicht fortsetzbar:
Resume-Konfiguration oder Eingänge geändert"). Pinnt: (1) Der Marker im
Versuchs-Log wird erkannt; (2) der Watchdog stoppt dann sofort fail-closed mit
Exit 3 statt neu zu starten; (3) externe Kills (kein Marker) behalten das
bisherige Resume-Verhalten.

Modellfrei: der Sweep-Befehl ist ein Fake-Prozess, der den Marker ausgibt.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from scripts.sweep_resume_watchdog import _log_hat_nicht_fortsetzbar, main

MARKER = "Sweep-Evidenz nicht fortsetzbar"


def _schreibe_fake_sweep(ordner: Path, marker: bool, rows: int = 0) -> Path:
    """Legt ein Fake-Skript an, das optional den Marker ausgibt (Resume-Verweigerer)."""
    script = ordner / "fake_sweep.py"
    script.write_text(
        "import sys\n"
        + ('print("' + MARKER + '", file=sys.stderr)\n' if marker else "")
        + "sys.exit(1 if bool("
        + str(int(marker))
        + ") else 0)\n",
        encoding="utf-8",
    )
    return script


def test_marker_erkannt(tmp_path: Path) -> None:
    log = tmp_path / "v1.log"
    log.write_text("irgendwas\n" + MARKER + ": Resume-Konfiguration geändert\n", encoding="utf-8")
    assert _log_hat_nicht_fortsetzbar(log) is True
    leer = tmp_path / "v2.log"
    leer.write_text("kein Marker, externer Kill\n", encoding="utf-8")
    assert _log_hat_nicht_fortsetzbar(leer) is False
    assert _log_hat_nicht_fortsetzbar(tmp_path / "fehlt.log") is False


def test_failfast_statt_neustart(tmp_path: Path, monkeypatch) -> None:
    """Resume-Verweigerer ⇒ sofort Exit 3, genau EIN Startversuch (keine 30er-Schleife)."""
    ausgang = tmp_path / "sweep.jsonl"
    ausgang.write_text(json.dumps({"titles": ["alt"]}) + "\n", encoding="utf-8")
    fake = _schreibe_fake_sweep(tmp_path, marker=True)
    befehl = [sys.executable, str(fake), "--ausgang", str(ausgang)]

    _patche_log_pfad(monkeypatch, tmp_path)

    exit_code = main(
        ["--ziel", "2", "--ausgang", str(ausgang), "--max-versuche", "5", "--warte-sek", "0", "--"] + befehl
    )
    assert exit_code == 3
    logs = list(tmp_path.glob("sweep_watchdog_*.log"))
    assert len(logs) == 1, f"Fail-fast erwartet 1 Versuch, gefunden: {len(logs)}"
    assert MARKER in logs[0].read_text(encoding="utf-8")


def test_externer_kill_behaelt_resume(tmp_path: Path, monkeypatch) -> None:
    """Kein Marker (Exit 1 wie OOM-Kill) ⇒ Watchdog startet erneut (Resume-Semantik unverändert)."""
    ausgang = tmp_path / "sweep.jsonl"
    ausgang.write_text(json.dumps({"titles": ["alt"]}) + "\n", encoding="utf-8")
    fake = _schreibe_fake_sweep(tmp_path, marker=False)
    befehl = [sys.executable, str(fake), "--ausgang", str(ausgang)]

    _patche_log_pfad(monkeypatch, tmp_path)

    exit_code = main(
        ["--ziel", "2", "--ausgang", str(ausgang), "--max-versuche", "2", "--warte-sek", "0", "--"] + befehl
    )
    assert exit_code == 3  # Ziel nach 2 Versuchen nicht erreicht (fail-closed)
    logs = list(tmp_path.glob("sweep_watchdog_*.log"))
    assert len(logs) == 2, f"Resume-Verhalten erwartet 2 Versuche, gefunden: {len(logs)}"


def _patche_log_pfad(monkeypatch, tmp_path: Path) -> None:
    """Lenkt die /tmp-Log-Pfade des Watchdogs in tmp_path um (nur Dateinamen, ohne Rekursion)."""
    original = Path
    monkeypatch.setattr("scripts.sweep_resume_watchdog.Path", lambda p: tmp_path / original(p).name)
