#!/usr/bin/env python3
"""scripts/gold_set_manager.py — Gold-Set-Verwaltung (N19, 2026-12-29).

Verwaltet die Hör-Referenz-Paare (Referenz vs. Restaurierung) die für die
Metrik-Kalibrierung und DRT-16 Belege benötigt werden.

Prinzip (Hörordnung §3): Metriken sind Zeugen. Dieses Tool macht die
Hör-Referenzen explizit und erweiterbar.

Aufruf:
    python scripts/gold_set_manager.py --status        # Aktuellen Stand zeigen
    python scripts/gold_set_manager.py --add-pair      # Neues Paar hinzufügen
    python scripts/gold_set_manager.py --calibrate     # Kalibrierung durchführen
    python scripts/gold_set_manager.py --report        # Bericht generieren
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLD_SET_FILE = ROOT / "config" / "gold_set.json"
CALIBRATION_LEDGER = ROOT / ".github" / "METRIC_CALIBRATION_LEDGER.md"

# Metriken die kalibriert werden können
METRICS = [
    "BassKraft",
    "Brillanz",
    "Waerme",
    "Natuerlichkeit",
    "Authentizitaet",
    "Emotionalitaet",
    "Transparenz",
    "Groove",
    "SpatialDepth",
    "TimbralAuthenticity",
]


def _load_gold_set() -> dict:
    """Lädt das Gold-Set."""
    if GOLD_SET_FILE.exists():
        return json.loads(GOLD_SET_FILE.read_text(encoding="utf-8"))
    return {"version": 1, "pairs": [], "metadata": {"created": datetime.now(timezone.utc).isoformat()}}


def _save_gold_set(data: dict) -> None:
    """Speichert das Gold-Set."""
    GOLD_SET_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _show_status(data: dict) -> None:
    """Zeigt den aktuellen Status."""
    pairs = data.get("pairs", [])
    print("Gold-Set Status (N19)")
    print("=" * 50)
    print(f"Paare gesamt: {len(pairs)}")
    print()

    # Nach Kategorie gruppieren
    categories = {}
    for p in pairs:
        cat = p.get("category", "unbekannt")
        categories[cat] = categories.get(cat, 0) + 1

    print("Nach Kategorie:")
    for cat, count in sorted(categories.items()):
        print(f"  {cat}: {count}")
    print()

    # Hör-Bewertungen
    rated = [p for p in pairs if p.get("hoer_bewertung")]
    print(f"Mit Hör-Bewertung: {len(rated)}/{len(pairs)}")

    # Metrik-Scores
    with_scores = [p for p in pairs if p.get("metrik_scores")]
    print(f"Mit Metrik-Scores: {len(with_scores)}/{len(pairs)}")
    print()

    if len(pairs) < 50:
        print("WARNUNG: Gold-Set zu klein (min 50 für Kalibrierung)")
        print(f"  → Fehlen: {50 - len(pairs)} Paare")
    else:
        print(f"OK: Gold-Set hat {len(pairs)} Paare (min 50 erreicht)")


def _add_pair(data: dict) -> None:
    """Fügt ein neues Paar hinzu."""
    print("Neues Gold-Set-Paar hinzufügen")
    print("-" * 50)

    pair = {
        "id": f"gs-{len(data['pairs']) + 1:04d}",
        "referenz_datei": input("Referenz-Datei (Pfad): ").strip(),
        "restaurierung_datei": input("Restaurierung-Datei (Pfad): ").strip(),
        "kategorie": input("Kategorie (vinyl/cassette/cd/reel2reel/other): ").strip(),
        "defekt_typ": input("Defekt-Typ (kratzer/hiss/crackle/hum/declip/other): ").strip(),
        "hoer_bewertung": None,  # Wird später hinzugefügt
        "metrik_scores": {},
        "notizen": input("Notizen: ").strip(),
        "hinzugefuegt": datetime.now(timezone.utc).isoformat(),
    }

    data["pairs"].append(pair)
    _save_gold_set(data)
    print(f"Paar {pair['id']} hinzugefügt.")


def _calibrate(data: dict) -> None:
    """Führt die Kalibrierung durch."""
    pairs = data.get("pairs", [])
    rated = [p for p in pairs if p.get("hoer_bewertung")]

    if len(rated) < 10:
        print(f"WARNUNG: Nur {len(rated)} Paare mit Hör-Bewertung (min 10 für Kalibrierung)")
        return

    print(f"Kalibrierung mit {len(rated)} Paaren")
    print("-" * 50)

    # Pearson-Korrelation pro Metrik
    import math

    results = {}
    for metric in METRICS:
        scores = []
        ratings = []
        for p in rated:
            if metric in p.get("metrik_scores", {}):
                scores.append(p["metrik_scores"][metric])
                ratings.append(p["hoer_bewertung"])

        if len(scores) >= 3:
            # Pearson-Korrelation
            n = len(scores)
            sum_x = sum(scores)
            sum_y = sum(ratings)
            sum_xy = sum(s * r for s, r in zip(scores, ratings))
            sum_x2 = sum(s * s for s in scores)
            sum_y2 = sum(r * r for r in ratings)

            denom = math.sqrt((n * sum_x2 - sum_x**2) * (n * sum_y2 - sum_y**2))
            if denom > 0:
                r = (n * sum_xy - sum_x * sum_y) / denom
                results[metric] = {"r": round(r, 3), "n": n}
            else:
                results[metric] = {"r": 0.0, "n": n}
        else:
            results[metric] = {"r": None, "n": len(scores)}

    print()
    print("Ergebnisse:")
    for metric, res in results.items():
        if res["r"] is not None:
            status = "KALIBRIERT" if res["r"] >= 0.75 else ("TEILKALIBRIERT" if res["r"] >= 0.60 else "UNKALIBRIERT")
            print(f"  {metric}: r={res['r']:.3f} (n={res['n']}) → {status}")
        else:
            print(f"  {metric}: zu wenig Daten (n={res['n']})")

    # Ledger aktualisieren
    print()
    print("Nächste Schritte:")
    print("  1. Ergebnisse in .github/METRIC_CALIBRATION_LEDGER.md eintragen")
    print("  2. Status aktualisieren (KALIBRIERT/TEILKALIBRIERT/UNKALIBRIERT)")
    print("  3. Bei Algorithmus-Wechseln neu kalibrieren (N16)")


def _report(data: dict) -> None:
    """Generiert einen Bericht."""
    pairs = data.get("pairs", [])
    rated = [p for p in pairs if p.get("hoer_bewertung")]

    report = {
        "gold_set_status": {
            "total_pairs": len(pairs),
            "rated_pairs": len(rated),
            "categories": {},
            "defect_types": {},
        },
        "calibration_readiness": {
            "sufficient_for_calibration": len(rated) >= 50,
            "sufficient_for_drt16": len(rated) >= 100,
            "missing_pairs": max(0, 50 - len(rated)),
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    for p in pairs:
        cat = p.get("category", "unbekannt")
        report["gold_set_status"]["categories"][cat] = report["gold_set_status"]["categories"].get(cat, 0) + 1
        defect = p.get("defekt_typ", "unbekannt")
        report["gold_set_status"]["defect_types"][defect] = report["gold_set_status"]["defect_types"].get(defect, 0) + 1

    print(json.dumps(report, indent=2, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description="Gold-Set-Verwaltung (N19)")
    parser.add_argument("--status", action="store_true", help="Status zeigen")
    parser.add_argument("--add-pair", action="store_true", help="Paar hinzufügen")
    parser.add_argument("--calibrate", action="store_true", help="Kalibrierung")
    parser.add_argument("--report", action="store_true", help="Bericht")
    args = parser.parse_args()

    data = _load_gold_set()

    if args.status:
        _show_status(data)
    elif args.add_pair:
        _add_pair(data)
    elif args.calibrate:
        _calibrate(data)
    elif args.report:
        _report(data)
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
