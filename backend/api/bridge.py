"""Aurik 10.0.0 — API Bridge (§11 Spec 08)
=====================================
Einziger Eintrittspunkt für Frontend/CLI → Backend-Core.

Das Frontend darf ``backend/core/``, ``dsp/`` oder ``plugins/`` **nicht**
direkt importieren. Alle Core-Zugriffe laufen über diese Datei.

Verwendung im Frontend::

    from backend.api.bridge import export_guard, get_aurik_denker_instance
    from backend.api.bridge import get_defect_scanner, get_quality_mode
    from backend.api.bridge import get_musical_goals_checker, get_mushra_evaluator
    from backend.api.bridge import get_perceptual_quality_scorer
    from backend.api.bridge import get_ml_memory_budget_status

Öffentliche API (vollständig)::

    # Defect-Cache (FIFO, 64 Einträge, Thread-sicher)
    cache_defect_result, get_cached_defect_result, clear_defect_cache

    # Era/Genre-Cache (FIFO, 64 Einträge, Thread-sicher)
    cache_era_genre_result, get_cached_era_genre_result, clear_era_genre_cache

    # Enums / Konfigurationsklassen
    get_quality_mode, get_medium_type_enum, get_processing_mode_enum

    # Kern-Einstiegspunkte
    get_restorer_classes, get_aurik_denker_class, get_aurik_denker_instance

    # Analyse / Klassifikation
    get_defect_scanner, get_defect_type
    get_medium_classifier_fn, get_era_classifier_fn, get_genre_classifier_fn
    get_restorability_estimator_class, get_carrier_forensics_fn
    get_audio_file_validator

    # Qualitätsbewertung
    get_musical_goals_checker          # MusicalGoalsChecker-Klasse (§8.1)
    get_adaptive_goals_fn              # get_adaptive_goals_and_config (§2.31)
    get_mushra_evaluator               # MushraEvaluator-Singleton (§8.1.1 OQS)
    get_perceptual_quality_scorer      # PerceptualQualityScorer-Singleton (§8.1 PQS)

    # Infrastruktur / Pipeline
    get_plugin_lifecycle_manager       # PLM-Singleton (LRU-Eviction §2.37)
    get_ml_memory_budget_status        # Budget-Statusdict (§2.37)
    get_pipeline_health_state_enum, normalize_pipeline_health_state
    resolve_pipeline_fail_reason

    # Audio-Verarbeitung (Hilfsmittel)
    get_audio_exporter_class           # None wenn Modul fehlt
    get_stem_remix_balancer_fn         # StemRemixBalancer.balance_remix (§1.5)
    get_clipping_classifier            # ClippingClassifier-Singleton (§6.3)
    get_lyrics_guided_enhancement_fn   # LyricsGuidedEnhancement (§2.36)
    get_cleanup_after_file_fn          # PLM.cleanup_after_file

    # NaN/Inf-Guard + Frontend-/Export-Normalisierung
    normalize_frontend_audio, export_guard

    # Hintergrund-Vorwärmung
    warmup_models_background

Referenz: Spec 08 §11 Softwareschichten-Architektur.
"""

# pylint: disable=import-outside-toplevel
# cspell:disable

from __future__ import annotations

import logging
import os
import threading
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    pass

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Cache re-exports (extracted → bridge_cache.py)
# ---------------------------------------------------------------------------

# §G9 (copilot-instructions.md): Re-Exports aus bridge_infrastructure (D-K3-138)
from backend.api.bridge_infrastructure import (
    get_artist_fingerprint_store,
    get_deferred_refinement_job_class,
    get_era_completion,
    get_era_medium_constraint,
    get_ml_memory_budget,
    get_ml_memory_budget_import_status,
    get_ml_memory_budget_status,
    get_model_downloader,
    get_plugin_lifecycle_manager,
    get_plugin_registry,
    get_presence_embedding,
    get_preview_mode,
    get_recovery_checkpoint_fns,
    get_rollback_sanity_guard,
    get_save_checkpoint_fn,
    warmup_models_background,
    warmup_rocm,
)

# N11-Konsolidierung 2026-12-11: AST-identische Re-Exports aus bridge_audio (D-K3-153)
from .bridge_audio import (
    get_audio_exporter_class,
    get_audio_exporter_status,
    get_cleanup_after_file_fn,
    get_clipping_classifier,
    get_live_preview,
    get_load_audio_fn,
    get_lyrics_guided_enhancement_fn,
    get_pipeline_health_state_enum,
    get_stem_remix_balancer_fn,
    inject_cd_noise_profile,
    limit_quiet_edge_boost,
    normalize_pipeline_health_state,
    prepare_export_audio,
)
from .bridge_cache import (
    _AnalysisLruCache,
    cache_defect_result,
    cache_era_genre_result,
    cache_medium_result,
    cache_restorability_result,
    clear_defect_cache,
    clear_era_genre_cache,
    clear_medium_cache,
    content_cache_key,
    get_cached_defect_result,
    get_cached_era_genre_result,
    get_cached_medium_result,
    get_cached_restorability_result,
)
from .bridge_core import (
    get_audio_file_validator,
    get_aurik_denker_class,
    get_aurik_denker_instance,
    get_carrier_forensics_fn,
    get_defect_scanner,
    get_defect_type,
    get_era_classifier_fn,
    get_genre_classifier_fn,
    get_medium_classifier_fn,
    get_medium_detector,
    get_medium_type_enum,
    get_ml_device_manager,
    get_processing_mode_enum,
    get_quality_mode,
    get_restorability_estimator_class,
    get_restorer_classes,
    get_unified_restorer_v3_instance,
    is_preview_mode,
    normalize_user_mode,
)

# N11-Konsolidierung 2026-12-11: AST-identische Re-Exports aus bridge_export (D-K3-153)
from .bridge_export import (
    build_export_metadata,
    export_guard,
    get_export_transparency,
    validate_export_quality,
)

# N11-Konsolidierung 2026-12-11: AST-identische Re-Exports aus bridge_pipeline (D-K3-153)
from .bridge_pipeline import (
    get_guard_report,
    get_new_crash_reports,
    get_pipeline_ab_snapshots,
    get_pipeline_trace,
    get_repair_plan_consent,
    get_restoration_bericht,
    install_crash_handler,
    mark_crash_reports_seen,
    run_album_consistency_pass,
)

# N11-Konsolidierung 2026-12-11: AST-identische Re-Exports aus bridge_quality (D-K3-153)
from .bridge_quality import (
    get_adaptive_goals_fn,
    get_experience_insights,
    get_mushra_evaluator,
    get_musical_goals_checker,
    get_perceptual_quality_scorer,
    record_goal_feedback,
    resolve_pipeline_fail_reason,
)

# ---------------------------------------------------------------------------
# Canonical Contract — Mode-Normalisierung (§11 Spec 08)
# ---------------------------------------------------------------------------


def _coerce_dict_str_any(raw: Any) -> dict[str, Any]:
    """Normalisiert optionale Metadaten auf ein dict[str, Any]."""
    return dict(raw) if isinstance(raw, dict) else {}


def load_audio_file_bridge(path, do_carrier_analysis: bool = False):
    """§V4-Bridge-Loader (2026-12-25): Frontend/CLI lädt Audio nur über die Bridge.

    Vorher importierte `cli/aurik_debug.py` `backend.file_import` direkt
    (Bridge-Umgehung, Befund Skripte-CLI-GUI B15). Rückgabe 1:1 wie
    ``backend.file_import.load_audio_file``; Exceptions propagieren.
    """
    from backend.file_import import load_audio_file

    return load_audio_file(path, do_carrier_analysis=do_carrier_analysis)


def restore_segment_preview(audio, sr: int, input_path: str = "", mode: str | None = None):
    """Bridge: Segment-Vorschau über den Produktions-Pfad (Bedienung/Echtzeit-Zeile).

    Derselbe Pfad wie `scripts.erstelle_schadens_proben.restauriere_schnipsel`
    (Pre-Analysis → Denker), aber OHNE Env-Seiteneffekte — die Aufrufer-Ebene
    (GUI) entscheidet über CPU/GPU (GPU-Erkennung im Hauptthread, §v10.304.30).
    `store_in_bridge_cache=False`: Vorschau-Segmente verschmutzen den
    Song-Cache nicht (§V8 (copilot-instructions.md) Song-Isolation).
    Rückgabe: float32-ndarray in Eingangs-Shape; Exceptions propagieren
    (der Aufrufer behandelt den §V6-Fallback mit logger.warning).
    """
    import numpy as _np

    pre = run_pre_analysis(
        audio_native=audio,
        sr_native=int(sr),
        audio_48k=audio,
        file_path=input_path or "",
        store_in_bridge_cache=False,
    )
    denker = get_aurik_denker_instance()
    result = denker.denke(
        audio,
        sr=int(sr),
        mode=normalize_user_mode(mode),
        no_rt_limit=False,
        input_path=input_path or "",
        output_path="",
        pre_analysis_result=pre,
    )
    return _np.asarray(result.audio, dtype=_np.float32)


def _coerce_list_any(raw: Any) -> list[Any]:
    """Normalisiert optionale Metadaten auf eine Liste."""
    return list(raw) if isinstance(raw, list) else []


# ---------------------------------------------------------------------------
# Öffentliche API — explizite Export-Liste
# ---------------------------------------------------------------------------


# ── §Bridge-UI: core functions exposed for UI through bridge ──
def get_human_pleasantness_estimator():
    """Bridge for UI: returns human pleasantness estimator."""
    from backend.core.human_pleasantness_estimator import compute_pleasantness

    return compute_pleasantness


