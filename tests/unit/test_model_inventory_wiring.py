"""§G9 (copilot-instructions.md): Verdrahtungs-Audit der Modellartefakte (WP0 · Befund 2026-10-06).

Hintergrund: `models/` enthielt 61 Verzeichnisse, während das Inventar nur 30
kuratierte Einträge pflegte. Lokal vorhandenes Kapital ohne Konsumenten —
trainiert oder A/B-gewonnen, aber von keiner Produktionsstelle geladen — war
damit unsichtbar (`ddsp_predictor/c4_head.pth`, `scnet_4stems`).

Die Tests sind modell-unabhängig: geprüft wird nur der Quelltext-Abgleich,
nicht die Existenz von Gewichten.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]


def _load_inventory():
    spec = importlib.util.spec_from_file_location("model_inventory", _ROOT / "scripts" / "model_inventory.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # @dataclass löst über sys.modules[cls.__module__] auf — ohne Registrierung
    # scheitert exec_module mit AttributeError (NoneType.__dict__).
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def inventory():
    return _load_inventory()


def test_no_undocumented_orphan_model_dirs(inventory):
    """Jedes Modellverzeichnis ist verdrahtet oder begründet ausgenommen."""
    wiring = inventory.audit_wiring()
    if not wiring:
        pytest.skip("kein models/-Bestand vorhanden (z. B. CI ohne Modell-Bundle)")
    orphan = sorted(name for name, status in wiring.items() if status == "verwaist")
    assert orphan == [], (
        f"verwaiste Modellverzeichnisse ohne Begründung: {orphan} — verdrahten, entfernen "
        "oder in scripts/model_inventory._WIRING_ALLOWLIST begründet aufnehmen (§G8 copilot-instructions.md)"
    )


def test_wiring_allowlist_points_at_existing_dirs(inventory):
    """Die Ausnahmeliste darf nicht verwaisen, sonst kaschiert sie spätere Löschungen."""
    models_dir = _ROOT / "models"
    if not models_dir.is_dir():
        pytest.skip("kein models/-Bestand vorhanden")
    for name in inventory.wiring_allowlist():
        assert (models_dir / name).is_dir(), f"Ausnahme verweist auf fehlendes Verzeichnis: {name}"


def test_wiring_status_vocabulary_is_closed(inventory):
    """Nur zwei Status-Werte — kein stiller Wildwuchs im Audit."""
    for name, status in inventory.audit_wiring().items():
        assert status == "verdrahtet" or status.startswith("bewusst-verwaist: "), f"{name}: {status!r}"


def test_zoo_discovers_nested_and_root_artifacts_without_activation(tmp_path):
    from backend.core.model_zoo_registry import get_models

    paths = [
        "cantus/finetuned/best.pt",
        "cantus/cantus_dit.onnx",
        "apollo/apollo_core.onnx",
        "unknown_model/export/core.onnx",
        "_archive_old/unused.pt",
        "material_crnn.pt",
    ]
    for name in paths:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"test-artifact")
    (tmp_path / "unknown_model/export/core.onnx.data").write_bytes(b"external-weights")
    (tmp_path / "unknown_model/README.md").write_text("not a model", encoding="utf-8")
    (tmp_path / "unknown_model/__pycache__").mkdir()
    (tmp_path / "unknown_model/__pycache__/ignored.pt").write_bytes(b"not a model")
    endungslos = tmp_path / "mp_senet" / "g_best"
    endungslos.parent.mkdir()
    endungslos.write_bytes(b"PK\x03\x04" + b"\0" * (1 << 20))

    entries = {entry.name: entry for entry in get_models(tmp_path)}
    assert entries["cantus"].status == "training"
    assert entries["symphonia"].status == "pending_training"
    assert len(entries["cantus"].artifacts) == 2
    assert entries["apollo"].purpose == "repair"
    assert entries["unknown_model"].status == "unreviewed"
    assert entries["_archive_old"].status == "archive"
    assert entries["material_crnn.pt"].artifacts == ("models/material_crnn.pt",)
    discovered = {path for entry in entries.values() for path in entry.artifacts}
    assert discovered == {"models/" + name for name in paths} | {"models/mp_senet/g_best"}
    assert entries["unknown_model"].support_files == ("models/unknown_model/export/core.onnx.data",)


def test_zoo_refreshes_inventory_without_mutating_activation_policy(tmp_path):
    from backend.core import model_zoo_registry as zoo

    before = {entry.name: entry for entry in zoo.get_models(tmp_path)}
    assert before["cantus"].artifacts == ()
    assert before["melbandroformer"].status == "missing"
    path = tmp_path / "cantus/cantus_dit.onnx"
    path.parent.mkdir()
    path.write_bytes(b"checkpoint")
    mel = tmp_path / "melbandroformer/melbandroformer_optimized.onnx"
    mel.parent.mkdir()
    mel.write_bytes(b"model")
    after = {entry.name: entry for entry in zoo.get_models(tmp_path)}
    assert after["cantus"].artifacts == ("models/cantus/cantus_dit.onnx",)
    assert after["cantus"].status == before["cantus"].status == "training"
    assert after["melbandroformer"].status == "active"
    assert next(entry for entry in zoo.MODEL_ZOO if entry.name == "cantus").artifacts == ()


def test_zoo_reports_repair_roles_and_real_sgmse_gate():
    from backend.core.model_zoo_registry import get_model

    sgmse = get_model("sgmse_plus")
    assert sgmse.status == "gated"
    assert "sgmse_musik_core.onnx" in sgmse.path
    assert "NO-GO" in sgmse.notes
    assert get_model("cqtdiff").purpose == "repair"
    assert "phase_55" in get_model("cqtdiff").integration
    assert get_model("diffwave").purpose == "repair"
    assert "diffwave_vocal_ft.ckpt" in get_model("diffwave").path


def test_zoo_metadata_is_not_a_runtime_consumer(inventory, tmp_path, monkeypatch):
    (tmp_path / "models/unbound_model").mkdir(parents=True)
    core = tmp_path / "backend/core"
    core.mkdir(parents=True)
    (core / "model_zoo_registry.py").write_text("MODEL_ZOO = ['unbound_model']\n", encoding="utf-8")
    monkeypatch.setattr(inventory, "_ROOT", tmp_path)
    assert inventory.audit_wiring()["unbound_model"] == "verwaist"
    (core / "loader.py").write_text("MODEL_PATH = 'models/unbound_model/core.onnx'\n", encoding="utf-8")
    assert inventory.audit_wiring()["unbound_model"] == "verdrahtet"
