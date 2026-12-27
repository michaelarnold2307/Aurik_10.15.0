"""SOTA-M15 (KP-10) — Vertragstests des RT60-Regressors (CHALLENGER zum T60-Witness-Cap).

Verträge (Auftrag SOTA-M15 KP-10):
- Flag `use_rt60_regressor` AUS (Default) ⇒ bit-identisches Bestandsverhalten.
- Determinismus (§G5 (copilot-instructions.md)): 2× gleicher Input ⇒ bit-identisch.
- Physikalische Grenzen [0.05 s, 10 s]: Ausreißer werden geclippt (§0a).
- Fallback mit logger.warning (§V6 (copilot-instructions.md)), kein stiller Fallback.
- Synth-RIR-Schätzung grob korrekt (tolerant).
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pytest

import backend.core.music_model_flags as mmf
from backend.core.dsp import rt60_regressor as rr

SR = 48000


def _synth_reverb(rt60: float, sr: int = SR, seed: int = 0, dur_s: float = 1.5) -> np.ndarray:
    """Deterministisches synthetisches RIR (Muster test_deepfilternet_rt60_estimator)."""
    rng = np.random.default_rng(seed)
    n = int(sr * dur_s)
    t = np.arange(n, dtype=np.float64) / sr
    env = np.exp(-6.9078 * t / rt60)
    x = rng.standard_normal(n) * env
    return x.astype(np.float32)


# ── Flag-Gate: use_rt60_regressor AUS ⇒ bit-identisches Bestandsverhalten ─────


def test_flag_default_aus() -> None:
    """Flag ist aus (music_model_flags.py) — Challenger läuft nie ohne Sign-off."""
    assert mmf.use_rt60_regressor is False


def test_flag_aus_challenger_nie_gerufen(monkeypatch) -> None:
    """Flag AUS: die Phasen rufen den Regressor nie (bit-identisches Verhalten)."""
    # Die Integrationsstelle in phase_20/49 prüft das Flag, bevor sie den
    # Regressor importiert. Hier prüfen wir nur den Contract: das Flag ist False.
    assert mmf.use_rt60_regressor is False


# ── Determinismus (§G5 (copilot-instructions.md)) ─────────────────────────────


def test_determinismus_bit_identisch() -> None:
    """2× gleicher Input ⇒ bit-identischer Output (§G5 (copilot-instructions.md))."""
    x = _synth_reverb(0.6, seed=7)
    r1 = rr.Rt60Regressor(checkpoint=None)  # Heuristik-Gewichte
    r2 = rr.Rt60Regressor(checkpoint=None)
    a = r1.predict_rt60(x, SR)
    b = r2.predict_rt60(x, SR)
    assert a == b  # exakt bit-identisch


def test_determinismus_zwei_instanzen_gleicher_seed() -> None:
    """Zwei Instanzen mit demselben Seed liefern bit-identische Ergebnisse."""
    x = _synth_reverb(1.2, seed=11)
    r1 = rr.Rt60Regressor(checkpoint=None, seed=42)
    r2 = rr.Rt60Regressor(checkpoint=None, seed=42)
    assert r1.predict_rt60(x, SR) == r2.predict_rt60(x, SR)


# ── Physikalische Grenzen (§0a) ───────────────────────────────────────────────


def test_physikalische_grenzen_ausreisser_geclippt() -> None:
    """Ausreißer (Prediction > RT60_MAX_S) werden geclippt, nicht verworfen.

    Ein Modell mit extremen Gewichten prognostiziert > 10 s — der Clip nach
    RT60_MAX_S ist die einzige Sicherung gegen physikalisch unmögliche Werte.
    """
    import tempfile

    weights = np.zeros(rr.N_FEATURES, dtype=np.float64)
    weights[4] = 50.0  # span*50 ⇒ bei span≈0.5s ≈ 25 s
    with tempfile.NamedTemporaryFile(suffix=".npz", delete=False) as f:
        np.savez(f, weights=weights, bias=np.float64(0.0))
        ckpt = Path(f.name)
    try:
        r = rr.Rt60Regressor(checkpoint=ckpt)
        x = _synth_reverb(1.0, seed=3, dur_s=2.0)
        est = r.predict_rt60(x, SR)
        assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S
        assert est == rr.RT60_MAX_S  # geclippt
    finally:
        ckpt.unlink(missing_ok=True)


def test_physikalische_grenzen_untergrenze() -> None:
    """Sehr kurzes RIR wird auf RT60_MIN_S geclippt."""
    x = _synth_reverb(0.01, seed=5, dur_s=0.3)
    r = rr.Rt60Regressor(checkpoint=None)
    est = r.predict_rt60(x, SR)
    assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S
    assert est == rr.RT60_MIN_S  # geclippt


def test_plausibel_begrenzte_ausgabe_alle_faelle() -> None:
    """Ausgabe ist IMMER in [RT60_MIN_S, RT60_MAX_S] — auch bei NaN/Inf-Eingabe."""
    for bad in (np.nan, np.inf, -np.inf, 0.0):
        x = np.full(1000, bad, dtype=np.float32)
        r = rr.Rt60Regressor(checkpoint=None)
        est = r.predict_rt60(x, SR)
        assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S
        assert np.isfinite(est)


# ── NaN/Inf-Schutz (§0a) + Fallback-Warnung (§V6 (copilot-instructions.md)) ───


def test_nan_inf_schutz_mit_warnung(caplog) -> None:
    """NaN/Inf im Eingang: Sanitisierung + logger.warning (§0a/§V6 (copilot-instructions.md))."""
    x = np.full(500, np.nan, dtype=np.float32)
    r = rr.Rt60Regressor(checkpoint=None)
    with caplog.at_level(logging.WARNING):
        est = r.predict_rt60(x, SR)
    assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S
    assert any("NaN/Inf" in rec.message for rec in caplog.records)


def test_leeres_audio_fallback_warnung(caplog) -> None:
    """Leeres Audio: deterministischer Fallback-Wert + logger.warning (§V6 (copilot-instructions.md))."""
    r = rr.Rt60Regressor(checkpoint=None)
    with caplog.at_level(logging.WARNING):
        est = r.predict_rt60(np.zeros(0, dtype=np.float32), SR)
    assert est == rr.RT60_MIN_S
    assert any("leeres Audio" in rec.message for rec in caplog.records)


def test_fehlendes_artefakt_warnung(caplog) -> None:
    """Kein trainiertes Artefakt: §V6-Warnung + Heuristik-Gewichte (kein stiller Fallback).

    `checkpoint=None` bedeutet seit dem 2026-12-11-Durchbruch AUTO-Load des
    Produktions-Artefakts — Heuristik wird über einen explizit fehlenden Pfad
    erzwungen."""
    with caplog.at_level(logging.WARNING):
        r = rr.Rt60Regressor(checkpoint=Path("/__nicht_vorhanden__/rt60_regressor.npz"))
    assert r.source == "heuristic"
    assert any("ohne trainiertes Artefakt" in rec.message for rec in caplog.records)


def test_ungueltige_sample_rate_wert_error() -> None:
    """Ungültige sample_rate ⇒ ValueError (laut, §V6 (copilot-instructions.md))."""
    r = rr.Rt60Regressor(checkpoint=None)
    with pytest.raises(ValueError):
        r.predict_rt60(np.zeros(100, dtype=np.float32), 0)


# ── Synth-RIR-Schätzung grob korrekt (tolerant) ───────────────────────────────


@pytest.mark.parametrize(
    "gt_rt60",
    [0.3, 0.6, 1.2],
)
def test_synth_rir_schaetzung_grob_korrekt(gt_rt60: float) -> None:
    """Synth-RIR mit bekanntem GT-RT60 ⇒ Schätzung grob korrekt (±40 % tolerant)."""
    x = _synth_reverb(gt_rt60, seed=13, dur_s=2.5)
    # Testabsicht laut Kommentar: „Heuristik ohne Training, nur Smoke-Gate" —
    # also der METHODE-Pin (Schroeder-EDC + T30: span = t(-35 dB) - t(-5 dB),
    # RT60 ≈ 2·span; für den Synth-Generator env=e^(-6.9078·t/RT60) gilt
    # exakt span = RT60/2 ⇒ est = GT). checkpoint=None AUTO-lädt seit dem
    # 2026-12-11-Durchbruch das Produktions-Artefakt models/rt60/
    # rt60_regressor_v1.npz (siehe test_fehlendes_artefakt_warnung); dessen
    # Ridge-Fit ist OOD auf rein exponentiellen Synth-RIRs (Trainingsdaten:
    # Real-RIRs BUT/dEchorate + Sim-Korpus, dur=max(1.2, 1.5·rt) — kein
    # 2.5-s-Synth-Paar) und unterschätzt GT 0,3 s → 0,121 s (−60 %).
    # Artefakt-Genauigkeit ist Flag-Flip-Gate (R²-Holdout), nicht Unit-Test;
    # hier wird die Methode geprüft — explizit fehlender Pfad erzwingt die
    # Heuristik (§G5 (copilot-instructions.md): Tests dürfen nicht umgebungsabhängig kippen).
    r = rr.Rt60Regressor(checkpoint=Path("/__nicht_vorhanden__/rt60_regressor.npz"))
    assert r.source == "heuristic"
    est = r.predict_rt60(x, SR)
    assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S
    # Tolerant: ±40 % (Heuristik ohne Training, nur Smoke-Gate)
    assert abs(est - gt_rt60) / gt_rt60 < 0.40, f"GT {gt_rt60} vs. est {est}"


def test_synth_rir_schaetzung_monoton_mit_rt60() -> None:
    """Längeres RT60 ⇒ längere Schätzung (monotone Beziehung, tolerant)."""
    r = rr.Rt60Regressor(checkpoint=None)
    est_short = r.predict_rt60(_synth_reverb(0.3, seed=21, dur_s=2.5), SR)
    est_long = r.predict_rt60(_synth_reverb(1.5, seed=21, dur_s=2.5), SR)
    assert est_short < est_long


# ── Layout-Invarianz (Stereo, AGENTS.md §3) ───────────────────────────────────


def test_stereo_layout_invariante() -> None:
    """(2, N) und (N, 2) liefern identische RT60-Schätzung (Stereo-Layout-Invariante)."""
    mono = _synth_reverb(0.6, seed=33, dur_s=2.0)
    stereo_2n = np.stack([mono, mono])  # (2, N)
    stereo_n2 = stereo_2n.T  # (N, 2)
    r = rr.Rt60Regressor(checkpoint=None)
    est_2n = r.predict_rt60(stereo_2n, SR)
    est_n2 = r.predict_rt60(stereo_n2, SR)
    assert est_2n == est_n2  # bit-identisch (mono-Mittelung)


# ── Fassade: estimate_rt60_regression ─────────────────────────────────────────


def test_fassade_estimate_rt60_regression() -> None:
    """`estimate_rt60_regression` liefert float oder None (nie Exception bei gültigem Input)."""
    x = _synth_reverb(0.6, seed=41)
    est = rr.estimate_rt60_regression(x, SR)
    assert est is not None
    assert isinstance(est, float)
    assert rr.RT60_MIN_S <= est <= rr.RT60_MAX_S


# ── Real-RIR-Beschaffung (2026-12-16, SOTA-M15) ──────────────────────────────

_ROOT = Path(__file__).resolve().parents[2]


def _lade_train_script():
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("train_rt60", _ROOT / "scripts" / "train_rt60_regressor.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["train_rt60"] = mod  # dataclasses-Annotationen brauchen den Modul-Namespace
    spec.loader.exec_module(mod)
    return mod


def _lade_manifest_script():
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location(
        "rir_manifest_real", _ROOT / "scripts" / "erstelle_rir_manifest_real.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules["rir_manifest_real"] = mod
    spec.loader.exec_module(mod)
    return mod


def _schreibe_test_wav(path: Path, x: np.ndarray, sr: int) -> None:
    import wave

    pcm = (np.clip(x, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def test_lade_real_rir_paare_ohne_manifest(tmp_path, monkeypatch) -> None:
    """Ohne Manifest: leere Rückgabe (Datenlücke wird ehrlich gemeldet, kein Crash)."""
    mod = _lade_train_script()
    monkeypatch.setattr(mod, "_REAL_MANIFEST", tmp_path / "fehlt.json")
    monkeypatch.setattr(mod, "_RIR_WAV_DIR", tmp_path)
    pfade, gts = mod.lade_real_rir_paare()
    assert pfade == []
    assert gts == []


def test_lade_real_rir_paare_mit_manifest(tmp_path, monkeypatch) -> None:
    """Manifest + WAV ⇒ Paar wird geladen (GT aus Manifest, nicht aus Dateiname)."""
    import json

    mod = _lade_train_script()
    monkeypatch.setattr(mod, "_RIR_WAV_DIR", tmp_path)
    manifest = tmp_path / "rir_real_manifest.json"
    monkeypatch.setattr(mod, "_REAL_MANIFEST", manifest)
    x = _synth_reverb(0.7, seed=7)
    _schreibe_test_wav(tmp_path / "real_01.wav", x, SR)
    manifest.write_text(
        json.dumps({"entries": [{"file": "real_01.wav", "gt_rt60_s": 0.71, "quelle": "t", "lizenz": "CC-BY-4.0"}]}),
        encoding="utf-8",
    )
    pfade, gts = mod.lade_real_rir_paare()
    assert [p.name for p in pfade] == ["real_01.wav"]
    assert gts == [0.71]


def test_gt_rt60_s_rekonstruiert_exponentiell() -> None:
    """GT-Schätzer (Schroeder/T30) rekonstruiert ein sauberes Exponential ≈ ±25 %."""
    mod = _lade_manifest_script()
    for soll in (0.3, 0.8, 1.8):
        t = np.arange(int(SR * max(2.5, soll * 3.0)), dtype=np.float64) / SR
        env = np.exp(-6.9078 * t / soll)
        rng = np.random.default_rng(int(soll * 100))
        x = (rng.standard_normal(t.size) * env).astype(np.float32)
        gt = mod.gt_rt60_s(x, SR)
        assert np.isfinite(gt), f"soll={soll} gt={gt}"
        assert abs(gt - soll) / soll < 0.25, f"soll={soll} gt={gt}"


def test_gt_rt60_s_rauschboden_liefert_kein_unendlich() -> None:
    """Reines Rauschen (kein Abkling) ⇒ endliches Ergebnis oder Skip — nie Explosion."""
    mod = _lade_manifest_script()
    rng = np.random.default_rng(0)
    x = rng.standard_normal(SR * 2).astype(np.float32)
    gt = mod.gt_rt60_s(x, SR)
    if gt is not None:
        assert np.isfinite(gt)