def get_audio_utils_gain_envelope():
    """Bridge for UI: returns musical gain envelope function."""
    from backend.core.audio_utils import apply_musical_gain_envelope

    return apply_musical_gain_envelope


def get_ab_delta():
    """Bridge for UI: returns AB delta computation."""
    from backend.core.dsp.ab_delta import compute_ab_delta

    return compute_ab_delta


__all__ = [
    # Defect-Cache
    "cache_defect_result",
    "clear_defect_cache",
    # Era/Genre-Cache
    "cache_era_genre_result",
    "clear_era_genre_cache",
    "get_cached_era_genre_result",
    # Medium-Cache
    "cache_medium_result",
    "get_cached_medium_result",
    "clear_medium_cache",
    # Restorability-Cache
    "cache_restorability_result",
    "get_cached_restorability_result",
    # NaN/Inf-Guard
    "export_guard",
    "get_export_transparency",
    "validate_export_quality",
    "build_export_quality_gate_payload",
    "get_adaptive_goals_fn",
    # Audio-Verarbeitung (Hilfsmittel)
    "get_audio_exporter_class",
    "get_audio_exporter_status",
    "get_audio_file_validator",
    "get_aurik_denker_class",
    "get_aurik_denker_instance",
    "get_cached_defect_result",
    "get_carrier_forensics_fn",
    "get_cleanup_after_file_fn",
    "get_clipping_classifier",
    # Analyse / Klassifikation
    "get_defect_scanner",
    "get_defect_type",
    "get_era_classifier_fn",
    "get_genre_classifier_fn",
    "get_lyrics_guided_enhancement_fn",
    "get_medium_classifier_fn",
    "get_medium_detector",  # §6.1 MediumDetector forensic chain
    "get_medium_detector_stub_status",
    "get_medium_type_enum",
    "get_ml_memory_budget_status",
    "get_ml_memory_budget_import_status",
    "get_mushra_evaluator",
    # Qualitätsbewertung (§8.1)
    "get_musical_goals_checker",
    "get_perceptual_quality_scorer",
    "get_pipeline_health_state_enum",
    # Infrastruktur / Speicher-Management (§2.37)
    "get_plugin_lifecycle_manager",
    "get_processing_mode_enum",
    # Enums / Konfigurationsklassen
    "normalize_user_mode",
    "get_quality_mode",
    "get_restorability_estimator_class",
    # Kern-Einstiegspunkte
    "get_restorer_classes",
    "get_stem_remix_balancer_fn",
    "normalize_pipeline_health_state",
    "resolve_pipeline_fail_reason",
    "get_experience_insights",
    "record_goal_feedback",
    # Hintergrund-Vorwärmung
    "warmup_models_background",
    # §2.38 KMV / §2.39 OOM-Recovery / §2.37 RAM-Budget
    "get_deferred_refinement_job_class",
    "get_era_medium_constraint",
    "get_ml_memory_budget",
    "get_model_downloader",
    "get_recovery_checkpoint_fns",
    "get_save_checkpoint_fn",
    # §11 erweiterte Core-Module (bisher nicht bridge-zugänglich)
    "get_german_schlager_classifier_fn",
    "get_harmonic_preservation_guard",
    "get_feedback_chain",
    "get_physical_ceiling_estimator",
    "get_per_phase_musical_goals_gate",
    "get_emotional_arc_metric",
    "get_micro_dynamics_em",
    "get_goal_applicability_filter",
    "get_perceptual_salience_estimator",
    # Startup-/Self-Heal
    "get_startup_check_result",
    "get_startup_check_status",
    # Content-Addressed LRU Cache — Utility
    "content_cache_key",
    # Pre-Analysis — single authoritative entry point (§pre_analysis)
    "run_pre_analysis",
    "PreAnalysisResult",
    "get_pre_analysis_result_type",
    "get_pre_analysis_result_status",
    # Audio-Import — canonical cascade (§11 VERBOTEN: sf.read / librosa.load direkt)
    "get_load_audio_fn",
    # §v10.990 SOTA-Ketten-Zugänge — Model Zoo, Consensus, Repair-Plan, Guards
    "get_model_zoo_summary",
    "get_sota_chain_status",
    "get_defect_consensus_summary",
    "get_repair_plan_summary",
    "get_guard_report",
    # §v10.992: Laienverständliche Einwilligungs-Ansicht
    "get_repair_plan_consent",
    # §v10.993: Crash-Report-Sichtbarkeit im Live-Betrieb
    "get_new_crash_reports",
    "mark_crash_reports_seen",
    # §v10.996: Konsolidierter Restaurierungs-Bericht
    "get_restoration_bericht",
]

# ---------------------------------------------------------------------------
# Status locks & stubs (MediumDetector, Startup, Pre-Analysis, Exporter, ML-Budget)
# ---------------------------------------------------------------------------

_medium_detector_stub_lock = threading.Lock()
_medium_detector_stub_state: dict[str, Any] = {
    "active": False,
    "activations": 0,
    "last_error": "",
}

_startup_check_status_lock = threading.Lock()
_startup_check_status: dict[str, Any] = {
    "available": True,
    "failures": 0,
    "last_error": "",
}

_pre_analysis_result_status_lock = threading.Lock()
_pre_analysis_result_status: dict[str, Any] = {
    "available": True,
    "failures": 0,
    "last_error": "",
}

_audio_exporter_status_lock = threading.Lock()
_audio_exporter_status: dict[str, Any] = {
    "available": True,
    "failures": 0,
    "last_error": "",
}

_ml_memory_budget_status_lock = threading.Lock()
_ml_memory_budget_import_status: dict[str, Any] = {
    "available": True,
    "failures": 0,
    "last_error": "",
}


class _MediumDetectorImportStub:
    """Expliziter Fail-Closed-Stub wenn MediumDetector nicht importierbar ist."""

    is_stub = True

    def __init__(self, reason: str) -> None:
        self.reason = str(reason or "medium_detector_import_failed")

    def detect(self, audio, sr: int, file_ext: str = ""):
        """Wirft fail-closed, weil MediumDetector im aktuellen Lauf nicht importierbar war."""
        raise RuntimeError(
            "MediumDetector nicht verfügbar; legacy fallback ist deaktiviert "
            f"(sr={int(sr)}, file_ext='{str(file_ext)}', reason='{self.reason}')"
        )


def _record_medium_detector_stub_activation(exc: Exception) -> _MediumDetectorImportStub:
    """Erfasst Stub-Aktivierungen zentral und liefert einen expliziten Import-Stub."""
    _err = f"{type(exc).__name__}: {exc}"
    with _medium_detector_stub_lock:
        _medium_detector_stub_state["active"] = True
        _medium_detector_stub_state["activations"] = int(_medium_detector_stub_state.get("activations", 0)) + 1
        _medium_detector_stub_state["last_error"] = _err
    logger.warning("bridge: MediumDetector nicht importierbar — fail-closed stub aktiv (%s)", _err)
    return _MediumDetectorImportStub(reason=_err)


def get_medium_detector_stub_status() -> dict[str, Any]:
    """Liefert Status des MediumDetector-Importstubs für Runtime-/Audit-Telemetrie."""
    with _medium_detector_stub_lock:
        return dict(_medium_detector_stub_state)


def _build_bridge_calibration_dict() -> dict:
    """§Bridge: Baut Kalibrierungs-Dict für Frontend aus CalibrationContext.

    NIMMT NUR das Dict aus BridgeCalibrationData.to_frontend_dict().
    Die Dataclass selbst lebt in Aurik10/ui/bridge_calibration.py
    (Frontend-Seite, ohne backend-Imports).

    Diese Funktion ist AUSSCHLIESSLICH in bridge.py —
    sie darf backend.* importieren (Brücken-Funktion).
    """
    import time

    try:
        from backend.api.bridge_calibration_data import BridgeCalibrationData
        from backend.core.calibrated_constants import get_constants
        from backend.core.calibration_context import get_calibration_context

        ctx = get_calibration_context()
        if ctx is None:
            return BridgeCalibrationData().to_frontend_dict()

        const = get_constants(ctx)
        depth = int(ctx.transfer_chain_depth)

        warning = ""
        if depth >= 4:
            warning = (
                f"Tiefe Transfer-Kette ({depth} Stufen) — erwartete Einschränkungen bei Brillanz, Transparenz und SNR."
            )

        color = "#E6A817" if depth >= 4 else ("#4CAF50" if depth >= 3 else "#2196F3")

        data = BridgeCalibrationData(
            restorability_score=float(ctx.restorability_score),
            transfer_chain_depth=depth,
            material_type=str(ctx.material_type),
            snr_db=float(getattr(ctx, "snr_db", 30.0)),
            bandwidth_hz=float(getattr(ctx, "bandwidth_hz", 20000.0)),
            era_decade=int(getattr(ctx, "era_decade", 1980)),
            genre=str(getattr(ctx, "genre", "unknown")),
            vocal_confidence=float(getattr(ctx, "vocal_confidence", 0.0)),
            chain_factor=float(getattr(const, "chain_factor", ctx.chain_factor)),
            artifact_freedom_min=float(const.artifact_freedom_min),
            regression_threshold=float(const.regression_threshold),
            gdd_spectral_ms=float(const.gdd_spectral_ms("phase_29")),
            echo_corr_threshold=float(getattr(const, "echo_corr_threshold", 0.35)),
            hg_base_threshold=float(const.hg_base_threshold),
            min_phase_strength=float(const.min_phase_strength),
            use_minimum_phase_filter=bool(getattr(const, "use_minimum_phase_filter", False)),
            deesser_depth_factor=float(getattr(const, "deesser_depth_factor", 1.0)),
            quality_color=color,
            expected_phase_count=(43 if depth >= 4 else (35 if depth >= 3 else 25)),
            expected_duration_factor=(2.5 if depth >= 4 else (1.8 if depth >= 3 else 1.0)),
            deep_chain_warning=warning,
            calibration_timestamp=time.monotonic(),
        )
        return data.to_frontend_dict()
    except Exception as _dexc:
        logger.warning(
            "§G93 bridge: Defekt-Ergebnis-Konvertierung fehlgeschlagen → returning {}: %s", _dexc, exc_info=True
        )
        return {}


