"""scripts/verify_kammfilter_gate.py — Kanal-Gate der Disziplin Phasen/Kammfilter (Gerüst 2026-12-12).

Vorbereitung der OFFEN-Disziplin Phasen-/Kammfilter-Artefakte
(WETTBEWERBS_PARITAET.md, Zeile „Phasen-/Kammfilter-Artefakte | RX Phase / Acon |
OFFEN“) auf den SOTA-2026-Stand: defekt-spezifischer Witness-/DRT-Zyklus für
die Klasse ``kammfilter``. Dieses Gerüst prüft die Kanal-Voraussetzungen
fail-closed und delegiert die eigentliche Messung an das kanonische Haus-Gate
``scripts/verify_witness_kopf_gate.py`` (EINE Quelle der Mess-Logik,
§V25 (copilot-instructions.md)) — keine Doppel-Implementierung von
Q-/Never-worsen-Semantik.

- ``--vorpruefung`` (Muster ``scripts/wohlklang_ordnungs_sweep.py``): prüft nur
  Klassen-Registrierung, Produktions-Semantik, Checkpoints, Manifest-Regionen
  (n ≥ 1, ≥ 2 Titel für den Holdout-Leak-Schutz) und Manifest-Schema —
  KEIN Restaurierungslauf, KEINE Messung. Exit 0 = bereit, 1 = fehlt.
  Derzeit meldet die Vorprüfung erwartungsgemäß „manifest_regionen fehlt“:
  kammfilter hat noch keine Klassen-Regionen im Manifest
  (docs/reports/current/2026-11-19_offene_punkte_produktreife.md, „Datenpfad
  fehlt“) — das ist der dokumentierte nächste Kanal-Schritt, kein stiller Fallback.
- Vollmodus: Vorprüfung fail-closed — fehlt etwas, ABBRUCH mit Exit 2 VOR jeder
  Messung (§V6 (copilot-instructions.md)); sonst Delegation an das Haus-Gate
  (Gewinn-Arm Q ≥ 0,5, Schutz-Arm Never-worsen ≥ 0,95, §4-Hörbeleg-Pflicht
  D-K3-155) und Weitergabe dessen Exit-Codes.
- ``--manifest`` gilt für die Vorprüfung; die kanonische Messung liest
  ``data/klassen_paare/manifest.jsonl`` (Haus-Konstante, eine Quelle).

CPU-only, deterministisch (Seed 42, §G5 (copilot-instructions.md)), kein
Flag-Flip, Report-only — die Aktivierung bleibt §4 vorbehalten.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.core.dsp.witness_detektor import WITNESS_CHECKPOINT_PFADE
from scripts.verify_witness_kopf_gate import PRODUKTIONS_SEMANTIK

KLASSE = "kammfilter"
SCHEMA = "aurik.kammfilter_gate/1"
SEED = 42
MIN_TITEL = 2  # Holdout-Leak-Schutz: Detektor/Kopf-Training braucht ≥ 2 Titel
MAX_REGIONEN_CHECK = 200  # Obergrenze der Datei-Prüfung je Vorprüfung (deterministisch, manifest-Ordnung)
MANIFEST = _ROOT / "data" / "klassen_paare" / "manifest.jsonl"
REPORT_DIR = _ROOT / "docs" / "reports" / "current"
PFLICHTFELDER = ("klasse", "titel", "schaden", "clean", "restauriert")


def _manifest_regionen(manifest: Path) -> tuple[list[dict[str, Any]], int, int]:
    """Regionen der Klasse aus dem Manifest (deterministisch, manifest-Ordnung)."""
    eintraege: list[dict[str, Any]] = []
    if not manifest.is_file():
        return eintraege, 0, 0
    for line in manifest.open(encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue  # defekte Zeile zählt nicht als Region (Schema-Check meldet sie)
        if d.get("klasse") == KLASSE:
            eintraege.append(d)
    titel = sorted({str(e.get("titel", "")) for e in eintraege})
    return eintraege, len(eintraege), len(titel)


def _vorpruefung(manifest: Path, kopf_ckpt: Path, witness_ckpt: Path) -> dict[str, Any]:
    """Fail-closed-Vorprüfung der Kanal-Voraussetzungen — keine Messung, kein Modell-Load."""
    pruefung: dict[str, Any] = {}

    registriert = KLASSE in WITNESS_CHECKPOINT_PFADE
    pruefung["klassen_registriert"] = {
        "ok": registriert,
        "detail": (
            f"{KLASSE} in WITNESS_CHECKPOINT_PFADE → {WITNESS_CHECKPOINT_PFADE.get(KLASSE)}"
            if registriert
            else f"{KLASSE} fehlt in WITNESS_CHECKPOINT_PFADE"
        ),
    }

    eintrag = PRODUKTIONS_SEMANTIK.get(KLASSE)
    modul_fn = None
    if eintrag is not None:
        import importlib

        try:
            modul = importlib.import_module(f"backend.core.dsp.{eintrag[0]}")
            modul_fn = getattr(modul, eintrag[1], None)
        except (ImportError, AttributeError) as exc:
            pruefung["produktions_semantik"] = {"ok": False, "detail": f"Modul nicht ladbar: {exc}"}
        else:
            pruefung["produktions_semantik"] = {"ok": callable(modul_fn), "detail": str(eintrag)}
    else:
        pruefung["produktions_semantik"] = {"ok": False, "detail": f"{KLASSE} fehlt in PRODUKTIONS_SEMANTIK"}

    # Fail-closed-Verhalten des Produktions-DSP: ohne Kopf darf NIE Audio gefasst werden.
    if callable(modul_fn):
        import numpy as np

        ausgang = modul_fn(np.zeros(64, dtype=np.float32), 44100)
        pruefung["dsp_fail_closed"] = {
            "ok": ausgang is None,
            "detail": f"modul_fn(64 Samples, 44,1 kHz) → {ausgang!r} (None = Pass-Through erwartet)",
        }
    else:
        pruefung["dsp_fail_closed"] = {"ok": False, "detail": "Produktions-DSP nicht aufrufbar"}

    pruefung["kopf_checkpoint"] = {
        "ok": kopf_ckpt.is_file(),
        "detail": f"{kopf_ckpt} {'vorhanden' if kopf_ckpt.is_file() else 'fehlt'}",
    }
    pruefung["witness_checkpoint"] = {
        "ok": witness_ckpt.is_file(),
        "detail": f"{witness_ckpt} {'vorhanden' if witness_ckpt.is_file() else 'fehlt'}",
    }

    regionen, n_regionen, n_titel = _manifest_regionen(manifest)
    pruefung["manifest_regionen"] = {
        "ok": n_regionen >= 1,
        "detail": f"n_regionen={n_regionen} (≥ 1 erforderlich)",
    }
    pruefung["manifest_titel"] = {
        "ok": n_titel >= MIN_TITEL,
        "detail": f"n_titel={n_titel} (≥ {MIN_TITEL} für Holdout-Leak-Schutz)",
    }

    fehlende_felder = sorted({feld for e in regionen for feld in PFLICHTFELDER if feld not in e or e[feld] is None})
    pruefung["manifest_schema"] = {
        "ok": not fehlende_felder,
        "detail": (
            f"Pflichtfelder {PFLICHTFELDER} in allen {n_regionen} Regionen vorhanden"
            if not fehlende_felder
            else f"Pflichtfelder fehlen/null: {', '.join(fehlende_felder)}"
        ),
    }

    fehlende_dateien = [
        str(e[feld])
        for e in regionen[:MAX_REGIONEN_CHECK]
        for feld in ("schaden", "clean", "restauriert")
        if feld in e and e[feld] and not (_ROOT / str(e[feld])).is_file()
    ]
    pruefung["manifest_dateien"] = {
        "ok": not fehlende_dateien,
        "detail": (
            f"alle WAV-Dateien der ersten {min(len(regionen), MAX_REGIONEN_CHECK)} Regionen vorhanden"
            if not fehlende_dateien
            else f"{len(fehlende_dateien)} fehlende WAV-Dateien, z. B. {fehlende_dateien[0]}"
        ),
    }

    pruefung["determinismus"] = {"ok": SEED == 42, "detail": f"SEED={SEED}"}
    pruefung["bereit"] = all(
        not isinstance(pruefung[key], dict) or bool(pruefung[key].get("ok")) for key in pruefung if key != "bereit"
    )
    return pruefung


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--vorpruefung",
        action="store_true",
        help="Nur Kanal-Voraussetzungen prüfen; kein Restaurierungslauf/Messbeleg",
    )
    ap.add_argument("--manifest", type=Path, default=MANIFEST, help="Manifest-JSONL für die Vorprüfung")
    ap.add_argument(
        "--checkpoint",
        default=None,
        help="Kopf-Checkpoint (Default: models/klassen_koepfe/witness_kammfilter_best.pt)",
    )
    ap.add_argument(
        "--hoerbeleg",
        default=None,
        help="aurik.hoerbeleg/1-Beleg (Blind-Paar-Hörbefund inkl. Gegenprobe) — Pflicht für die Annahme (D-K3-155)",
    )
    ap.add_argument(
        "--ausgang",
        type=Path,
        default=None,
        help="Vorprüfungs-Beleg (Default: docs/reports/current/<datum>_kammfilter_gate_vorpruefung.json)",
    )
    args = ap.parse_args(argv)

    kopf = (
        Path(args.checkpoint) if args.checkpoint else _ROOT / "models" / "klassen_koepfe" / f"witness_{KLASSE}_best.pt"
    )
    witness = _ROOT / "models" / f"witness_{KLASSE}" / "witness.pt"
    pruefung = _vorpruefung(args.manifest, kopf, witness)

    if args.vorpruefung:
        beleg = {"schema": SCHEMA, "datum": date.today().isoformat(), "klasse": KLASSE, "vorpruefung": pruefung}
        ziel = args.ausgang or (REPORT_DIR / f"{date.today().isoformat()}_kammfilter_gate_vorpruefung.json")
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(json.dumps(beleg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(beleg, indent=2, ensure_ascii=False))
        print(f"Beleg: {ziel}")
        return 0 if pruefung["bereit"] else 1

    fehlend = [key for key, wert in pruefung.items() if isinstance(wert, dict) and wert.get("ok") is False]
    if fehlend:
        for key in fehlend:
            print(f"ABBRUCH: {key}: {pruefung[key]['detail']}")
        return 2

    # Voraussetzungen vollständig ⇒ Messung über das kanonische Haus-Gate
    # (eine Quelle der Q-/Never-worsen-Semantik, §V25 (copilot-instructions.md)).
    from scripts.verify_witness_kopf_gate import main as haus_gate_main

    haus_argv = ["--klasse", KLASSE, "--checkpoint", str(kopf)]
    if args.hoerbeleg:
        haus_argv += ["--hoerbeleg", args.hoerbeleg]
    return haus_gate_main(haus_argv)


if __name__ == "__main__":
    raise SystemExit(main())
