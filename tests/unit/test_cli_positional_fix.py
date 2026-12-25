"""Pins §P1-CLI-Fix (2026-12-25, Tiefenanalyse Skripte-CLI-GUI B12).

Befund: Flag-Werte (z. B. ``16`` aus ``--bit-depth 16``) verschmutzten den
Positional-Fallback → falsche Eingabedatei. Fix: konsumierte Indizes werden
ausgeschlossen. Quelltext-Pins, weil ``main()`` die volle Pipeline startet
(der Paritätstest deckt die Denker-Ebene ab, nie diese Parser-Schicht).
"""

from __future__ import annotations

from pathlib import Path

import pytest

_SRC = Path(__file__).resolve().parents[2] / "cli" / "aurik_cli.py"


def test_consumed_set_defined_and_used_in_fallback() -> None:
    src = _SRC.read_text(encoding="utf-8")
    assert "consumed: set[int] = set()" in src
    assert "idx not in consumed and not a.startswith" in src


def test_all_six_flag_sites_consume_values() -> None:
    """input, output, album, mode, bit-depth, output-sr = 6 Verbrauchsstellen."""
    src = _SRC.read_text(encoding="utf-8")
    assert src.count("consumed.add(i + 1)") == 6


def test_positional_fallback_simulation() -> None:
    """Simuliert die neue Fallback-Logik (Verhalten 1:1 zum Code)."""
    args = ["--bit-depth", "16", "lied.wav", "ausgabe.wav"]
    consumed = {1}  # Wert von --bit-depth
    positional = [a for idx, a in enumerate(args) if idx not in consumed and not a.startswith("-")]
    assert positional == ["lied.wav", "ausgabe.wav"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
