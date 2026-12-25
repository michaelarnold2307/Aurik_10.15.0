"""Pins §P1-argv/atomic-Fixes (2026-12-25, Tiefenanalyse Skripte-CLI-GUI B11/B13/B14).

- B11: calibrate_mushra_cv — Flag-Werte per Nachbar-Position statt fester Indizes.
- B13: gepaarte_messung — Usage-Guard + atomarer JSON-Write (tmp + os.replace).
- B14: session_memory/expert_mode/aurik_cli — encoding="utf-8" + atomare Writes.
"""

from __future__ import annotations

from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]


# ── B11: calibrate_mushra_cv ────────────────────────────────────────────


def test_argv_value_neighbor_position() -> None:
    import scripts.calibrate_mushra_cv as cm

    assert cm._argv_value("--k", "5") == "5"  # Flag fehlt → Default
    assert cm._argv_value("--alpha", "1.0") == "1.0"

    # Funktions-Semantik über den echten argv-Pfad simulieren (Monkeypatch)
    import sys

    old = list(sys.argv)
    try:
        sys.argv = ["prog", "--alpha", "0.5", "--k", "10"]
        assert cm._argv_value("--k", "5") == "10"
        assert cm._argv_value("--alpha", "1.0") == "0.5"
        # Flag als letztes Argument ohne Wert → Default statt IndexError
        sys.argv = ["prog", "--alpha"]
        assert cm._argv_value("--alpha", "1.0") == "1.0"
    finally:
        sys.argv = old


# ── B13: gepaarte_messung ───────────────────────────────────────────────


def test_gepaarte_messung_usage_guard() -> None:
    """Ohne Argumente: Exit-Code 2 + Usage-Hinweis statt IndexError.

    Der echte Einstieg ist der argparse-main (zweiter __main__-Guard) —
    argparse fängt fehlende Argumente bereits sauber ab (Exit 2, usage).
    """
    import subprocess
    import sys

    res = subprocess.run(
        [sys.executable, str(_ROOT / "scripts" / "gepaarte_messung.py")],
        capture_output=True,
        text=True,
    )
    assert res.returncode == 2
    assert "usage:" in res.stderr
    assert "--weizen-flags" in res.stderr


def test_gepaarte_messung_atomic_write_source_pin() -> None:
    src = (_ROOT / "scripts" / "gepaarte_messung.py").read_text(encoding="utf-8")
    assert "os.replace(tmp, ausgang)" in src
    assert 'open(tmp, "w", encoding="utf-8")' in src


# ── B14: GUI/CLI encoding + Atomic ──────────────────────────────────────


def test_session_memory_encoding_and_atomic_pins() -> None:
    src = (_ROOT / "Aurik10" / "core" / "session_memory.py").read_text(encoding="utf-8")
    assert 'open(SESSION_PATH, encoding="utf-8")' in src
    assert 'tmp_path = str(SESSION_PATH) + ".tmp"' in src
    assert "os.replace(tmp_path, SESSION_PATH)" in src
    assert 'open(SESSION_PATH, "w")' not in src


def test_expert_mode_encoding_and_atomic_pins() -> None:
    src = (_ROOT / "Aurik10" / "core" / "expert_mode.py").read_text(encoding="utf-8")
    assert 'open(EXPERT_CONFIG_PATH, encoding="utf-8")' in src
    assert "os.replace(tmp_path, EXPERT_CONFIG_PATH)" in src


def test_aurik_cli_abx_mapping_atomic_pin() -> None:
    src = (_ROOT / "cli" / "aurik_cli.py").read_text(encoding="utf-8")
    assert 'open(tmp_path, "w", encoding="utf-8")' in src
    assert "os.replace(tmp_path, mapping_path)" in src


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
