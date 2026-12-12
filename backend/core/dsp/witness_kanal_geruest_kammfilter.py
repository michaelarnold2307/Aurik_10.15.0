"""Witness-Kopf kammfilter — Kanal-Gerüst der Disziplin Phasen/Kammfilter (2026-12-12).

Vorbereitung der OFFEN-Disziplin Phasen-/Kammfilter-Artefakte
(WETTBEWERBS_PARITAET.md) auf den SOTA-2026-Stand: defekt-spezifischer
Witness-/DRT-Zyklus nach dem Haus-Muster `witness_kopf_wow.py`
(D-K3-95-Folge). Der Reparatur-Kopf ist noch NICHT trainiert
(`models/klassen_koepfe/witness_kammfilter_best.pt` und
`models/witness_kammfilter/witness.pt` fehlen) — dieses Modul ist das
fail-closed-Gerüst, das die Produktions-Semantik festlegt, ohne Audio zu fassen:

- Fail-closed: fehlender Kopf-/Witness-Checkpoint oder ungültige Abtastrate ⇒
  None (Aufrufer = Pass-Through, §V6 (copilot-instructions.md) mit
  logger.warning) — vor der Gate-Bestehung ist None der einzige legale Pfad.
- Aktivierung NUR über ein künftiges `use_witness_kopf_kammfilter`-Flag
  (Default AUS, Muster wow); der Flip ist klangwirksam und läuft über §4 —
  KEIN Flag-Flip in diesem Gerüst, kein Import des Flag-Moduls.
- Deployment-Stufe nach Gate-Bestehung: Trigger-Maske (Witness P > threshold),
  200-ms-Hann-Fades (§III (copilot-instructions.md): 6 dB/200 ms Soft-Knee),
  Never-worsen-Guard und DRT-11-Kontext-Sperre (anteil_trigger >
  _MAX_TRIGGER_ANTEIL ⇒ Kontext-Sperre) werden 1:1 aus `witness_kopf_wow.py`
  übernommen — eine Quelle, keine Zweit-Implementierung.
- Deterministisch: reine Inferenz, kein Zufall (§G5 (copilot-instructions.md)).
- Messung/Annahme: `scripts/verify_kammfilter_gate.py` (Vorprüfung) → kanonisch
  `scripts/verify_witness_kopf_gate.py` (Gewinn-Arm Q, Schutz-Arm Never-worsen,
  §4-Hörbeleg D-K3-155).

Hinweis zur Defekt-Klasse: kammfilter hat derzeit keine k398-Regionen im
Manifest (docs/reports/current/2026-11-19_offene_punkte_produktreife.md:
„Datenpfad fehlt“) — die Vorprüfung des Gate-Gerüsts meldet das fail-closed
(manifest_regionen), bis `scripts/erstelle_klassen_paare.py` Regionen liefert.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[3]

_KOPF_CKPT = _ROOT / "models" / "klassen_koepfe" / "witness_kammfilter_best.pt"
_WITNESS_CKPT = _ROOT / "models" / "witness_kammfilter" / "witness.pt"
_TARGET_SR = 44100
_DEFAULT_THRESHOLD = 0.5
_MAX_TRIGGER_ANTEIL = 0.5  # DRT-11-Kontext-Sperre: anteil_trigger > _MAX_TRIGGER_ANTEIL ⇒ Bypass


def witness_kopf_kammfilter(
    audio: np.ndarray,
    sample_rate: int,
    threshold: float = _DEFAULT_THRESHOLD,
) -> np.ndarray | None:
    """kammfilter-Reparatur via Witness-Kopf; None = Pass-Through (fail-closed).

    Args:
        audio: Mono-Waveform (N,) float32.
        sample_rate: Abtastrate (44,1 kHz erwartet).
        threshold: Witness-Detektionsschwelle (P > threshold ⇒ Kopf aktiv;
            wirkt erst in der Deployment-Stufe).

    Returns:
        Repariertes Mono-Signal (N,) float32 — oder None (Ersatzpfad).
    """
    if not _KOPF_CKPT.is_file():
        logger.warning("Witness-Kopf kammfilter: Kopf-Checkpoint fehlt (%s) — Ersatzpfad.", _KOPF_CKPT)
        return None
    if not _WITNESS_CKPT.is_file():
        logger.warning("Witness-Kopf kammfilter: Witness-Checkpoint fehlt (%s) — Ersatzpfad.", _WITNESS_CKPT)
        return None
    if int(sample_rate) <= 0:
        logger.warning("Witness-Kopf kammfilter: sr=%d ungültig — Ersatzpfad.", sample_rate)
        return None
    # Deployment-Stufe nach Gate-Bestehung: wow-Semantik (Trigger-Maske,
    # 200-ms-Fades, Never-worsen-Guard, DRT-11-Kontext-Sperre) hier 1:1
    # aus witness_kopf_wow.py übernehmen.
    logger.warning(
        "Witness-Kopf kammfilter: Reparatur-Kopf noch nicht trainiert — Ersatzpfad (§V6 (copilot-instructions.md))."
    )
    return None
