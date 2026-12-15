#!/usr/bin/env python3
"""erstelle_vinylnet_hoerpaare — blinde A/B-Hörpaare für den VinylNet-Retrain (§4, D-K3-178).

Muster: `erstelle_aspade_hoerpaare.py --produktionspfad` (Fahrplan A-1), hier für
den Flag `use_vinylnet_retrain` (D-K3-178, VERDRAHTET 2026-12-12):
A = UV3-Produktionspfad mit Flag AUS (Basis `vinylnet_base_best.pt`),
B = UV3-Produktionspfad mit Flag AN (Retrain `runs/vinylnet/final_infer.pt`).
Maschineller Vorsprung des Retrains: +4,89 dB SI-SDR, Never-worsen auf allen
4 Schweregraden (Gate 2026-11-23) — der Hörbeleg entscheidet den §4-Flip.

Deterministisch (§G5 (copilot-instructions.md)), CPU-only (AURIK_FORCE_CPU=1),
Pegel-Matching p25 (Hörordnung §7), KEIN Flag-Flip. Blind über schluessel.json.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SR_QUELLE = 48000


def _code_rev() -> str:
    try:
        return (
            subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
            ).stdout.strip()
            or "unbekannt"
        )
    except Exception:  # pylint: disable=broad-except
        return "unbekannt"


def _aurik_version() -> str:
    try:
        from backend.core.version import AURIK_VERSION  # pylint: disable=import-outside-toplevel

        return str(AURIK_VERSION)
    except Exception:  # pylint: disable=broad-except
        return "unbekannt"


def _wav_lesen(pfad: Path) -> tuple[int, np.ndarray]:
    daten, sr = sf.read(str(pfad), dtype="float32", always_2d=True)
    mono = np.asarray(daten, dtype=np.float64).mean(axis=1)
    return int(sr), np.asarray(mono, dtype=np.float32)


def _wav_schreiben(pfad: Path, audio: np.ndarray, sr: int) -> None:
    sf.write(str(pfad), np.asarray(audio, dtype=np.float32), sr, subtype="PCM_16")


def _ausgabe_pfad(out: Path, dateiname: str) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    return out / dateiname


def _fenster_schlimmstes(x: np.ndarray, fenster: int, schwelle: float, schritt: int) -> np.ndarray:
    """Deterministisches Worst-Fenster: Argmax der Sample-Anzahl über der Schwelle."""
    anzahl: list[int] = []
    for start in range(0, max(1, len(x) - fenster + 1), schritt):
        anzahl.append(int(np.sum(np.abs(x[start : start + fenster]) >= schwelle)))
    if not anzahl:
        return x[:fenster]
    best = int(np.argmax(anzahl))
    start = best * schritt
    return x[start : start + fenster]


def _p25(x: np.ndarray) -> float:
    return float(np.percentile(np.abs(x), 25))


def _pegel_gematcht(ziel: np.ndarray, quelle: np.ndarray) -> np.ndarray:
    """p25-Pegelmatching der Quelle an das Ziel (Hörordnung §7)."""
    pz, pq = _p25(ziel), _p25(quelle)
    if pq < 1e-9:
        return np.asarray(quelle, dtype=np.float32)
    return np.asarray(quelle * (pz / max(pq, 1e-9)), dtype=np.float32)


def _produktionspfad_lauf(audio: np.ndarray, sr: int, retrain: bool) -> np.ndarray:
    """Echter UV3-Produktionspfad mit use_vinylnet_retrain AUS/AN — kein Plugin-Direktaufruf."""
    import backend.core.music_model_flags as mmf
    from backend.core.unified_restorer_v3 import UnifiedRestorerV3
    from backend.core.watchdog import StallWatchdog

    alt = mmf.use_vinylnet_retrain
    mmf.use_vinylnet_retrain = bool(retrain)
    try:
        with StallWatchdog(budget_s=2700.0, name=f"vinylnet retrain={retrain}"):
            return np.asarray(UnifiedRestorerV3().restore(audio, sample_rate=int(sr)).audio, dtype=np.float32)
    finally:
        mmf.use_vinylnet_retrain = alt


_BASIS_CHECKPOINTS: frozenset[str] = frozenset({"vinylnet_base_best.pt", "vinylnet_small_best.pt", "best_infer.pt"})


def _vinylnet_ladestand() -> str | None:
    """Zuletzt geladener VinylNet-Checkpoint (None = Phase 68 lief in diesem Lauf nicht).

    Beweis-Schritt für die Paar-Validität (Befund 2026-12-15): RAM-Deferrals können
    phase_68 in genau einem der beiden Läufe überspringen — ein solches Fenster
    wäre ein on/off-Vergleich, KEIN Basis/Retrain-Vergleich, und wird verworfen."""
    from plugins.vinylnet_decrackle_plugin import get_vinylnet_decrackle_plugin

    return get_vinylnet_decrackle_plugin().loaded_checkpoint


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Blinde A/B-Hörpaare für den VinylNet-Retrain (D-K3-178)")
    ap.add_argument("--schaden-dir", default=str(Path.home() / "Musik" / "schadens_proben_ganz"))
    ap.add_argument("--ausgang", default=str(ROOT / "study_stimuli" / "hoerproben" / "vinylnet_retrain"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sekunden", type=float, default=10.0)
    ap.add_argument("--paare", type=int, default=6)
    args = ap.parse_args(argv)

    rng = np.random.default_rng(args.seed)
    schaden_dir = Path(args.schaden_dir)
    out = Path(args.ausgang)
    out.mkdir(parents=True, exist_ok=True)
    schluessel: dict[str, str] = {}
    kandidaten = sorted(p for p in schaden_dir.glob("* (vinyl).wav") if p.is_file())
    if len(kandidaten) < args.paare:
        # Vinyl-Rezept hat die Klick-Komponente; Clicks-Rezept ergänzt das Material.
        kandidaten += sorted(p for p in schaden_dir.glob("* (clicks).wav") if p.is_file())
    if len(kandidaten) < args.paare:
        print(f"FEHLER: nur {len(kandidaten)} Vinyl/Clicks-Proben für {args.paare} Paare", file=sys.stderr)
        return 2
    gesehen: set[tuple[str, str]] = set()
    for schaden_pfad in kandidaten:
        if len(schluessel) >= args.paare:
            break
        rezept = schaden_pfad.name.split("(")[-1].split(")")[0].strip()
        stamm = schaden_pfad.stem.split(" (")[0][:50]
        if (stamm, rezept) in gesehen:
            continue
        sr, audio = _wav_lesen(schaden_pfad)
        fenster = int(args.sekunden * sr)
        if len(audio) < fenster:
            continue
        # Worst-Fenster: die klick-dichteste 10-s-Stelle (Schwelle 0,4 — Vinyl-Klicks
        # sind transient, nicht gesättigt wie beim Clipping-Rezept).
        segment = _fenster_schlimmstes(audio, fenster, 0.4, sr // 2)
        basis = _produktionspfad_lauf(segment, sr, retrain=False)
        if _vinylnet_ladestand() not in _BASIS_CHECKPOINTS:
            # Phase 68 lief auf der Basis-Seite nicht (RAM-Deferral o. ä.) —
            # kein valider Basis/Retrain-Vergleich für dieses Fenster.
            continue
        retrain_out = _produktionspfad_lauf(segment, sr, retrain=True)
        if _vinylnet_ladestand() != "final_infer.pt":
            # Retrain-Seite lud nicht den Retrain — Vergleich wäre on/off statt Basis/Retrain.
            continue
        # Gemeinsamer Gain (Befund 2026-12-14): je-Seite-Matching erzeugt einen
        # Gain-Versatz — EIN Faktor, vom Bestand abgeleitet, für beide Seiten.
        _g_v = _p25(segment) / max(_p25(basis), 1e-9)
        basis = basis * _g_v
        retrain_out = retrain_out * _g_v
        if np.array_equal(basis, retrain_out):
            # Flag ohne Wirkung auf diesem Fenster ⇒ kein hörbarer Unterschied zu prüfen.
            continue
        a_ist_retrain = bool(rng.random() < 0.5)
        slug = "".join(c if c.isalnum() else "_" for c in stamm)[:60]
        _wav_schreiben(_ausgabe_pfad(out, f"{slug}_{rezept}_A.wav"), retrain_out if a_ist_retrain else basis, sr)
        _wav_schreiben(_ausgabe_pfad(out, f"{slug}_{rezept}_B.wav"), basis if a_ist_retrain else retrain_out, sr)
        schluessel[f"{slug}_{rezept}"] = "A=retrain" if a_ist_retrain else "A=basis"
        gesehen.add((stamm, rezept))
    if len(schluessel) < args.paare:
        print(f"FEHLER: nur {len(schluessel)} wirksame Paare erzeugt (< {args.paare})", file=sys.stderr)
        return 2
    manifest: dict[str, Any] = {
        "schema": "aurik.hoerpaare/1",
        "zweck": "D-K3-178-Hörpaket: UV3-Produktionspfad use_vinylnet_retrain AUS (Basis) vs. AN (Retrain), blindes A/B",
        "seed": args.seed,
        "paare": len(schluessel),
        "hinweis": "Hör-Entscheidung menschlich (scripts/hoersitzung.py) — kein Flag-Flip.",
        "code_rev": _code_rev(),
        "aurik_version": _aurik_version(),
    }
    _ausgabe_pfad(out, "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    _ausgabe_pfad(out, "schluessel.json").write_text(
        json.dumps(schluessel, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Hörpaare: {len(schluessel)} nach {out} (Schlüssel getrennt in schluessel.json)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
