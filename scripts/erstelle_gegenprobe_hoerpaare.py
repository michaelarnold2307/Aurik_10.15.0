"""scripts/erstelle_gegenprobe_hoerpaare.py — §4-Gegenprobe auf fremdem Song (D-K3-151-Folge).

Alle bisherigen Witness-Hörpaare stammen aus dem Elke-k398-Korpus. Diese
Gegenprobe rendert A/B-Paare auf einem **anderen, echt beschädigten Volltitel**
(Standard: `Secretariat - Borderline (kassette)`, Sweep-Korpus 2026-12-06),
um zu prüfen, ob die Hör-Urteile materialunabhängig halten.

Semantik identisch zum Hauptgenerator (§4 (hoerordnung.instructions.md)):
A = Schadens-Kontext, B = Witness-Reparatur an der Trigger-Position
(10-ms-Crossfade); EIN gemeinsamer Gain aus A für beide Seiten (Ziel-RMS 0,15,
Peak-Deckel 0,95, Hörordnung §7 (hoerordnung.instructions.md)). Getrennte Gains je
Seite (bis 2026-12-16) hoben Pegel-Löcher der Reparatur auf Fensterebene wieder an
und verschoben den Kontext-Pegel — der Vergleich hörte Skala statt Reparatur.
Trigger-Suche deterministisch (1-s-Raster ab der Mitte,
nach außen, gedeckelt via --max-positionen). Ausgabe:
`study_stimuli/hoerproben/witness_kopf/<kanal>_gegenprobe/` mit manifest.jsonl —
die Hörsitzung lädt die Blöcke automatisch als `witness_<kanal>_gegenprobe`.
Kein Flag-Flip: die Blöcke haben keinen Aktivierungs-Träger (Gegenprobe =
Evidenz, nicht Aktivierung).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
_ROOT = _SCRIPTS.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from beleg_identity import beleg_meta  # N8 Build-Identität
from erstelle_witness_kopf_hoerproben import (
    _LADE_FUNKTIONEN,
    AUSGANG_BASE,
    CROSSFADE_S,
    KANAELE,
    KONTEXT_S,
    SR,
    _lade_quelle,
    _schreibe_wav,
    _splice,
    checkpoint_identitaet,
    entferne_verwaiste_proben,
    gemeinsamer_pegel,
)

# /2 (2026-12-16): gemeinsamer Gain + Checkpoint-Identität je Klasse/Zeile.
SCHEMA = "aurik.hoerproben_gegenprobe/2"
DEFAULT_QUELLE = _ROOT / "data" / "wohlklang_sweep_volltitel_20261206" / "Secretariat - Borderline (kassette).wav"


def _suche_trigger(
    x: np.ndarray,
    f,
    max_positionen: int,
    ziel_paare: int,
) -> list[int]:
    """Deterministische Trigger-Suche: 1-s-Raster ab der Mitte nach außen,
    gedeckelt; liefert bis zu ziel_paare Start-Offsets."""
    if len(x) < SR:
        return []
    schritt = SR
    mitte = max(0, min(len(x) - SR, len(x) // 2))
    kandidaten = list(range(mitte, -1, -schritt)) + list(range(mitte + schritt, len(x) - SR + 1, schritt))
    funde: list[int] = []
    for nr, r0 in enumerate(kandidaten):
        if nr >= max_positionen or len(funde) >= ziel_paare:
            break
        region = np.asarray(x[r0 : r0 + SR], dtype=np.float32)
        repariert = f(region, SR)
        if repariert is None:
            continue
        repariert = np.asarray(repariert, dtype=np.float32).reshape(-1)[:SR]
        if np.array_equal(repariert, region):
            continue
        funde.append(r0)
    return funde


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--quelle", type=Path, default=DEFAULT_QUELLE)
    ap.add_argument("--kanal", default="alle", help="Komma-Liste oder 'alle'")
    ap.add_argument("--paare-pro-kanal", type=int, default=2)
    ap.add_argument("--max-positionen", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--ausgang", type=Path, default=AUSGANG_BASE, help="Zielwurzel (unter dem Repo)")
    ap.add_argument("--beleg", type=Path, default=None, help="Beleg-JSON (Default: docs/reports/current/<Datum>_…)")
    args = ap.parse_args(argv)

    if not args.quelle.is_file():
        print(f"ABBRUCH: Quelle fehlt: {args.quelle}", file=sys.stderr)
        return 2
    if args.kanal == "alle":
        kanal_liste = sorted(KANAELE)
    else:
        kanal_liste = [k.strip() for k in args.kanal.split(",") if k.strip()]
        unbekannt = [k for k in kanal_liste if k not in KANAELE]
        if unbekannt:
            print(f"ABBRUCH: unbekannte Kanaele: {unbekannt}", file=sys.stderr)
            return 2

    np.random.default_rng(args.seed)  # §G5 (GEBOTE.md): Seed-Parameter vorhanden (Suche ist deterministisch)
    x = _lade_quelle(args.quelle)
    stamm = args.quelle.stem
    titel = f"Gegenprobe: {stamm}"
    print(f"Quelle: {args.quelle.name} ({len(x) / SR:.1f} s @ {SR} Hz)", flush=True)

    gesamt = beleg_meta(
        SCHEMA,
        datum=date.today().isoformat(),
        seed=args.seed,
        quelle=str(args.quelle),
        paare_pro_kanal=args.paare_pro_kanal,
        max_positionen=args.max_positionen,
        klassen={},
    )
    for klasse in kanal_liste:
        f = _LADE_FUNKTIONEN[klasse]
        ckpt = checkpoint_identitaet(klasse)
        funde = _suche_trigger(x, f, args.max_positionen, args.paare_pro_kanal)
        ziel = args.ausgang.resolve() / f"{klasse}_gegenprobe"
        ziel.mkdir(parents=True, exist_ok=True)
        zeilen = []
        for nr, r0 in enumerate(funde, start=1):
            s0 = max(0, r0 - int(KONTEXT_S * SR))
            s1 = min(len(x), r0 + SR + int(KONTEXT_S * SR))
            fenster = np.asarray(x[s0:s1], dtype=np.float32).copy()
            region = np.asarray(x[r0 : r0 + SR], dtype=np.float32)
            repariert = np.asarray(f(region, SR), dtype=np.float32).reshape(-1)[:SR]
            b = _splice(fenster, repariert, r0 - s0, int(CROSSFADE_S * SR))
            a_norm, b_norm = gemeinsamer_pegel(fenster, b)
            a_pfad = ziel / f"probe{nr:02d}_a.wav"
            b_pfad = ziel / f"probe{nr:02d}_b.wav"
            _schreibe_wav(a_pfad, a_norm)
            _schreibe_wav(b_pfad, b_norm)
            zeilen.append(
                {
                    "probe": nr,
                    "a": str(a_pfad.relative_to(_ROOT)),
                    "b": str(b_pfad.relative_to(_ROOT)),
                    "titel": titel,
                    **ckpt,
                }
            )
        (ziel / "manifest.jsonl").write_text(
            "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n",
            encoding="utf-8",
        )
        entfernt = entferne_verwaiste_proben(ziel, zeilen)
        gesamt["klassen"][klasse] = {
            "paare": len(zeilen),
            "ziel": str(ziel.relative_to(_ROOT)),
            "verwaist_entfernt": len(entfernt),
            **ckpt,
        }
        print(f"{klasse}: {len(zeilen)} Paare", flush=True)

    beleg = args.beleg or (
        _ROOT / "docs" / "reports" / "current" / f"{date.today().isoformat()}_hoerproben_gegenprobe.json"
    )
    beleg.write_text(json.dumps(gesamt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Beleg: {beleg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
