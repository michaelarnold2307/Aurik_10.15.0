"""backend/core/model_path_resolver.py — §13.3 On-Demand-Modell-Auflösung.

Zentrale Funktion für direkte Ladepfade (Plugins, DSP-Module): Existiert die
lokale Datei, wird sie direkt genutzt. Fehlt sie (frischer Checkout,
unvollständige Installation, LFS-Pull-Fehler), wird sie über das Manifest
(delivery=release) aus GitHub Releases nachgeladen. Schlägt das fehl, liefert
der Resolver None — der Aufrufer nutzt seinen DSP-Fallback
(§V6 (copilot-instructions.md): Logging mit Begründung).

- Kill-Switch: AURIK_MODEL_DOWNLOAD=0 (kein Netzwerk, reine lokale Prüfung).
- Thread-safe Pfad-Cache; lokale Existenzpruefung ohne Laden der Modellgewichte.
"""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).parent.parent.parent
_MODELS_DIR = _PROJECT_ROOT / "models"
_DOWNLOAD_ENABLED = os.environ.get("AURIK_MODEL_DOWNLOAD", "1").strip().lower() not in {
    "0",
    "false",
    "no",
    "off",
}

_lock = threading.Lock()
_cache: dict[str, Path] = {}


def _set_cache(key: str, value: Path) -> None:
    with _lock:
        _cache[key] = value


def _get_cache(key: str) -> Path | None:
    with _lock:
        return _cache.get(key)


def resolve_model_path(rel_path: str | Path, *, download: bool = True) -> Path | None:
    """Löst einen Modellpfad lokal auf und lädt fehlende Dateien bei Bedarf nach.

    Args:
        rel_path: Absoluter Pfad oder relativ zum Projekt-/models-Verzeichnis.
        download: False = reine lokale Prüfung (kein Netzwerk).

    Returns:
        Lokaler Pfad oder None (DSP-Fallback nötig). Downloads prüft der
        Downloader gegen das Manifest; lokale Dateien werden nicht gehasht.
    """
    requested = Path(str(rel_path).replace("\\", "/"))
    if requested.is_absolute():
        local = requested
        rel = requested.as_posix()
        if requested.is_relative_to(_MODELS_DIR):
            rel = (Path("models") / requested.relative_to(_MODELS_DIR)).as_posix()
    else:
        relative = Path(*requested.parts[1:]) if requested.parts[:1] == ("models",) else requested
        local = _MODELS_DIR / relative
        rel = (Path("models") / relative).as_posix()
    cache_key = str(local.absolute())
    if not local.is_file():
        local = requested  # Expliziter CWD-Ersatzpfad (z. B. Tests).
    if local.is_file():
        return local.absolute()

    cached = _get_cache(cache_key)
    if cached is not None and cached.is_file():
        return cached

    if not download or not _DOWNLOAD_ENABLED:
        logger.warning(
            "§V6 (copilot-instructions.md): Modell %s nicht lokal verfügbar — DSP-Ersatzpfad (Download %s)",
            rel,
            "deaktiviert (AURIK_MODEL_DOWNLOAD=0)" if not _DOWNLOAD_ENABLED else "übersprungen",
        )
        return None

    try:
        from backend.core.model_downloader import get_model_downloader as _get_dl

        _dl = _get_dl()
        _entry = _dl.get_entry_by_path(rel)
        if _entry is None:
            logger.warning(
                "§V6 (copilot-instructions.md): Modell %s fehlt und hat keinen Manifest-Eintrag — DSP-Ersatzpfad",
                rel,
            )
            return None
        resolved = _dl.load_bundled(_entry)
        if isinstance(resolved, Path) and resolved.is_file():
            _set_cache(cache_key, resolved)
            return resolved
        if resolved is not None:
            logger.warning("Modell %s: Downloader lieferte keinen vorhandenen Dateipfad — DSP-Ersatzpfad", rel)
    except Exception as exc:
        logger.warning(
            "§V6 (copilot-instructions.md): On-Demand-Auflösung für %s fehlgeschlagen — DSP-Ersatzpfad: %s",
            rel,
            exc,
        )
    return None


def clear_resolver_cache() -> None:
    """Leert den Pfad-Cache (Tests, Session-Wechsel)."""
    with _lock:
        _cache.clear()


__all__ = ["resolve_model_path", "clear_resolver_cache"]
