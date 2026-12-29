"""Quality-Gate-Check Cache (Runtime-Optimierung, N17, 2026-12-29).

Problem: compute_vqi wird 3× aufgerufen, get_holistic_gate 2× pro Case.
Jeder Aufruf berechnet die Metrik neu — das ist der Haupt-Runtime-Overhead
(Korrelation runtime vs. phases_executed = -0.084, also NICHT die Phasen).

Lösung: Ergebnis-Cache mit Hash-Key (Audio-Hash + Parameter).
"""

from __future__ import annotations

import hashlib
import logging
import threading
from collections.abc import Callable
from typing import Any

_logger = logging.getLogger(__name__)
_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {}
_MAX_ENTRIES = 512


def _make_key(*args: Any, **kwargs: Any) -> str:
    """Erstellt einen Cache-Key aus den Argumenten."""
    h = hashlib.sha256()
    for a in args:
        if hasattr(a, "tobytes"):
            h.update(a.tobytes()[:4096])  # Nur erste 4096 Bytes für Speed
        elif isinstance(a, (int, float, str, bool, type(None))):
            h.update(str(a).encode())
        else:
            h.update(str(type(a).__name__).encode())
    for k, v in sorted(kwargs.items()):
        h.update(k.encode())
        if hasattr(v, "tobytes"):
            h.update(v.tobytes()[:4096])
        elif isinstance(v, (int, float, str, bool, type(None))):
            h.update(str(v).encode())
    return h.hexdigest()


def cached_quality_check(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator für Quality-Gate-Checks mit Cache.

    Verwendet für:
    - compute_vqi (3× pro Case)
    - get_holistic_gate (2× pro Case)
    - measure_goosebumps (1× pro Case)
    """

    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = _make_key(func.__name__, *args, **kwargs)
        with _LOCK:
            if key in _CACHE:
                _logger.debug("Quality-Check Cache Hit: %s", func.__name__)
                return _CACHE[key]
        result = func(*args, **kwargs)
        with _LOCK:
            if len(_CACHE) >= _MAX_ENTRIES:
                # Ältesten Eintrag entfernen (FIFO)
                oldest = next(iter(_CACHE))
                del _CACHE[oldest]
            _CACHE[key] = result
        return result

    return wrapper


def clear_quality_cache() -> None:
    """Cache leeren (für Tests)."""
    with _LOCK:
        _CACHE.clear()


def get_cache_stats() -> dict[str, int]:
    """Cache-Statistiken."""
    with _LOCK:
        return {"entries": len(_CACHE), "max_entries": _MAX_ENTRIES}
