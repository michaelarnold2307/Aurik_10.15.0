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

Pegel-Loch (2026-12-16, Hörsitzung b50c8cd3280c „Rechtecksignal“): Kandidat
liegt in einem 0,25-s-Musikfenster (Median der 10-ms-Frames, nach Abzug des
Median-Pegelversatzes) mehr als 6 dB unter dem Bestand — ein anhaltender
Musik-Aussetzer. Grenze und Messung kommen aus dem Produktions-Guard der
Witness-Köpfe (``witness_detektor.energie_plausibel``/``tiefstes_pegel_loch_db``):
ein solches Witness-Paar zeigt einen Kandidaten, den der Produktionspfad
verwirft, und ist kein Flag-Vergleich (Hörordnung §8d.1). Gemessen: legitime
Reparaturen ≥ −4,9 dB, Witness-Gegenproben vom 09.12. −17…−42 dB, wow −8…−12 dB.
Für Nicht-Witness-Blöcke ist der Befund report-only (Dereverb entfernt
Nachhallfahnen legitim, gemessen −6,6 dB).

Schmalband-Artefakt (2026-12-19, D-K3-113 Folge-Schritt ②, kalibriert auf den
114 Paaren der Sitzung b50c8cd3280c + synthetischem Buzz): ein stationärer
Schmalband-Ton im Reparatur-Delta (Kandidat − Bestand), der im Bestand KEIN
Gegenstück hat — die gebuchte 0,35-Ton-Dominanz-Schwelle war durch die
Messung 2026-12-19 widerlegt (Musik ist tonal: ≥ 0,35 auf 108/114 Reparatur-
UND 107/114 Bestand-Hälften). Kalibrierte Kriterien (Beleg
``docs/reports/current/2026-12-19_spektral_arm_kalibrierung.md``): Anteil der
Fenster, deren lautester Bin im Modus-Bin (±2) liegt ≥ 0,8; Median der
Modus-Bin-Energieanteile im Delta ≥ 0,25; Bestand-Anteil am selben Bin ≤ 0,10
(darüber = vorhandener Ton, dessen Entfernung legitim ist — Hum-Fall).
Fail-closed nur für witness_*-Blöcke (D-K3-180-Muster), sonst report-only.

Kontext-Grenze: Mittlere Übersteuerung (Plateau 0,1–0,3) ist ohne Rezept-Kontext
nicht von einem gewollten Clip-Defekt zu trennen. Sie wird am Erzeuger
abgefangen (`erstelle_schadens_proben._warne_uebersteuerung`, D-K3-181), nicht hier.
Der Bericht weist sie report-only als „übersteuert“ aus (Plateau > 0,05 ∧ Crest < 2);
für Nicht-Clip-Blöcke ist ein solcher Versuch nicht entscheidungsreif.

Modi:
- ``--sitzung DIR`` prüft je Versuch das tatsächlich gespielte Cache-Audio
  (erstes | Lücke | zweites) und ordnet die Hälften Bestand/Kandidat zu.
- ``--dateien ...`` prüft beliebige WAV-Dateien.

Exit 0 = alle gesund, 3 = mindestens ein zerstörter Stimulus oder ein Witness-Pegel-Loch.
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

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.core.dsp.witness_detektor import ENERGIE_FAKTOR, tiefstes_pegel_loch_db

logger = logging.getLogger(__name__)

SCHEMA = "aurik.stimuli_gesundheit/3"
FRAC_GRENZE = 0.3
CREST_GRENZE = 2.0
MEDIAN_TOLERANZ = 0.01
PLATEAU_GRENZE = 0.3
PLATEAU_TOLERANZ = 1e-3
UEBERSTEUERT_PLATEAU = 0.05
DECKE_GRENZE = 0.05  # int16-Cast-Bug pinnt Samples auf ±1,0; komprimiertes Material: 0,0000
HOERBAR_MIN = 1e-4
LUECKE_S = 0.8  # GAP_S in scripts/hoersitzung.py
PEGEL_LOCH_GRENZE_DB = float(20.0 * np.log10(ENERGIE_FAKTOR))  # −6,02 dB, eine Quelle mit dem Produktions-Guard

# Schmalband-Arm (D-K3-113 Folge-Schritt ②, kalibriert 2026-12-19):
SCHMALBAND_NFFT = 4096
SCHMALBAND_HOP = 1024
SCHMALBAND_F_LO = 30.0  # DC-/Drift-Bins ausschließen (DC-Bin-Falle der Ton-Dominanz-Messung)
SCHMALBAND_F_HI = 8000.0
SCHMALBAND_STATIONAER = 0.8  # Anteil der Fenster, deren lautester Bin im Modus-Bin (±2) liegt
SCHMALBAND_DOMINANZ = 0.25  # Median der Modus-Bin-Energieanteile im Reparatur-Delta
SCHMALBAND_BESTAND_MAX = 0.10  # Bestand-Anteil am selben Bin — darüber = vorhandener Ton (Entfernung legitim)


