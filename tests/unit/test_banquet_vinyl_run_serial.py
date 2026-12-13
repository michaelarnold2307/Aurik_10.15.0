"""Hang-Fix-Test des BANQUET-Vinyl-ONNX-Pfads (2026-12-13, Faulthandler-Befund).

Vertrag: `session.run` wird über `_onnx_run_lock` serialisiert — nie zwei
gleichzeitige Runs auf der einen ORT-Session (der parallele Zugriff hing
stundenlang ohne Exception, die §V6-Quarantäne griff nie). Bit-identisch
(§G5 (copilot-instructions.md)); modell-frei via Fake-Session.
"""

import threading
import time

import numpy as np

from plugins.banquet_vinyl_plugin import BanquetVinylPlugin


class _FakeSession:
    """ORT-Session-Double: zählt gleichzeitige Runs, liefert Null-Ausgabe."""

    def __init__(self):
        self.aktiv = 0
        self.max_aktiv = 0
        self._zaehler_lock = threading.Lock()
        self.run_calls = 0

    def run(self, outputs, feeds):
        with self._zaehler_lock:
            self.aktiv += 1
            self.max_aktiv = max(self.max_aktiv, self.aktiv)
            self.run_calls += 1
        time.sleep(0.05)
        with self._zaehler_lock:
            self.aktiv -= 1
        return [np.zeros((1, 48000), dtype=np.float32)]


def test_session_run_ist_serialisiert(monkeypatch):
    plugin = BanquetVinylPlugin(model_dir="/tmp/gibt_es_nicht")
    fake = _FakeSession()
    plugin._session = fake  # type: ignore[attr-defined]
    plugin._runtime_quarantined = False  # type: ignore[attr-defined]
    plugin._input_name = "x"  # type: ignore[attr-defined]
    plugin._output_name = "y"  # type: ignore[attr-defined]
    plugin._chunk_failures = 0  # type: ignore[attr-defined]
    channels = 1
    chunk_len = 48000

    def fake_prepare(chunk, _channels):
        return np.zeros((1, 1, 160, 2), dtype=np.float32), None

    def fake_extract(raw, _channels, _chunk_len, _ctx):
        return np.zeros((channels, chunk_len), dtype=np.float32)

    monkeypatch.setattr(plugin, "_prepare_input", fake_prepare)
    monkeypatch.setattr(plugin, "_extract_output", fake_extract)

    chunk = np.zeros((channels, chunk_len), dtype=np.float32)
    fehler = []

    def laeufer():
        try:
            plugin._infer_window(chunk, channels, chunk_len, 1.0)
        except Exception as exc:  # pylint: disable=broad-except
            fehler.append(exc)

    threads = [threading.Thread(target=laeufer) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)

    assert not fehler, f"Ausnahmen im Parallel-Lauf: {fehler}"
    assert fake.run_calls == 4
    assert fake.max_aktiv == 1, "session.run lief parallel — Serialisierung verletzt"
