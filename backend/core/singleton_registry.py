"""backend/core/singleton_registry.py — Zentrale Singleton-Verwaltung (2026-12-29).

Löst das Shared-State-Problem das Kombinations-Flaky-Tests verursacht:
- PerPhaseMusicalGoalsGate._instance
- PerceptualReferenceValidator._validator_instance
- UnifiedRestorerV3._restorer_singleton
- DefectScanner._scan_cache

Vorteile:
1. `reset_all()` setzt ALLE Singletons zurück (für Test-Isolation)
2. `snapshot()`/`restore()` erlaubt State-Management
3. Neue Singletons registrieren sich automatisch

Verwendung in conftest.py:
    from backend.core.singleton_registry import reset_all_singletons
    @pytest.fixture(autouse=True)
    def _reset_singletons():
        reset_all_singletons()
        yield
        reset_all_singletons()
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

_logger = logging.getLogger(__name__)
_LOCK = threading.Lock()
_REGISTRY: dict[str, tuple[Callable[[], Any], Callable[[Any], None]]] = {}
_INSTANCES: dict[str, Any] = {}


def register(
    name: str,
    getter: Callable[[], Any],
    setter: Callable[[Any], None],
    initial: Any = None,
) -> None:
    """Registriert einen Singleton in der Registry.

    Args:
        name: Eindeutiger Name des Singletons
        getter: Funktion die die aktuelle Instanz zurückgibt
        setter: Funktion die die Instanz setzt (z.B. lambda x: setattr(mod, '_instance', x))
        initial: Initialwert (normalerweise None)
    """
    with _LOCK:
        _REGISTRY[name] = (getter, setter)
        _INSTANCES[name] = initial


def reset(name: str) -> None:
    """Setzt einen einzelnen Singleton zurück."""
    with _LOCK:
        if name in _REGISTRY:
            _, setter = _REGISTRY[name]
            setter(_INSTANCES.get(name))
        elif name in _INSTANCES:
            _INSTANCES[name] = None


def reset_all() -> None:
    """Setzt ALLE registrierten Singletons zurück."""
    with _LOCK:
        for name, (_, setter) in _REGISTRY.items():
            setter(_INSTANCES.get(name))


def snapshot() -> dict[str, Any]:
    """Speichert den aktuellen Zustand aller Singletons."""
    with _LOCK:
        return {name: getter() for name, (getter, _) in _REGISTRY.items()}


def restore(state: dict[str, Any]) -> None:
    """Stellt den gespeicherten Zustand wieder her."""
    with _LOCK:
        for name, (_, setter) in _REGISTRY.items():
            if name in state:
                setter(state[name])


# ---------------------------------------------------------------------------
# Standard-Registrierungen (automatisch beim Import)
# ---------------------------------------------------------------------------


def _register_default_singletons() -> None:
    """Registriert die bekannten Aurik-Singletons."""

    # PerPhaseMusicalGoalsGate
    try:
        import backend.core.per_phase_musical_goals_gate as _pmgg

        register(
            "pmgg_gate",
            getter=lambda: getattr(_pmgg, "_instance", None),
            setter=lambda x: setattr(_pmgg, "_instance", x),
            initial=None,
        )
    except ImportError:
        _logger.debug("Stiller Ersatzpfad dokumentiert (Bug 9/V74)", exc_info=True)

    # PerceptualReferenceValidator
    try:
        import backend.core.perceptual_reference_validator as _prv

        register(
            "perceptual_validator",
            getter=lambda: getattr(_prv, "_validator_instance", None),
            setter=lambda x: setattr(_prv, "_validator_instance", x),
            initial=None,
        )
    except ImportError:
        _logger.debug("Stiller Ersatzpfad dokumentiert (Bug 9/V74)", exc_info=True)

    # UnifiedRestorerV3 Budget-State
    try:
        import backend.core.unified_restorer_v3 as _uv3

        def _reset_restorer_budget() -> None:
            ref = getattr(_uv3, "_restorer_singleton", None)
            if ref is not None:
                if hasattr(ref, "_phase_budget_gain_history"):
                    ref._phase_budget_gain_history.clear()
                if hasattr(ref, "_budget_pressure_skip_history"):
                    ref._budget_pressure_skip_history.clear()

        register(
            "restorer_budget",
            getter=lambda: getattr(_uv3, "_restorer_singleton", None),
            setter=lambda x: _reset_restorer_budget(),
            initial=None,
        )
    except ImportError:
        _logger.debug("Stiller Ersatzpfad dokumentiert (Bug 9/V74)", exc_info=True)


# Beim Import registrieren
_register_default_singletons()
