#!/usr/bin/env python3
"""Statisches Declip-Trigger-Preflight für gebundene §4-Render-Quellen (D-K4-1).

Prüft die Datei-Ebene VOR jedem teuren Phase-07-/Challenger-/Render-Lauf, ob die
Eingangsbedingungen der neuronalen Declip-Zweige erfüllt sein werden — ohne
ein Modell zu laden. Vermiedene unnötige Läufe (Befundkette 2026-12-20):

1. int16-Quantisierung zerstückelte die schweren Flat-Top-Läufe (PCM_16 spaltet
   das 0,9-Plateau in ±29489/±29490) — der Challenger lief dann nie an;
2. die Probe war über Datei-Format-Varianten instabil (Acceptance ist kein
   Datei-Attribut) — Preflight und Probe ersetzen sich nicht, aber das
   Preflight filtert die strukturell chancenlosen Dateien, bevor Probe/Render
   Minuten verbrennen.

Kriterien (Spiegel der Phase-07-Eingangsbedingungen,
`backend/core/phases/phase_07_declipper.py`):
  A. Peak ≤ 0,99 (Stimulus-Legalität, D-K3-187/End-Peak-Decke);
  B. Clip-Anteil an der selbstkalibrierten Schwelle ≥ 1 % (`clip_fraction`-Gate);
  C. durchgehender Clip-Lauf ≥ 50 ms an der Schwelle (`has_severe_runs`);
  D. Plateau im Wesentlichen EINE float32-Ebene (Quantisierungs-Fragmentierung
     würde C brechen — der Int16-Befund);
  E. Crest ≥ 2,0 (keine Zerstörungs-Signatur).

Schwelle: Histogramm-Heuristik des Produktionsmoduls für material="unknown"
(P99,5 geclippt auf [0,88; 0,999]) — identische Berechnung, keine Backend-
Importe, deterministisch (§G5 (copilot-instructions.md)).

Exit 0 nur, wenn ALLE Dateien bestehen; sonst Exit 1 mit Fehlerliste.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SCHWELLE_MIN = 0.88
SCHWELLE_MAX = 0.999
SEVERE_RUN_MIN_MS = 50.0
CLIP_FRACTION_MIN = 0.01
CREST_MIN = 2.0
PEAK_DECKEL = 0.99


def _schwelle(x: np.ndarray) -> float:
    """Spiegel von _histogram_clip_threshold(material='unknown'): P99,5 geclippt."""
    p995 = float(np.percentile(np.abs(x), 99.5))
    return float(np.clip(p995, SCHWELLE_MIN, SCHWELLE_MAX))


def _laengster_lauf(x: np.ndarray, schwelle: float) -> int:
    mask = np.abs(x) >= schwelle - 1e-6
    lauf = laengster = 0
    for m in mask:
        lauf = lauf + 1 if m else 0
        laengster = max(laengster, lauf)
    return laengster


def pruefe_datei(pfad: Path) -> dict:
    """Prüft eine WAV-Datei gegen die Trigger-Eingangsbedingungen."""
    a, sr = sf.read(str(pfad), dtype="float64", always_2d=True)
    # always_2d liefert (Frames, Kanäle) — Kanalzahl ist shape[1].
    if a.shape[1] != 1:
        return {"datei": pfad.name, "ok": False, "fehler": ["nicht mono"]}
    x = a.mean(axis=1)
    peak = float(np.max(np.abs(x)))
    schwelle = _schwelle(x)
    maske = np.abs(x) >= schwelle - 1e-6
    clip_anteil = float(np.mean(maske))
    lauf_ms = _laengster_lauf(x, schwelle) / sr * 1000.0
    crest = peak / (float(np.sqrt(np.mean(x**2))) + 1e-12)
    # Plateauebenen-Dominanz: int16-Quantisierung spaltet das Plateau in zwei
    # annähernd gleich große Nachbar-Level (~54/46) — float32 hält EINE Ebene
    # (~100 %). Nur der Masken-Bereich zählt (der Unter-Decken-Bereich ist ein
    # Kontinuum und würde das Kriterium sonst fälschlich anschlagen).
    werte, zaehler = np.unique(np.round(np.abs(x)[maske], 8), return_counts=True)
    dominant_anteil = float(zaehler.max() / max(zaehler.sum(), 1))
    fehler = []
    if peak > PEAK_DECKEL + 1e-6:
        fehler.append(f"Peak {peak:.4f} > 0,99")
    if clip_anteil < CLIP_FRACTION_MIN:
        fehler.append(f"Clip-Anteil {clip_anteil:.4%} < 1 %")
    if lauf_ms < SEVERE_RUN_MIN_MS:
        fehler.append(f"Längster Clip-Lauf {lauf_ms:.1f} ms < 50 ms")
    if dominant_anteil < 0.8:
        fehler.append(f"Plateau gespalten: dominante Ebene nur {dominant_anteil:.0%} (int16-Befund)")
    if crest < CREST_MIN:
        fehler.append(f"Crest {crest:.2f} < 2,0")
    return {
        "datei": pfad.name,
        "ok": not fehler,
        "fehler": fehler,
        "peak": round(peak, 6),
        "schwelle": round(schwelle, 6),
        "clip_anteil": round(clip_anteil, 6),
        "lauf_max_ms": round(lauf_ms, 1),
        "crest": round(crest, 2),
        "sr": sr,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verzeichnis", help="Paket-Ordner mit *.wav (z. B. ~/Musik/declip_paket_severe/haupt)")
    ap.add_argument("--dateien", nargs="*", help="Explizite Dateien (Alternative zu --verzeichnis)")
    ap.add_argument("--json", action="store_true", help="Ergebnis als JSON auf stdout")
    args = ap.parse_args(argv)

    pfade: list[Path] = [Path(p) for p in (args.dateien or [])]
    if args.verzeichnis:
        pfade += sorted(Path(args.verzeichnis).glob("*.wav"))
    if not pfade:
        print("Keine Dateien angegeben (--verzeichnis oder --dateien)", file=sys.stderr)
        return 2

    ergebnisse = [pruefe_datei(p) for p in pfade]
    if args.json:
        print(json.dumps(ergebnisse, indent=2, ensure_ascii=False))
        return 0 if all(e["ok"] for e in ergebnisse) else 1

    for e in ergebnisse:
        status = "OK  " if e["ok"] else "FEHL"
        zeile = (
            f"{status} {e['datei'][:55]:55s} peak={e.get('peak', float('nan')):.4f} "
            f"schwelle={e.get('schwelle', float('nan')):.6f} "
            f"clip={e.get('clip_anteil', float('nan')):.2%} "
            f"lauf={e.get('lauf_max_ms', float('nan')):6.1f} ms crest={e.get('crest', float('nan')):.2f}"
        )
        print(zeile)
        for f in e["fehler"]:
            print(f"       {f}")
    ok_n = sum(1 for e in ergebnisse if e["ok"])
    print(f"PREFLIGHT: {ok_n}/{len(ergebnisse)} Dateien trigger-fähig")
    return 0 if ok_n == len(ergebnisse) else 1


if __name__ == "__main__":
    sys.exit(main())
