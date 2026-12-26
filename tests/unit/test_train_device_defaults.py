"""Vertragstests Geräte-Defaults der Trainer (D-K4-22, 2026-12-26).

Pin: Trainer mit GPU-Klar-Gewinn starten per Default „auto" (GPU-first über
`runtime_gpu_allowed()`, Geräte-Regel 2026-12-23); hartkodiertes „cuda" trägt
einen §V6-Rückfall; MERT-ONNX bleibt CPU (§III.9); das M9-Gate belegt sein
Gerät im Beleg. Diese Muster sichern, dass ein manueller Aufruf ohne
``--device`` nicht still CPU läuft, wo GPU klar gewinnt — und dass CPU dort
erhalten bleibt, wo CPU Referenz ist.
"""

from __future__ import annotations

from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent


def _src(name: str) -> str:
    return (REPO / "scripts" / name).read_text(encoding="utf-8")


AUTO_DEFAULTS = {
    "train_aspade_declipper.py": 'default="auto"',
    "train_tf_gridnet_denoiser.py": 'default="auto"',
    "train_tp_v2_phase.py": 'default="auto"',
    "train_bw_v5.py": 'default="auto"',
    "train_witness_kopf.py": 'default="auto"',
    "train_wf4_warp_head.py": 'default="auto"',
}


def test_auto_defaults_in_grossen_trainern() -> None:
    """--device-Default „auto\" in allen GPU-Klar-Gewinn-Trainern (L1/L6)."""
    for name, muster in AUTO_DEFAULTS.items():
        text = _src(name)
        assert muster in text, f"{name}: --device-Default ist nicht auto"
        assert 'default="cpu"' not in text, f"{name}: alter cpu-Default noch vorhanden"


def test_auto_aufloesung_nutzt_runtime_gpu_allowed() -> None:
    """Die auto-Auflösung konsultiert die gemeinsame Runtime-Freigabe."""
    for name in AUTO_DEFAULTS:
        text = _src(name)
        assert "runtime_gpu_allowed" in text, f"{name}: auto ohne runtime_gpu_allowed"
        assert "torch.cuda.is_available()" in text


def test_cuda_hartverdrahtungen_mit_rueckfall() -> None:
    """Hartkodiertes cuda trägt einen §V6-Rückfall statt zu stürzen."""
    for name in (
        "train_df_expanded.py",
        "train_harmonic_inpainting.py",
        "train_mask_inpainting.py",
        "train_mert_denoiser.py",
    ):
        text = _src(name)
        assert "torch.cuda.is_available()" in text, f"{name}: cuda hart ohne Prüfung"
        assert "Rückfall auf CPU" in text, f"{name}: §V6-Rückfall fehlt"


def test_mert_onnx_bleibt_cpu() -> None:
    """§III.9 (copilot-instructions.md): ONNX bleibt reiner CPU-Fallback — für
    MERT-ONNX ohne Paritäts-Nachweis kein ROCM-EP."""
    text = _src("train_mert_denoiser.py")
    assert 'providers=["CPUExecutionProvider"]' in text
    assert "ROCMExecutionProvider" not in text.split("mert.onnx")[1]


def test_m9_gate_belegt_geraet() -> None:
    """M9-Gate: Gerät + Begründung im Beleg (Messpfade L4: auditierbare
    Geräte-Wahl; CPU bleibt Referenz der Schwellen-Kalibrierung)."""
    text = _src("verify_m9_gate.py")
    assert '"geraet": "cpu"' in text
    assert '"geraet_begruendung"' in text
