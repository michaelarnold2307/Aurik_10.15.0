"""tests/normative/conftest.py — Test-Isolation für normative Tests (2026-12-29).

Verhindert Shared-State-Pollution zwischen Test-Dateien:
- PerPhaseMusicalGoalsGate Singleton-Reset
- UnifiedRestorerV3 Budget-State-Reset

Begründung: test_wall_budget_gain_prioritization.py pollutierte den PMGG-Gate
über _execute_pipeline() → _budget_pressure_skip_reason() → _phase_budget_gain_history.
"""

import pytest


@pytest.fixture(autouse=True)
def _reset_shared_state():
    """Reset global state before and after each normative test."""
    import backend.core.per_phase_musical_goals_gate as _pmgg
    import backend.core.unified_restorer_v3 as _uv3

    # Gate-Singleton zurücksetzen
    _pmgg._instance = None

    # Budget-State des Restorer-Singletons zurücksetzen
    _ref = getattr(_uv3, "_restorer_singleton", None)
    if _ref is not None:
        if hasattr(_ref, "_phase_budget_gain_history"):
            _ref._phase_budget_gain_history.clear()
        if hasattr(_ref, "_budget_pressure_skip_history"):
            _ref._budget_pressure_skip_history.clear()

    yield

    # Nach dem Test: erneut zurücksetzen
    _pmgg._instance = None
    _ref = getattr(_uv3, "_restorer_singleton", None)
    if _ref is not None:
        if hasattr(_ref, "_phase_budget_gain_history"):
            _ref._phase_budget_gain_history.clear()
        if hasattr(_ref, "_budget_pressure_skip_history"):
            _ref._budget_pressure_skip_history.clear()
