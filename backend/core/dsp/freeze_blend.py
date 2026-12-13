"""Clean-Region-Freeze-Blend (Tier-1-Welle D-K3-167, Mechanismus 1).

Blendet außerhalb der Trigger-Regionen den EINGANG zurück: nur getriggerte
(hörbare) Defektregionen dürfen bearbeitet werden, saubere Passagen bleiben
unangetastet (R-1 Minimal-Eingriff, §0b (copilot-instructions.md)).

Fail-closed/Default-AUS (§V6 (copilot-instructions.md)): `maske is None` oder
überall True ⇒ Rückgabe der bearbeiteten Variante UNVERÄNDERT (bit-identisch
zum Bestandsverhalten). Kanten werden mit Hann-Faltung aufgeweicht (keine
Klicks, §0a (copilot-instructions.md)). Rein + deterministisch
(§G5 (copilot-instructions.md)).
"""

from __future__ import annotations

import numpy as np


def clean_region_freeze(
    eingang: np.ndarray,
    bearbeitet: np.ndarray,
    maske: np.ndarray | None,
    *,
    crossfade_s: float = 0.05,
    sample_rate: int = 48000,
) -> np.ndarray:
    """Blendet den Eingang außerhalb der Trigger-Regionen zurück.

    Args:
        eingang: unverarbeitetes Signal (C, N) oder (N,).
        bearbeitet: verarbeitetes Signal, gleiche Form wie `eingang`.
        maske: Trigger-Kontext-Maske (True = bearbeiten) oder None.
        crossfade_s: Aufweich-Länge der Masken-Kanten in Sekunden.
        sample_rate: Abtastrate.

    Returns:
        Blend-Ergebnis — bei maske None/all-True exakt `bearbeitet`.
    """
    if maske is None or not np.any(~maske):
        return bearbeitet
    w = maske.astype(np.float64)
    kanten = max(1, int(round(crossfade_s * sample_rate)))
    kernel = np.hanning(2 * kanten + 1)
    kernel = kernel / kernel.sum()
    # Rand-Padding (edge), damit die Gewichte an den Signalgrenzen nicht
    # einbrechen (Hann-Faltung am Rand sonst ≈ 0,5 statt 1,0).
    w_padded = np.pad(w, (kanten, kanten), mode="edge")
    w = np.convolve(w_padded, kernel, mode="same")[kanten:-kanten]
    w = np.clip(w, 0.0, 1.0)
    if eingang.ndim == 2:
        w = w[None, :]
    ergebnis = eingang.astype(np.float64) * (1.0 - w) + bearbeitet.astype(np.float64) * w
    ergebnis_typed: np.ndarray = ergebnis.astype(eingang.dtype)
    return ergebnis_typed