def rechteck_signatur(audio: np.ndarray) -> dict[str, float] | None:
    """Liefert {'frac', 'plateau', 'crest', 'decke'} für ein Mono-/Mehrkanal-Signal (N, C) bzw. (N,).

    None, wenn kein hörbares Sample vorhanden ist.
    ``decke`` = Anteil der hörbaren Samples mit |x| ≥ 0,999 — die Signatur des
    int16→float-Cast-Bugs (2026-12-14-Befund: 99,7 % auf ±1). Legitimes
    komprimiertes Material (niedriger Crest, hoher Median-Anteil) hat decke
    ≈ 0 und darf NICHT als Rechteck zählen (D-K4-Kompressions-Kanäle-Befund
    2026-12-16).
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
    decke = float(np.mean(hoerbar >= 0.999))
    crest = float(spitze / (np.sqrt(np.mean(np.square(x))) + 1e-12))
    return {"frac": frac, "plateau": plateau, "crest": crest, "decke": decke}


def ist_zerstoert(signatur: dict[str, float] | None) -> bool:
    if signatur is None:
        return False
    if signatur["crest"] >= CREST_GRENZE:
        return False
    # Rechteck-Arm (int16-Cast-Bug, D-K3-180): Median-Häufung UND die Decken-
    # Signatur (±1,0-Pinning) — komprimiertes Material hat decke ≈ 0 und bleibt
    # gesund (D-K4-Kompressions-Kanäle-Befund 2026-12-16). Dauer-Clip-Arm
    # (D-K3-181, raum): Peak-Plateau unverändert.
    rechteck = signatur["frac"] > FRAC_GRENZE and signatur.get("decke", 0.0) > DECKE_GRENZE
    return rechteck or signatur.get("plateau", 0.0) > PLATEAU_GRENZE


def ist_uebersteuert(signatur: dict[str, float] | None) -> bool:
    """Report-only: hörbarer Clip-Anteil ohne Zerstörungs-Signatur (Kontext prüfen, D-K3-181)."""
    if signatur is None or ist_zerstoert(signatur):
        return False
    return signatur["crest"] < CREST_GRENZE and signatur.get("plateau", 0.0) > UEBERSTEUERT_PLATEAU


def pegel_loch_db(bestand: np.ndarray, kandidat: np.ndarray, sr: int) -> float | None:
    """Tiefster lokaler Pegel-Abfall des Kandidaten gegenüber dem Bestand (dB, Median-Versatz abgezogen)."""
    return tiefstes_pegel_loch_db(bestand, kandidat, int(sr), gain_angleich=True)


def hat_pegel_loch(loch_db: float | None) -> bool:
    return loch_db is not None and loch_db < PEGEL_LOCH_GRENZE_DB


def _schmalband_fenster(x: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Je Fenster: Index und Energieanteil des lautesten Bands (F_LO…F_HI) plus alle normierten Bins."""
    x = np.asarray(x, dtype=np.float64).reshape(-1)
    window = np.hanning(SCHMALBAND_NFFT)
    freqs = np.fft.rfftfreq(SCHMALBAND_NFFT, 1.0 / float(sr))
    band = (freqs >= SCHMALBAND_F_LO) & (freqs <= SCHMALBAND_F_HI)
    ks: list[int] = []
    ss: list[float] = []
    anteile: list[np.ndarray] = []
    for start in range(0, max(1, x.shape[0] - SCHMALBAND_NFFT + 1), SCHMALBAND_HOP):
        seg = x[start : start + SCHMALBAND_NFFT]
        if seg.shape[0] < SCHMALBAND_NFFT:
            seg = np.pad(seg, (0, SCHMALBAND_NFFT - seg.shape[0]))
        e = np.square(np.abs(np.fft.rfft(seg * window)))
        gesamt = float(np.sum(e))
        if gesamt <= 1e-20:
            continue
        e2 = e * band
        k_idx = int(np.argmax(e2))
        ks.append(k_idx)
        ss.append(float(e2[k_idx] / gesamt))
        anteile.append(e / gesamt)
    return np.array(ks), np.array(ss), np.array(anteile), freqs


