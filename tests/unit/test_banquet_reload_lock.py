"""Lock-Disziplin des BANQUET-torch-Reloads (§10.14.1-Fix, fail-closed).

Der teure Kern-Build (Gewichte, .to("cuda")) darf den Zustands-Lock nicht
halten; parallele Reload-Aufrufer teilen einen einzigen Ladeversuch
(Double-Checked-Locking mit _core_building), weitere Aufrufer fallen
fail-closed auf None zurück (§V6 (copilot-instructions.md)).
"""

import threading

import pytest

from backend.core import gpu_model_registry
from backend.core.dsp import banquet_torch_rocm as btr


class _FakeCore:
    def to(self, _device):
        return self


def _reset():
    with btr._lock:
        btr._core = None
        btr._core_resolved = False
        btr._core_building = False


@pytest.fixture()
def fake_gpu(monkeypatch):
    """ROCm verfügbar; echter Kern-Build durch kontrollierbaren Fake ersetzt."""
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda *_: "test-roc")
    monkeypatch.setattr(gpu_model_registry, "force_cpu_requested", lambda: False)
    return torch


def test_build_laeuft_ausserhalb_des_locks(fake_gpu, monkeypatch):
    _reset()
    lock_gehalten = []

    def fake_build():
        lock_gehalten.append(btr._lock.locked())
        return _FakeCore()

    monkeypatch.setattr(btr, "_build_core", fake_build)
    core = btr.get_banquet_torch_core()
    assert isinstance(core, _FakeCore)
    assert lock_gehalten == [False]  # Build lief außerhalb des Zustands-Locks
    _reset()


def test_parallele_reloader_teilen_einen_ladeversuch(fake_gpu, monkeypatch):
    _reset()
    build_started = threading.Event()
    allow_finish = threading.Event()
    aufrufe = []

    def fake_build():
        aufrufe.append(1)
        build_started.set()
        assert allow_finish.wait(10), "Build-Freigabe kam nie"
        return _FakeCore()

    monkeypatch.setattr(btr, "_build_core", fake_build)

    ergebnisse = {}

    def laeder():
        ergebnisse["thread"] = btr.get_banquet_torch_core()

    thread = threading.Thread(target=laeder)
    thread.start()
    assert build_started.wait(10)
    # Während der Build läuft: weiterer Aufrufer → fail-closed None, KEIN 2. Build.
    assert btr.get_banquet_torch_core() is None
    assert len(aufrufe) == 1
    allow_finish.set()
    thread.join(10)
    assert isinstance(ergebnisse["thread"], _FakeCore)
    # Danach: gecachter Kern, weiterhin genau ein Build.
    assert isinstance(btr.get_banquet_torch_core(), _FakeCore)
    assert len(aufrufe) == 1
    _reset()


def test_fail_closed_bei_build_fehler(fake_gpu, monkeypatch):
    _reset()

    def kaputt():
        raise RuntimeError("Gewichte kaputt")

    monkeypatch.setattr(btr, "_build_core", kaputt)
    assert btr.get_banquet_torch_core() is None
    with btr._lock:
        assert btr._core_resolved is True
        assert btr._core_building is False
    # Gecachter Fehlschlag: kein Retry-Sturm.
    assert btr.get_banquet_torch_core() is None
    _reset()
