"""§Ebene-1 (Hörordnung) Level-1 Invariants Guard — Aurik 10.0.0

Misst die fünf unverhandelbaren Hör-Invarianten nach jeder Phase:
  1. Stimm-Identität (singer_identity_cosine ≥ 0.92)
  2. Konsonanten-/Atem-Energie (consonant_clarity ≥ 0.85)
  3. Vibrato-Erhalt (Rate-Fehler ≤ 0.3 Hz, Tiefen-Erhalt ≥ 0.85)
  4. Dynamikbogen (EmotionalArc-Korrelation ≥ Schwelle)
  5. Atem-Zeitstruktur (Anzahl/Position der Atemer ≤ 10 % Änderung durch NR)

Verletzt eine Phase eine dieser Invarianten, wird die **verursachende Phase
zurückgenommen oder geblendet** — nicht erst am Pipeline-Ende „wiederhergestellt".

Kanonische Nutzung (UV3 post-phase hook):
    from backend.core.dsp.level_1_invariants_guard import check_level_1_invariants, Level1Result
    result = check_level_1_invariants(pre, post, sr, context)
    # UV3 blendet Phase wenn result.blend_factor < 1.0

Reference: .github/instructions/hoerordnung.instructions.md §3
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from backend.core.audio_layout import mono_mix, to_channels_first

# pylint: disable=import-outside-toplevel

logger = logging.getLogger(__name__)

# ── Invariant-Schwellen (aus Hörordnung §3) ────────────────────────────────
_SINGER_IDENTITY_THRESHOLD = 0.92
_CONSONANT_CLARITY_THRESHOLD = 0.85
_VIBRATO_RATE_ERROR_HZ = 0.3
_VIBRATO_DEPTH_PRESERVATION = 0.85
_EMOTIONAL_ARC_CORRELATION_THRESHOLD = 0.70  # aus Spec 01 §2.35e-ii
_BREATH_CHANGE_PERCENT = 0.10  # max 10 % Änderung


# ── Domänen-Regel §III.11 (copilot-instructions.md) ─────────────


def resemblyzer_music_unlocked() -> bool:
    """Ist der Sprach-Embedder (Resemblyzer/LibriSpeech) als Richter freigegeben?

    EINE Quelle für alle Aufrufer (§G9 copilot-instructions.md): Ebene-1-Guard,
    phase_65 und die VQI-Messung. Das Flag wird zur Laufzeit am Modul gelesen,
    damit Tests und Konfiguration es wirksam umschalten können.
    """
    try:
        import backend.core.music_model_flags as _mmf

        return bool(getattr(_mmf, "use_resemblyzer_music", False))
    except Exception as _exc:  # pylint: disable=broad-except
        logger.warning("Resemblyzer-Domänen-Flag nicht lesbar (%s) — DSP-Proxy (§V6 copilot-instructions.md)", _exc)
        return False


def _to_mono_float(audio: np.ndarray) -> np.ndarray:
    """Mono-Normalisierung (channels-first (C, N) bevorzugt, (N, C) bedient) → float64."""
    _arr = mono_mix(np.asarray(audio))
    _clean: np.ndarray = np.nan_to_num(_arr.astype(np.float64), nan=0.0, posinf=0.0, neginf=0.0)
    return _clean


def _plugin_available(plugin: object) -> bool:
    """Prüft die Plugin-Verfügbarkeit — Attribut ODER Methode (beide Formen existieren)."""
    _av = getattr(plugin, "available", None)
    if callable(_av):
        try:
            return bool(_av())
        except Exception:  # pylint: disable=broad-except
            # §G8 (copilot-instructions.md): fehlgeschlagene Verfügbarkeitsprüfung
            # gilt als „nicht verfügbar" — transparent auf Debug-Level.
            logger.debug("§G8 (copilot-instructions.md) Verfügbarkeitsprüfung des Plugins fehlgeschlagen → False")
            return False
    return bool(_av)


def measure_singer_identity_cosine(
    pre: np.ndarray,
    post: np.ndarray,
    sr: int,
    *,
    plugin: object | None = None,
    plugin_getter: Any = None,
) -> float | None:
    """Kanonische Stimm-Identitäts-Messung (§0p / Hörordnung Ebene 1) — domänenrein.

    Ein auf SPRACHE trainiertes Embedding (Resemblyzer/LibriSpeech) darf Musik
    und Gesang nicht beurteilen, solange kein Musik-Fine-Tune vorliegt (§III.11
    copilot-instructions.md). Daher:

    1. Resemblyzer-Embedding **nur** mit Freigabe (`use_resemblyzer_music`);
    2. sonst der domänenneutrale DSP-Proxy (MFCC- + spektraler
       Centroid-Korrelation) — genau der Pfad, der zuvor schon der Ersatz war.

    Rückgabe: Kosinus in [0, 1] oder ``None``, wenn keine Messung möglich ist
    (konstantes/stummes Signal). ``None`` bedeutet ausdrücklich NICHT „schlecht":
    Ohne Messwert darf kein Eingriff bestraft werden
    (§V6 copilot-instructions.md / Zeuge-Prinzip). Deterministisch (§G5 GEBOTE.md).
    """
    _mono_pre = _to_mono_float(pre)
    _mono_post = _to_mono_float(post)
    if resemblyzer_music_unlocked():
        _pl = plugin
        if _pl is None:
            try:
                if plugin_getter is not None:
                    _pl = plugin_getter()
                else:
                    from plugins.resemblyzer_plugin import get_resemblyzer_plugin

                    _pl = get_resemblyzer_plugin()
            except Exception as _exc:  # pylint: disable=broad-except
                logger.warning("Resemblyzer-Embedder nicht ladbar (%s) — DSP-Proxy (§V6 copilot-instructions.md)", _exc)
                _pl = None
        if _pl is not None and _plugin_available(_pl):
            # Plugin-API ist duck-typed (Package-Kaskade oder ONNX-Fassade) →
            # bewusst dynamisch, geprüft über _plugin_available oben.
            _pl_dyn: Any = _pl
            try:
                _e_pre = _pl_dyn.embed(_mono_pre, sr)
                _e_post = _pl_dyn.embed(_mono_post, sr)
                if _e_pre is not None and _e_post is not None:
                    _cos = float(_pl_dyn.cosine_similarity(_e_pre, _e_post))
                    return float(np.clip(_cos, 0.0, 1.0))
            except Exception as _exc:  # pylint: disable=broad-except
                logger.warning(
                    "Resemblyzer-Messung fehlgeschlagen (%s) — DSP-Proxy (§V6 copilot-instructions.md)", _exc
                )
    else:
        logger.debug("Singer-Identität: Sprach-Embedder gesperrt (§III.11 copilot-instructions.md) — DSP-Proxy aktiv")
    # Der DSP-Proxy braucht messbares Signal: konstant/stumm ⇒ kein Messwert.
    if _mono_pre.size < 256 or _mono_post.size < 256:
        logger.debug("Singer-Identität nicht messbar (Signal zu kurz) — kein Messwert")
        return None
    if float(np.std(_mono_pre)) < 1e-6 or float(np.std(_mono_post)) < 1e-6:
        logger.debug("Singer-Identität nicht messbar (konstantes Signal) — kein Messwert")
        return None
    # Domänenneutraler Proxy: dieselbe Rechnung wie im bisherigen Ersatzpfad.
    _guard = get_level_1_guard()
    _mfcc = _guard._mfcc_correlation(_mono_pre, _mono_post, sr)  # pylint: disable=protected-access
    _cent = _guard._spectral_centroid_correlation(_mono_pre, _mono_post, sr)  # pylint: disable=protected-access
    if _mfcc is None or _cent is None:
        return None
    _proxy = float(np.clip((_mfcc + _cent) / 2.0, 0.0, 1.0))
    if not np.isfinite(_proxy):
        logger.warning("Singer-Identitäts-Proxy nicht endlich — kein Messwert (§V6 copilot-instructions.md)")
        return None
    return _proxy


@dataclass
class Level1Result:
    """Ergebnis der Ebene-1-Invarianten-Prüfung.

    Attributes:
        singer_identity: Cosine-Score [0,1] (≥ 0.92 erforderlich).
        consonant_clarity: Klarheits-Score [0,1] (≥ 0.85 erforderlich).
        vibrato_rate_error_hz: Fehler in Hz (≤ 0.3 Hz erforderlich).
        vibrato_depth_preservation: Erhaltung [0,1] (≥ 0.85 erforderlich).
        emotional_arc_correlation: Korrelation [-1,1] (≥ 0.70 erforderlich).
        breath_change_percent: Änderung in % (≤ 0.10 = 10 % erforderlich).
        blend_factor: Empfohlener Blend-Faktor für die Phase
            (1.0 = kein Eingriff, < 1.0 = Strength reduzieren).
        violated_invariants: Liste der verletzten Invarianten-Namen.
        singer_identity_cosine_muq: Zusätzlicher report-only MuQ-MuLan-
            Identitäts-Kosinus [0,1] (KP-3, Pfad A — kein Veto). None wenn kein
            Messwert vorliegt. Ändert KEINE Schwelle/Veto-Logik (§III.11
            (copilot-instructions.md)).
    """

    singer_identity: float | None = None
    consonant_clarity: float | None = None
    vibrato_rate_error_hz: float | None = None
    vibrato_depth_preservation: float | None = None
    emotional_arc_correlation: float | None = None
    breath_change_percent: float | None = None
    blend_factor: float = 1.0
    violated_invariants: list[str] = field(default_factory=list)
    singer_identity_cosine_muq: float | None = None
    measurement_methods: dict[str, str] = field(default_factory=dict)
    sample_count: int = 0
    sample_rate: int = 0

    @property
    def unmeasured_invariants(self) -> list[str]:
        values = {
            "singer_identity": self.singer_identity,
            "consonant_clarity": self.consonant_clarity,
            "vibrato_rate": self.vibrato_rate_error_hz,
            "vibrato_depth": self.vibrato_depth_preservation,
            "emotional_arc": self.emotional_arc_correlation,
            "breath_structure": self.breath_change_percent,
        }
        return [name for name, value in values.items() if value is None or not np.isfinite(value)]

    @property
    def evidence_complete(self) -> bool:
        """Alle skalaren Messwerte vorhanden; keine Volltitel- oder Panelabnahme."""
        return not self.unmeasured_invariants

    def as_evidence(self) -> dict[str, Any]:
        """Messabdeckung, nicht Wohlklangfreigabe; None bleibt auch im Export None."""
        from dataclasses import asdict

        return {
            **asdict(self),
            "schema": "aurik.phase_hearing/1",
            "scope": "paired_phase_segment",
            "evidence_complete": self.evidence_complete,
            "unmeasured_invariants": self.unmeasured_invariants,
            "report_only_invariants": ["breath_structure"],
            "calibration_status": "vorbelegung_hoerpanel_offen",
            "measurement_limits": {
                "vibrato": "paired_4s_windows_full_sequence; nsdf_cycle_refinement; synthetic_calibration_only",
                "breath_structure": "level_matched_noise_candidates; report_only; singing_breath_calibration_open",
                "singer_identity": "similarity_witness; not_a_quality_oracle",
            },
        }


# ── Singleton für teure Metriken (Resemblyzer, etc.) ───────────────────────
_instance: Level1InvariantsGuard | None = None
_lock = threading.Lock()


def get_level_1_guard() -> Level1InvariantsGuard:
    """Thread-safe Singleton accessor."""
    global _instance  # pylint: disable=global-statement
    if _instance is None:
        with _lock:
            if _instance is None:
                _instance = Level1InvariantsGuard()
    return _instance


class Level1InvariantsGuard:
    """§Ebene-1 Invarianten-Wächter.

    Misst alle fünf Hör-Invarianten und berechnet den Blend-Faktor
    basierend auf der Schwere der Verletzungen.
    """

    def __init__(self) -> None:
        # Resemblyzer-Witness (2026-09-13): das Resemblyzer-Package ist in manchen
        # Umgebungen nicht importierbar — das Plugin liefert die Kaskade
        # Package→ONNX→None (plugins/resemblyzer_plugin.py, opset-17-Export,
        # Parität cos=1.0000). Der alte Import "Resemblyzer" (falscher
        # Paketname, Großbuchstabe) schlug immer fehl und deaktivierte den
        # echten ML-Pfad still — Produktionsbefund §Ebene-1.
        self._resemblyzer_plugin: object | None = None
        if not resemblyzer_music_unlocked():
            # §III.11 copilot-instructions.md: Ein sprachtrainiertes Embedding ist
            # ohne Musik-Fine-Tune kein zulässiger Richter über Musik/Gesang — der
            # DSP-Proxy trägt die Stimm-Identität, das Modell wird nicht geladen.
            logger.debug(
                "§Ebene-1: Resemblyzer gesperrt (Sprach-Modell, §III.11 copilot-instructions.md) — "
                "DSP-Proxy (MFCC + Centroid) trägt die Stimm-Identität"
            )
            return
        try:
            from plugins.resemblyzer_plugin import get_resemblyzer_plugin

            self._resemblyzer_plugin = get_resemblyzer_plugin()
        except Exception:
            # §V74 (VERBOTEN.md): kein stilles except:pass — Resemblyzer ist optional,
            # der fehlende Import wird bewusst akzeptiert (DSP-Ersatzpfad greift).
            logger.debug("Resemblyzer-Witness nicht verfügbar — DSP-Ersatzpfad aktiv")

    def check(
        self,
        pre: np.ndarray,
        post: np.ndarray,
        sr: int,
        context: dict[str, object] | None = None,
    ) -> Level1Result:
        """Prüft alle fünf Ebene-1-Invarianten.

        Args:
            pre: Audio vor der Phase. Shape [N] oder [2, N].
            post: Audio nach der Phase.
            sr: Sample-Rate in Hz.
            context: Optionale Messungen genau dieses Vorher-/Nachher-Paares.

        Returns:
            Level1Result mit Scores und blend_factor.
        """
        if sr <= 0:
            raise ValueError("Ebene-1-Messung benötigt eine positive Abtastrate")
        _fallback = Level1Result()

        try:
            pre = to_channels_first(np.asarray(pre, dtype=np.float32))
            post = to_channels_first(np.asarray(post, dtype=np.float32))
            if (
                pre.ndim not in (1, 2)
                or pre.shape != post.shape
                or pre.shape[-1] < 256
                or not np.isfinite(pre).all()
                or not np.isfinite(post).all()
            ):
                logger.warning("Ebene-1-Messung unbewiesen: ungleiche, zu kurze oder nichtendliche Audios")
                return _fallback

            # ── Invariante 1: Stimm-Identität ──────────────────────────────
            singer_identity = self._measure_singer_identity(pre, post, sr, context)

            # ── MuQ-MuLan-Identitäts-Zeuge (KP-3, Pfad A — zusätzlicher
            #    report-only Witness, kein Veto). Misst IMMER, ändert keine
            #    Schwelle und flippt kein Flag (§III.11 (copilot-instructions.md)).
            singer_identity_cosine_muq = self._measure_music_identity_muq(pre, post, sr)

            # ── Invariante 2: Konsonanten-/Atem-Energie ────────────────────
            consonant_clarity = self._measure_consonant_clarity(pre, post, sr)

            # ── Invariante 3: Vibrato-Erhalt ───────────────────────────────
            vibrato_rate_error, vibrato_depth = self._measure_vibrato_preservation(pre, post, sr, context)

            # ── Invariante 4: Dynamikbogen ─────────────────────────────────
            emotional_arc_corr = self._measure_emotional_arc(pre, post, sr)

            # ── Invariante 5: Atem-Zeitstruktur ────────────────────────────
            breath_change = self._measure_breath_structure(pre, post, sr, context)

            # ── Blend-Faktor berechnen ─────────────────────────────────────
            violated = []
            blend = 1.0

            values = [
                singer_identity,
                consonant_clarity,
                vibrato_rate_error,
                vibrato_depth,
                emotional_arc_corr,
                breath_change,
                singer_identity_cosine_muq,
            ]
            names = (
                "singer_identity",
                "consonant_clarity",
                "vibrato_rate",
                "vibrato_depth",
                "emotional_arc",
                "breath_structure",
                "muq",
            )
            for index, value in enumerate(values):
                if value is not None and not np.isfinite(value):
                    logger.warning("Ebene-1-Messung %s unbewiesen: nichtendlicher Messwert", names[index])
                    values[index] = None
            (
                singer_identity,
                consonant_clarity,
                vibrato_rate_error,
                vibrato_depth,
                emotional_arc_corr,
                breath_change,
                singer_identity_cosine_muq,
            ) = values

            if singer_identity is not None and singer_identity < _SINGER_IDENTITY_THRESHOLD:
                violated.append("singer_identity")
                blend = min(blend, float(np.clip(singer_identity / _SINGER_IDENTITY_THRESHOLD * 0.5, 0.1, 0.8)))

            if consonant_clarity is not None and consonant_clarity < _CONSONANT_CLARITY_THRESHOLD:
                violated.append("consonant_clarity")
                blend = min(blend, float(np.clip(consonant_clarity / _CONSONANT_CLARITY_THRESHOLD * 0.5, 0.1, 0.8)))

            if vibrato_rate_error is not None and vibrato_rate_error > _VIBRATO_RATE_ERROR_HZ:
                violated.append("vibrato_rate")
                blend = min(blend, float(np.clip(1.0 - vibrato_rate_error / 1.0, 0.1, 0.7)))

            if vibrato_depth is not None and vibrato_depth < _VIBRATO_DEPTH_PRESERVATION:
                violated.append("vibrato_depth")
                blend = min(blend, float(np.clip(vibrato_depth / _VIBRATO_DEPTH_PRESERVATION * 0.5, 0.1, 0.8)))

            if emotional_arc_corr is not None and emotional_arc_corr < _EMOTIONAL_ARC_CORRELATION_THRESHOLD:
                violated.append("emotional_arc")
                blend = min(
                    blend, float(np.clip(emotional_arc_corr / _EMOTIONAL_ARC_CORRELATION_THRESHOLD * 0.5, 0.1, 0.8))
                )

            if breath_change is not None and breath_change > _BREATH_CHANGE_PERCENT:
                # Rauschen ist kein bestätigter Gesangsatem: Hörordnung §1, Zeugen-Rolle.
                logger.info(
                    "Atemkandidaten-Zeitstruktur verändert (%.1f%%), nur Zeuge: Gesangsatem-Kalibrierung offen",
                    100.0 * breath_change,
                )

            if violated:
                logger.info(
                    "§Ebene-1 Invarianten verletzt: %s → blend=%.2f",
                    ", ".join(violated),
                    blend,
                )

            return Level1Result(
                singer_identity=round(singer_identity, 4) if singer_identity is not None else None,
                consonant_clarity=round(consonant_clarity, 4) if consonant_clarity is not None else None,
                vibrato_rate_error_hz=round(vibrato_rate_error, 3) if vibrato_rate_error is not None else None,
                vibrato_depth_preservation=round(vibrato_depth, 4) if vibrato_depth is not None else None,
                emotional_arc_correlation=round(emotional_arc_corr, 4) if emotional_arc_corr is not None else None,
                breath_change_percent=round(breath_change, 4) if breath_change is not None else None,
                blend_factor=round(blend, 3),
                violated_invariants=violated,
                singer_identity_cosine_muq=(
                    round(singer_identity_cosine_muq, 4) if singer_identity_cosine_muq is not None else None
                ),
                measurement_methods={
                    "singer_identity": "paired_vqi_or_canonical_identity_measurement",
                    "consonant_clarity": "band_amplitude_ratio_2_4khz_proxy",
                    "vibrato": "paired_nsdf_modulation_fit_worst_window",
                    "emotional_arc": "preservation_metrics",
                    "breath_structure": "level_matched_noise_segments_count_and_overlap_report_only",
                },
                sample_count=pre.shape[-1],
                sample_rate=sr,
            )

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as exc:
            logger.warning("Level-1 Invarianten nicht messbar, kein Annahmebeleg: %s", exc)
            return _fallback

    def _measure_singer_identity(
        self,
        pre: np.ndarray,
        post: np.ndarray,
        sr: int,
        context: dict[str, object] | None,
    ) -> float | None:
        """Misst Stimm-Identität über die kanonische, domänenreine Quelle.

        §III.11 copilot-instructions.md: Der Sprach-Embedder (Resemblyzer) wird nur
        mit Musik-Freigabe befragt, sonst trägt der DSP-Proxy (MFCC + Centroid).
        Ein bereits vorliegender VQI-Wert hat Vorrang (keine Doppelmessung).
        """
        try:
            # Zuerst VQI-basierte Messung versuchen (bereits im Kontext vorhanden)
            _raw_vqi = context.get("vqi_result") if context else None
            if isinstance(_raw_vqi, dict) and _raw_vqi.get("singer_identity_cosine") is not None:
                singer_cosine = float(_raw_vqi["singer_identity_cosine"])
                if not np.isfinite(singer_cosine) or not 0.0 <= singer_cosine <= 1.0:
                    raise ValueError("VQI-Identitätsmessung außerhalb [0, 1]")
                return singer_cosine

            _measured = measure_singer_identity_cosine(pre, post, sr, plugin=self._resemblyzer_plugin)
            return float(_measured) if _measured is not None else None

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as e:
            logger.warning("§Ebene-1 singer_identity Messung fehlgeschlagen: %s", e)
            return None

    def _measure_music_identity_muq(self, pre: np.ndarray, post: np.ndarray, sr: int) -> float | None:
        """Zusätzlicher report-only MuQ-MuLan-Identitäts-Kosinus (KP-3, Pfad A).

        Misst den Kosinus der musiktrainierten MuQ-MuLan-Embeddings von pre/post
        und liefert ihn als zusätzlichen Zeugenwert zurück — KEINE Änderung an
        Schwelle, Veto-Logik oder `singer_identity` (§III.11 (copilot-instructions.md)).
        None wenn kein Messwert vorliegt (Modell fehlt / konstantes Signal); das
        ist ausdrücklich kein Eingriff (§V6 (copilot-instructions.md)).
        """
        try:
            from backend.core.dsp.music_identity_oracle import (
                music_identity_cosine,  # pylint: disable=import-outside-toplevel
            )

            _cos_muq, _reasons_muq = music_identity_cosine(pre, post, sr)
            if _cos_muq is None:
                if _reasons_muq:
                    logger.debug("§Ebene-1 MuQ-Identitäts-Zeuge: %s", _reasons_muq[0])
                return None
            return float(_cos_muq)
        except Exception as e:
            logger.warning("§Ebene-1 MuQ-Identitäts-Zeuge fehlgeschlagen: %s", e)
            return None

    def _measure_consonant_clarity(self, pre: np.ndarray, post: np.ndarray, sr: int) -> float | None:
        """Misst Konsonanten-/Atem-Energie im 2–4 kHz Band."""
        try:
            from scipy.signal import butter, sosfiltfilt

            mono_pre = _to_mono_float(pre)
            mono_post = _to_mono_float(post)

            nyq = sr / 2.0
            # Konsonanten-Band: 2–4 kHz (Butter 4. Ordnung, zero-phase)
            sos = butter(4, [2000 / nyq, 4000 / nyq], btype="band", output="sos")
            filtered_pre = sosfiltfilt(sos, mono_pre)
            filtered_post = sosfiltfilt(sos, mono_post)

            # RMS-Energie im Konsonanten-Band
            rms_pre = float(np.sqrt(np.mean(filtered_pre**2)))
            rms_post = float(np.sqrt(np.mean(filtered_post**2)))
            if rms_pre < 1e-12:
                return None

            # Klarheit = post/pre Verhältnis (≥ 0.85 = kein signifikanter Verlust)
            clarity = rms_post / (rms_pre + 1e-12)
            return float(np.clip(clarity, 0.0, 1.5))

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as e:
            logger.warning("§Ebene-1 consonant_clarity Messung fehlgeschlagen: %s", e)
            return None

    def _measure_vibrato_preservation(
        self,
        pre: np.ndarray,
        post: np.ndarray,
        sr: int,
        context: dict[str, object] | None,
    ) -> tuple[float | None, float | None]:
        """Misst Vibrato-Erhalt (Rate-Fehler in Hz + Tiefen-Erhaltung)."""
        try:
            from backend.core.vibrato_detector import measure_vibrato_preservation

            measurement = measure_vibrato_preservation(pre, post, sr)
            depth = measurement.depth_preservation
            return measurement.rate_error_hz, float(np.clip(depth, 0.0, 1.0)) if depth is not None else None

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as e:
            logger.warning("§Ebene-1 vibrato_preservation Messung fehlgeschlagen: %s", e)
            return None, None

    def _measure_emotional_arc(self, pre: np.ndarray, post: np.ndarray, sr: int) -> float | None:
        """Misst Dynamikbogen (EmotionalArc-Korrelation)."""
        try:
            # §Dead-Import-Fix (2026-09-06): aura_preserver.compute_emotional_arc
            # existiert nicht — der Import warf ImportError und landete still im
            # konservativen Default (§V6, copilot-instructions.md). Kanonisch ist §G54:
            # preservation_metrics.compute_emotional_arc_score (Rückgabe [0,1]).
            from backend.core.preservation_metrics import compute_emotional_arc_score

            return float(compute_emotional_arc_score(pre, post, sr))

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as e:
            logger.warning("§Ebene-1 emotional_arc Messung fehlgeschlagen: %s", e)
            return None

    def _measure_breath_structure(
        self,
        pre: np.ndarray,
        post: np.ndarray,
        sr: int,
        context: dict[str, object] | None,
    ) -> float | None:
        """Misst nur Zeitstruktur rauschähnlicher Kandidaten, keine bestätigten Atemzüge."""
        try:
            from backend.core.dsp.breath_emotion_classifier import classify_breath_emotions

            pre_mono = _to_mono_float(pre).astype(np.float64)
            post_mono = _to_mono_float(post).astype(np.float64)
            pre_rms = float(np.sqrt(np.mean(pre_mono**2)))
            post_rms = float(np.sqrt(np.mean(post_mono**2)))
            if pre_rms > 0.0 and post_rms > 0.0:
                post_mono = post_mono * (pre_rms / post_rms)
            before = classify_breath_emotions(pre_mono, sr, raise_on_error=True)
            after = classify_breath_emotions(post_mono, sr, raise_on_error=True)
            if not before:
                return None
            total_duration = sum(s.end_s - s.start_s for s in before + after)
            if total_duration <= 0:
                return None
            remaining = list(after)
            overlap = 0.0
            for segment in before:
                intersections = [
                    max(0.0, min(segment.end_s, other.end_s) - max(segment.start_s, other.start_s))
                    for other in remaining
                ]
                if intersections and max(intersections) > 0:
                    best = int(np.argmax(intersections))
                    overlap += intersections[best]
                    remaining.pop(best)
            count_change = abs(len(before) - len(after)) / len(before)
            position_change = 1.0 - 2.0 * overlap / total_duration
            return float(np.clip(max(count_change, position_change), 0.0, 1.0))

        except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as e:
            logger.warning("§Ebene-1 breath_structure Messung fehlgeschlagen: %s", e)
            return None

    def _mfcc_correlation(self, pre: np.ndarray, post: np.ndarray, sr: int) -> float | None:
        """Berechnet MFCC-Korrelation als Stimm-Identitäts-Proxy."""
        try:
            import librosa  # pylint: disable=import-outside-toplevel

            mfcc_pre = librosa.feature.mfcc(y=pre, sr=sr, n_mfcc=13)
            mfcc_post = librosa.feature.mfcc(y=post, sr=sr, n_mfcc=13)

            min_len = min(mfcc_pre.shape[1], mfcc_post.shape[1])
            if min_len < 2 or min(np.std(mfcc_pre[:, :min_len]), np.std(mfcc_post[:, :min_len])) < 1e-12:
                return None
            corr = float(np.corrcoef(mfcc_pre[:, :min_len].flatten(), mfcc_post[:, :min_len].flatten())[0, 1])
            if not np.isfinite(corr):
                return None
            return max(corr, 0.0)

        except Exception as _mfcc_exc:
            logger.warning(
                "DSP-Identitätsmessung _mfcc_correlation fehlgeschlagen, unbewiesen: %s",
                _mfcc_exc,
            )
            return None

    def _spectral_centroid_correlation(self, pre: np.ndarray, post: np.ndarray, sr: int) -> float | None:
        """Berechnet spektrale Centroid-Korrelation."""
        try:
            import librosa  # pylint: disable=import-outside-toplevel

            centroid_pre = librosa.feature.spectral_centroid(y=pre, sr=sr)
            centroid_post = librosa.feature.spectral_centroid(y=post, sr=sr)

            min_len = min(centroid_pre.shape[1], centroid_post.shape[1])
            if min_len < 2 or min(np.std(centroid_pre[:, :min_len]), np.std(centroid_post[:, :min_len])) < 1e-12:
                return None
            corr = float(np.corrcoef(centroid_pre[:, :min_len].flatten(), centroid_post[:, :min_len].flatten())[0, 1])
            if not np.isfinite(corr):
                return None
            return max(corr, 0.0)

        except Exception as _sc_exc:
            logger.warning(
                "DSP-Identitätsmessung _spectral_centroid_correlation fehlgeschlagen, unbewiesen: %s",
                _sc_exc,
            )
            return None


# ── Convenience-Funktion für UV3-Integration ────────────────────────────────
def check_level_1_invariants(
    pre: np.ndarray,
    post: np.ndarray,
    sr: int,
    context: dict[str, object] | None = None,
) -> Level1Result:
    """Prüft alle fünf Ebene-1-Invarianten (Singleton-basiert).

    Args:
        pre: Audio vor der Phase. Shape [N] oder [2, N].
        post: Audio nach der Phase.
        sr: Sample-Rate in Hz.
        context: Optionale Messungen genau dieses Vorher-/Nachher-Paares.

    Returns:
        Level1Result mit Scores und blend_factor.
    """
    return get_level_1_guard().check(pre, post, sr, context)


def build_phase_hearing_report(
    stage_id: str,
    candidate: Level1Result,
    retained: Level1Result,
    *,
    path: str,
    report_only: bool,
    applied_blend_factor: float = 1.0,
    error: str | None = None,
) -> dict[str, Any]:
    """Ein Belegvertrag für Phasen, Vorstufen und äußere Orchestrierung."""
    return {
        "schema": "aurik.phase_hearing/1",
        "phase_id": stage_id,
        "scope": "paired_phase_segment",
        "path": path,
        "stage": "phase_output_observation" if report_only else "level_1_guard",
        "chain_acceptance": "not_established_by_local_phase_observer",
        "candidate": candidate.as_evidence(),
        "retained": retained.as_evidence(),
        "applied_blend_factor": applied_blend_factor,
        "error": error,
    }


def observe_level_1_stage(
    stage_id: str, before: np.ndarray, after: np.ndarray, sample_rate: int, *, path: str
) -> dict[str, Any]:
    """Misst den tatsächlich behaltenen Ausgang, ohne Audio oder Entscheidungen zu ändern."""
    error = None
    try:
        if isinstance(before, np.ndarray) and isinstance(after, np.ndarray) and np.array_equal(before, after):
            measured = Level1Result(measurement_methods={"signal_comparison": "sample_identical_passthrough"})
        else:
            measured = check_level_1_invariants(before, after, sample_rate)
        if measured.violated_invariants:
            logger.warning(
                "Ebene-1 %s: lokale Schlussmessung mit Befunden %s, Gesamtketten-Abnahme offen",
                stage_id,
                measured.violated_invariants,
            )
    except (ImportError, RuntimeError, ValueError, TypeError, FloatingPointError) as exc:
        measured = Level1Result()
        error = str(exc)
        logger.warning("Ebene-1 %s unbewiesen: %s", stage_id, exc)
    return build_phase_hearing_report(stage_id, measured, measured, path=path, report_only=True, error=error)
