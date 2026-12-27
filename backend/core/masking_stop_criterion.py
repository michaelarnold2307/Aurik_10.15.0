"""
Gemeinsames Maskierungs-Stopp-Kriterium für Defekt-Gates (D-K4-21a).

Zielformel (copilot-instructions.md): "Defekte unter die Maskierungsschwelle −6 dB"
— die Reparatur stoppt, sobald der Defekt 6 dB unter der frequenzabhängigen
Maskierungsschwelle liegt (statt absoluter Pegel-Schwellen).

Normative Basis:
- Zielformel (copilot-instructions.md): Defekte unter die Maskierungsschwelle −6 dB
- Hörordnung §4 (hoerordnung.instructions.md): Audibility (Maskierungsschwelle
  statt Mess-Null) — Ebene 2 vor Ebene 3
- §V7 (copilot-instructions.md): Ursache statt Symptom — Stopp an der Maske,
  nicht an absoluten Pegeln
- §G5 (copilot-instructions.md): Determinismus

Verwendung in Defekt-Gates:
    from backend.core.masking_stop_criterion import masking_stop_criterion

    # In der Reparatur-Schleife:
    if masking_stop_criterion(defekt_pegel_db, maskierungspegel_db):
        break  # Defekt ist unter der Maske −6 dB → Reparatur stoppen
"""

import logging

import numpy as np

logger = logging.getLogger(__name__)

# Zielformel: Defekt muss 6 dB unter der Maskierungsschwelle liegen
MASKING_STOP_OFFSET_DB = -6.0


def masking_stop_criterion(
    defekt_pegel_db: float,
    maskierungspegel_db: float,
    offset_db: float = MASKING_STOP_OFFSET_DB,
) -> bool:
    """
    Prüft ob die Reparatur gestoppt werden soll (Zielformel).

    Die Reparatur stoppt, wenn der Defekt-Pegel 6 dB unter der
    frequenzabhängigen Maskierungsschwelle liegt.

    Args:
        defekt_pegel_db: Pegel des Defekts in dB (negativ = leise)
        maskierungspegel_db: Maskierungsschwelle in dB (frequenzabhängig,
            aus ERBAuditoryMaskingModel)
        offset_db: Sicherheits-Abstand unter der Maske (Default: −6 dB,
            Zielformel copilot-instructions.md)

    Returns:
        True wenn Reparatur gestoppt werden soll (Defekt ist maskiert),
        False wenn Reparatur fortgesetzt werden soll.

    NaN/Inf-Schutz (§0a (copilot-instructions.md)): NaN/Inf-Eingaben
        führen zu False (Reparatur wird fortgesetzt — fail-safe).
    """
    # NaN/Inf-Guard (§0a (copilot-instructions.md))
    if not np.isfinite(defekt_pegel_db) or not np.isfinite(maskierungspegel_db):
        logger.debug(
            "masking_stop_criterion: NaN/Inf-Eingabe (defekt=%s, maske=%s) — Reparatur wird fortgesetzt (§0a)",
            defekt_pegel_db,
            maskierungspegel_db,
        )
        return False

    # Zielformel: Defekt < Maske + offset_db → stoppen
    stopp_schwelle = maskierungspegel_db + offset_db
    soll_stopp = bool(defekt_pegel_db < stopp_schwelle)

    logger.debug(
        "masking_stop_criterion: defekt=%.1f dB, maske=%.1f dB, schwelle=%.1f dB → %s",
        defekt_pegel_db,
        maskierungspegel_db,
        stopp_schwelle,
        "STOPP" if soll_stopp else "WEITER",
    )

    return bool(soll_stopp)


def masking_stop_criterion_batch(
    defekt_pegel_db: np.ndarray,
    maskierungspegel_db: np.ndarray,
    offset_db: float = MASKING_STOP_OFFSET_DB,
) -> np.ndarray:
    """
    Batch-Version: Prüft für Arrays von Pegeln ob gestoppt werden soll.

    Args:
        defekt_pegel_db: Array von Defekt-Pegeln in dB
        maskierungspegel_db: Array von Maskierungsschwellen in dB
            (gleiche Form wie defekt_pegel_db)
        offset_db: Sicherheits-Abstand (Default: −6 dB)

    Returns:
        Boolean-Array: True = stoppen, False = fortsetzen.

    NaN/Inf-Schutz (§0a (copilot-instructions.md)): NaN/Inf-Eingaben
        führen zu False (fortsetzen).
    """
    defekt = np.asarray(defekt_pegel_db, dtype=np.float64)
    maske = np.asarray(maskierungspegel_db, dtype=np.float64)

    if defekt.shape != maske.shape:
        logger.warning(
            "masking_stop_criterion_batch: Form-Mismatch (defekt=%s, maske=%s) — nutze Broadcast",
            defekt.shape,
            maske.shape,
        )

    # NaN/Inf-Guard (§0a (copilot-instructions.md))
    gueltig = np.isfinite(defekt) & np.isfinite(maske)

    stopp_schwelle = maske + offset_db
    soll_stopp = defekt < stopp_schwelle

    # NaN/Inf → False (fortsetzen)
    soll_stopp = soll_stopp & gueltig

    return np.asarray(soll_stopp, dtype=bool)  # type: ignore[no-any-return]  # numpy stubs kennen asarray nicht