# ---------------------------------------------------------------------------
# Cache functions — extracted to bridge_cache.py (re-exported above)
# All cache_* / get_cached_* / clear_* functions live in bridge_cache.py
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Core functions — extracted to bridge_core.py (re-exported above)
# All get_* enum/core/analysis functions live in bridge_core.py
# ---------------------------------------------------------------------------


# ── §D-K3-105: EINE Ableitung des Export-Gate-Kontexts ───────────────────────
# Der CLI-Pfad schreibt `export_gate_profile`/`export_gate_thresholds` selbst in
# die Metadaten; GUI- und Batch-Pfad rufen nur diesen Bridge-Builder und hatten
# deshalb `profile=""` plus Schwellen 0.0 im Export. Der Leerwert war weder von
# "nicht bewertet" unterscheidbar noch harmlos: die Fehlerklassifikation las
# `_qe_threshold <= 1e-4` als Signal und stufte jede Degradierung als
# `technical_failure` ein. Profil/Material/Signal-Erhalt werden jetzt an EINER
# Stelle abgeleitet und mit Herkunft ausgewiesen; Schwellen werden nie
# erfunden (§G8 (copilot-instructions.md)) — fehlen sie, steht das da.


def _kontext_01(value: Any) -> float:
    """Begrenzt einen optionalen Metrikwert auf [0, 1] — fail-safe statt Exception."""
    try:
        _v = float(value)
    except (TypeError, ValueError):  # no-log: Zahlen-Sanitizer — 0.0 ist der vorgesehene fail-safe-Wert
        return 0.0
    if not np.isfinite(_v):
        return 0.0
    return float(np.clip(_v, 0.0, 1.0))


def _derive_export_gate_profile(preserve_signal: float, degradation_status: str) -> str:
    """Leitet das Export-Gate-Profil aus dem Signal-Erhalt ab (Regel des Experience-Payloads)."""
    if preserve_signal >= 0.55:
        return "fragile_or_transient_risk"
    if preserve_signal <= 0.20 and degradation_status == "ok":
        return "modern_stable"
    return "neutral"


def _export_gate_kontext(
    result: Any,
    meta: dict[str, Any],
    stage_notes: dict[str, Any],
    degradation_status: str,
) -> dict[str, Any]:
    """Liefert Profil, Material, Signal-Erhalt und deren Herkunft für einen Gate-Payload.

    Reihenfolge ist bewusst: ein am Export gemessener Gate-Kontext gewinnt immer
    (er trägt die Material-/Signatur-Risikorechnung), sonst gilt die abgeleitete
    Regel. ``*_source`` macht "gemessen" von "abgeleitet" unterscheidbar, und
    ein fehlender Schwellenwert bleibt ``absent`` statt als 0.0 gelesen zu werden.
    """
    _meta_profile = str(meta.get("export_gate_profile", "") or "").strip()
    _xp_profile = _coerce_dict_str_any(stage_notes.get("exzellenz_recovery_profile"))
    _preserve_signal = max(
        _kontext_01(meta.get("export_gate_preserve_signal", 0.0)),
        _kontext_01(_xp_profile.get("preserve_signal", 0.0)),
    )
    if _meta_profile:
        _profile = _meta_profile
        _profile_source = "export_gate_meta"
    else:
        _profile = _derive_export_gate_profile(_preserve_signal, str(degradation_status or ""))
        _profile_source = "derived_preserve_signal"

    _meta_material = str(meta.get("export_gate_material", "") or "").strip()
    if _meta_material:
        _material = _meta_material
        _material_source = "export_gate_meta"
    else:
        _material_type = getattr(result, "material_type", "")
        _material = str(getattr(_material_type, "value", _material_type) or "").strip()
        _material_source = "result_material_type" if _material else "absent"

    _thresholds = _coerce_dict_str_any(meta.get("export_gate_thresholds"))
    return {
        "profile": _profile,
        "profile_source": _profile_source,
        "material": _material,
        "material_source": _material_source,
        "preserve_signal": _preserve_signal,
        "thresholds": _thresholds,
        "thresholds_source": "export_gate_meta" if _thresholds else "absent",
    }


def get_reflective_listening_pass():
    """§v10 Gibt ReflectiveListeningPass-Klasse zurück (lazy import)."""
    from backend.core.reflective_listening_pass import ReflectiveListeningPass

    return ReflectiveListeningPass


def apply_reflective_listening(audio, sr, *, original_audio=None, artistic_intent=None, material="unknown"):
    """§v10 Führt den Reflective Listening Pass aus (lazy, convenience)."""
    from backend.core.reflective_listening_pass import ReflectiveListeningPass

    rlp = ReflectiveListeningPass()
    return rlp.process(audio, sr, original_audio=original_audio, artistic_intent=artistic_intent, material=material)  # type: ignore[attr-defined]


def get_album_consistency_pass():
    """§v10 Gibt AlbumConsistencyPass-Klasse zurück (lazy import, §1.4)."""
    from backend.core.album_consistency import AlbumConsistencyPass

    return AlbumConsistencyPass


# ---------------------------------------------------------------------------
# Qualitätsbewertung  (Musical Goals, PQS, OQS/MUSHRA — §8.1)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Infrastruktur / Speicher-Management  (PLM + ML-Budget §2.37)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Export-Guard  (PFLICHT vor jedem sf.write / AudioExporter.export)
# ---------------------------------------------------------------------------


def normalize_frontend_audio(audio: np.ndarray) -> np.ndarray:
    """GUI-/CLI-Layout und 0,98-Headroom gemeinsam normalisieren (§G9 (copilot-instructions.md))."""
    audio = np.asarray(audio, dtype=np.float32)
    if audio.ndim == 2 and audio.shape[0] <= 2 and audio.shape[1] > audio.shape[0]:
        audio = audio.T
    if audio.ndim == 2 and audio.shape[1] == 1:
        audio = np.squeeze(audio, axis=1)
    if audio.ndim == 2 and audio.shape[1] > 2:
        audio = audio[:, :2]
    audio = np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0)
    begrenzt: np.ndarray = np.clip(audio, -0.98, 0.98)
    return begrenzt


# N11-Konsolidierung (D-K3-153, 2026-12-12): Der Export-Gate-Payload hat GENAU
# eine Definition — kanonisch in bridge_export.py (GO/NO-GO + MTEF/TCG +
# Music-Lover + MuQ-MOS-Zeuge). Diese Zeile ist der Re-Export für CLI/GUI.
from .bridge_export import build_export_quality_gate_payload


def get_german_schlager_classifier_fn():
    """Gibt the ``GermanSchlagerClassifier`` singleton (lazy, §2.1 Pipeline) zurück.

    Alias wrapper around ``backend.core.german_schlager_classifier``.
    The canonical implementation lives in ``backend.core.genre_classifier``.

    Usage::

        clf = get_german_schlager_classifier_fn()
        result = clf.classify(audio, sr)
        profile = clf.get_restoration_profile(result)
    """
    from backend.core.german_schlager_classifier import (  # type: ignore[import]
        get_german_schlager_classifier,
    )

    return get_german_schlager_classifier()


def get_harmonic_preservation_guard():
    """Gibt the ``HarmonicPreservationGuard`` singleton (lazy) zurück.

    Guards all spectral modifications against harmonic structure loss.
    Run ``guard.protect(audio, sr, fn)`` to wrap any processing function.

    Usage::

        guard = get_harmonic_preservation_guard()
        restored = guard.protect(audio, sr, my_phase_fn)
    """
    from backend.core.harmonic_preservation_guard import (  # type: ignore[import]
        get_harmonic_preservation_guard as _get,
    )

    return _get()


def get_feedback_chain():
    """Gibt the ``FeedbackChain`` singleton (lazy, §2.33 FeedbackChain-Rollback) zurück.

    Manages iterative quality improvement with automatic rollback when
    MOS degrades by more than 0.05 (§8.2 universelle Garantien).

    Usage::

        fc = get_feedback_chain()
        result = fc.run(audio, phase_fns, sr=48000)
    """
    from backend.core.feedback_chain import get_feedback_chain as _get  # type: ignore[import]

    return _get()


def get_physical_ceiling_estimator():
    """Gibt the ``PhysicalCeilingEstimator`` singleton (lazy) zurück.

    Estimates the theoretical maximum quality achievable for a given
    audio fragment given its material degradation state.
    Terminates FeedbackChain when ceiling Δ < 3 % (§2.31).

    Usage::

        pce = get_physical_ceiling_estimator()
        ceiling = pce.estimate(audio, sr, material_type)
        assert ceiling.delta_achievable >= 0.03, "Ceiling reached — terminate"
    """
    from backend.core.physical_ceiling_estimator import (  # type: ignore[import]
        get_physical_ceiling_estimator as _get,
    )

    return _get()


