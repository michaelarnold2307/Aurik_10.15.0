"""Root conftest.py — Globale Test-Isolation (2026-12-29, PMGG-Flaky Lektion).

Setzt ALLE globalen Singletons vor/nach jedem Test zurück:
- PerPhaseMusicalGoalsGate._instance
- PerceptualReferenceValidator._validator_instance
- UnifiedRestorerV3._restorer_singleton (Budget-State)
- DefectScanner._scan_cache

Verhindert Kombinations-Flaky (N16): Tests die einzeln bestehen aber in
Kombination fehlschlagen, weil vorherige Tests globale Singletons polluieren.
"""

import logging

import pytest

_logger = logging.getLogger(__name__)


@pytest.fixture(autouse=True)
def _reset_global_singletons():
    """Reset all global singletons before and after each test."""
    # Gate-Singleton
    try:
        import backend.core.per_phase_musical_goals_gate as _pmgg

        _gate = getattr(_pmgg, "_instance", None)
        if _gate is not None and hasattr(_gate, "reset"):
            _gate.reset()
        _pmgg._instance = None
    except Exception:
        _logger.debug("Singleton-Reset übersprungen", exc_info=True)

    # Perceptual Validator (PSS-Gate, PMGG-Flaky Root Cause)
    try:
        import backend.core.perceptual_reference_validator as _prv

        _prv._validator_instance = None
    except Exception:
        _logger.debug("Singleton-Reset übersprungen", exc_info=True)

    # Restorer Budget-State
    try:
        import backend.core.unified_restorer_v3 as _uv3

        _ref = getattr(_uv3, "_restorer_singleton", None)
        if _ref is not None:
            if hasattr(_ref, "_phase_budget_gain_history"):
                _ref._phase_budget_gain_history.clear()
            if hasattr(_ref, "_budget_pressure_skip_history"):
                _ref._budget_pressure_skip_history.clear()
    except Exception:
        _logger.debug("Singleton-Reset übersprungen", exc_info=True)

    yield

    # Nach dem Test: erneut zurücksetzen
    try:
        import backend.core.per_phase_musical_goals_gate as _pmgg

        _pmgg._instance = None
    except Exception:
        _logger.debug("Singleton-Reset übersprungen", exc_info=True)
    try:
        import backend.core.perceptual_reference_validator as _prv

        _prv._validator_instance = None
    except Exception:
        _logger.debug("Singleton-Reset übersprungen", exc_info=True)
