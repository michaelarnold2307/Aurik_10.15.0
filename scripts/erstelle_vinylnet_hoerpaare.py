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
# Pegel-Boden statt Normalisierung (Befund 2026-12-15): Eine p25-Normalisierung auf
# −20 dBFS kippte die MediumDetector-Entscheidung von shellac/vinyl nach mp3_high
# (digital_clip als Primärursache) — phase_68 lief dann nie. Der Detektor arbeitet
# auf natürlichen Pegeln; zu leise Fenster (−37 dBFS) lösen dagegen den
# UV3-Qualitäts-Guard (v10.709 EMERGENCY-STOP) aus. Deshalb: nur Fenster mit
# p25 ≥ _P25_BODEN verwenden, Pegel unangetastet lassen.
_P25_BODEN = 10 ** (-34 / 20)  # ≈ 0,02 ≙ −34 dBFS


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


def _fenster_kandidaten(x: np.ndarray, fenster: int, schwelle: float, schritt: int, k: int) -> list[int]:
    """Top-k Fenster-Startindizes nach Klick-Dichte (deterministisch, absteigend)."""
    anzahl: list[int] = []
    for start in range(0, max(1, len(x) - fenster + 1), schritt):
        anzahl.append(int(np.sum(np.abs(x[start : start + fenster]) >= schwelle)))
    if not anzahl:
        return [0]
    order = sorted(range(len(anzahl)), key=lambda i: anzahl[i], reverse=True)[:k]
    return [i * schritt for i in order]


