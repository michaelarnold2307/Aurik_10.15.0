"""scripts/haenge_klassen_manifest_an.py — Zeilen einer Klasse ans Haupt-Manifest anhängen.

Letzter Schritt der Daten-Expansions-Ketten (Crackle, Vocal-Harshness;
2026-11-19): hängt die Zeilen EINER Klasse aus einem generierten
`erstelle_klassen_paare.py`-Manifest an das Haupt-Manifest
`data/klassen_paare/manifest.jsonl` an.

Garantien:
- titel-/rezept-/start-/end-dedupliziert: mehrfacher Aufruf ist idempotent
  (Self-Healing der Ketten — ein Neustart der Kette darf nichts verdoppeln);
- Zeilen ANDERER Klassen bleiben unangetastet (kein Leak über Klassen);
- fehlt das Quell-Manifest, wird das gemeldet und mit Exit 0 beendet
  (die Kette darf nicht an einem fehlenden Vorgänger-Artefakt hängen);
- Report-only, kein Flag-Flip, kein Deploy;
- Append-only: eine unausgerichtete Altzeile (ohne `ausrichtung_schema`) im
  Ziel blockiert die ausgerichtete Neuzeile desselben Schlüssels. Das wird als
  WARNUNG + `blockiert_unausgerichtet` im Beleg gemeldet — der Trainer verwirft
  die Altzeile (D-K3-183, SOTA_DEFICIT_REGISTER.md); Abhilfe: Haupt-Manifest
  frisch mit `erstelle_klassen_paare.py` erzeugen, dann erneut anhängen.

Beleg: docs/reports/current/<datum>_klassen_manifest_anhaengen_<klasse>.json
(Tests übergeben `--beleg-dir`; sonst überschreibt ein Testlauf den echten
Ketten-Beleg desselben Tages — D-K3-182, SOTA_DEFICIT_REGISTER.md).
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

SCHEMA = "aurik.klassen_manifest_anhaengen/1"
DEFAULT_ZIEL = _ROOT / "data" / "klassen_paare" / "manifest.jsonl"
REPORT_DIR = _ROOT / "docs" / "reports" / "current"


def _schluessel(zeile: dict) -> tuple[str, str, int, int]:
    return (
        str(zeile.get("titel", "")),
        str(zeile.get("rezept", "")),
        int(zeile.get("start", 0)),
        int(zeile.get("end", 0)),
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Manifest-Zeilen einer Klasse dedupliziert anhängen")
    ap.add_argument("--quelle", type=Path, required=True, help="Generiertes erstelle_klassen_paare-Manifest")
    ap.add_argument("--ziel", type=Path, default=DEFAULT_ZIEL, help="Haupt-Manifest (wird nur ANGEHÄNGT)")
    ap.add_argument("--klasse", required=True, help="Nur Zeilen dieser Klasse anhängen")
    ap.add_argument("--beleg-dir", type=Path, default=REPORT_DIR, help="Verzeichnis für den Beleg")
    args = ap.parse_args(argv)

    if not args.quelle.is_file():
        print(f"HINWEIS: Quell-Manifest fehlt ({args.quelle}) — nichts anzuhängen (Exit 0).")
        return 0
    if not args.ziel.is_file():
        print(f"ABBRUCH: Ziel-Manifest fehlt ({args.ziel}).")
        return 2

    quelle_zeilen = [
        json.loads(l)
        for l in args.quelle.read_text(encoding="utf-8").splitlines()
        if l.strip() and json.loads(l).get("klasse") == args.klasse
    ]
    ziel_text = args.ziel.read_text(encoding="utf-8")
    ziel_zeilen = [json.loads(l) for l in ziel_text.splitlines() if l.strip()]
    vorhandene = {_schluessel(z) for z in ziel_zeilen}
    unausgerichtet = {_schluessel(z) for z in ziel_zeilen if not z.get("ausrichtung_schema")}

    neu = [z for z in quelle_zeilen if _schluessel(z) not in vorhandene]
    blockiert = sum(1 for z in quelle_zeilen if z.get("ausrichtung_schema") and _schluessel(z) in unausgerichtet)
    with args.ziel.open("a", encoding="utf-8") as fh:
        for z in neu:
            fh.write(json.dumps(z, ensure_ascii=False) + "\n")

    beleg = {
        "schema": SCHEMA,
        "datum": date.today().isoformat(),
        "klasse": args.klasse,
        "quelle": str(args.quelle),
        "ziel": str(args.ziel),
        "quelle_zeilen": len(quelle_zeilen),
        "neu_angehaengt": len(neu),
        "uebersprungen_duplikat": len(quelle_zeilen) - len(neu),
        "blockiert_unausgerichtet": blockiert,
    }
    ziel_pfad = args.beleg_dir / f"{date.today().isoformat()}_klassen_manifest_anhaengen_{args.klasse}.json"
    ziel_pfad.write_text(json.dumps(beleg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if blockiert:
        print(
            f"WARNUNG: {blockiert} ausgerichtete Zeilen durch unausgerichtete Altzeilen im Ziel blockiert "
            "(D-K3-183, SOTA_DEFICIT_REGISTER.md) — der Trainer verwirft die Altzeilen; Haupt-Manifest frisch "
            "mit scripts/erstelle_klassen_paare.py erzeugen und erneut anhängen."
        )
    print(
        f"Klasse {args.klasse}: {len(neu)} Zeilen angehängt ({len(quelle_zeilen) - len(neu)} Duplikate übersprungen). Beleg: {ziel_pfad}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