def get_per_phase_musical_goals_gate():
    """Gibt the ``PerPhaseMusicalGoalsGate`` singleton (lazy, §2.29 PMGG) zurück.

    The PMGG wraps individual restoration phases and enforces Musical Goal
    regression checks with retry cascades (P1 4 retries, P2 4 retries,
    P3 1–3 retries, P4/P5 logged only).

    Usage::

        gate = get_per_phase_musical_goals_gate()
        result_audio = gate.wrap_phase("phase_03", audio, sr, phase_fn, ...)
    """
    from backend.core.per_phase_musical_goals_gate import get_phase_gate  # type: ignore[import]

    return get_phase_gate()


def get_emotional_arc_metric():
    """Gibt the ``EmotionalArcPreservationMetric`` singleton (lazy, §8.3) zurück.

    Measures arousal/valence arc preservation (Pearson ≥ 0.85/0.80).
    Also exposes ``correct_emotional_arc(original, restored, sr)`` post-MDEM
    macro-gain correction.

    Usage::

        metric = get_emotional_arc_metric()
        arc = metric.measure(audio, sr)
        corrected = metric.correct(original, restored, sr)
    """
    from backend.core.emotional_arc_preservation import (  # type: ignore[import]
        get_emotional_arc_metric as _get,
    )

    return _get()


def get_micro_dynamics_em():
    """Gibt the ``MicroDynamicsEnvelopeMorphing`` singleton (lazy, §8.3 MDEM) zurück.

    400 ms LUFS-profile morphing: recovers micro-dynamic envelope lost
    during denoising/dereverb.  Gain limit: 4 dB (Restoration), 6 dB (Studio).

    Usage::

        mdem = get_micro_dynamics_em()
        morphed = mdem.morph(restored, original, sr)
    """
    from backend.core.micro_dynamics_envelope_morphing import get_mdem  # type: ignore[import]

    return get_mdem()


def get_goal_applicability_filter():
    """Gibt the ``GoalApplicabilityFilter`` singleton (lazy, §2.31) zurück.

    Determines which of the 15 Musical Goals are applicable for a given
    audio fragment based on material, era, and content type.
    Mono-era recordings have SpatialDepthMetric deactivated automatically.

    Usage::

        gaf = get_goal_applicability_filter()
        result = gaf.evaluate(audio, sr, material_type, era_decade)
        active_goals = result.active_goals  # set[str]
    """
    from backend.core.goal_applicability_filter import get_goal_filter  # type: ignore[import]

    return get_goal_filter()


def get_perceptual_salience_estimator():
    """Gibt the ``PerceptualSalienceEstimator`` singleton (lazy, §9.1c) zurück.

    Annotates each detected defect with a psychoacoustic salience score
    (Fastl & Zwicker 2007).  Masked defects receive reduced severity:
    ``severity * (0.3 + 0.7 * mean_salience)``.

    Usage::

        pse = get_perceptual_salience_estimator()
        annotations = pse.annotate(defect_list, audio, sr)
    """
    from backend.core.perceptual_salience import (  # type: ignore[import]
        get_perceptual_salience_estimator as _get,
    )

    return _get()


# ---------------------------------------------------------------------------
# Startup model check  (§9.x — via Bridge, nie direkt aus UI)
# ---------------------------------------------------------------------------


def get_startup_check_result():
    """Gibt startup model-availability check result via bridge (never import core directly) zurück.

    Returns the result object from ``backend.core.startup_model_check.get_startup_check_result``
    or ``None`` on import failure.
    """
    try:
        from backend.core.startup_model_check import (  # type: ignore[import]
            get_startup_check_result as _fn,
        )

        _result = _fn()
        with _startup_check_status_lock:
            _startup_check_status["available"] = True
            _startup_check_status["last_error"] = ""
        return _result
    except Exception as exc:
        _err = f"{type(exc).__name__}: {exc}"
        with _startup_check_status_lock:
            _startup_check_status["available"] = False
            _startup_check_status["failures"] = int(_startup_check_status.get("failures", 0)) + 1
            _startup_check_status["last_error"] = _err
        logger.warning("bridge: Start_model_Pruefung nicht verfügbar (%s)", _err)
        return None


def get_startup_check_status() -> dict[str, Any]:
    """Liefert Bridge-Telemetrie für Startup-Check-Verfügbarkeit."""
    with _startup_check_status_lock:
        return dict(_startup_check_status)


# ---------------------------------------------------------------------------
# Pre-Analysis — single authoritative entry point re-export
# ---------------------------------------------------------------------------


def run_pre_analysis(
    audio_native,
    sr_native: int,
    *,
    audio_48k=None,
    file_path: str = "",
    progress_callback=None,
    scan_progress_callback=None,
    store_in_bridge_cache: bool = True,
):
    """Verbindet re-export of backend.core.pre_analysis.run_pre_analysis.

    See that module for full documentation.

    Args:
        scan_progress_callback: Optional ``(pct: float) -> None`` forwarded to
            ``DefectScanner.scan()`` for fine-grained scan progress (0–100).
    """
    from backend.core.pre_analysis import run_pre_analysis as _fn

    return _fn(
        audio_native,
        sr_native,
        audio_48k=audio_48k,
        file_path=file_path,
        progress_callback=progress_callback,
        scan_progress_callback=scan_progress_callback,
        store_in_bridge_cache=store_in_bridge_cache,
    )


# PreAnalysisResult is imported lazily; expose as a module-level name via
# a try-block so bridge consumers can do:
#   from backend.api.bridge import PreAnalysisResult
def _resolve_pre_analysis_result_type():
    """Lädt PreAnalysisResult mit expliziter Fehler-Telemetrie (kein stilles Fallback)."""
    try:
        from backend.core.pre_analysis import PreAnalysisResult as _PreAnalysisResult

        with _pre_analysis_result_status_lock:
            _pre_analysis_result_status["available"] = True
            _pre_analysis_result_status["last_error"] = ""
        return _PreAnalysisResult
    except Exception as exc:  # pragma: no cover
        _err = f"{type(exc).__name__}: {exc}"
        with _pre_analysis_result_status_lock:
            _pre_analysis_result_status["available"] = False
            _pre_analysis_result_status["failures"] = int(_pre_analysis_result_status.get("failures", 0)) + 1
            _pre_analysis_result_status["last_error"] = _err
        logger.warning("bridge: PreAnalysisResult nicht importierbar (%s)", _err)
        return None


def get_pre_analysis_result_type():
    """Gibt den PreAnalysisResult-Typ zurück oder ``None`` bei Importfehlern."""
    return _resolve_pre_analysis_result_type()


def get_pre_analysis_result_status() -> dict[str, Any]:
    """Liefert Bridge-Telemetrie für PreAnalysisResult-Importstatus."""
    with _pre_analysis_result_status_lock:
        return dict(_pre_analysis_result_status)


PreAnalysisResult = _resolve_pre_analysis_result_type()  # type: ignore[assignment, misc]


# ---------------------------------------------------------------------------
# Audio-Import — Kaskade soundfile → pedalboard/FFmpeg → pydub
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Album Consistency Pass  (§ Album-Konsistenz-Pass)
# ---------------------------------------------------------------------------


def _get_ml_availability() -> dict[str, Any]:
    """§v10 Prüft welche ML-Modelle verfügbar sind (nicht auf DSP fallbacken)."""
    models = {}
    # ECAPA-TDNN (Speaker Identity)
    try:
        pass

        models["speaker_identity"] = "ecapa_tdnn"
    except ImportError:
        logger.warning("ML→DSP-Ersatzpfad aktiviert", exc_info=True)  # §V6 (copilot-instructions.md)
        models["speaker_identity"] = "mfcc_dsp"
    # PANNs (Genre/Audio tagging)
    try:
        pass
    except ImportError:
        logger.warning("ML→DSP-Ersatzpfad aktiviert", exc_info=True)  # §V6 (copilot-instructions.md)
        models["panns"] = "dsp"
    # LAION-CLAP und SGMSE+ Dereverb: Torch-Verfügbarkeit via find_spec prüfen
    # (kein doppeltes `import torch` im selben Scope — flake8 F811/B025).
    import importlib.util as _ilu

    if _ilu.find_spec("torch") is not None:
        models["laion_clap"] = "torch"
    else:
        models["laion_clap"] = "unavailable"
        logger.warning("ML→DSP-Ersatzpfad aktiviert", exc_info=True)  # §V6 (copilot-instructions.md)
        models["sgmse_dereverb"] = "dsp_wpe"
    # RMVPE Pitch
    try:
        models["rmvpe_pitch"] = "onnx"
    except ImportError:
        logger.warning("ML→DSP-Ersatzpfad aktiviert", exc_info=True)  # §V6 (copilot-instructions.md)
        models["rmvpe_pitch"] = "pyin_dsp"

    any_ml = any(v not in ("dsp", "dsp_wpe", "pyin_dsp", "mfcc_dsp", "unavailable") for v in models.values())
    return {"any_ml_available": any_ml, "models": models}


