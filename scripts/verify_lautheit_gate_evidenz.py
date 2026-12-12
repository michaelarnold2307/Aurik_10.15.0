"""scripts/verify_lautheit_gate_evidenz.py — Loudness-Gate-Evidenz (Master-Finish/Lautheit, Disziplin OFFEN).

Prüft den maschinenlesbaren Beleg ``aurik.loudness_gate_evidenz/1`` gegen die
SOTA-2026-Schwellen der Disziplin Master-Finish/Lautheit
(.github/WETTBEWERBS_PARITAET.md, Zeile „Master-Finish/Lautheit“). Dieses Skript
misst NICHTS selbst (kein Audio-I/O, kein pyloudnorm, kein torch/numpy): Es
bewertet ausschließlich einen vorgelegten Beleg, der aus einer verifizierten
BS.1770-4/EBU-Mode-Messung (z. B. pyloudnorm) stammen muss. Fail-closed: Ohne
Beleg oder mit ungültigem Beleg ist das Gate NICHT bestanden (Exit 1).

Schwellen (SOTA-belegt, Quellen im Report .kun/research/w2-dynamik-master-kanal.md):
- Zielband integrierte Lautheit: Streaming-Konvention −14 LUFS (Tidal/Amazon/
  YouTube/Spotify; Salai 2026: Überschreiten bringt keinen perzeptuellen Gewinn),
  Toleranz ±1,0 LU (EBU R 128 erlaubt ±0,5 LU, bei Live-Material ±1 LU — Gate-Band
  bewusst auf der weiten Normgrenze).
- True Peak: ≤ −1,0 dBTP (EBU R 128 Produktionsgrenze).
- Loudness Range (Dynamik-Boden): Ausgangs-LRA ≥ Eingangs-LRA (Never-worsen;
  Toleranz 0,0 LU, bewusst streng — eine Kalibrierung nach ersten Messungen
  bleibt einem §4-Entscheid vorbehalten).
- Gating-Dokumentation: BS.1770-4 Absolut-Gate −70 LUFS, Relativ-Gate −10 LU.

Betriebsarten:
- ``--beleg PFAD``: bewertet den Beleg; Exit 0 = bestanden, 1 = nicht bestanden.
- ``--vorpruefung``: statischer Selbsttest des Gerüsts (Schema-Konstanten,
  Quelltext-Pins: kein Audio-I/O, kein torch/numpy, kein Flag-Import, keine
  Messung) — das Gate selbst bleibt ohne bestandenen Beleg OFFEN (Exit 1).
- ``--vorpruefung --beleg PFAD``: Selbsttest plus Beleg-Bewertung in einem Lauf.

Kein Flag-Flip, kein Training, keine GPU, deterministisch (§G5 (copilot-instructions.md)).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

SCHEMA = "aurik.loudness_gate_evidenz/1"

# --- SOTA-Schwellen (normativ belegt, Änderungen nur mit Beleg im Report) ---
LUFS_ZIEL_STREAMING = -14.0  # Tidal/Amazon/YouTube/Spotify (Plattform-Konvention)
LUFS_ZIEL_R128 = -23.0  # EBU R 128 v5 (2023-11) Broadcast-Ziel (Doku-Referenz)
LU_TOLERANZ = 1.0  # EBU R 128: ±0,5 LU (live ±1 LU) — Gate nutzt die weite Grenze
TP_MAX_DPT = -1.0  # EBU R 128: maximaler True Peak in Produktion
LRA_NW_TOLERANZ_LU = 0.0  # Dynamik-Boden: Ausgangs-LRA ≥ Eingangs-LRA (Never-worsen)
GATE_ABS_LUFS = -70.0  # BS.1770-4 Absolut-Gate (Doku)
GATE_REL_LU = -10.0  # BS.1770-4 Relativ-Gate (Doku)
KONSISTENZ_TOL = 0.01  # Rundungstoleranz für Delta-Konsistenzprüfung

PFLICHTFELDER: tuple[str, ...] = (
    "schema",
    "datum",
    "titel",
    "bs1770_version",
    "messweg",
    "ziel_lufs",
    "eingang_integrated_lufs",
    "ausgang_integrated_lufs",
    "lautheits_delta_lu",
    "ziel_abstand_lu",
    "eingang_true_peak_dbtp",
    "ausgang_true_peak_dbtp",
    "eingang_lra_lu",
    "ausgang_lra_lu",
    "lra_delta_lu",
)

BEREICHE: dict[str, tuple[float, float]] = {
    "ziel_lufs": (-25.0, -8.0),
    "eingang_integrated_lufs": (-70.0, 0.0),
    "ausgang_integrated_lufs": (-70.0, 0.0),
    "eingang_true_peak_dbtp": (-10.0, 3.0),
    "ausgang_true_peak_dbtp": (-10.0, 3.0),
    "eingang_lra_lu": (0.0, 40.0),
    "ausgang_lra_lu": (0.0, 40.0),
    "lautheits_delta_lu": (-40.0, 40.0),
    "ziel_abstand_lu": (-40.0, 40.0),
    "lra_delta_lu": (-40.0, 40.0),
}


def _fehler(beleg: dict[str, Any] | None, grund: str) -> dict[str, Any]:
    """Fail-closed-Rahmen: jede Fehlerklasse endet hier, nie in einem Bestehen."""
    return {
        "schema": SCHEMA,
        "gate_bestanden": False,
        "status": "NICHT_BESTANDEN",
        "grund": grund,
        "begruendungen": [grund],
    }


def pruefe_beleg(beleg: dict[str, Any] | None) -> dict[str, Any]:
    """Bewertet einen vorgelegten Beleg gegen die SOTA-Schwellen (rein, deterministisch)."""
    if beleg is None:
        return _fehler(None, "Kein Beleg vorgelegt — Gate nicht bestanden (fail-closed).")
    if not isinstance(beleg, dict):
        return _fehler(None, "Beleg ist kein JSON-Objekt — Gate nicht bestanden.")
    if beleg.get("schema") != SCHEMA:
        return _fehler(beleg, f"Schema muss {SCHEMA} sein (ist: {beleg.get('schema')!r}).")
    fehlend = [f for f in PFLICHTFELDER if f not in beleg]
    if fehlend:
        return _fehler(beleg, f"Pflichtfelder fehlen: {', '.join(fehlend)}.")
    begruendungen: list[str] = []

    def _zahl(feld: str) -> float:
        wert = beleg[feld]
        return float(wert) if isinstance(wert, (int, float)) and not isinstance(wert, bool) else float("nan")

    zahlen = {f: _zahl(f) for f in BEREICHE}
    for feld, (lo, hi) in BEREICHE.items():
        wert = zahlen[feld]
        if not (lo <= wert <= hi):
            begruendungen.append(f"{feld}={wert} außerhalb [{lo}, {hi}].")

    # Delta-Konsistenz: die Beleg-Deltas müssen die Differenzen der Messwerte abbilden.
    eingang = zahlen["eingang_integrated_lufs"]
    ausgang = zahlen["ausgang_integrated_lufs"]
    ziel = zahlen["ziel_lufs"]
    lra_ein = zahlen["eingang_lra_lu"]
    lra_aus = zahlen["ausgang_lra_lu"]
    if abs(zahlen["lautheits_delta_lu"] - (ausgang - eingang)) > KONSISTENZ_TOL:
        begruendungen.append("lautheits_delta_lu inkonsistent zu ausgang − eingang.")
    if abs(zahlen["ziel_abstand_lu"] - (ausgang - ziel)) > KONSISTENZ_TOL:
        begruendungen.append("ziel_abstand_lu inkonsistent zu ausgang − ziel_lufs.")
    if abs(zahlen["lra_delta_lu"] - (lra_aus - lra_ein)) > KONSISTENZ_TOL:
        begruendungen.append("lra_delta_lu inkonsistent zu ausgang − eingang (LRA).")

    # Schwellen-Urteil (alle drei Arme müssen bestehen).
    if abs(zahlen["ziel_abstand_lu"]) > LU_TOLERANZ:
        begruendungen.append(
            f"Zielband verfehlt: |{zahlen['ziel_abstand_lu']:+.2f}| LU > {LU_TOLERANZ} LU (Ziel {ziel} LUFS)."
        )
    if zahlen["ausgang_true_peak_dbtp"] > TP_MAX_DPT:
        begruendungen.append(f"True Peak {zahlen['ausgang_true_peak_dbtp']:+.2f} dBTP > {TP_MAX_DPT} dBTP (EBU R 128).")
    if zahlen["lra_delta_lu"] < -LRA_NW_TOLERANZ_LU:
        begruendungen.append(
            f"Dynamik-Boden verletzt: LRA-Delta {zahlen['lra_delta_lu']:+.2f} LU < "
            f"{-LRA_NW_TOLERANZ_LU} LU (Ausgang darf keine Dynamik verlieren)."
        )

    bestanden = not begruendungen
    return {
        "schema": SCHEMA,
        "gate_bestanden": bestanden,
        "status": "BESTANDEN" if bestanden else "NICHT_BESTANDEN",
        "grund": "Alle drei Gate-Arme bestanden." if bestanden else "; ".join(begruendungen),
        "begruendungen": begruendungen,
        "titel": beleg.get("titel"),
        "ausgang_integrated_lufs": ausgang,
        "ziel_abstand_lu": zahlen["ziel_abstand_lu"],
        "ausgang_true_peak_dbtp": zahlen["ausgang_true_peak_dbtp"],
        "lra_delta_lu": zahlen["lra_delta_lu"],
    }


def _lade_beleg(pfad: Path) -> dict[str, Any] | None:
    """Liest den Beleg; jede Lesefehlerklasse meldet sich als None (fail-closed)."""
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"WARNUNG: Beleg fehlt: {pfad} — Gate nicht bestanden (§V6 (copilot-instructions.md)).")
    except json.JSONDecodeError as exc:
        print(f"WARNUNG: Beleg nicht parsebar ({pfad}): {exc} — Gate nicht bestanden.")
    return None


def vorpruefung() -> dict[str, Any]:
    """Statischer Gerüst-Selbsttest ohne Messung und ohne Flag-Import.

    Prüft Quelltext-Pins des eigenen Skripts: kein Audio-I/O (soundfile/librosa/
    pyloudnorm), kein torch/numpy (keine GPU, keine Messung), kein
    Import des Flag-Moduls (kein Flag-Flip-Kanal). Das Gate selbst bleibt ohne
    bestandenen Beleg OFFEN — der Report weist das explizit aus.
    """
    src = Path(__file__).read_text(encoding="utf-8")
    # Muster aus Teilen zusammengesetzt: als zusammenhängende Literale stünden sie
    # selbst im Quelltext und der Pin würde sich selbst finden (falsch-positiv).
    verbotene = (
        "import " + "torch",
        "import " + "numpy",
        "import " + "pyloudnorm",
        "import " + "soundfile",
        "import " + "librosa",
        "music_model" + "_flags",
    )
    pins = [f"Quelltext-Pin verletzt: {muster!r}" for muster in verbotene if muster in src]
    infrastruktur_ok = not pins
    return {
        "schema": SCHEMA,
        "modus": "vorpruefung",
        "infrastruktur_ok": infrastruktur_ok,
        "pins": pins,
        "gate_bestanden": False,
        "disziplin_status": "OFFEN",
        "messung_durchgefuehrt": False,
        "hinweis": (
            "Vorprüfung ist ein Gerüst-Selbsttest; das Gate-Urteil entsteht "
            "ausschließlich aus einem vorgelegten Mess-Beleg (--beleg)."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--beleg", type=Path, default=None, help="aurik.loudness_gate_evidenz/1-Beleg (JSON)")
    ap.add_argument(
        "--vorpruefung",
        action="store_true",
        help="Statischer Gerüst-Selbsttest (keine Messung, kein Flag-Import); Gate bleibt ohne Beleg OFFEN",
    )
    args = ap.parse_args(argv)

    if args.vorpruefung:
        bericht = vorpruefung()
        if args.beleg is not None:
            bewertung = pruefe_beleg(_lade_beleg(args.beleg))
            bericht.update(bewertung)
        print(json.dumps(bericht, indent=2, ensure_ascii=False))
        if bericht.get("gate_bestanden"):
            return 0
        print("Ergebnis: Vorprüfung ohne bestandenen Beleg — Gate nicht bestanden (fail-closed).")
        return 1

    if args.beleg is None:
        print(json.dumps(_fehler(None, "Kein Beleg vorgelegt — Gate nicht bestanden (fail-closed)."), indent=2))
        return 1
    bericht = pruefe_beleg(_lade_beleg(args.beleg))
    print(json.dumps(bericht, indent=2, ensure_ascii=False))
    return 0 if bericht["gate_bestanden"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
