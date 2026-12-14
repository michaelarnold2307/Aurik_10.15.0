"""§2.72 Vibrato-Tiefe Guard.

Prüft nach NR/Dynamics-Phasen, ob die F0-Modulationstiefe (Vibrato) in
Vibrato-Zonen erhalten bleibt. Mehr als 10 % Reduktion → Strength × 0.5
in Vibrato-Segmenten.

Kanonische Nutzung (UV3 post-phase hook):
    from backend.core.dsp.vibrato_guard import check_vibrato_depth_preservation, VibratoDepthResult
    result = check_vibrato_depth_preservation(pre, post, sr)
    if not result.ok:
        # Strength-Reduktion um 50 % in Vibrato-Segmenten (s. §2.72)
        ...
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np

from backend.core.residuum_masking import estimate_delta_masking_jnd_db
from backend.core.vibrato_detector import measure_vibrato_preservation

logger = logging.getLogger(__name__)

# Erlaubte Tiefe-Reduktion in Prozent
VIBRATO_MAX_REDUCTION_PCT = 10.0
# P1-3-Restdeckung (§G10 (copilot-instructions.md)): §SCK-Form — Reduktion in
# Prozent ist keine dB-Größe → beschränkte lineare Relaxation der Toleranz
# bei maskiertem Phasen-Delta (volle 6-dB-JND → max. +5 Prozentpunkte).
_JND_FULL_DB = 6.0
_RELAX_CAP_PP = 5.0


@dataclass
class VibratoDepthResult:
    """Ergebnis der Vibrato-Tiefe-Messung.

    Attributes:
        depth_pre_hz: F0-Modulationstiefe vor der Phase (max-min F0 in Hz).
        depth_post_hz: F0-Modulationstiefe nach der Phase.
        depth_reduction_pct: Relative Reduktion in Prozent (0–100).
        ok: True wenn depth_reduction_pct <= effektive Toleranz (max(10 %, JND-relaxiert)).
        effective_tolerance_pct: Effektive Toleranz in Prozent (10 % + JND-Relaxation).
        masking_jnd_db: Maskierte Delta-Marge in dB (P1-3, §SOTA-PSY-A1).
    """

    depth_pre_hz: float
    depth_post_hz: float
    depth_reduction_pct: float
    ok: bool
    effective_tolerance_pct: float = VIBRATO_MAX_REDUCTION_PCT
    masking_jnd_db: float = 0.0
    measurement_status: str = "unmeasured"


def check_vibrato_depth_preservation(
    pre: np.ndarray,
    post: np.ndarray,
    sr: int,
) -> VibratoDepthResult:
    """Prüft ob die Vibrato-Tiefe durch die Phase reduziert wurde.

    Args:
        pre: Audio vor der Phase. Shape [N] oder [2, N].
        post: Audio nach der Phase.
        sr: Sample-Rate in Hz.

    Returns:
        VibratoDepthResult. ok ist nur die Eingriffsempfehlung; ein
        Annahmebeleg benötigt zusätzlich measurement_status == "measured".
    """
    _fallback = VibratoDepthResult(depth_pre_hz=0.0, depth_post_hz=0.0, depth_reduction_pct=0.0, ok=True)

    try:
        measurement = measure_vibrato_preservation(pre, post, sr)
        depth_pre = measurement.depth_pre_hz
        depth_post = measurement.depth_post_hz
        if depth_pre is None or depth_post is None:
            return _fallback

        reduction_pct = float(np.clip(100.0 * (depth_pre - depth_post) / (depth_pre + 1e-9), 0.0, 100.0))
        # P1-3-Restdeckung (§G10 (copilot-instructions.md), §SOTA-PSY-A1): maskierter Anteil des
        # Phasen-Deltas ist unhörbar → Toleranz begrenzt relaxiert (§SCK-Form).
        _jnd = estimate_delta_masking_jnd_db(pre, post, sr)
        _relax_pp = float(np.clip(_jnd.jnd_db * (_RELAX_CAP_PP / _JND_FULL_DB), 0.0, _RELAX_CAP_PP))
        _eff_tolerance_pct = VIBRATO_MAX_REDUCTION_PCT + _relax_pp
        ok = reduction_pct <= _eff_tolerance_pct

        if not ok:
            logger.info(
                "§2.72 Vibrato-Tiefe: pre=%.2f Hz post=%.2f Hz reduction=%.1f%% > %.1f%% (fest %.0f%%, JND-Relax %.1f pp)",
                depth_pre,
                depth_post,
                reduction_pct,
                _eff_tolerance_pct,
                VIBRATO_MAX_REDUCTION_PCT,
                _relax_pp,
            )

        return VibratoDepthResult(
            depth_pre_hz=round(depth_pre, 3),
            depth_post_hz=round(depth_post, 3),
            depth_reduction_pct=round(reduction_pct, 2),
            ok=ok,
            effective_tolerance_pct=round(_eff_tolerance_pct, 2),
            masking_jnd_db=round(float(_jnd.jnd_db), 3),
            measurement_status="measured",
        )

    except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as exc:
        logger.warning("Vibrato-Tiefenmessung unbewiesen, keine Eingriffsempfehlung: %s", exc)
        return _fallback
