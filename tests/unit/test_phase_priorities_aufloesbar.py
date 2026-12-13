"""PHASE_PRIORITIES-Auflösbarkeits-Pin (fail-closed, Phasen-Inventur 2026-12-12).

Jeder Schlüssel der Prioritäts-Tabelle muss über `_priority_key` von einem
echten Phasen-Modul erreichbar sein, und jedes Alias-Ziel muss in der
Tabelle existieren — sonst fällt eine Priorisierung still auf den Default
zurück (§G15 (copilot-instructions.md), System-Kohärenz: Wurzel vor Symptom).
"""

import re
from pathlib import Path

from backend.core.performance_guard import PerformanceGuard

ROOT = Path(__file__).resolve().parent.parent.parent

# Dokumentierte Ausnahme-Schlüssel ohne Phasen-Modul (bewusst: keine
# Priorisierungs-Vortäuschung).
DOKUMENTIERT_OHNE_MODUL: frozenset = frozenset()


def _modul_suffixe() -> set[str]:
    suffixe: set[str] = set()
    muster = re.compile(r"^phase_\d+_(.+)\.py$")
    for verzeichnis in (ROOT / "backend" / "core" / "phases", ROOT / "backend" / "core"):
        if not verzeichnis.is_dir():
            continue
        for pfad in verzeichnis.glob("phase_*.py"):
            m = muster.match(pfad.name)
            if m:
                suffixe.add(m.group(1))
    return suffixe


def test_jeder_prioritaets_schluessel_ist_von_einem_modul_erreichbar():
    suffixe = _modul_suffixe()
    erreichbar = {PerformanceGuard._priority_key(s) for s in suffixe}
    tote = [
        key for key in PerformanceGuard.PHASE_PRIORITIES if key not in erreichbar and key not in DOKUMENTIERT_OHNE_MODUL
    ]
    assert not tote, (
        f"PHASE_PRIORITIES-Schlüssel ohne erreichbares Phasen-Modul: {sorted(tote)} — "
        "Schlüssel entfernen, Alias ergänzen oder Modul anlegen"
    )


def test_jedes_alias_ziel_existiert_in_der_tabelle():
    """Alias-Ziel ohne Tabellen-Eintrag fällt still auf den Default (latenter Bug)."""
    fehlend = sorted(set(PerformanceGuard.PHASE_PRIORITY_ALIASES.values()) - set(PerformanceGuard.PHASE_PRIORITIES))
    assert not fehlend, (
        f"PHASE_PRIORITY_ALIASES-Ziele ohne Tabellen-Eintrag: {fehlend} — Alias oder Tabellen-Schlüssel angleichen"
    )
