#!/usr/bin/env python3
"""MAPSS-Witness — zweiter Metrik-Zeuge (SOTA-2026-Kanon, Kandidat 4, report-only).

Der erste Zeuge ist ``musik_mos`` (richtungszertifiziert, Spearman 0,9487).
Dieses Modul ist das modell-freie Gerüst für MAPSS PS/PM (perceptual score /
pitch metric) als ZWEITEN Zeugen:

- Fail-closed: fehlende Modell-Artefakte oder ungültige Eingaben liefern
  ``{"available": False, "ps": 0.0, "pm": 0.0}`` mit logger.warning (§V6 (VERBOTEN.md)) — ein fehlender Zeuge behauptet NIE ein Urteil.
- Deterministisch: reine Funktionen, kein RNG, kein globaler Zustand
  (§G5 (copilot-instructions.md)).
- Report-only: kein Flag-Import, keine Gate-Entscheidung, keine CUDA-Abhängigkeit.
  Die eigentliche PS/PM-Inferenz wird im GPU-Fenster hinter
  ``models/mapss/`` geladen (Modell-Download/Training sind NICHT Teil dieses
  Gerüsts).
- Richtungszertifikat-Gerüst nach D-K4-9-Muster: ``richtungsspearman`` prüft
  die Übereinstimmung des Zeugen mit gepaarten Ohr-Urteilen (Korrelation nach
  Spearman) — erst ein bestandenes Zertifikat erlaubt dem Zeugen, in
  Auswertungen auszusagen (Metriken sind Zeugen, die Hör-Instanz entscheidet,
  Hörordnung §1).
"""

from __future__ import annotations

import logging
import math
from pathlib import Path

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[1]
_MAPSS_DIR = _ROOT / "models" / "mapss"
_SCHEMA_VERSION = 1


def _rangwerte(werte: list[float]) -> list[float]:
    """Durchschnittsränge (Spearman-Vorstufe) — deterministisch, bindungsfest."""
    geordnet = sorted((wert, idx) for idx, wert in enumerate(werte))
    raenge = [0.0] * len(werte)
    i = 0
    while i < len(geordnet):
        j = i
        while j + 1 < len(geordnet) and geordnet[j + 1][0] == geordnet[i][0]:
            j += 1
        mittelrang = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            raenge[geordnet[k][1]] = mittelrang
        i = j + 1
    return raenge


def richtungsspearman(urteile: list[float], scores: list[float]) -> float:
    """Richtungszertifikat-Kern (D-K4-9-Muster): Spearman-Rangkorrelation zwischen
    gepaarten Ohr-Urteilen (z. B. +1 = Aurik besser, −1 = Referenz besser) und
    den Zeugen-Scores. Leere/variable Eingaben liefern 0,0 (fail-closed)."""
    if len(urteile) != len(scores) or len(urteile) < 2:
        return 0.0
    rx = _rangwerte(list(urteile))
    ry = _rangwerte(list(scores))
    n = float(len(rx))
    mx = sum(rx) / n
    my = sum(ry) / n
    kov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx <= 0.0 or vy <= 0.0:
        return 0.0
    return float(kov / math.sqrt(vx * vy))


def mapss_witness(
    audio_in: object,
    audio_out: object,
    sample_rate: int,
) -> dict[str, object]:
    """MAPSS PS/PM-Witness (report-only, fail-closed).

    Returns:
        {"available": bool, "ps": float, "pm": float, "schema_version": int}
        — bis das Modell-Artefakt existiert immer ``available=False``.
    """
    try:
        if int(sample_rate) <= 0:
            logger.warning("MAPSS-Witness: sr=%r ungültig — Zeuge nicht verfügbar.", sample_rate)
            return {"available": False, "ps": 0.0, "pm": 0.0, "schema_version": _SCHEMA_VERSION}
        _in = _MAPSS_DIR / "mapss_in.pt"
        _out = _MAPSS_DIR / "mapss_out.pt"
        if not _in.is_file() or not _out.is_file():
            logger.warning(
                "MAPSS-Witness: Modell-Artefakte fehlen (%s) — Zeuge nicht verfügbar (§V6 (VERBOTEN.md)).",
                _MAPSS_DIR,
            )
            return {"available": False, "ps": 0.0, "pm": 0.0, "schema_version": _SCHEMA_VERSION}
        # GPU-Fenster (später): PS/PM-Inferenz hier — deterministisch, ohne Gate-Wirkung.
        logger.info(
            "MAPSS-Witness: Artefakte vorhanden, Inferenz-Pfad ist Teil des GPU-Fensters — "
            "dieses Gerüst liefert weiterhin report-only."
        )
        return {"available": False, "ps": 0.0, "pm": 0.0, "schema_version": _SCHEMA_VERSION}
    except Exception as _exc:  # pragma: no cover - Resilienz
        logger.warning("MAPSS-Witness: Fehler im Zeugen-Pfad — fail-closed: %s", _exc)
        return {"available": False, "ps": 0.0, "pm": 0.0, "schema_version": _SCHEMA_VERSION}


if __name__ == "__main__":  # pragma: no cover - CLI-Selbsttest
    import argparse

    parser = argparse.ArgumentParser(description="MAPSS-Witness (report-only, fail-closed)")
    parser.add_argument("--selbsttest", action="store_true", help="Gerüst-Vertrag prüfen")
    args = parser.parse_args()
    if args.selbsttest:
        out = mapss_witness(None, None, 48000)
        assert out["available"] is False and out["ps"] == 0.0
        assert abs(richtungsspearman([1.0, 0.5, -0.5, -1.0], [0.9, 0.4, -0.4, -0.9]) - 1.0) < 1e-9
        assert abs(richtungsspearman([1.0, 0.5, -0.5, -1.0], [-0.9, -0.4, 0.4, 0.9]) + 1.0) < 1e-9
        assert richtungsspearman([], []) == 0.0
        print("MAPSS-Witness: Selbsttest ok (Schema 1, fail-closed, Spearman-Kern).")
