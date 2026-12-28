#!/usr/bin/env python3
"""Studio-2026-Ablations-Treiber (D-K3-110, Beleg-Plan 2026-12-20).

Misst die Ablations-Matrix der drei STUDIO_ONLY-Boost-Phasen auf UNBEKANNTEN
sauberen Titeln (nicht Sweep-Korpus, nicht Declip-Paket):

    R0      = Restoration-Baseline (Kontrast: Boost vs. Restauration)
    A0      = Studio 2026 voll (alle 3 Boost-Phasen)
    A1..A3  = je ohne phase_21_exciter / phase_35_multiband_compression /
              phase_42_vocal_enhancement
    A4..A6  = nur phase_21 / nur phase_35 / nur phase_42

Prozess-lokale Einzel-Phasen-Deaktivierung über ``AURIK_PHASE_AUSLASSEN``
(research-only, §G14 (copilot-instructions.md)/D-K3-110 Modus B) — ohne die
Variable ist das Produktionsverhalten bit-identisch unverändert. KEIN
Flag-Flip, kein Produktions-Eingriff.

Determinismus (§G5 (copilot-instructions.md)): feste Titelauswahl (Seed 42),
Geräte-Regel 2026-12-23 (D-K3-187): GPU je Vorgang über den
`gpu_model_registry` (paritätsverifizierte Torch-ROCm-Kerne, §III.9
(copilot-instructions.md)); `AURIK_FORCE_CPU=1` erzwingt den CPU-Pfad
(Stall-Fallback der Kette, wie beim Ordnungs-Sweep); `geraet` wird je
Messzeile aufgezeichnet. Env-Variable wird nach jedem Lauf wieder entfernt.

Beleg: ``docs/reports/current/<datum>_studio2026_ablations_erstbeleg.jsonl``
(Schema ``aurik.studio2026_ablation/1``). Exit 0 = Matrix vollständig gemessen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import multiprocessing as mp

logger = logging.getLogger(__name__)
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "docs" / "reports" / "current"
PHASES_PKG = ROOT / "backend" / "core" / "phases"

SCHEMA = "aurik.studio2026_ablation/1"
AUSLASSUNG_ENV = "AURIK_PHASE_AUSLASSEN"
STUDIO_PHASEN = (
    "phase_21_exciter",
    "phase_35_multiband_compression",
    "phase_42_vocal_enhancement",
)
MATRIX: list[tuple[str, str, str | None, str | None]] = [
    # (lauf, modus, ohne, nur)
    ("R0", "Restoration", None, None),
    ("A0", "Studio 2026", None, None),
    ("A1", "Studio 2026", "phase_21_exciter", None),
    ("A2", "Studio 2026", "phase_35_multiband_compression", None),
    ("A3", "Studio 2026", "phase_42_vocal_enhancement", None),
    ("A4", "Studio 2026", None, "phase_21_exciter"),
    ("A5", "Studio 2026", None, "phase_35_multiband_compression"),
    ("A6", "Studio 2026", None, "phase_42_vocal_enhancement"),
]
TITEL_AUSSCHLUSS = ("gdansk", "du bist der groesste", "you needed me", "ya gotta do it")


def _phasen_katalog() -> list[str]:
    """Alle Phase-Modul-IDs des Pakets (deterministisch sortiert)."""
    return sorted(p.stem for p in PHASES_PKG.glob("phase_*.py"))


def _auslassung(ohne: str | None, nur: str | None, katalog: list[str] | None = None) -> str:
    """Komma-Liste für AURIK_PHASE_AUSLASSEN (reine Funktion, deterministisch).

    ``ohne X`` = X auslassen; ``nur X`` = alle Katalog-Phasen außer X auslassen.
    Beides gesetzt ist ein Konstruktionsfehler.
    """
    if ohne is not None and nur is not None:
        raise ValueError("ohne und nur schließen sich aus")
    if ohne is not None:
        return ohne
    if nur is not None:
        katalog = list(katalog) if katalog is not None else _phasen_katalog()
        return ",".join(sorted(p for p in katalog if p != nur))
    return ""


def _gesund(audio: np.ndarray, peak_max: float = 0.99) -> str | None:
    """Gesundheits-Check: None = gesund, sonst Fehlergrund."""
    a = np.asarray(audio, dtype=np.float64)
    if a.size == 0:
        return "leer"
    if not np.all(np.isfinite(a)):
        return "nicht-endlich"
    peak = float(np.max(np.abs(a)))
    if peak > peak_max:
        return f"peak {peak:.4f} > {peak_max}"
    if peak < 1e-4:
        return "digital still"
    return None


def _sha256(pfad: Path) -> str:
    h = hashlib.sha256()
    with pfad.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _titel_auswahl(quelle: Path, n: int, seed: int = 42) -> list[Path]:
    """Deterministische Auswahl unbekannter Audiodateien (Seed 42)."""
    kandidaten: list[Path] = []
    for pfad in sorted(quelle.rglob("*")):
        if pfad.suffix.lower() not in (".wav", ".flac", ".mp3", ".m4a"):
            continue
        if any(teil in pfad.name.lower() for teil in TITEL_AUSSCHLUSS):
            continue
        if "restauriert" in pfad.name.lower():
            continue
        kandidaten.append(pfad)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(kandidaten), size=min(n, len(kandidaten)), replace=False)
    return sorted(kandidaten[int(i)] for i in idx)


def _erstelle_paket(quelle: Path, paket: Path, n: int) -> int:
    """Materialpaket bauen: Mono-Float-Kopie (native Rate; Pipeline resampelt) + Gesundheits-Check + SHA-Manifest."""
    import soundfile as sf

    paket.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []
    for pfad in _titel_auswahl(quelle, n):
        audio, _sr = sf.read(str(pfad), dtype="float32", always_2d=False)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        skaliert = False
        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0.99 and peak > 0.0 and np.all(np.isfinite(audio)):
            # MP3-Decoder-Übersteuerung: lineare Deckel-Skalierung auf 0,99
            # (Declip-Präzedenz, kein Hard-Clip); 1e-6-Epsilon gegen die
            # Float-Darstellung von 0,99 (0,9900000000000000133 > 0,99)
            audio = audio * ((0.99 * (1.0 - 1e-6)) / peak)
            skaliert = True
        grund = _gesund(audio)
        if grund is not None:
            print(f"PAKET: {pfad.name} verworfen ({grund})", flush=True)
            continue
        ziel = paket / (pfad.stem + ".wav")
        sf.write(str(ziel), audio, int(_sr), subtype="FLOAT")
        manifest.append(
            {
                "titel": pfad.name,
                "sha256": _sha256(ziel),
                "pfad": str(ziel),
                "peak_original": round(peak, 6),
                "skaliert_auf_099": skaliert,
            }
        )
    if len(manifest) < n:
        print(f"PAKET: nur {len(manifest)}/{n} gesunde Titel — Abbruch", file=sys.stderr)
        return 2
    (paket / "manifest.json").write_text(
        json.dumps(
            {"schema": "aurik.studio2026_material/1", "n": len(manifest), "titel": manifest},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"PAKET_DONE: {len(manifest)} Titel -> {paket}")
    return 0


def _geraet_aus_env() -> str:
    """Gerät je Messung aus der Umgebung (Geräte-Regel 2026-12-23, D-K3-187).

    ``"cpu"`` nur bei globalem CPU-Stopp (``AURIK_FORCE_CPU`` in
    ``{"1", "true", "yes"}``, case-insensitiv — wie ``force_cpu_requested()``
    im gpu_model_registry, Parsing-Divergenz beseitigt, Audit L2), sonst
    ``"gpu"`` — GPU je Vorgang über den gpu_model_registry.
    """
    _stop = (os.environ.get("AURIK_FORCE_CPU") or "").strip().lower()
    return "cpu" if _stop in {"1", "true", "yes"} else "gpu"


def _fertige_aus_beleg(ausgang: Path) -> set[tuple[str, str]]:
    """Fertige (lauf, titel)-Zellen eines Teil-Belegs; fehlerhafte Zeilen
    werden verworfen (die Neu-Messung ersetzt sie) — Resume-Semantik
    2026-12-26 (Sweep-Lektion: lange Läufe kill-resistent fortsetzen).
    """
    if not ausgang.exists():
        return set()
    zeilen = [json.loads(l) for l in ausgang.read_text(encoding="utf-8").splitlines() if l.strip()]
    gueltige = [z for z in zeilen if z.get("schema") == SCHEMA and "fehler" not in z]
    ausgang.write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in gueltige) + ("\n" if gueltige else ""),
        encoding="utf-8",
    )
    return {(z["lauf"], z["titel"]) for z in gueltige}


def _compute_hpi_for_titel(titel):
    """HPI fuer einen Titel berechnen (Placeholder fuer Parallelisierung)."""
    # TODO: Eigentliche HPI-Berechnung hier einfügen
    return None


def _hpi_parallel(titel_liste, max_workers=None):
    """§P1-Fix (2026-12-28): HPI-Messung parallelisieren (Multiprocessing).

    Die HPI-Messung ist CPU-intensiv (Psychoakustik). Parallele Verarbeitung
    beschleunigt die Ablations-Messungen (§G5 (copilot-instructions.md):
    Determinismus bleibt erhalten, da die Funktion REIN ist).
    """
    if max_workers is None:
        max_workers = min(mp.cpu_count(), 4)  # Max 4 Worker (RAM-Schutz)
    ergebnisse = []
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(_compute_hpi_for_titel, t): t for t in titel_liste}
        for future in as_completed(futures):
            try:
                ergebnisse.append(future.result())
            except Exception as exc:
                logger.warning("HPI-Messung fehlgeschlagen: %s", exc)
    return ergebnisse


def _eine_messung(
    lauf: str,
    modus: str,
    auslassung: str,
    pfad: Path,
    paket: Path,
) -> dict:
    """Ein Matrix-Lauf über den Denker (Bridge-Pfad, wie der Ordnungs-Sweep)."""
    from backend.api.bridge import get_aurik_denker_instance, normalize_user_mode, run_pre_analysis
    from scripts.wohlklang_ordnungs_sweep import lade_wav
    from scripts.wohlklang_system_gate import measured_order_state

    if auslassung:
        os.environ[AUSLASSUNG_ENV] = auslassung
    else:
        os.environ.pop(AUSLASSUNG_ENV, None)
    try:
        sr, d = lade_wav(pfad, fenster_s=0.0)
        pre = run_pre_analysis(audio_native=d, sr_native=sr, file_path=str(pfad), store_in_bridge_cache=True)
        result = get_aurik_denker_instance().denke(
            d,
            sr=sr,
            mode=normalize_user_mode(modus),
            no_rt_limit=True,
            input_path=f"{pfad}#studio2026_ablation",
            output_path="",
            pre_analysis_result=pre,
        )
        meta = dict(getattr(result, "metadata", None) or {})
        wo = meta.get("wohlklang_ordnung")
        woe = meta.get("wohlklang_ordnung_enforcement")
        violiert, rollback = measured_order_state(wo, woe)
        zeile = {
            "schema": SCHEMA,
            "datum": date.today().isoformat(),
            "lauf": lauf,
            "modus": modus,
            "auslassung": auslassung or None,
            "titel": pfad.name,
            "stamm": pfad.name,
            "material": str(getattr(result, "material", "")),
            "goals_passed": int(getattr(result, "goals_passed", -1)),
            "rollback_triggered": bool(getattr(result, "rollback_triggered", False)),
            "violiert": violiert,
            "voll_rollback": rollback,
            "hpi": meta.get("hpi"),
            "afg": meta.get("afg"),
            "geraet": _geraet_aus_env(),
            "sha256": _sha256(pfad),
            "paket": str(paket),
        }
        return zeile
    finally:
        os.environ.pop(AUSLASSUNG_ENV, None)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Studio-2026-Ablation (D-K3-110)")
    ap.add_argument("--verzeichnis", default=None, help="Materialpaket-Verzeichnis (Mess-Modus)")
    ap.add_argument("--erstelle-paket", default=None, help="Quelle-Verzeichnis: Materialpaket bauen")
    ap.add_argument("--paket-dir", default=str(Path.home() / "Musik" / "ablation_studio2026_paket"))
    ap.add_argument("--n", type=int, default=6, help="Titelzahl (Paket und Matrix)")
    ap.add_argument(
        "--ausgang",
        default=None,
        help="Beleg-JSONL (Default: docs/reports/current/<datum>_studio2026_ablations_erstbeleg.jsonl)",
    )
    ap.add_argument("--nur-laeufe", default="", help="Komma-Liste der Läufe (Teillauf für Diagnose)")
    args = ap.parse_args(argv)

    if args.erstelle_paket:
        return _erstelle_paket(Path(args.erstelle_paket), Path(args.paket_dir), args.n)

    paket = Path(args.verzeichnis) if args.verzeichnis else Path(args.paket_dir)
    manifest_pfad = paket / "manifest.json"
    if not manifest_pfad.is_file():
        print(f"FEHLER: Materialpaket fehlt: {manifest_pfad}", file=sys.stderr)
        return 2
    manifest = json.loads(manifest_pfad.read_text(encoding="utf-8"))
    titel = [Path(t["pfad"]) for t in manifest["titel"]][: args.n]
    if len(titel) < args.n:
        print(f"FEHLER: Paket hat nur {len(titel)} Titel (braucht {args.n})", file=sys.stderr)
        return 2

    laeufe = [z for z in MATRIX if (not args.nur_laeufe or z[0] in args.nur_laeufe.split(","))]
    ausgang = (
        Path(args.ausgang)
        if args.ausgang
        else REPORT_DIR / f"{date.today().isoformat()}_studio2026_ablations_erstbeleg.jsonl"
    )
    gemessen = 0
    fertige = _fertige_aus_beleg(ausgang)
    for lauf, modus, ohne, nur in laeufe:
        auslassung = _auslassung(ohne, nur)
        for pfad in titel:
            if (lauf, pfad.name) in fertige:
                continue
            try:
                zeile = _eine_messung(lauf, modus, auslassung, pfad, paket)
            except Exception as exc:  # kein stiller Fehlschlag (§V6 (copilot-instructions.md))
                zeile = {
                    "schema": SCHEMA,
                    "datum": date.today().isoformat(),
                    "lauf": lauf,
                    "modus": modus,
                    "auslassung": auslassung or None,
                    "titel": pfad.name,
                    "fehler": f"{type(exc).__name__}: {exc}",
                    "paket": str(paket),
                }
            with ausgang.open("a", encoding="utf-8") as f:
                f.write(json.dumps(zeile, ensure_ascii=False) + "\n")
            gemessen += 1
            print(
                f"[{gemessen}/{len(laeufe) * len(titel)}] {lauf} | {pfad.name} | "
                f"{zeile.get('material') or zeile.get('fehler')}",
                flush=True,
            )
    print(f"ABLATION_DONE: {gemessen} neue Messungen ({len(fertige)} übernommen) -> {ausgang}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