def schmalband_artefakt(bestand: np.ndarray, kandidat: np.ndarray, sr: int) -> dict[str, float] | None:
    """Stationärer Schmalband-Ton im Reparatur-Delta ohne Bestand-Gegenstück.

    Kriterien (kalibriert 2026-12-19, Beleg docs/reports/current/2026-12-19_spektral_arm_kalibrierung.md):
    - f_anteil: Anteil der Fenster, deren lautestes Band-Bin im Modus-Bin (±2) liegt;
    - s_med: Median der Energieanteile des Modus-Bins im Delta;
    - bestand_anteil: Median des Bestand-Anteils am selben Bin (vorhandener Ton ⇒ Entfernung legitim).
    None, wenn Formen abweichen oder kein Fenster messbar ist (z. B. Kandidat == Bestand).
    """
    b = np.asarray(bestand, dtype=np.float64)
    k = np.asarray(kandidat, dtype=np.float64)
    if b.shape != k.shape:
        return None
    if b.ndim == 2:
        b = b.mean(axis=1)
        k = k.mean(axis=1)
    b = np.nan_to_num(b, nan=0.0, posinf=0.0, neginf=0.0)
    k = np.nan_to_num(k, nan=0.0, posinf=0.0, neginf=0.0)
    n = min(b.shape[0], k.shape[0])
    ks_d, ss_d, _, freqs = _schmalband_fenster(k[:n] - b[:n], int(sr))
    if ks_d.size == 0:
        return None
    mode_k = int(np.argmax(np.bincount(ks_d)))
    maske = np.abs(ks_d - mode_k) <= 2
    f_anteil = float(np.mean(maske))
    s_med = float(np.median(ss_d[maske]))
    _, _, anteile_b, _ = _schmalband_fenster(b[:n], int(sr))
    bestand_anteil = float(np.median(anteile_b[:, mode_k])) if anteile_b.size else 0.0
    return {
        "f_anteil": round(f_anteil, 4),
        "s_med": round(s_med, 4),
        "f_hz": round(float(freqs[mode_k]), 1),
        "bestand_anteil": round(bestand_anteil, 4),
        "n_fenster": int(ks_d.size),
    }


def hat_schmalband_artefakt(artefakt: dict[str, float] | None) -> bool:
    if artefakt is None:
        return False
    return (
        artefakt["f_anteil"] >= SCHMALBAND_STATIONAER
        and artefakt["s_med"] >= SCHMALBAND_DOMINANZ
        and artefakt["bestand_anteil"] <= SCHMALBAND_BESTAND_MAX
    )


def ist_witness_block(block: str) -> bool:
    return str(block).startswith("witness_")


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
            "pegel_loch": 0,
            "schmalband": 0,
            "versuche_zerstoert": [],
            "versuche_uebersteuert": [],
            "versuche_pegel_loch": [],
            "versuche_schmalband": [],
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
        loch = (
            pegel_loch_db(seiten["bestand"], seiten["kandidat"], int(sr))
            if seiten["bestand"].shape == seiten["kandidat"].shape
            else None
        )
        if loch is not None and hat_pegel_loch(loch):
            block["pegel_loch"] += 1
            block["versuche_pegel_loch"].append(
                {"versuch": tid, "loch_db": round(float(loch), 2), "fail_closed": ist_witness_block(v["block"])}
            )
        artef = schmalband_artefakt(seiten["bestand"], seiten["kandidat"], int(sr))
        if artef is not None and hat_schmalband_artefakt(artef):
            block["schmalband"] += 1
            block["versuche_schmalband"].append(
                {"versuch": tid, "artefakt": artef, "fail_closed": ist_witness_block(v["block"])}
            )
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
        n_loch = sum(b["pegel_loch"] for e in ergebnisse for name, b in e["bloecke"].items() if ist_witness_block(name))
        n_schmalband = sum(
            b["schmalband"] for e in ergebnisse for name, b in e["bloecke"].items() if ist_witness_block(name)
        )
        for e in ergebnisse:
            logger.info("Sitzung %s (%s)", e["sitzung"], e["sitzung_id"])
            for name, b in e["bloecke"].items():
                logger.info(
                    "  %-40s n=%d gesund=%d zerstört=%d unbelegt=%d übersteuert=%d pegel_loch=%d schmalband=%d",
                    name,
                    b["n"],
                    b["gesund"],
                    b["zerstoert"],
                    b["unbelegt"],
                    b["uebersteuert"],
                    b["pegel_loch"],
                    b["schmalband"],
                )
    else:
        ergebnisse = [pruefe_datei(p) for p in args.dateien]
        n_zerstoert = sum(1 for e in ergebnisse if e["zerstoert"])
        n_loch = 0
        n_schmalband = 0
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
                        "pegel_loch_grenze_db": round(PEGEL_LOCH_GRENZE_DB, 2),
                        "pegel_loch_fail_closed": "witness_*-Blöcke",
                        "schmalband_stationaer": SCHMALBAND_STATIONAER,
                        "schmalband_dominanz": SCHMALBAND_DOMINANZ,
                        "schmalband_bestand_max": SCHMALBAND_BESTAND_MAX,
                        "schmalband_f_bereich_hz": [SCHMALBAND_F_LO, SCHMALBAND_F_HI],
                        "schmalband_fail_closed": "witness_*-Blöcke",
                    },
                    "ergebnisse": ergebnisse,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
    if n_zerstoert or n_loch or n_schmalband:
        logger.warning(
            "Stimuli-Gesundheit: %d zerstörte Stimuli/Versuche, %d Witness-Versuche mit Pegel-Loch, "
            "%d Witness-Versuche mit Schmalband-Artefakt",
            n_zerstoert,
            n_loch,
            n_schmalband,
        )
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
