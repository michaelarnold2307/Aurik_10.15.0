"""Stall-Watchdog (Lehre 2026-12-13): Hänger-Diagnostik in Langläufern.

Der BANQUET-Vinyl-ONNX-Defekt hing stundenlang OHNE Exception — §V6-Fallbacks
griffen nie, weil kein Fehlerpfad lief. Dieser Watchdog gehört deshalb in jeden
Langläufer (Render-Skripte, Trainings): überschreitet ein überwachter Abschnitt
sein Budget, wird ein vollständiger Thread-Dump (faulthandler, alle Threads)
geschrieben und laut geloggt — der Hängepunkt ist danach im Log sichtbar, statt
stundenlang still zu bleiben. Deterministisch (§G5 (copilot-instructions.md)):
nur Zeit-basiert, kein RNG.
"""

from __future__ import annotations

import faulthandler
import logging
import threading
import time

logger = logging.getLogger(__name__)


class StallWatchdog:
    """Überwacht einen Abschnitt auf Stillstand und dumpft bei Budget-Überschreitung."""

    def __init__(self, budget_s: float, name: str = "Abschnitt", all_threads: bool = True) -> None:
        self.budget_s = budget_s
        self.name = name
        self.all_threads = all_threads
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def __enter__(self) -> StallWatchdog:
        self._stop.clear()

        def _waechter() -> None:
            faulthandler.enable()
            if not self._stop.wait(self.budget_s):
                logger.error(
                    "§V6 (copilot-instructions.md)-Watchdog: %s überschritt %s s ohne Abschluss — Thread-Dump folgt",
                    self.name,
                    self.budget_s,
                )
                faulthandler.dump_traceback(all_threads=self.all_threads)

        self._thread = threading.Thread(target=_waechter, name=f"stall-watchdog-{self.name}", daemon=True)
        self._thread.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
