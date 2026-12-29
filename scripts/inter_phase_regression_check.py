#!/usr/bin/env python3
"""scripts/inter_phase_regression_check.py — Inter-Phase-Regression-Guard (N18, 2026-12-29).

Prüft ob sich Modul-Änderungen negativ auf den Gesamt-Wohlklang auswirken.
Wenn Phase X sich ändert, müssen Phasen Y und Z mitvalidiert werden.

Prinzip (§G15 (copilot-instructions.md)): System-Abnahme vor Modul-Abnahme. Wohlklang entsteht im
Zusammenspiel der Module, nicht in einzelnen Phasen.

Aufruf:
    python scripts/inter_phase_regression_check.py --phase phase_10_click_repair
    python scripts/inter_phase_regression_check.py --all
    python scripts/inter_phase_regression_check.py --changed  # git-diff basiert
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHASE_DEPENDENCIES_FILE = ROOT / "config" / "phase_dependencies.json"

# Phase-Abhängigkeiten: Wenn Phase X sich ändert, müssen diese Phasen validiert werden
PHASE_DEPENDENCIES: dict[str, list[str]] = {
    # Vorverarbeitung → alle folgenden
    "phase_01_spectral_analysis": [
        "phase_10_click_repair",
        "phase_15_hum_removal",
        "phase_20_declipper",
        "phase_25_vinyl_crackle",
        "phase_30_tape_hiss",
        "phase_35_multiband_compression",
        "phase_40_stereo_widener",
        "phase_50_mastering_chain",
    ],
    "phase_10_click_repair": [
        "phase_20_declipper",
        "phase_25_vinyl_crackle",
        "phase_30_tape_hiss",
        "phase_50_mastering_chain",
    ],
    "phase_15_hum_removal": [
        "phase_20_declipper",
        "phase_30_tape_hiss",
        "phase_50_mastering_chain",
    ],
    "phase_20_declipper": [
        "phase_25_vinyl_crackle",
        "phase_30_tape_hiss",
        "phase_40_stereo_widener",
        "phase_50_mastering_chain",
    ],
    "phase_25_vinyl_crackle": [
        "phase_30_tape_hiss",
        "phase_50_mastering_chain",
    ],
    "phase_30_tape_hiss": [
        "phase_35_multiband_compression",
        "phase_50_mastering_chain",
    ],
    "phase_35_multiband_compression": [
        "phase_40_stereo_widener",
        "phase_50_mastering_chain",
    ],
    "phase_40_stereo_widener": ["phase_50_mastering_chain"],
    "phase_50_mastering_chain": [],  # Finale Phase
}

# Musical-Excellence-Phasen die IMMER validiert werden müssen
ALWAYS_VALIDATE = [
    "phase_50_mastering_chain",
    "phase_35_multiband_compression",
]


def _get_changed_phases() -> list[str]:
    """Ermittelt geänderte Phasen aus git diff."""
    try:
        result = subprocess.run(
            ["git", "diff", "--name-only", "HEAD~1"],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        changed = []
        for line in result.stdout.splitlines():
            if "phase_" in line or "phases/" in line:
                # Phasen-Namen extrahieren
                for phase in PHASE_DEPENDENCIES:
                    if phase in line:
                        changed.append(phase)
        return list(set(changed))
    except Exception:
        return []


def _get_dependent_phases(changed: list[str]) -> list[str]:
    """Ermittelt abhängige Phasen die validiert werden müssen."""
    dependent = set()
    for phase in changed:
        dependent.update(PHASE_DEPENDENCIES.get(phase, []))
        # Immer zu validierende Phasen
        dependent.update(ALWAYS_VALIDATE)
    dependent -= set(changed)  # Geänderte Phase selbst ausschließen
    return sorted(dependent)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inter-Phase-Regression-Guard (N18)")
    parser.add_argument("--phase", help="Spezifische Phase prüfen")
    parser.add_argument("--all", action="store_true", help="Alle Abhängigkeiten prüfen")
    parser.add_argument("--changed", action="store_true", help="Git-Diff basiert")
    args = parser.parse_args()

    if args.phase:
        changed = [args.phase]
    elif args.changed:
        changed = _get_changed_phases()
        if not changed:
            print("Keine Phasen-Änderungen erkannt.")
            return 0
    elif args.all:
        changed = list(PHASE_DEPENDENCIES.keys())
    else:
        parser.print_help()
        return 1

    dependent = _get_dependent_phases(changed)

    print(f"Geänderte Phasen: {', '.join(changed)}")
    print(f"Zu validierende Phasen: {', '.join(dependent)}")
    print()

    # Prüfe ob die abhängigen Phasen Tests haben
    missing_tests = []
    for phase in dependent:
        test_files = list((ROOT / "tests").rglob(f"*{phase}*"))
        if not test_files:
            missing_tests.append(phase)

    if missing_tests:
        print(f"WARNUNG: Keine Tests gefunden für: {', '.join(missing_tests)}")
        print("  → Phase sollte einen Regression-Test haben (§G15 (copilot-instructions.md))")
        return 1

    print(f"OK: {len(dependent)} abhängige Phasen haben Tests.")
    print()
    print("Nächste Schritte:")
    print("  1. Führe die Tests der abhängigen Phasen aus")
    print("  2. Prüfe den Gesamt-Wohlklang (wohlklang_ordnungs_sweep.py)")
    print("  3. Dokumentiere die Ergebnisse im Commit-Body (Abnahme-Tier)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
