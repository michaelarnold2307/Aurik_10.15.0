#!/usr/bin/env python3
"""erstelle_klassen_paare — Per-Klassen-Trainingsdaten aus den Schadens-Rezepten.

Trainingsstrategie Stufe 3 (Report
`docs/reports/current/2026-11-13_hoerzentrierte_trainingsstrategie.md`):
Die deterministischen Schadens-Rezepte (`erstelle_schadens_proben.py`) plus
Clean-Originale sind bereits überwachte Reparatur-Paare. Dieses Skript
extrahiert je Defektklasse (DefectScanner-Typ) die Regionen als
schaden/restauriert/clean-Tripel — Grundlage für kleine Per-Klassen-Köpfe
(Priorität = die Q≈0-Klassen der §G13-Erstbelege: compression_artifacts,
dynamic_compression_excess, groove_echo, hum, jitter_artifacts, sibilance,
sticky_shed_residue, tape_head_clog, tape_head_level_dip, transport_bump).

Deterministisch (§G5 (copilot-instructions.md)), CPU-only, sha256_pcm. Kein Flag-Flip.

Ausrichtungs-Vertrag (D-K3-183, SOTA_DEFICIT_REGISTER.md, 2026-12-14): Das
Clean-Original wird auf die Schaden-Rate resampelt und je Region per
Kreuzkorrelation auf die Schaden-Zeitbasis verschoben; jede Zeile trägt
``ausrichtung_schema``/``clean_lag_samples``/``clean_ausricht_r``. Zeilen ohne
diesen Nachweis stammen aus dem Altbestand (44,1-kHz-Quellen ungeresampelt,
Kassetten-FIR-Laufzeit unkompensiert) und taugen nicht als L1-Ziel.

Aufruf:
    python3 -B scripts/erstelle_klassen_paare.py \
        --schaden-dir ~/Musik/schadens_proben_ganz --clean-dir ~/Musik/k398_quellen \
        --out data/klassen_paare
    # Bestand prüfen (report-only):
    python3 -B scripts/erstelle_klassen_paare.py \
        --pruefe-ausrichtung data/klassen_paare/manifest.jsonl --stichprobe 2000 --beleg <json>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys

logger = logging.getLogger(__name__)
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _sha256_pcm(audio: np.ndarray) -> str:
    """Deterministischer PCM-Hash (Repo-Standard, D-K3-88-Lehre: kein WAV-Hash)."""
    h = hashlib.sha256()
    h.update(np.ascontiguousarray(audio, dtype=np.float32).tobytes())
    return h.hexdigest()[:16]


def _pfad_relativ(pfad: Path) -> str:
    """Repo-relativ, wenn möglich — sonst absolut (externe Daten-/tmp-Dirs)."""
    aufgeloest = pfad.resolve()
    try:
        return str(aufgeloest.relative_to(ROOT))
    except ValueError:
        return str(aufgeloest)


def _regions_mergen(regionen: list[dict], merge_gap: int, min_dauer: int) -> list[dict]:
    """Gleiche Klasse mit Gap ≤ merge_gap verschmelzen; unter min_dauer verwerfen.

    Trainingsstrategie-Lektion (2026-11-13): die Roh-Scanner-Regionen sind
    Millisekunden-Fragmente (~10k/Titel) — für Per-Klassen-Köpfe braucht es
    zusammenhängende Regionen mit Mindestdauer.
    """
    verschmolzen: list[dict] = []
    for r in regionen:
        if verschmolzen and verschmolzen[-1]["typ"] == r["typ"] and (r["start"] - verschmolzen[-1]["end"]) <= merge_gap:
            verschmolzen[-1]["end"] = r["end"]
        else:
            verschmolzen.append(dict(r))
    return [r for r in verschmolzen if (r["end"] - r["start"]) >= min_dauer]


def _wav_lesen(pfad: Path) -> tuple[int, np.ndarray]:
    from scipy.io import wavfile

    gelesen = wavfile.read(pfad)
    if not isinstance(gelesen, tuple) or len(gelesen) < 2:  # Bug 12: Index-basiert statt Unpacking
        raise ValueError("wavfile.read() ohne (sr, data)-Tupel")
    sr = int(gelesen[0])
    daten = np.asarray(gelesen[1])
    if np.issubdtype(daten.dtype, np.integer):
        daten = daten.astype(np.float32) / 32768.0
    else:
        daten = daten.astype(np.float32)
    return sr, daten


def _wav_schreiben(pfad: Path, audio: np.ndarray, sr: int) -> None:
    from scipy.io import wavfile

    pfad.parent.mkdir(parents=True, exist_ok=True)
    from backend.core.dsp.powr_dither import quantize_to_int

    wavfile.write(pfad, sr, quantize_to_int(audio, 16, int(sr), seed=42))


AUSRICHTUNG_SCHEMA = "aurik.klassen_paar_ausrichtung/1"


def _auf_rate(audio: np.ndarray, sr_quelle: int, sr_ziel: int) -> np.ndarray:
    """Clean-Quelle auf die Schaden-Rate bringen (D-K3-183, SOTA_DEFICIT_REGISTER.md).

    Befund 2026-12-14: 44,1-kHz-Originale wurden ohne Resampling gegen die
    48-kHz-Schadensfassung geschnitten — die Zeitbasis lief je Sekunde um
    3900 Samples auseinander, das Clean-Ziel war für 59 % der Zeilen fremdes
    Material.
    """
    if sr_quelle == sr_ziel:
        return audio
    from math import gcd

    from scipy.signal import resample_poly

    teiler = gcd(int(sr_ziel), int(sr_quelle))
    return np.asarray(
        resample_poly(audio.astype(np.float64), sr_ziel // teiler, sr_quelle // teiler, axis=0),
        dtype=np.float32,
    )


def _mono(audio: np.ndarray) -> np.ndarray:
    return np.asarray(audio.mean(axis=1) if audio.ndim == 2 else audio, dtype=np.float64)


def _region_ausrichten(
    clean: np.ndarray, schaden: np.ndarray, start: int, ende: int, max_lag: int
) -> tuple[int, float]:
    """Ganzzahligen Versatz des Clean-Ziels gegen die Schaden-Region schätzen.

    Rückgabe ``(lag, r)``: ``schaden[start:ende]`` entspricht
    ``clean[start - lag : ende - lag]``; ``r`` ist die Pearson-Korrelation
    bei diesem Versatz. Gesucht wird nur die POSITIVE Korrelationsspitze —
    Antikorrelation ist keine Ausrichtung. Das Kassetten-Rezept verzögert
    deterministisch um die FIR-Gruppenlaufzeit (65 Taps ⇒ 32 Samples) plus
    Wow ±19 Samples; ohne Ausgleich lernt ein Kopf mit L1-Ziel gegen ein
    versetztes Clean die Stille (D-K3-183, SOTA_DEFICIT_REGISTER.md).
    """
    from scipy.signal import correlate

    s = _mono(schaden[start:ende])
    lo = max(0, start - max_lag)
    hi = min(len(clean), ende + max_lag)
    c = _mono(clean[lo:hi])
    if len(s) < 2 or len(c) < len(s) or float(np.std(s)) < 1e-9:
        return 0, 0.0
    xc = correlate(c, s, mode="valid", method="fft")
    # xc[k] vergleicht clean[lo + k : lo + k + len(s)] mit der Region ⇒ lag = start - (lo + k).
    k = int(np.argmax(xc))
    lag = start - (lo + k)
    c_seg = c[k : k + len(s)]
    if float(np.std(c_seg)) < 1e-9:
        return lag, 0.0
    return lag, float(np.corrcoef(s, c_seg)[0, 1])


def pruefe_ausrichtung(manifest: Path, wurzel: Path, max_zeilen: int | None = None) -> dict:
    """Bestandsmanifest auf Sample-Ausrichtung clean↔schaden prüfen (report-only).

    Je Zeile mit Clean: Versatz und Korrelation innerhalb der gespeicherten
    Region (Suchfenster ± halbe Regionslänge). ``max_zeilen`` zieht eine
    deterministische Stichprobe (Seed 42, §G5 (copilot-instructions.md)).
    """
    zeilen = [json.loads(z) for z in manifest.read_text(encoding="utf-8").splitlines() if z.strip()]
    mit_clean = [z for z in zeilen if z.get("clean")]
    if max_zeilen is not None and len(mit_clean) > max_zeilen:
        wahl = np.random.default_rng(42).choice(len(mit_clean), size=max_zeilen, replace=False)
        mit_clean = [mit_clean[int(i)] for i in sorted(wahl)]
    gruppen: dict[str, dict] = {}
    for z in mit_clean:
        _, schaden = _wav_lesen(wurzel / z["schaden"])
        _, clean = _wav_lesen(wurzel / z["clean"])
        n = min(len(schaden), len(clean))
        lag, r = _region_ausrichten(clean[:n], schaden[:n], n // 4, n - n // 4, n // 4)
        g = gruppen.setdefault(
            f"{z['titel']} ({z['rezept']})",
            {"n": 0, "lag0": 0, "r_lag0": [], "r_best": [], "lags": [], "mit_nachweis": 0},
        )
        g["n"] += 1
        g["lags"].append(lag)
        g["r_best"].append(r)
        g["lag0"] += int(lag == 0)
        g["mit_nachweis"] += int(z.get("ausrichtung_schema") == AUSRICHTUNG_SCHEMA)
        m = n // 4
        a, b = _mono(schaden[m : n - m]), _mono(clean[m : n - m])
        g["r_lag0"].append(float(np.corrcoef(a, b)[0, 1]) if np.std(a) > 1e-9 and np.std(b) > 1e-9 else 0.0)
    bericht: dict = {"schema": AUSRICHTUNG_SCHEMA, "manifest": _pfad_relativ(manifest), "gruppen": {}}
    for name, g in sorted(gruppen.items()):
        bericht["gruppen"][name] = {
            "n": g["n"],
            "anteil_lag0": round(g["lag0"] / g["n"], 4),
            "median_abs_lag": float(np.median(np.abs(g["lags"]))),
            "median_r_lag0": round(float(np.median(g["r_lag0"])), 4),
            "median_r_best": round(float(np.median(g["r_best"])), 4),
            "mit_ausrichtungsnachweis": g["mit_nachweis"],
        }
    bericht["n_zeilen_geprueft"] = len(mit_clean)
    bericht["n_zeilen_gesamt"] = len(zeilen)
    return bericht


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Per-Klassen-Trainingspaare aus den Schadens-Rezepten")
    ap.add_argument("--schaden-dir", default=None)
    ap.add_argument("--clean-dir", default=None)
    ap.add_argument("--out", default=str(ROOT / "data" / "klassen_paare"))
    ap.add_argument("--rezepte", default="clipping,kassette")
    ap.add_argument("--merge-gap-s", type=float, default=0.25, help="Gleiche Klasse mit Gap ≤ s verschmelzen")
    ap.add_argument("--min-dauer-ms", type=int, default=50, help="Mindestdauer einer Region (ms)")
    ap.add_argument(
        "--ausricht-max-ms",
        type=float,
        default=5.0,
        help="Suchfenster des Clean-Versatzes (ms); Kassette: FIR-Laufzeit 32 + Wow ±19 Samples",
    )
    ap.add_argument(
        "--pruefe-ausrichtung",
        default=None,
        help="Nur prüfen: Bestandsmanifest auf clean↔schaden-Ausrichtung messen (report-only)",
    )
    ap.add_argument("--stichprobe", type=int, default=None, help="Prüfmodus: deterministische Stichprobe (Seed 42)")
    ap.add_argument("--beleg", default=None, help="Prüfmodus: Bericht als JSON schreiben")
    args = ap.parse_args(argv)

    # §P1-Fix (B4, 2026-12-27): maschinenspezifische Defaults entfernt —
    # Verzeichnisse muessen explizit angegeben und existieren (Evidenz-Pflicht).
    _pfad_checks = []
    _pfad_checks.append(("--schaden-dir", args.schaden_dir))
    _pfad_checks.append(("--clean-dir", args.clean_dir))
    for _name, _pfad in _pfad_checks:
        if _pfad is None or not Path(_pfad).is_dir():
            logger.error(
                "FEHLER: %s nicht gefunden oder kein Verzeichnis: %s — bitte explizit angeben (Evidenz-Pflicht)",
                _name,
                _pfad,
            )
            return 2

    if args.pruefe_ausrichtung:
        mpfad = Path(args.pruefe_ausrichtung)
        bericht = pruefe_ausrichtung(mpfad, mpfad.resolve().parent.parent.parent, args.stichprobe)
        text = json.dumps(bericht, ensure_ascii=False, indent=2)
        if args.beleg:
            Path(args.beleg).write_text(text + "\n", encoding="utf-8")
        print(text)
        return 0

    from backend.core.defect_scanner import DefectScanner
    from backend.core.dsp.defekt_delta import regionen_aus_defekt_scores

    schaden_dir = Path(args.schaden_dir)
    clean_dir = Path(args.clean_dir)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    rezepte = tuple(r.strip() for r in args.rezepte.split(",") if r.strip())
    manifest_pfad = out / "manifest.jsonl"
    # Deterministische Neugenerierung: Altbestand entfernen (keine Stale-WAVs).
    for kind in out.glob("*"):
        if kind.is_dir():
            import shutil

            shutil.rmtree(kind)
        elif kind.name != "manifest.jsonl":
            kind.unlink()
    zeilen: list[str] = []
    klassen_zaehler: dict[str, int] = {}

    for schaden_pfad in sorted(schaden_dir.glob("*.wav")):
        name = schaden_pfad.name
        if "_restauriert" in name:
            continue
        rezept = next((r for r in rezepte if f"({r})" in name), None)
        if rezept is None:
            continue
        base = name[: -len(f" ({rezept}).wav")]
        rest_pfad = schaden_dir / f"{base} ({rezept})_restauriert.wav"
        if not rest_pfad.exists():
            print(f"ÜBERSPRUNGEN (kein _restauriert): {name}", file=sys.stderr)
            continue
        schluessel = base.split(" (")[0] if " (" in base else base
        clean_kandidaten = [p for p in clean_dir.glob("*.wav") if schluessel in p.name and "original" in p.name.lower()]
        clean_pfad = clean_kandidaten[0] if clean_kandidaten else None

        sr_d, audio_schaden = _wav_lesen(schaden_pfad)
        sr_r, audio_rest = _wav_lesen(rest_pfad)
        audio_clean = None
        sr_c = None
        if clean_pfad is not None:
            sr_c, audio_clean_roh = _wav_lesen(clean_pfad)
            audio_clean_roh = _auf_rate(audio_clean_roh, int(sr_c), int(sr_d))
            n = min(audio_schaden.shape[0], audio_clean_roh.shape[0])
            # Offset-0-Annahme der Rezept-Erzeugung (volle Titel ab Start); der
            # lokale Versatz je Region wird unten gemessen und ausgeglichen.
            audio_clean = audio_clean_roh[:n]
            audio_schaden = audio_schaden[:n]
            audio_rest = audio_rest[:n]
        max_lag = int(args.ausricht_max_ms / 1000.0 * sr_d)

        scan = DefectScanner().scan(audio_schaden, sample_rate=int(sr_d))
        regionen = _regions_mergen(
            regionen_aus_defekt_scores(scan.scores, int(sr_d)),
            merge_gap=int(args.merge_gap_s * sr_d),
            min_dauer=int(args.min_dauer_ms / 1000.0 * sr_d),
        )
        slug_titel = "".join(c if c.isalnum() else "_" for c in base)

        for region in regionen:
            start, ende = int(region["start"]), int(region["end"])
            start = max(0, min(start, audio_schaden.shape[0] - 1))
            ende = max(start + 1, min(ende, audio_schaden.shape[0]))
            klasse = str(region.get("typ", "unbekannt"))
            klassen_zaehler[klasse] = klassen_zaehler.get(klasse, 0) + 1
            slug = f"{slug_titel}_{start}_{ende}"
            kdir = out / klasse
            p_schaden = kdir / f"{slug}_schaden.wav"
            p_rest = kdir / f"{slug}_restauriert.wav"
            p_clean = kdir / f"{slug}_clean.wav"
            _wav_schreiben(p_schaden, audio_schaden[start:ende], int(sr_d))
            _wav_schreiben(p_rest, audio_rest[start:ende], int(sr_r))
            eintrag: dict = {
                "klasse": klasse,
                "titel": base,
                "rezept": rezept,
                "start": start,
                "end": ende,
                "schaden": _pfad_relativ(p_schaden),
                "restauriert": _pfad_relativ(p_rest),
                "clean": None,
                "sha256_pcm_schaden": _sha256_pcm(audio_schaden[start:ende]),
            }
            if audio_clean is not None:
                lag, r = _region_ausrichten(audio_clean, audio_schaden, start, ende, max_lag)
                c_start, c_ende = start - lag, ende - lag
                clean_region = audio_clean[max(0, c_start) : max(0, c_ende)]
                if clean_region.shape[0] != ende - start:
                    lag, r = 0, 0.0
                    clean_region = audio_clean[start:ende]
                _wav_schreiben(p_clean, clean_region, int(sr_d))
                eintrag["clean"] = _pfad_relativ(p_clean)
                eintrag["sha256_pcm_clean"] = _sha256_pcm(clean_region)
                eintrag["ausrichtung_schema"] = AUSRICHTUNG_SCHEMA
                eintrag["clean_lag_samples"] = int(lag)
                eintrag["clean_ausricht_r"] = round(float(r), 4)
                eintrag["clean_sr_quelle"] = int(sr_c) if sr_c is not None else int(sr_d)
            zeilen.append(json.dumps(eintrag, ensure_ascii=False))

    manifest_pfad.write_text("\n".join(zeilen) + ("\n" if zeilen else ""), encoding="utf-8")
    print(f"Manifest: {manifest_pfad} ({len(zeilen)} Regionen)")
    print("Klassen-Bilanz (sortiert):")
    for klasse, anzahl in sorted(klassen_zaehler.items(), key=lambda kv: -kv[1]):
        print(f"  {klasse}: {anzahl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