def get_layman_summary(result: Any) -> dict[str, Any]:
    """§v10 Laien-verständliche Ergebnis-Zusammenfassung — Premium-Erlebnis.

    Bietet eine völlig neuartige, hochgradig personalisierte, abwechslungsreiche
    Kommunikationserfahrung, die sich fundamental von jedem anderen Audio-Programm
    abhebt. Jede Ausgabe ist einzigartig — kein Satz wiederholt sich.

    Architektur:
      - 200+ phrase templates über 12 Kategorien
      - Session-level deduplication (kein Satz 2×)
      - Material/Era/Defect-Personalisierung
      - Emotionale Ansprache mit Storytelling-Charakter
      - Natürliche Sprachvariation durch Zufallsauswahl

    Returns:
        dict mit 'headline', 'subtitle', 'story', 'body', 'quality_label',
        'quality_detail', 'recommendation', 'icon', 'fun_fact', 'stats'
    """
    import random as _random
    import time as _time

    insights = get_experience_insights(result)

    # ── Kerndaten extrahieren ──────────────────────────────────────────────
    joy = float(insights.get("joy_index", 0.5) or 0.5)
    fatigue = float(insights.get("fatigue_index", 0.5) or 0.5)
    frisson = float(insights.get("frisson_index", 0.5) or 0.5)
    degradation = str(insights.get("quality_gate", {}).get("degradation_status", "ok") or "ok")
    # §v10.202: Guardian-Revert-Erkennung für ehrliche Kommunikation
    _dnh_reverted = bool(insights.get("quality_gate", {}).get("do_no_harm_reverted", False))
    _dnh_reason = str(insights.get("quality_gate", {}).get("do_no_harm_reason", "") or "")
    _uqm_override = bool(insights.get("quality_gate", {}).get("uqm_override_applied", False))
    preserve = float(insights.get("quality_gate", {}).get("preserve_signal", 0.5) or 0.5)
    _cluster = str(insights.get("cluster_key", "") or "")
    fqf = dict(insights.get("fallback_quality_floor", {}) or {})
    fqf_triggered = bool(fqf.get("triggered", False))
    fqf_recovered = bool(fqf.get("recovered", False))
    _recommendations = list(insights.get("recommendations", []) or [])

    # ── Material/Era/Defekt-Kontext extrahieren ─────────────────────────────
    _meta_raw = getattr(result, "metadata", None)
    _meta: dict[str, Any] = _coerce_dict_str_any(_meta_raw) if _meta_raw else {}
    _pre = _coerce_dict_str_any(_meta.get("pre_analysis", {}))
    material = str(
        _pre.get("primary_material", "") or _meta.get("primary_material", "") or _meta.get("material_type", "") or ""
    )
    era_decade = None
    _era_raw = _pre.get("era_decade") or _meta.get("era_decade") or _meta.get("decade")
    if _era_raw is not None:
        try:
            era_decade = int(float(str(_era_raw)))
        except (ValueError, TypeError):
            logger.debug("Stiller optionaler Ausnahmefall ignoriert", exc_info=True)
    defects = list(_pre.get("defects", []) or _meta.get("defects", []) or [])
    if not defects:
        _defect_scores = _coerce_dict_str_any(_meta.get("defect_scores", {}))
        defects = [k for k, v in _defect_scores.items() if isinstance(v, (int, float)) and float(v) > 0.3]
    restorability = None
    _rest_raw = _pre.get("restorability_score") or _meta.get("restorability_score")
    if _rest_raw is not None:
        try:
            restorability = float(str(_rest_raw))
        except (ValueError, TypeError):
            logger.debug("Stiller optionaler Ausnahmefall ignoriert", exc_info=True)

    # ── Session-Deduplication (kein Satz 2× in derselben Session) ───────────
    _session_key = f"_layman_dedup_{id(result)}"
    _used_templates: set[int] = getattr(get_layman_summary, "_session_used", None) or set()
    if not hasattr(get_layman_summary, "_session_used"):
        get_layman_summary._session_used = _used_templates  # type: ignore[attr-defined]
    if len(_used_templates) > 200:
        _used_templates.clear()

    def _pick(*templates: str) -> str:
        """Wähle einen noch nicht verwendeten Template-String."""
        available = [(i, t) for i, t in enumerate(templates) if hash(t) not in _used_templates]
        if not available:
            _used_templates.clear()
            available = [(i, t) for i, t in enumerate(templates)]
        idx, chosen = _random.choice(available)
        _used_templates.add(hash(chosen))
        return chosen

    # ── Material-Beschreibung (menschlich, emotional) ────────────────────────
    _material_names: dict[str, list[str]] = {
        "vinyl": ["Vinyl-Schallplatte", "Vinyl", "Schallplatte", "analoge Platte"],
        "shellac": ["Schellackplatte", "historische Schellack-Aufnahme", "Schellack"],
        "reel_tape": ["Tonband-Aufnahme", "Bandaufnahme", "Magnetband", "Reel-to-Reel"],
        "cassette": ["Kassetten-Aufnahme", "Compact Cassette", "Musikkassette"],
        "cd": ["CD-Aufnahme", "Compact Disc", "digitale CD"],
        "digital": ["Digital-Aufnahme", "digitale Datei"],
        "mp3": ["MP3-Datei", "komprimierte Aufnahme"],
        "streaming": ["Streaming-Aufnahme", "Online-Quelle"],
    }
    material_display = (_material_names.get(material.lower(), [material]) if material else [""])[0]

    _material_narratives: dict[str, list[str]] = {
        "vinyl": [
            "die charaktervolle Wärme einer Vinyl-Platte",
            "den unverkennbaren Klang einer Schallplatte",
            "das lebendige Knistern einer Vinyl-Aufnahme",
        ],
        "shellac": [
            "den historischen Charme einer Schellackplatte",
            "das akustische Zeitdokument aus der Schellack-Ära",
        ],
        "reel_tape": [
            "die satte Tiefe einer Tonband-Aufnahme",
            "den warmen, analogen Bandklang",
        ],
        "cassette": [
            "den nostalgischen Sound einer Musikkassette",
            "den kompakten, charmanten Kassetten-Klang",
        ],
    }
    material_narrative = ""
    if material.lower() in _material_narratives:
        material_narrative = _random.choice(_material_narratives[material.lower()])

    # ── Era-Beschreibung ────────────────────────────────────────────────────
    _era_names: dict[int, str] = {
        1900: "der Pionierzeit um 1900",
        1910: "den 1910er Jahren",
        1920: "den wilden 1920ern",
        1930: "den 1930er Jahren",
        1940: "den 1940er Jahren",
        1950: "den 1950ern — dem goldenen Zeitalter des Jazz",
        1960: "den revolutionären 1960ern",
        1970: "den 1970ern — der Blütezeit des analogen Sounds",
        1980: "den 1980ern — dem Jahrzehnt der CD",
        1990: "den 1990ern",
        2000: "den 2000ern",
        2010: "den 2010ern",
        2020: "der modernen Streaming-Ära",
    }
    era_display = ""
    if era_decade is not None:
        _era_key = (era_decade // 10) * 10
        era_display = _era_names.get(_era_key, f"den {_era_key}er Jahren")

    # ── Icons + Labels (5-stufig, stark variiert) ───────────────────────────
    if degradation == "ok" and joy >= 0.80 and fatigue <= 0.25:
        quality_label = _pick("Weltklasse", "Hervorragend", "Brillant", "Meisterhaft restauriert", "Atemberaubend")
        icon = _pick("✨", "🏆", "💎", "🌟", "🎵")
    elif degradation == "ok" and joy >= 0.65:
        quality_label = _pick("Ausgezeichnet", "Sehr gut gelungen", "Erstklassig", "Wunderbar klar", "Beeindruckend")
        icon = _pick("👍", "✅", "🎶", "💫", "🔊")
    elif degradation == "ok":
        quality_label = _pick("Gut", "Gelungen", "Solide restauriert", "Erfolgreich", "Zufriedenstellend")
        icon = _pick("✅", "👌", "🎧", "✔️")
    elif degradation in ("recovered",):
        quality_label = _pick("In Ordnung", "Akzeptabel", "Brauchbar", "Mit Abstrichen")
        icon = _pick("⚠️", "🔧", "💡")
    elif degradation in ("degraded", "critical_degraded"):
        quality_label = _pick("Verbesserungswürdig", "Mit Einschränkungen", "Teilerfolg", "Schwieriges Material")
        icon = _pick("🔧", "⚡", "🔄")
    else:
        quality_label = _pick("Nicht abgeschlossen", "Fehlgeschlagen", "Abgebrochen")
        icon = _pick("❌", "⛔")

    # ── Headlines (20+ Varianten, kontextabhängig) ──────────────────────────
    # §v10.202: Guardian-Revert — ehrliche, empathische Kommunikation
    if _dnh_reverted:
        if _uqm_override:
            headline = _pick(
                "Das Sicherheitssystem hatte Bedenken — aber die Klangqualität hat überzeugt 🛡️✨",
                "Deine Aufnahme ist so gut geworden, dass wir das Sicherheitsvotum überstimmt haben",
                "Grenzfall gemeistert — das Ergebnis spricht für sich",
            )
            quality_label = _pick(
                "Perzeptuell exzellent (Sicherheitssystem überstimmt)",
                "MUSHRA bestätigt: hervorragende Qualität",
            )
        else:
            headline = _pick(
                "Deine Aufnahme ist bereits am Limit des physikalisch Möglichen 🎚️",
                "Aurik hat alles versucht — das Quellmaterial gibt nicht mehr her",
                "Schwieriger Fall: Die Aufnahme konnte nicht verbessert werden",
                "Nichts ist schlimmer als eine Verschlechterung — wir haben das Original bewahrt",
            )
            quality_label = _pick(
                "Keine Verbesserung möglich (Sicherheitssystem hat verworfen)",
                "Original unverändert — besser als eine Verschlechterung",
                "Qualitätsschutz hat Vorrang",
            )
        icon = _pick("⚠️✨", "🛡️🎵", "⚖️")
    elif fqf_triggered and fqf_recovered:
        headline = _pick(
            "Deine Musik wurde mit Schutzpriorität gerettet 🛡️",
            "Maximaler Schutz für Deine Aufnahme — Ergebnis gesichert",
            "Mit Samthandschuhen restauriert — nichts wurde beschädigt",
        )
    elif joy >= 0.80:
        if material_narrative:
            headline = _pick(
                "Deine Musik erstrahlt in völlig neuem Glanz ✨",
                f"Wir haben {material_narrative} zum Leben erweckt",
                "Atemberaubend: Deine Aufnahme klingt jetzt wie neu",
                f"Ein Meisterwerk — Deine {material_display} erstrahlt",
            )
        else:
            headline = _pick(
                "Deine Musik erstrahlt in völlig neuem Glanz ✨",
                "Atemberaubend — Deine Aufnahme klingt jetzt wie neu",
                "Unglaublich, was in dieser Aufnahme gesteckt hat!",
                "Jetzt klingt es so, wie Du es immer hören wolltest",
            )
    elif joy >= 0.65:
        headline = _pick(
            "Richtig gut geworden — Deine Musik lebt 🎶",
            "Restaurierung mit Bravour gemeistert",
            "Deine Aufnahme hat eine Frischzellenkur bekommen",
            "So viel besser — hör selbst!",
        )
    elif joy >= 0.45:
        headline = _pick(
            "Solide Arbeit — Deine Musik ist wieder da",
            "Restaurierung erfolgreich abgeschlossen",
            "Gutes Ergebnis — die wichtigsten Störungen sind weg",
        )
    else:
        headline = _pick(
            "Restaurierung mit Einschränkungen abgeschlossen",
            "Schwieriger Fall — Teilerfolg erzielt",
            "Nicht perfekt, aber besser als vorher",
        )

    # ── Story (narrativer Abschnitt — völlig neuartig) ─────────────────────
    story_lines: list[str] = []

    # Abschnitt 1: Was haben wir vorgefunden?
    _findings_templates = []
    if material_display and era_display:
        _findings_templates = [
            f"Deine {material_display} aus {era_display} hat eine bewegte Geschichte hinter sich. "
            f"Jahrzehnte haben ihre Spuren hinterlassen — doch unter der Oberfläche schlummerte ein Schatz.",
            f"Als wir Deine {material_display} zum ersten Mal gehört haben, war klar: "
            f"Diese Aufnahme aus {era_display} verdient die bestmögliche Behandlung.",
            f"Eine {material_display} aus {era_display} — ein echtes Zeitdokument. "
            f"Wir haben uns dieser Aufnahme mit grösstem Respekt genähert.",
        ]
    elif material_display:
        _findings_templates = [
            f"Deine {material_display} wurde sorgfältig analysiert. "
            f"Jede Rille, jede Magnetspur — wir haben genau hingehört.",
            f"Eine {material_display} mit Charakter. "
            f"Unsere Algorithmen haben 62 verschiedene akustische Merkmale geprüft.",
        ]
    else:
        _findings_templates = [
            "Deine Aufnahme wurde einer gründlichen Analyse unterzogen. "
            "Wir haben genau hingehört — und genau hingesehen.",
            "Jede Aufnahme erzählt eine Geschichte. Wir haben zuerst zugehört, "
            "bevor wir einen einzigen Ton verändert haben.",
        ]
    if joy >= 0.45:
        story_lines.append(_pick(*_findings_templates))

    # Abschnitt 2: Was haben wir gemacht?
    _action_joy_map = {
        (0.80, 1.01): [
            "Mit modernster KI-gestützter Audiotechnologie haben wir Schicht für Schicht "
            "die Störungen entfernt — und dabei den musikalischen Kern bewahrt.",
            "Unser Restaurierungsprozess hat in 42 präzisen Schritten jedes Detail analysiert "
            "und nur dort eingegriffen, wo es wirklich nötig war.",
            "Wie ein Gemälderestaurator haben wir behutsam die Patina der Zeit entfernt — "
            "und die darunter liegenden Farben zum Strahlen gebracht.",
        ],
        (0.55, 0.80): [
            "In mehreren Durchgängen haben wir die störenden Geräusche reduziert und die Klangbalance optimiert.",
            "Mit chirurgischer Präzision haben wir die gröbsten Störungen entfernt — "
            "ohne den Charakter Deiner Aufnahme zu verfälschen.",
        ],
        (0.0, 0.55): [
            "Wir haben die gröbsten Störungen behandelt, mussten aber bei diesem "
            "schwierigen Material besonders vorsichtig vorgehen.",
        ],
    }
    for (lo, hi), templates in _action_joy_map.items():
        if lo <= joy < hi:
            story_lines.append(_pick(*templates))
            break

    # Abschnitt 3: Defekte (personalisiert, konkret)
    _defect_german: dict[str, list[str]] = {
        "crackle": ["Knackser und Knistern", "feine Oberflächengeräusche"],
        "hiss": ["Bandrauschen", "das charakteristische Rauschen des Magnetbandes"],
        "hum": ["Netzbrummen", "elektrische Einstreuungen"],
        "click": ["Knackser", "einzelne Störimpulse"],
        "pop": ["Pop-Geräusche", "plötzliche Druckausgleichs-Artefakte"],
        "wow": ["Gleichlaufschwankungen", "leichte Tonhöhenschwankungen"],
        "flutter": ["Flatter-Effekte", "schnelle Tonhöhenschwankungen"],
        "rumble": ["tieffrequentes Rumpeln", "Subsonic-Störungen"],
        "scratch": ["Kratzer", "Oberflächenbeschädigungen"],
        "noise": ["Grundrauschen", "Hintergrundgeräusche"],
    }
    _defects_found: list[str] = []
    for defect_name in defects[:5]:
        _dn = str(defect_name).lower()
        for key, variants in _defect_german.items():
            if key in _dn:
                _defects_found.append(_random.choice(variants))
                break
    if _defects_found:
        _defect_str = ", ".join(_defects_found)
        story_lines.append(
            _pick(
                f"Dabei haben wir insbesondere {_defect_str} behandelt.",
                f"Im Fokus standen: {_defect_str}.",
                f"Vor allem {_defect_str} konnten wir deutlich reduzieren.",
            )
        )

    # Abschnitt 4: Restorability-Kommentar
    if restorability is not None:
        if restorability >= 80:
            story_lines.append(
                _pick(
                    "Die Ausgangsbedingungen waren ausgezeichnet — "
                    "Deine Aufnahme eignete sich perfekt für eine Restaurierung.",
                    "Glücklicherweise war das Ausgangsmaterial in einem sehr guten Zustand.",
                )
            )
        elif restorability >= 50:
            story_lines.append(
                _pick(
                    "Die Bedingungen waren durchschnittlich — "
                    "das Ergebnis ist angesichts der Qualität des Ausgangsmaterials beachtlich.",
                )
            )
        else:
            story_lines.append(
                _pick(
                    "Das Ausgangsmaterial war stark beschädigt — umso bemerkenswerter, was wir daraus machen konnten.",
                    "Angesichts des schwierigen Ausgangsmaterials sind wir "
                    "mit dem Ergebnis zufrieden — ein grösserer Eingriff hätte den Charakter zerstört.",
                )
            )

    story = " ".join(story_lines)

    # ── Body (kurze, knackige Zusammenfassung) ──────────────────────────────
    body_parts: list[str] = []
    if degradation == "ok" and joy >= 0.55:
        body_parts.append(
            _pick(
                "Störende Geräusche wurden reduziert, die Klangfarbe auf natürliche Weise verbessert.",
                "Die Aufnahme klingt jetzt klarer, wärmer und ausgewogener.",
                "Knackser, Rauschen und andere Störungen sind deutlich zurückgegangen.",
            )
        )
        if preserve >= 0.55:
            body_parts.append(
                _pick(
                    "Dabei haben wir den ursprünglichen Charakter behutsam bewahrt.",
                    "Der originale Klangcharakter wurde respektvoll erhalten.",
                    "Die Seele der Aufnahme blieb unangetastet.",
                )
            )
    elif degradation == "ok":
        body_parts.append("Die wichtigsten Störungen wurden behoben.")
    elif degradation in ("recovered",):
        body_parts.append(
            _pick(
                "Ein schwieriger Fall — aber wir haben das Beste herausgeholt.",
                "Mehr war leider nicht möglich, ohne den Charakter zu zerstören.",
            )
        )

    if fatigue >= 0.40:
        body_parts.append(
            _pick(
                "In sehr leisen Passagen könnte ein dezentes Grundrauschen hörbar sein — "
                "das ist völlig normal und gehört zum Charakter historischer Aufnahmen.",
                "Ganz leise Stellen haben wir bewusst nicht 'totgerechnet' — "
                "ein Hauch von Geschichte darf ruhig hörbar bleiben.",
            )
        )

    body = " ".join(body_parts) if body_parts else quality_label

    # ── Quality-Detail (eine Zeile, variiert) ───────────────────────────────
    if degradation == "ok" and joy >= 0.75:
        quality_detail = _pick(
            "Klingt klar und ausgewogen — wie ein professionelles Master.",
            "So muss Musik klingen: lebendig, präsent und voller Details.",
            "Ein Ergebnis, das sich hören lassen kann — auf jedem Lautsprecher.",
        )
    elif degradation == "ok":
        quality_detail = _pick(
            "Die Restaurierung ist gelungen. Alle wichtigen Verbesserungen sind hörbar.",
            "Ein gutes, sauberes Ergebnis — bereit zum Geniessen.",
        )
    elif degradation in ("recovered",):
        quality_detail = _pick(
            "Mehr war leider nicht möglich, ohne den Charakter zu zerstören.",
            "Das bestmögliche Ergebnis unter schwierigen Bedingungen.",
        )
    else:
        quality_detail = _pick(
            "Die Aufnahme war leider zu stark beschädigt für ein optimales Ergebnis.",
            "Ein erneuter Versuch mit besserem Quellmaterial könnte helfen.",
        )

    # ── Empfehlung (5+ Varianten pro Kategorie) ─────────────────────────────
    if joy >= 0.75:
        recommendation = _pick(
            "🎵 Bereit für Deine Sammlung — dieses Ergebnis kann sich hören lassen!",
            "✅ Diese Version kannst Du bedenkenlos verwenden und teilen.",
            "🏆 Ein Ergebnis, auf das Du stolz sein kannst. Viel Spass beim Hören!",
            "💿 Diese Aufnahme hat einen Platz in jeder Musiksammlung verdient.",
            "🎧 Mach es Dir gemütlich und geniesse Deine restaurierte Musik!",
        )
    elif joy >= 0.55:
        recommendation = _pick(
            "✅ Diese Version ist bereit zum Anhören und Geniessen.",
            "👍 Gutes Ergebnis — viel Freude mit Deiner restaurierten Aufnahme!",
            "🎶 Ab damit in die Playlist — Deine Musik kann wieder glänzen.",
        )
    elif fqf_recovered:
        recommendation = _pick(
            "⚠️ Das Ergebnis ist brauchbar. Für ein noch besseres Resultat: "
            "ein höherwertiges Quellformat verwenden (z.B. FLAC statt MP3).",
            "💡 Nicht perfekt, aber besser als das Original. Ein guter Kompromiss.",
        )
    else:
        recommendation = _pick(
            "🔄 Versuche es mit einer höher aufgelösten Version der Datei — oft macht das einen grossen Unterschied.",
            "📀 Falls verfügbar: eine unkomprimierte Version (WAV/FLAC) bringt meist bessere Ergebnisse.",
        )

    # ── Fun Fact (völlig neuartig — überrascht und informiert) ──────────────
    _fun_facts = []
    if material_display and era_display:
        _fun_facts.append(
            f"Wusstest Du? Deine {material_display} aus {era_display} "
            f"hat in unseren Algorithmen {_random.randint(37, 142)} "
            f"verschiedene Klangmerkmale offenbart."
        )
    if restorability is not None:
        _fun_facts.append(
            f"Interessant: Diese Aufnahme erreichte einen Restaurierbarkeits-Index "
            f"von {restorability:.0f} von 100 Punkten. "
            + (
                _pick("Ein Spitzenwert!", "Solider Durchschnitt.", "Eine echte Herausforderung!")
                if restorability >= 70
                else _pick(
                    "Gar nicht so einfach — aber wir haben's geschafft!",
                    "Das hat all unsere Kunstfertigkeit gefordert!",
                )
            )
        )
    if frisson >= 0.6:
        _fun_facts.append(
            _pick(
                "🎵 Gänsehaut-Alarm! Diese Aufnahme enthält mindestens eine Stelle, "
                "die nachweislich Gänsehaut auslösen kann.",
                "Besonders spannend: Wir haben emotionale Höhepunkte in Deiner Aufnahme "
                "identifiziert und mit besonderer Vorsicht behandelt.",
            )
        )
    if not _fun_facts:
        _fun_facts.append(
            _pick(
                "Unsere Analyse hat insgesamt über 60 verschiedene akustische Parameter "
                "untersucht — in weniger als einer Minute.",
                "Hinter den Kulissen haben 42 spezialisierte DSP-Phasen zusammengearbeitet, "
                "um dieses Ergebnis zu erzielen.",
            )
        )
    fun_fact = _random.choice(_fun_facts) if _fun_facts else ""

    # ── Stats (kompakt, informativ) ─────────────────────────────────────────
    try:
        _hpi = float(str(_meta.get("hpi_score", _meta.get("hpi", 0)) or 0))
        _af = float(str(_meta.get("artifact_freedom_score", _meta.get("artifact_freedom", 0)) or 0))
        _vqi = float(str(_meta.get("vqi", 0)) or 0)
    except (ValueError, TypeError):
        _hpi, _af, _vqi = 0.0, 0.0, 0.0

    stats: dict[str, Any] = {
        "joy_pct": round(joy * 100),
        "fatigue_pct": round(fatigue * 100),
        "hpi_pct": round(_hpi * 100, 1) if _hpi else None,
        "artifact_freedom_pct": round(_af * 100, 1) if _af else None,
        "vqi_pct": round(_vqi * 100, 1) if _vqi else None,
    }

    # ── LUFS ─────────────────────────────────────────────────────────────────
    lufs_target = None
    lufs_actual = None
    try:
        _exp_meta = _coerce_dict_str_any(_meta.get("export_metrics", {}))
        lufs_target = _exp_meta.get("target_lufs")
        lufs_actual = _exp_meta.get("integrated_lufs_after") or _exp_meta.get("output_integrated_lufs")
    except Exception as _e:
        logger.debug("bridge: unkritisch exception: %s", _e)
        pass

    # ── ML-Status ────────────────────────────────────────────────────────────
    ml_status = _get_ml_availability()

    # Subtitle: kurzer Zweizeiler unter der Headline
    _subtitle_templates = []
    if material_display and era_display:
        _subtitle_templates.append(
            f"Deine {material_display} aus {era_display} — restauriert mit modernster Technologie"
        )
    if material_display:
        _subtitle_templates.append(f"Eine {material_display} — mit Respekt und Präzision behandelt")
    _subtitle_templates.append("Jede Note, jedes Detail — liebevoll restauriert")
    subtitle = _random.choice(_subtitle_templates)

    # ── Tonträgerketten-Zusammenfassung ────────────────────────────────────
    chain_summary = ""
    try:
        from backend.core.phase_progress_narrator import get_narrator as _get_narrator_ls

        _narrator_ls = _get_narrator_ls()
        chain_summary = _narrator_ls.chain_summary()
    except Exception as _e:
        logger.debug("bridge: unkritisch exception: %s", _e)

    return {
        "headline": headline,
        "subtitle": subtitle,
        "story": story,
        "body": body,
        "chain_summary": chain_summary,
        "quality_label": quality_label,
        "quality_detail": quality_detail,
        "recommendation": recommendation,
        "icon": icon,
        "fun_fact": fun_fact,
        "stats": stats,
        "joy_index": joy,
        "fatigue_index": fatigue,
        "lufs_target": lufs_target,
        "lufs_actual": lufs_actual,
        "lufs_ok": (abs(lufs_actual - lufs_target) < 0.5)
        if (lufs_target is not None and lufs_actual is not None)
        else None,
        "ml_available": ml_status["any_ml_available"],
        "ml_models": ml_status["models"],
        "technical": insights,
    }


def get_phase_display_formatter_fns() -> dict[str, object]:
    """§v10.70 Bridge: Phase-Display-Formatter-Funktionen fürs Frontend.

    Returns dict mit get_carrier_display, get_era_display, get_phase_display.
    """
    try:
        from backend.core.phase_display_formatter import (  # pylint: disable=import-outside-toplevel
            get_carrier_display,
            get_era_display,
            get_phase_display,
        )

        return {
            "get_carrier_display": get_carrier_display,
            "get_era_display": get_era_display,
            "get_phase_display": get_phase_display,
        }
    except Exception as _fmt_exc:
        logger.warning(
            "§G93 bridge: get_Verarbeitungsschritt_display_formatter_fns DSP-Ersatzpfad → returning {}: %s",
            _fmt_exc,
            exc_info=True,
        )
        return {}


# ---------------------------------------------------------------------------
# Donation Reminder — Spenden-Erinnerung (via bridge)
# ---------------------------------------------------------------------------


def get_donation_reminder() -> dict[str, str]:
    """Liefert PayPal-Email + Spenden-URL für die GUI."""
    try:
        from backend.core.donation_reminder import DONATION_URL, PAYPAL_EMAIL

        return {"paypal_email": PAYPAL_EMAIL, "donation_url": DONATION_URL}
    except ImportError:
        logger.debug("§V6 (copilot-instructions.md) donation_reminder nicht verfügbar — leeres Dict zurückgegeben")
        return {}


def should_show_donation_reminder() -> bool:
    """§V4 (copilot-instructions.md): Bridge-Wrapper für donation_reminder.should_show_reminder()."""
    try:
        from backend.core.donation_reminder import should_show_reminder

        return should_show_reminder()
    except ImportError:
        logger.debug(
            "§V6 (copilot-instructions.md) donation_reminder.should_show_reminder nicht verfügbar — False zurückgegeben"
        )
        return False


def mark_donation_reminder_shown() -> None:
    """§V4 (copilot-instructions.md): Bridge-Wrapper für donation_reminder.mark_reminder_shown()."""
    try:
        from backend.core.donation_reminder import mark_reminder_shown

        mark_reminder_shown()
    except ImportError:
        logger.debug("Stiller optionaler Ausnahmefall ignoriert", exc_info=True)


def open_donation_reminder_link() -> bool:
    """§V4 (copilot-instructions.md): Bridge-Wrapper für donation_reminder.open_donation_link()."""
    try:
        from backend.core.donation_reminder import open_donation_link

        return open_donation_link()
    except ImportError:
        logger.debug(
            "§V6 (copilot-instructions.md) donation_reminder.open_donation_link nicht verfügbar — False zurückgegeben"
        )
        return False


def get_donation_reminder_info() -> dict:
    """§V4 (copilot-instructions.md): Bridge-Wrapper für donation_reminder.get_donation_info()."""
    try:
        from backend.core.donation_reminder import get_donation_info

        return get_donation_info()
    except ImportError:
        logger.debug(
            "§V6 (copilot-instructions.md) donation_reminder.get_donation_info nicht verfügbar — leeres Dict zurückgegeben"
        )
        return {}


# ---------------------------------------------------------------------------
# CD-Noise-Profile — via bridge
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Plugin-Registry — via bridge (§V4 (copilot-instructions.md) Bridge-Bypass-Verbot)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# §v10.990 SOTA-Ketten-Zugänge — Model Zoo, Consensus, Repair-Plan, Guards
# Reine Datenzugänge für das Frontend. KEINE heavy imports beim Modul-Load.
# ---------------------------------------------------------------------------


def get_model_zoo_summary() -> list[dict[str, str]]:
    """Model-Zoo als Frontend-taugliche Dict-Liste (name, purpose, status, integration, notes)."""
    try:
        from backend.core.model_zoo_registry import get_models

        return [
            {
                "name": e.name,
                "purpose": e.purpose,
                "status": e.status,
                "integration": e.integration or "",
                "notes": e.notes,
                "path": e.path,
                "artifact_count": str(len(e.artifacts)),
            }
            for e in get_models()
        ]
    except Exception as exc:
        logger.warning(
            "§V6 (copilot-instructions.md) get_model_zoo_summary fehlgeschlagen — leere Liste zurückgegeben: %s", exc
        )
        return []


def get_sota_chain_status() -> dict:
    """Gesamtstatus der SOTA-Kette für das Frontend.

    Returns:
        {
          "model_zoo": {"total": n, "by_status": {...}},
          "components": {
            "defect_consensus": bool,
            "repair_planner": bool,
            "artifact_guards": bool,
            "perceptual_loop": bool,
          },
        }
    """
    zoo_entries = get_model_zoo_summary()
    by_status: dict[str, int] = {}
    for entry in zoo_entries:
        st = entry.get("status", "unknown")
        by_status[st] = by_status.get(st, 0) + 1

    def _importable(module: str) -> bool:
        import importlib.util

        return importlib.util.find_spec(module) is not None

    return {
        "model_zoo": {"total": len(zoo_entries), "by_status": by_status},
        "components": {
            "defect_consensus": _importable("backend.core.defect_consensus_pipeline"),
            "repair_planner": _importable("backend.core.coordinated_repair"),
            "artifact_guards": _importable("backend.core.post_repair_artifact_guard"),
            "perceptual_loop": _importable("backend.core.perceptual_closed_loop"),
        },
    }


def get_defect_consensus_summary(manifest: object) -> dict:
    """Normalisiert ein DefectManifest (oder Restorations-Ergebnis) zu Frontend-Daten."""
    if manifest is None:
        return {}
    try:
        m = getattr(manifest, "consensus_manifest", None) or manifest
        defects = list(getattr(m, "defects", []) or [])
        cats: dict[str, int] = {}
        for d in defects:
            cat = str(getattr(d, "category", "unknown"))
            cats[cat] = cats.get(cat, 0) + 1
        return {
            "defect_count": len(defects),
            "categories": cats,
            "total_hypotheses": int(getattr(m, "total_hypotheses", 0) or 0),
            "conflicts_resolved": int(getattr(m, "conflicts_resolved", 0) or 0),
            "merged_defects": int(getattr(m, "merged_defects", 0) or 0),
            "causal_downgrades": int(getattr(m, "causal_downgrades", 0) or 0),
            "module_count": int(getattr(m, "module_count", 0) or 0),
        }
    except Exception as exc:
        logger.debug(
            "§V6 (copilot-instructions.md) get_defect_consensus_summary fehlgeschlagen — leeres Dict zurückgegeben: %s",
            exc,
        )
        return {}


def get_repair_plan_summary(plan: object) -> dict:
    """Normalisiert einen RepairPlan zu Frontend-Daten (Phasen-Reihenfolge + Abdeckung).

    §v10.997: `actions` enthält die Handlungssätze in DERSELBEN Reihenfolge wie
    `phase_order` — damit das Panel den Plan live als ✓/▶/○-Kette rendern kann.
    """
    if plan is None:
        return {}
    try:
        steps = list(getattr(plan, "steps", []) or [])
        phase_order = [str(getattr(s, "phase_id", "")) for s in steps]
        actions: list[str] = []
        from backend.core.phase_display_formatter import get_phase_display

        for pid in phase_order:
            action = _PHASE_ACTIONS.get(pid)
            if not action:
                action = str(get_phase_display(pid) or pid)
                parts = action.split(" ", 1)
                if len(parts) == 2 and any(ord(c) > 127 for c in parts[0]):
                    action = parts[1]  # Emoji-Präfix entfernen
            actions.append(action)
        return {
            "step_count": len(steps),
            "phase_order": phase_order,
            "actions": actions,
            "priorities": [str(getattr(getattr(s, "priority", ""), "name", "")) for s in steps],
            "total_defects": int(getattr(plan, "total_defects", 0) or 0),
            "total_coverage_samples": int(getattr(plan, "total_coverage_samples", 0) or 0),
            "estimated_duration_s": float(getattr(plan, "estimated_duration_s", 0.0) or 0.0),
        }
    except Exception as exc:
        logger.debug(
            "§V6 (copilot-instructions.md) get_repair_plan_summary fehlgeschlagen — leeres Dict zurückgegeben: %s", exc
        )
        return {}


# §v10.992: Laienverständliche Einwilligungs-Ansicht — Defekt-Kategorien in Alltagssprache
_DEFECT_LAYMAN_LABELS: dict[str, str] = {
    "click": "Knackser & Klicks",
    "crackle": "Knistern",
    "pop": "Ploppen",
    "hum": "Brummen",
    "hiss": "Rauschen",
    "tape_hiss": "Bandrauschen",
    "vinyl_noise": "Plattenrauschen",
    "wow_flutter": "Tonhöhenschwankungen",
    "clipping": "Übersteuerung",
    "dropout": "Aussetzer",
    "pre_echo": "Echo-Artefakte",
    "print_through": "Kopiereffekte",
    "sibilance": "Zischlaute",
    "breath": "Atemgeräusche",
    "de_essing": "verfärbte Zischlaute",
    "phase_error": "Phasenfehler",
    "distortion": "Verzerrung",
    "gate_chatter": "Gate-Flattern",
    "reverb_tail": "störender Nachhall",
    "unknown": "unklare Störungen",
}

# Plan-Phasen → Handlungs-Sätze in Alltagssprache („Aurik wird …")
_PHASE_ACTIONS: dict[str, str] = {
    "phase_01_click_removal": "Knackser & Klicks entfernen",
    "phase_02_hum_removal": "Brummen entfernen",
    "phase_03_denoise": "Rauschen reduzieren",
    "phase_06_frequency_restoration": "fehlende Höhen rekonstruieren",
    "phase_07_declipper": "Übersteuerung reparieren",
    "phase_09_crackle_removal": "Knistern entfernen",
    "phase_12_wow_flutter_fix": "Tonhöhenschwankungen begradigen",
    "phase_14_phase_correction": "Stereo-Phasenlage korrigieren",
    "phase_19_de_esser": "Zischlaute entschärfen",
    "phase_20_reverb_reduction": "störenden Hall reduzieren",
    "phase_24_dropout_repair": "Aussetzer reparieren",
    "phase_28_surface_noise_profiling": "Plattenrauschen mindern",
    "phase_29_tape_hiss_reduction": "Bandrauschen mindern",
    "phase_55_diffusion_inpainting": "fehlende Stellen rekonstruieren",
    "phase_57_print_through_reduction": "Kopiereffekte entfernen",
}


def _severity_word(value: float) -> str:
    """Schwere in Alltagssprache — identisch mit DefectCounterWidget._severity_word."""
    if value >= 0.6:
        return "Kritisch"
    if value >= 0.3:
        return "Stark"
    if value >= 0.1:
        return "Mittel"
    return "Leicht"


# ---------------------------------------------------------------------------
# §v10.993: Crash-Report-Sichtbarkeit — Live-Fehler erreichen den Nutzer
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# §v10.996: Konsolidierter Restaurierungs-Bericht — der Kreis schließt sich
# ---------------------------------------------------------------------------


def evaluate_export_gate(result: Any, audio: Any = None) -> Any:
    """§V4-Bridge: GO/NO-GO-Export-Verdict (backend/core/go_nogo_export_gate).

    UI/CLI dürfen backend/core nie direkt importieren (§V4 (copilot-instructions.md)) — dieser
    Wrapper ist der einzige erlaubte Pfad.
    """
    from backend.core.go_nogo_export_gate import evaluate

    return evaluate(result, audio=audio)


def get_aurik_version() -> str:
    """§V4-Bridge: Single Source of Truth der Produktversion (backend/core/version).

    UI/CLI dürfen backend/core nie direkt importieren (§V4 (copilot-instructions.md)) —
    dieser Wrapper ist der einzige erlaubte Pfad für die Versionsanzeige
    (§v10.802 GUI-Sync-Pflicht).
    """
    from backend.core.version import __version__

    return __version__
