#!/usr/bin/env python3
"""Stimuli-Gesundheitsprüfung für Hörsitzungen (D-K3-180, SOTA_DEFICIT_REGISTER.md).

Befund 2026-12-14: Der Witness-Kopf-Generator lud PCM_16 als float32 und
clippte anschließend auf ±1 — Musik wurde zum Rechtecksignal. Mehrere
Hörsitzungen spielten solche Stimuli; die Urteile darüber messen den
Lade-Defekt, nicht den Kanal. Diese Prüfung erkennt die Signatur am
gespielten Audio und macht sie maschinell sichtbar.

Signatur „zerstört“ (Rechteck/Dauer-Clip), Crest-Faktor < 2 UND einer von zwei Armen:
- Rechteck: Anteil der hörbaren Samples innerhalb 1 % des Median-Betrags > 0,3
  (gesunde Musik 0,006–0,03; gemessene Rechteck-Stimuli 0,33–0,71);
- Dauer-Clip (D-K3-181): Anteil der hörbaren Samples innerhalb 0,1 % der Spitze
  > 0,3. Liegen 30–50 % auf dem Clip-Plateau, sitzt der Median darunter und der
  Rechteck-Arm greift nicht (gemessen: raum-Schäden 0,42–0,44). Bewusste
  Clip-Defekte (declip-Stimuli) liegen bei ≤ 0,13 und bleiben zulässig.

Kontext-Grenze: Mittlere Übersteuerung (Plateau 0,1–0,3) ist ohne Rezept-Kontext
nicht von einem gewollten Clip-Defekt zu trennen. Sie wird am Erzeuger
abgefangen (`erstelle_schadens_proben._warne_uebersteuerung`, D-K3-181), nicht hier.
Der Bericht weist sie report-only als „übersteuert“ aus (Plateau > 0,05 ∧ Crest < 2);
für Nicht-Clip-Blöcke ist ein solcher Versuch nicht entscheidungsreif.

Modi:
- ``--sitzung DIR`` prüft je Versuch das tatsächlich gespielte Cache-Audio
  (erstes | Lücke | zweites) und ordnet die Hälften Bestand/Kandidat zu.
- ``--dateien ...`` prüft beliebige WAV-Dateien.

Exit 0 = alle gesund, 3 = mindestens ein zerstörter Stimulus.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)

SCHEMA = "aurik.stimuli_gesundheit/1"
FRAC_GRENZE = 0.3
CREST_GRENZE = 2.0
MEDIAN_TOLERANZ = 0.01
PLATEAU_GRENZE = 0.3
PLATEAU_TOLERANZ = 1e-3
UEBERSTEUERT_PLATEAU = 0.05
HOERBAR_MIN = 1e-4
LUECKE_S = 0.8  # GAP_S in scripts/hoersitzung.py


def rechteck_signatur(audio: np.ndarray) -> dict[str, float] | None:
    """Liefert {'frac', 'plateau', 'crest'} für ein Mono- oder Mehrkanal-Signal (N, C) bzw. (N,).

    None, wenn kein hörbares Sample vorhanden ist.
    """
    x = np.asarray(audio, dtype=np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1)
    x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
    betrag = np.abs(x)
    hoerbar = betrag[betrag > HOERBAR_MIN]
    if hoerbar.size == 0:
        return None
    median = float(np.median(hoerbar))
    spitze = float(np.max(betrag))
    frac = float(np.mean(np.abs(hoerbar - median) <= MEDIAN_TOLERANZ * median))
    plateau = float(np.mean(hoerbar >= (1.0 - PLATEAU_TOLERANZ) * spitze))
    crest = float(spitze / (np.sqrt(np.mean(np.square(x))) + 1e-12))
    return {"frac": frac, "plateau": plateau, "crest": crest}


def ist_zerstoert(signatur: dict[str, float] | None) -> bool:
    if signatur is None:
        return False
    if signatur["crest"] >= CREST_GRENZE:
        return False
    return signatur["frac"] > FRAC_GRENZE or signatur.get("plateau", 0.0) > PLATEAU_GRENZE


def ist_uebersteuert(signatur: dict[str, float] | None) -> bool:
    """Report-only: hörbarer Clip-Anteil ohne Zerstörungs-Signatur (Kontext prüfen, D-K3-181)."""
    if signatur is None or ist_zerstoert(signatur):
        return False
    return signatur["crest"] < CREST_GRENZE and signatur.get("plateau", 0.0) > UEBERSTEUERT_PLATEAU


def teile_versuch(audio: np.ndarray, sr: int, luecke_s: float = LUECKE_S) -> tuple[np.ndarray, np.ndarray] | None:
    """Trennt ein Versuchs-Audio (erstes | Stille | zweites) an der längsten exakten Null-Strecke."""
    x = np.asarray(audio)
    if x.ndim == 1:
        x = x[:, None]
    null = np.all(x == 0.0, axis=1).astype(np.int8)
    kanten = np.diff(np.concatenate([[0], null, [0]]))
    starts, enden = np.flatnonzero(kanten == 1), np.flatnonzero(kanten == -1)
    if starts.size == 0:
        return None
    i = int(np.argmax(enden - starts))
    beste_start, beste_laenge = int(starts[i]), int(enden[i] - starts[i])
    mindest = max(1, int(round(luecke_s * sr)) - 1)
    if beste_laenge < mindest or beste_start <= 0 or beste_start + beste_laenge >= x.shape[0]:
        return None
    return x[:beste_start], x[beste_start + beste_laenge :]


def pruefe_datei(pfad: Path) -> dict[str, Any]:
    daten, _ = sf.read(str(pfad), dtype="float64", always_2d=True)
    sig = rechteck_signatur(daten)
    return {
        "datei": str(pfad),
        "signatur": _runde(sig),
        "zerstoert": ist_zerstoert(sig),
        "uebersteuert": ist_uebersteuert(sig),
    }


def _runde(sig: dict[str, float] | None) -> dict[str, float] | None:
    return None if sig is None else {k: round(v, 4) for k, v in sig.items()}


def pruefe_sitzung(sitzung: Path) -> dict[str, Any]:
    """Prüft jeden Paar-Versuch einer versiegelten Sitzung am gespielten Cache-Audio."""
    schluessel = json.loads((sitzung / "versiegelt" / "schluessel.json").read_text(encoding="utf-8"))
    bloecke: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "n": 0,
            "zerstoert": 0,
            "gesund": 0,
            "unbelegt": 0,
            "uebersteuert": 0,
            "versuche_zerstoert": [],
            "versuche_uebersteuert": [],
        }
    )
    for tid, v in sorted(schluessel.get("versuche", {}).items()):
        if v.get("art") != "paar":
            continue
        block = bloecke[v["block"]]
        block["n"] += 1
        cache = sitzung / "cache" / f"{tid}.wav"
        if not cache.is_file():
            block["unbelegt"] += 1
            logger.warning("Stimuli-Gesundheit: Wiedergabe-WAV fehlt für %s/%s — Versuch unbelegt", sitzung.name, tid)
            continue
        daten, sr = sf.read(str(cache), dtype="float64", always_2d=True)
        haelften = teile_versuch(daten, int(sr))
        if haelften is None:
            block["unbelegt"] += 1
            logger.warning("Stimuli-Gesundheit: Lücke in %s/%s nicht gefunden — Versuch unbelegt", sitzung.name, tid)
            continue
        erst = v.get("erstes", "bestand")
        seiten = {erst: haelften[0], ("kandidat" if erst == "bestand" else "bestand"): haelften[1]}
        befund = {s: rechteck_signatur(a) for s, a in seiten.items()}
        zerstoerte = sorted(s for s, sig in befund.items() if ist_zerstoert(sig))
        if zerstoerte:
            block["zerstoert"] += 1
            block["versuche_zerstoert"].append(
                {"versuch": tid, "seiten": zerstoerte, "signatur": {s: _runde(befund[s]) for s in zerstoerte}}
            )
        else:
            block["gesund"] += 1
            uebersteuerte = sorted(s for s, sig in befund.items() if ist_uebersteuert(sig))
            if uebersteuerte:
                block["uebersteuert"] += 1
                block["versuche_uebersteuert"].append(
                    {"versuch": tid, "seiten": uebersteuerte, "signatur": {s: _runde(befund[s]) for s in uebersteuerte}}
                )
    return {
        "sitzung": sitzung.name,
        "sitzung_id": schluessel.get("sitzung_id"),
        "bloecke": dict(sorted(bloecke.items())),
    }


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    gruppe = ap.add_mutually_exclusive_group(required=True)
    gruppe.add_argument("--sitzung", type=Path, nargs="+", help="Sitzungsordner mit versiegelt/schluessel.json")
    gruppe.add_argument("--dateien", type=Path, nargs="+", help="Einzelne Audiodateien")
    ap.add_argument("--json", type=Path, help="Ergebnis als JSON schreiben")
    args = ap.parse_args(argv)

    if args.sitzung:
        ergebnisse: list[dict[str, Any]] = [pruefe_sitzung(s) for s in args.sitzung]
        n_zerstoert = sum(b["zerstoert"] for e in ergebnisse for b in e["bloecke"].values())
        for e in ergebnisse:
            logger.info("Sitzung %s (%s)", e["sitzung"], e["sitzung_id"])
            for name, b in e["bloecke"].items():
                logger.info(
                    "  %-40s n=%d gesund=%d zerstört=%d unbelegt=%d übersteuert=%d",
                    name,
                    b["n"],
                    b["gesund"],
                    b["zerstoert"],
                    b["unbelegt"],
                    b["uebersteuert"],
                )
    else:
        ergebnisse = [pruefe_datei(p) for p in args.dateien]
        n_zerstoert = sum(1 for e in ergebnisse if e["zerstoert"])
        for e in ergebnisse:
            logger.info("%s %s %s", "ZERSTÖRT" if e["zerstoert"] else "gesund", e["signatur"], e["datei"])

    if args.json:
        args.json.write_text(
            json.dumps(
                {
                    "schema": SCHEMA,
                    "kriterium": {
                        "frac_grenze": FRAC_GRENZE,
                        "plateau_grenze": PLATEAU_GRENZE,
                        "plateau_toleranz": PLATEAU_TOLERANZ,
                        "uebersteuert_plateau_report_only": UEBERSTEUERT_PLATEAU,
                        "crest_grenze": CREST_GRENZE,
                        "median_toleranz": MEDIAN_TOLERANZ,
                    },
                    "ergebnisse": ergebnisse,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    if n_zerstoert:
        logger.warning("Stimuli-Gesundheit: %d zerstörte Stimuli/Versuche gefunden", n_zerstoert)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