def _phase68_fenster(audio: np.ndarray, sr: int, fenster: int, schwelle: float, k: int = 4) -> np.ndarray | None:
    """Wählt das erste pegel-normalisierte Fenster, das die phase_68-Auslöse-
    bedingungen erfüllt — crackle > 0,15 ODER clicks > 0,25, gemessen mit dem
    Produktions-DefectScanner auf dem normalisierten Fenster (dieselben
    Bedingungen wie `unified_restorer_v3._select_phases`, Z. ~29902).

    Befund 2026-12-15: der klick-dichteste Fenster-Kandidat kann vom Scanner als
    speed_error/shellac klassifiziert werden und löst phase_68 nie aus — die
    Paar-Erzeugung lief dann ins Leere (kein VinylNet in beiden Seiten).
    None = kein Fenster dieses Files tauglich (§V6 (copilot-instructions.md): Scanner-Fehler ⇒ skip)."""
    from backend.core.defect_scanner import DefectScanner, DefectType, MaterialType
    from forensics.medium_detector import detect_medium_chain

    # Spiegelt `_DISC_MATERIALS_CRACKLE` aus unified_restorer_v3._select_phases
    # (Z. ~29857): phase_68 verlangt die SCANNER-Materialklassifikation als Disc.
    # Die Pipeline übergibt dem Scanner das MediumDetector-Ergebnis als
    # forensic_medium_result (§2.46f: MediumDetector ist autoritativ) — der
    # Scanner folgt dann dessen Material statt der Feature-Heuristik. Befund
    # 2026-12-15: ohne Forensic-Übergabe sagte der Auto-Scan SHELLAC (crackle
    # 0,39), die Pipeline aber MP3_HIGH → phase_68 lief nie. Deshalb hier
    # dieselbe Kette: MediumDetector → Scanner.
    _disc_materialien = {
        MaterialType.VINYL,
        MaterialType.SHELLAC,
        MaterialType.LACQUER_DISC,
        MaterialType.UNKNOWN,
    }
    scanner = DefectScanner(sample_rate=int(sr))
    for start in _fenster_kandidaten(audio, fenster, schwelle, sr // 2, k):
        seg = np.asarray(audio[start : start + fenster], dtype=np.float32)
        if _p25(seg) < _P25_BODEN:
            continue  # zu leise → EMERGENCY-STOP-Risiko in der Pipeline
        try:
            fmd = detect_medium_chain(seg, int(sr))
            res = scanner.scan(seg, sample_rate=int(sr), forensic_medium_result=fmd)
            scores = res.scores
        except Exception as exc:  # pragma: no cover - §V6 (copilot-instructions.md)
            print(f"WARNUNG: Scanner-Fehler auf Fenster @{start}: {exc}", file=sys.stderr)
            continue
        if getattr(res, "material_type", None) not in _disc_materialien:
            continue  # Pipeline sähe _is_disc=False ⇒ phase_68 nie eingeplant
        crackle = float(getattr(scores.get(DefectType.CRACKLE), "severity", 0.0) or 0.0)
        clicks = float(getattr(scores.get(DefectType.CLICKS), "severity", 0.0) or 0.0)
        if crackle > 0.15 or clicks > 0.25:
            print(
                f"  phase68-Fenster @{start}: crackle={crackle:.3f} clicks={clicks:.3f} mat={res.material_type}",
                file=sys.stderr,
            )
            return seg
    return None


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


def _vinylnet_maske_aktiv(segment: np.ndarray, sr: int) -> bool:
    """Masken-Nachweis: findet der VinylNet-Detektor auf dem Fenster überhaupt
    etwas (mask_samples > 0)? Sonst wäre VinylNet auf beiden Seiten Passthrough
    (A==B) und das Fenster kein hörbarer Vergleich (Befund 2026-12-15)."""
    from plugins.vinylnet_decrackle_plugin import (
        get_vinylnet_decrackle_plugin,
        set_vinylnet_retrain_preference,
    )

    set_vinylnet_retrain_preference(False)  # Basis; der A-Run lädt ohnehin frisch
    plugin = get_vinylnet_decrackle_plugin()
    try:
        _, meta = plugin.process(np.asarray(segment, dtype=np.float32), int(sr))
    except Exception as exc:  # pragma: no cover - §V6 (copilot-instructions.md)
        print(f"WARNUNG: VinylNet-Masken-Test fehlgeschlagen: {exc}", file=sys.stderr)
        return False
    return bool(int(meta.get("mask_samples", 0)) > 0)


def _pruefe_gesundheit(out: Path) -> None:
    """Fail-closed Stimuli-Gesundheitsprüfung (D-K3-180-Lehre): jede Paketerzeugung
    prüft ihre A/B-WAVs, bevor das Paket als Hörvorlage freigegeben wird."""
    wavs = sorted(out.glob("*.wav"))
    ergebnis = subprocess.run(
        [
            sys.executable,
            "-B",
            str(ROOT / "scripts" / "pruefe_stimuli_gesundheit.py"),
            "--dateien",
            *[str(w) for w in wavs],
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if ergebnis.returncode != 0:
        ausgabe = (ergebnis.stdout or "")[-500:] + "\n" + (ergebnis.stderr or "")[-500:]
        raise SystemExit(f"Stimuli-Gesundheit fehlgeschlagen (Exit {ergebnis.returncode}): {ausgabe}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Blinde A/B-Hörpaare für den VinylNet-Retrain (D-K3-178)")
    ap.add_argument("--schaden-dir", default=str(Path.home() / "Musik" / "schadens_proben_ganz"))
    ap.add_argument("--ausgang", default=str(ROOT / "study_stimuli" / "hoerproben" / "vinylnet_retrain"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sekunden", type=float, default=10.0)
    ap.add_argument("--paare", type=int, default=6)
    ap.add_argument(
        "--nur-vorauswahl",
        action="store_true",
        help="Nur Phase 1: Vor-Filter + Masken-Nachweis laufen lassen und die tauglichen "
        "Kandidaten ausgeben, ohne die stundenlangen A/B-Restores — der Vorab-Check "
        "gegen teure Fehlanläufe (Lehre 2026-12-15).",
    )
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
    # Phase 1 — Vorauswahl: ALLE Vor-Filter-Scans am Anfang, solange der
    # Prozess frisch ist (Lehre 2026-12-15: nach mehreren Restores evakuiert der
    # PluginLifecycleManager Scanner-Modelle, die Material-Klassifikation driftet
    # und der Vor-Filter verwirft taugliche Kandidaten). Zusätzlich Masken-Nachweis:
    # nur Fenster, auf denen der VinylNet-Detektor wirklich etwas findet
    # (mask_samples > 0) — sonst wären A und B bit-identisch.
    vorauswahl: list[tuple[str, str, int, np.ndarray]] = []
    for schaden_pfad in kandidaten:
        rezept = schaden_pfad.name.split("(")[-1].split(")")[0].strip()
        stamm = schaden_pfad.stem.split(" (")[0][:50]
        if (stamm, rezept) in gesehen:
            continue
        sr, audio = _wav_lesen(schaden_pfad)
        fenster = int(args.sekunden * sr)
        if len(audio) < fenster:
            continue
        segment = _phase68_fenster(audio, sr, fenster, 0.4)
        if segment is None:
            # Kein Fenster würde phase_68 einplanen ⇒ kein Basis/Retrain-Vergleich möglich.
            continue
        if not _vinylnet_maske_aktiv(segment, sr):
            # Detektor findet nichts ⇒ VinylNet-Passthrough auf beiden Seiten ⇒ kein Hör-Unterschied.
            continue
        vorauswahl.append((stamm, rezept, sr, segment))
        gesehen.add((stamm, rezept))
    if args.nur_vorauswahl:
        for i, (stamm, rezept, _sr, _seg) in enumerate(vorauswahl, 1):
            print(f"{i:2d}. {stamm} ({rezept})")
        print(f"VORAUSWAHL: {len(vorauswahl)} taugliche Kandidaten (benötigt: {args.paare})")
        return 0
    if len(vorauswahl) < args.paare:
        print(
            f"FEHLER: nur {len(vorauswahl)} taugliche Kandidaten für {args.paare} Paare "
            "(phase_68-Auslösung + Masken-Nachweis)",
            file=sys.stderr,
        )
        return 2
    # Phase 2 — Paar-Erzeugung über die vorausgewählten Fenster.
    for stamm, rezept, sr, segment in vorauswahl:
        if len(schluessel) >= args.paare:
            break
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
        # Fortschritts-Manifest: überlebt Reboot/Abbruch (Lehre 2026-12-16).
        (out / "fortschritt.json").write_text(
            json.dumps(
                {
                    "gesamt": args.paare,
                    "fertig": len(schluessel),
                    "paare": sorted(schluessel),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
    if len(schluessel) < args.paare:
        print(f"FEHLER: nur {len(schluessel)} wirksame Paare erzeugt (< {args.paare})", file=sys.stderr)
        return 2
    _pruefe_gesundheit(out)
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
