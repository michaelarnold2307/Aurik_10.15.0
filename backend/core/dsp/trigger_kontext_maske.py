"""Trigger-Kontext-Maske (Tier-1-Welle D-K3-167, Mechanismus 1 — Clean-Region-Freeze).

Basis der Eingriffs-Senkung (R-1 Minimal-Eingriff, §0b (copilot-instructions.md)):
außerhalb getriggerter (hörbarer) Defektregionen wird der Eingang unverändert
durchgereicht. Diese Maske markiert die Regionen, in denen Bearbeitung
zulässig ist: True = Defektregion (bearbeiten), False = saubere Region (Freeze).

Fail-closed (§V6 (copilot-instructions.md)):
- `zonen is None` (Scanner lief nicht)  ⇒ Maske überall True — es wird NIE
  ohne Positionsbelege eingefroren.
- Ein einzelnes unlesbares Zonen-Objekt ⇒ Maske überall True (Datenlage
  unvertrauenswürdig).
- `zonen == []` (Scanner lief, fand nichts) ⇒ Maske überall False — ein
  sauberer Titel bleibt unangetastet (Zielformel: mehr Bearbeitung als nötig
  ist ein Verstoß).
Rein und deterministisch (§G5 (copilot-instructions.md)): kein RNG, kein Zustand.
"""

from __future__ import annotations

import logging

import numpy as np

logger = logging.getLogger(__name__)


def trigger_kontext_maske(
    zonen: list | None,
    anzahl_samples: int,
    sample_rate: int = 48000,
    *,
    kontext_rand_s: float = 0.25,
    nur_hoerbare: dict[str, bool] | None = None,
) -> np.ndarray:
    """Bool-Maske der getriggerten Regionen (True = bearbeiten, False = Freeze).

    Args:
        zonen: Liste von DefectZone-artigen Objekten (start_s/end_s/defect_type)
            oder None, wenn kein Scan vorliegt.
        anzahl_samples: Signallänge in Samples.
        sample_rate: Abtastrate (für s→Samples-Umrechnung).
        kontext_rand_s: Sicherheitsrand um jede Zone (Übergangs-Toleranz).
        nur_hoerbare: defect_type → hörbar (Audibility-Gate-Verdikt); fehlende
            Typen gelten als hörbar (konservativ: eher bearbeiten als einfrieren).
    """
    maske_kein_scan: np.ndarray = np.ones(anzahl_samples, dtype=bool)
    if zonen is None or anzahl_samples <= 0:
        return maske_kein_scan
    if not zonen:
        # Scanner lief und fand nichts Hörbares: sauberer Titel ⇒ vollständiger
        # Freeze (R-1: kein Eingriff ohne hörbaren Defekt).
        maske_sauber: np.ndarray = np.zeros(anzahl_samples, dtype=bool)
        return maske_sauber
    # Freeze-Basis: mit vorhandenen Zonen wird außerhalb der Trigger-Regionen
    # eingefroren — nur hörbare Zonen heben die Maske an.
    maske: np.ndarray = np.zeros(anzahl_samples, dtype=bool)
    rand = int(round(kontext_rand_s * sample_rate))
    gefunden = False
    for zone in zonen:
        try:
            # Kein getattr(..., zone[0])-Default: Subscript-Defaults werden EAGER
            # ausgewertet und würden für Attribut-Objekte immer TypeError werfen.
            start_s = float(zone.start_s) if hasattr(zone, "start_s") else float(zone[0])
            end_s = float(zone.end_s) if hasattr(zone, "end_s") else float(zone[1])
            typ = str(getattr(zone, "defect_type", ""))
        except (TypeError, IndexError, ValueError) as exc:
            # Unlesbare Zone ⇒ Datenlage unvertrauenswürdig: kein Freeze
            # (§V6 (copilot-instructions.md) — kein stiller Fallback).
            logger.warning("Trigger-Kontext-Maske: unlesbare Zone (%s) — kein Freeze", exc)
            maske_unlesbar: np.ndarray = np.ones(anzahl_samples, dtype=bool)
            return maske_unlesbar
        if nur_hoerbare is not None and not nur_hoerbare.get(typ, True):
            continue  # nicht hörbarer Defekt ⇒ keine Trigger-Region
        a = max(0, int(start_s * sample_rate) - rand)
        b = min(anzahl_samples, int(end_s * sample_rate) + rand)
        if b <= a:
            continue
        maske[a:b] = True
        gefunden = True
    if not gefunden:
        # Zonen vorhanden, aber keine einzige hörbar ⇒ vollständiger Freeze.
        maske_unhoerbar: np.ndarray = np.zeros(anzahl_samples, dtype=bool)
        return maske_unhoerbar
    return maske
