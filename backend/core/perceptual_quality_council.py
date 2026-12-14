"""Diagnostischer Qualitätsrat: getrennte Zeugen, keine automatische Hörfreigabe.

Die fünf Dimensionen benötigen tatsächliche Messungen. Fehlende Werte sind
unbewiesen, nicht durchschnittlich gut. Die Bestandsgewichte und Material-
Erwartungen sind Projekt-Heuristiken, keine POLQA-/PEAQ-Implementierung und
keine ISO-226-Berechnung. Ihre Panel-Kalibrierung steht aus (Hörordnung §1/§7).
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# 1. Qualitäts-Dimensionen
# ═══════════════════════════════════════════════════════════════════════════════


@dataclass
class QualityDimension:
    """Eine einzelne Qualitätsdimension mit Score, Gewicht und Konfidenz."""

    name: str
    score: float | None  # None = nicht gemessen
    weight: float  # 0.0–1.0, Summe aller Weights = 1.0
    confidence: float = 1.0  # heuristisches Gewicht, keine statistische Konfidenz
    threshold_warn: float | None = None
    threshold_fail: float | None = None
    details: dict[str, Any] = field(default_factory=dict)


@dataclass
class PerceptualVerdict:
    """Vollständiges holistisches Qualitätsurteil."""

    holistic_score: float | None = None
    recommendation: str = "unproven"
    recommendation_reason: str = ""
    confidence_interval: tuple[float, float] | None = None
    dimensions: list[QualityDimension] = field(default_factory=list)
    material_baseline: float | None = None
    genre_expected: float | None = None
    restoration_gain_pct: float | None = None
    defect_improvement: dict[str, float] = field(default_factory=dict)
    scoring_method: str = "pqc_evidence_v1"
    evidence_status: str = "unproven"
    calibration_status: str = "vorbelegung_hoerpanel_offen"

    @property
    def missing_dimensions(self) -> list[str]:
        return [dimension.name for dimension in self.dimensions if dimension.score is None]

    @property
    def is_excellent(self) -> bool:
        return (
            self.calibration_status == "validated"
            and self.evidence_status == "measured"
            and self.holistic_score is not None
            and self.holistic_score >= 0.85
        )

    @property
    def is_acceptable(self) -> bool:
        return (
            self.calibration_status == "validated"
            and self.evidence_status == "measured"
            and self.holistic_score is not None
            and self.holistic_score >= 0.65
        )

    @property
    def needs_retry(self) -> bool:
        # Hörordnung §1: ein aggregierter Zeuge darf keinen Re-Run auslösen.
        return False


# ═══════════════════════════════════════════════════════════════════════════════
# 2. Material- und Genre-Erwartungen (Projekt-Heuristiken)
# ═══════════════════════════════════════════════════════════════════════════════

# Material-adaptive Bestands-Erwartungen; Panel-Kalibrierung offen.
_MATERIAL_QUALITY_BASELINE: dict[str, dict[str, float]] = {
    "wax_cylinder": {"mos": 3.0, "goals": 0.45, "temporal": 0.50, "gain": 0.60, "residual": 0.45},
    "shellac": {"mos": 3.3, "goals": 0.50, "temporal": 0.55, "gain": 0.55, "residual": 0.50},
    "lacquer_disc": {"mos": 3.3, "goals": 0.50, "temporal": 0.55, "gain": 0.55, "residual": 0.50},
    "vinyl": {"mos": 3.7, "goals": 0.60, "temporal": 0.65, "gain": 0.45, "residual": 0.60},
    "tape": {"mos": 3.9, "goals": 0.65, "temporal": 0.70, "gain": 0.40, "residual": 0.65},
    "reel_tape": {"mos": 4.0, "goals": 0.70, "temporal": 0.75, "gain": 0.35, "residual": 0.70},
    "cassette": {"mos": 3.5, "goals": 0.55, "temporal": 0.60, "gain": 0.50, "residual": 0.55},
    "wire_recording": {"mos": 3.2, "goals": 0.48, "temporal": 0.52, "gain": 0.58, "residual": 0.48},
    "cd_digital": {"mos": 4.3, "goals": 0.80, "temporal": 0.85, "gain": 0.15, "residual": 0.85},
    "streaming": {"mos": 4.2, "goals": 0.78, "temporal": 0.82, "gain": 0.18, "residual": 0.82},
}

# Genre-spezifische Qualitäts-Modifier (Multiplikator auf Goals-Erwartung)
_GENRE_QUALITY_MODIFIER: dict[str, float] = {
    # §v10.0.5: Alle 19 Genres vervollständigt
    "schlager": 1.05,
    "rock": 0.95,
    "pop": 1.00,
    "jazz": 1.08,
    "classical": 1.10,
    "klassik": 1.10,
    "oper": 1.10,
    "electronic": 0.90,
    "folk": 1.02,
    "metal": 0.92,
    "hiphop": 0.93,
    "hip-hop": 0.93,
    "rnb": 1.00,
    "soul": 1.02,
    "blues": 1.03,
    "country": 1.01,
    "funk": 0.98,
    "latin": 1.00,
    "gospel": 1.02,
    "reggae": 0.97,
    "ambient": 0.95,
    "world": 1.00,
}


# ═══════════════════════════════════════════════════════════════════════════════
# 3. Projekt-Gewichtung (nicht aus ISO-226-Konturen berechnet)
# ═══════════════════════════════════════════════════════════════════════════════

# Goal-Gewichte basierend auf perzeptiver Relevanz pro Frequenzbereich
_PSYCHOACOUSTIC_GOAL_WEIGHTS: dict[str, float] = {
    # Tiefen (20–200 Hz): Bass-Punch, Groove, Räumlichkeit-Tiefe
    "bass_praesenz": 0.12,
    "punch": 0.08,
    "groove": 0.10,
    # Mitten (200–2000 Hz): Wärme, Natürlichkeit, Text, Artikulation
    "waerme": 0.15,
    "natuerlichkeit": 0.12,
    "textverstaendlichkeit": 0.10,
    "artikulation": 0.08,
    "emotionalitaet": 0.10,
    "authentizitaet": 0.08,
    # Höhen (2000–20000 Hz): Brillanz, Transparenz, Luft
    "brillanz": 0.10,
    "transparenz": 0.08,
    "hoehen_luft": 0.06,
    # Räumlich
    "raeumlichkeit": 0.07,
    # Dynamik
    "mikrodynamik": 0.06,
    "makrodynamik": 0.05,
}


# ═══════════════════════════════════════════════════════════════════════════════
# 4. Hauptklasse
# ═══════════════════════════════════════════════════════════════════════════════


class PerceptualQualityCouncil:
    """Report-only-Zusammenfassung vorhandener Qualitätsmessungen.

    Verwendet ein 5-Dimensionen-Modell mit psychoakustischer Gewichtung,
    material-adaptiven Baselines und genre-spezifischen Erwartungen.
    """

    def evaluate(
        self,
        versa_mos: float = 0.0,
        musical_goals: dict[str, float] | None = None,
        material: str = "unknown",
        defect_severity: float | None = None,
        excellence_score: float | None = None,
        pre_restoration_mos: float = 0.0,
        pre_restoration_goals: dict[str, float] | None = None,
        genre_label: str = "",
        defect_types: list[str] | None = None,
        *,
        temporal_consistency: float | None = None,
    ) -> PerceptualVerdict:
        """Führt die vollständige holistische Bewertung durch.

        Args:
            versa_mos: VERSA MOS Score (1.0–5.0)
            musical_goals: 15 Musical Goal Scores (je 0.0–1.0)
            material: Material-Typ (vinyl, cassette, etc.)
            defect_severity: Gemessene AUSGANGS-Defektschwere (0.0–1.0), nicht der Eingang.
            excellence_score: ExzellenzDenker-Score (0.0–1.0)
            pre_restoration_mos: VERSA MOS des Originals (für Gain-Berechnung)
            pre_restoration_goals: Goals des Originals (für Gain-Berechnung)
            genre_label: Genre für Erwartungs-Modulation
            defect_types: Liste der reparierten Defekt-Typen
            temporal_consistency: Separat gemessener zeitlicher Erhalt, nie Goal-Streuung.
        """
        goals = musical_goals or {}
        observations = {
            **goals,
            **{f"pre_{key}": value for key, value in (pre_restoration_goals or {}).items()},
            "versa_mos": versa_mos,
            "pre_restoration_mos": pre_restoration_mos,
            "defect_severity": defect_severity,
            "excellence_score": excellence_score,
            "temporal_consistency": temporal_consistency,
        }
        for name, value in observations.items():
            if value is None:
                continue
            upper = 5.0 if name in {"versa_mos", "pre_restoration_mos"} else 1.0
            if not math.isfinite(value) or not 0.0 <= value <= upper:
                logger.warning("PQC: %s ist nicht endlich oder außerhalb des Messbereichs: %r", name, value)
                raise ValueError(f"{name} muss endlich und im Bereich [0, {upper}] sein")
        baseline = _MATERIAL_QUALITY_BASELINE.get(material, {})
        genre_mod = _GENRE_QUALITY_MODIFIER.get(genre_label.lower(), 1.0)

        dimensions: list[QualityDimension] = []

        # ── Dimension 1: VERSA MOS (objektive Sprach-/Musikqualität) ──────
        mos_norm = float(np.clip((versa_mos - 1.0) / 4.0, 0.0, 1.0)) if versa_mos > 0 else None
        mos_conf = 0.85 if mos_norm is not None else 0.0
        mos_baseline = (baseline["mos"] - 1.0) / 4.0 if baseline else None
        mos_warn = max(0.35, mos_baseline - 0.10) if mos_baseline is not None else None
        mos_fail = max(0.20, mos_baseline - 0.20) if mos_baseline is not None else None
        dimensions.append(
            QualityDimension(
                name="VERSA MOS",
                score=mos_norm,
                weight=0.25,
                confidence=mos_conf,
                threshold_warn=mos_warn,
                threshold_fail=mos_fail,
            )
        )

        # ── Dimension 2: Musical Goals (gewichtet, psychoakustisch) ───────
        goal_weighted = 0.0
        goal_total_w = 0.0
        for goal_name, score in goals.items():
            w = _PSYCHOACOUSTIC_GOAL_WEIGHTS.get(goal_name, 0.05)
            goal_weighted += score * w
            goal_total_w += w
        goal_score = goal_weighted / goal_total_w if goal_total_w > 0 else None
        goal_conf = 0.90 if goal_score is not None else 0.0
        goal_baseline = baseline["goals"] * genre_mod if baseline else None
        dimensions.append(
            QualityDimension(
                name="Musical Goals",
                score=goal_score,
                weight=0.30,
                confidence=goal_conf,
                threshold_warn=goal_baseline - 0.08 if goal_baseline is not None else None,
                threshold_fail=goal_baseline - 0.20 if goal_baseline is not None else None,
            )
        )

        # Goal-Dimensionen sind keine zeitlichen Stichproben.
        temporal_score = temporal_consistency
        temporal_conf = 0.60 if temporal_score is not None else 0.0
        dimensions.append(
            QualityDimension(
                name="Temporal Consistency",
                score=temporal_score,
                weight=0.15,
                confidence=temporal_conf,
                threshold_warn=0.55,
                threshold_fail=0.35,
            )
        )

        # ── Dimension 4: Restoration Gain (Delta zum Original) ────────────
        gain_score: float | None = None
        if pre_restoration_mos > 0 and versa_mos > 0:
            mos_gain = versa_mos - pre_restoration_mos
            gain_score = float(np.clip(0.5 + mos_gain / 3.0, 0.0, 1.0))
        elif pre_restoration_goals and goals:
            goal_deltas = []
            for g_name in sorted(set(pre_restoration_goals) & set(goals)):
                goal_deltas.append(goals[g_name] - pre_restoration_goals[g_name])
            if goal_deltas:
                avg_delta = float(np.mean(goal_deltas))
                gain_score = float(np.clip(0.5 + avg_delta * 2.0, 0.0, 1.0))
        gain_conf = 0.75 if gain_score is not None else 0.0
        dimensions.append(
            QualityDimension(
                name="Restoration Gain",
                score=gain_score,
                weight=0.15,
                confidence=gain_conf,
                threshold_warn=0.40,
                threshold_fail=0.25,
            )
        )

        # ── Dimension 5: Defect Residual (Exzellenz + Defekt-Schwere) ─────
        residual_score = (
            float(np.clip(0.30 * excellence_score + 0.70 * (1.0 - defect_severity), 0.0, 1.0))
            if excellence_score is not None and defect_severity is not None
            else None
        )
        dimensions.append(
            QualityDimension(
                name="Defect Residual",
                score=residual_score,
                weight=0.15,
                confidence=0.70 if residual_score is not None else 0.0,
                threshold_warn=baseline["residual"] - 0.08 if baseline else None,
                threshold_fail=baseline["residual"] - 0.20 if baseline else None,
            )
        )

        # ── Holistic Aggregation (gewichteter Mittelwert mit Konfidenz) ────
        weighted_sum = 0.0
        total_weight = 0.0
        for d in dimensions:
            if d.score is None:
                continue
            effective_w = d.weight * d.confidence
            weighted_sum += d.score * effective_w
            total_weight += effective_w

        holistic = float(np.clip(weighted_sum / total_weight, 0.0, 1.0)) if total_weight > 0 else None
        missing = [d.name for d in dimensions if d.score is None]
        rec = "unproven" if missing else "report_only"
        reason = (
            f"Messungen fehlen: {', '.join(missing)}"
            if missing
            else "Messungen vorhanden; Panel-Kalibrierung und Hörfreigabe bleiben separat"
        )
        if missing:
            logger.warning("PQC unbewiesen: %s", reason)

        # ── Restoration Gain % (wie viel besser als Original) ───────────────
        gain_pct = None
        if pre_restoration_mos > 0 and versa_mos > 0:
            gain_pct = (versa_mos - pre_restoration_mos) / max(pre_restoration_mos, 1.0) * 100.0

        # ── Defect-Verbesserung ──────────────────────────────────────────────
        defect_improvement: dict[str, float] = {}
        if defect_types and pre_restoration_goals and goals:
            for dt in defect_types:
                dt_key = dt.lower().replace(" ", "_")
                if dt_key in goals and dt_key in pre_restoration_goals:
                    defect_improvement[dt] = goals[dt_key] - pre_restoration_goals[dt_key]

        return PerceptualVerdict(
            holistic_score=holistic,
            recommendation=rec,
            recommendation_reason=reason,
            confidence_interval=None,
            dimensions=dimensions,
            material_baseline=baseline.get("goals"),
            genre_expected=goal_baseline,
            restoration_gain_pct=gain_pct,
            defect_improvement=defect_improvement,
            scoring_method="pqc_evidence_v1",
            evidence_status="unproven" if missing else "measured",
        )


# Singleton
_instance: PerceptualQualityCouncil | None = None


def get_perceptual_council() -> PerceptualQualityCouncil:
    global _instance
    if _instance is None:
        _instance = PerceptualQualityCouncil()
    return _instance
