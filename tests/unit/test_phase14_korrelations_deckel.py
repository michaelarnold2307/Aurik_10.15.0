"""Unit-Tests: UAT-R5-Korrelations-Deckel in Phase 14 (W4 2026-12-12).

Befund (WETTBEWERBS_PARITAET.md Z. 71): Vocals-Segment corr 0,595 → 0,758 —
MUST-FAIL gegen den R5-Segment-Deckel corr_before + 0,10
(tests/test_uat_acceptance_criteria.py Z. 1016–1032). Phase 14 dokumentiert als
Design-Ziel „Correlation improvement: +0.1 to +0.3“ (Dateikopf QUALITY TARGETS,
phase_14_phase_correction.py) — der Korrelations-Treiber über der R5-Grenze.

Der Deckel (Flag `use_phase14_korrelations_deckel`, Default AUS) begrenzt den
Gesamt-Korrelations-Zuwachs des Phasen-Ausgangs deterministisch per
Wet-Bisektion auf 0,08 (die schärfere R5-Global-Grenze; Segment-Grenze 0,10).
Modellfrei, §G5 (copilot-instructions.md), CPU-trivial (1-s-Snippets),
keine Modelle, keine GPU.
"""

import numpy as np
import pytest

from backend.core.defect_scanner import MaterialType
from backend.core.music_model_flags import use_phase14_korrelations_deckel as _FLAG_DEFAULT
from backend.core.phases.phase_14_phase_correction import (
    _KORRELATIONS_DECKEL_DEFAULT,
    PhaseCorrection,
    _decke_korrelations_zuwachs,
    _pearson_lr,
)

SR = 48000


def _stereo_mit_korrelation(corr: float, n: int = 48000, seed: int = 7) -> np.ndarray:
    """Deterministisches Stereo-Snippet (N, 2) mit EXAKTER Ziel-Korrelation `corr`.

    L = x (zentriert, Einheitsnorm), R = corr·x + sqrt(1−corr²)·perp mit
    perp ⊥ x, Einheitsnorm → Pearson(L, R) = corr. Werte sind winzig
    (Std ≈ 1/√n), es findet kein Clipping statt.
    """
    x = np.random.default_rng(seed).standard_normal(n).astype(np.float64)
    r = np.random.default_rng(seed + 1000).standard_normal(n).astype(np.float64)
    x = x - x.mean()
    r = r - r.mean()
    x = x / np.linalg.norm(x)
    r = r / np.linalg.norm(r)
    if corr >= 0.999:
        return np.column_stack([x, x]).astype(np.float32)
    proj = float(np.dot(x, r))
    perp = r - proj * x
    perp = perp / max(np.linalg.norm(perp), 1e-12)
    r_ziel = corr * x + np.sqrt(max(1.0 - corr * corr, 0.0)) * perp
    return np.column_stack([x, r_ziel]).astype(np.float32)


class TestPearsonLR:
    def test_identische_kanaele(self):
        x = np.random.default_rng(1).standard_normal(48000).astype(np.float32)
        assert abs(_pearson_lr(np.column_stack([x, x])) - 1.0) < 1e-6

    def test_gegenpol(self):
        x = np.random.default_rng(2).standard_normal(48000).astype(np.float32)
        assert abs(_pearson_lr(np.column_stack([x, -x])) + 1.0) < 1e-6

    def test_mono_und_kurz_ergeben_1(self):
        x = np.random.default_rng(3).standard_normal(100).astype(np.float32)
        assert _pearson_lr(x) == 1.0
        assert _pearson_lr(np.column_stack([x, x])) == 1.0  # n < 1024 → 1.0 (UAT-Parität)

    def test_zufallspaar_kleiner_0_2(self):
        a = np.random.default_rng(4).standard_normal(48000).astype(np.float32)
        b = np.random.default_rng(5).standard_normal(48000).astype(np.float32)
        assert abs(_pearson_lr(np.column_stack([a, b]))) < 0.2

    def test_channels_first_layout(self):
        x = np.random.default_rng(6).standard_normal(48000).astype(np.float32)
        cl = np.column_stack([x, x])
        assert abs(_pearson_lr(cl.T) - 1.0) < 1e-6


class TestDeckelHelfer:
    def test_zuwachs_unter_deckel_bleibt_unveraendert(self):
        original = _stereo_mit_korrelation(0.60, seed=21)
        kandidat = _stereo_mit_korrelation(0.62, seed=22)  # Zuwachs ≈ 0.02 ≤ 0.08
        aus, wet, max_delta = _decke_korrelations_zuwachs(original, kandidat, _KORRELATIONS_DECKEL_DEFAULT)
        assert wet == 1.0
        assert abs(max_delta - 0.02) < 0.02
        np.testing.assert_array_equal(aus, kandidat)  # unverändert durchgereicht

    def test_zuwachs_ueber_deckel_wird_gedeckelt(self):
        original = _stereo_mit_korrelation(0.50, seed=31)
        kandidat = _stereo_mit_korrelation(0.999, seed=32)  # Zuwachs ≈ 0.499 >> 0.08
        aus, wet, max_delta = _decke_korrelations_zuwachs(original, kandidat, _KORRELATIONS_DECKEL_DEFAULT)
        corr_in = _pearson_lr(original)
        corr_aus = _pearson_lr(aus)
        assert corr_aus <= corr_in + _KORRELATIONS_DECKEL_DEFAULT + 1e-4
        assert 0.0 < wet < 1.0
        assert max_delta > _KORRELATIONS_DECKEL_DEFAULT  # Kandidaten-Zuwachs wird dokumentiert
        np.testing.assert_allclose(aus, original + wet * (kandidat - original), atol=1e-6)

    def test_hoher_deckel_laesst_kandidat_durch(self):
        original = _stereo_mit_korrelation(0.50, seed=41)
        kandidat = _stereo_mit_korrelation(0.999, seed=42)
        aus, wet, _ = _decke_korrelations_zuwachs(original, kandidat, 0.9)
        assert wet == 1.0
        np.testing.assert_array_equal(aus, kandidat)

    def test_kein_zuwachs_kein_eingriff(self):
        original = _stereo_mit_korrelation(0.70, seed=51)
        kandidat = _stereo_mit_korrelation(0.60, seed=52)  # Zuwachs negativ
        aus, wet, _ = _decke_korrelations_zuwachs(original, kandidat, _KORRELATIONS_DECKEL_DEFAULT)
        assert wet == 1.0
        np.testing.assert_array_equal(aus, kandidat)

    def test_deterministisch(self):
        original = _stereo_mit_korrelation(0.50, seed=61)
        kandidat = _stereo_mit_korrelation(0.999, seed=62)
        a, wa, _ = _decke_korrelations_zuwachs(original, kandidat, _KORRELATIONS_DECKEL_DEFAULT)
        b, wb, _ = _decke_korrelations_zuwachs(original, kandidat, _KORRELATIONS_DECKEL_DEFAULT)
        np.testing.assert_array_equal(a, b)
        assert wa == wb


class TestPhaseVerdrahtung:
    def _signale(self) -> np.ndarray:
        """1-s-Stereo, in dem das mid_high-Band feuert (L/R dort unabhängig).

        Bass/low_mid/high sind korreliert (≈0,5–1,0 > Schwelle 0,35 VINYL),
        nur mid_high (1–8 kHz) liegt unter der Schwelle → die Phase läuft in
        den Hauptpfad (Korrektur + Rekonstruktion), wo der Deckel greift.
        Deterministisch (feste Seeds), CPU-trivial.
        """
        rng = np.random.default_rng(11)
        n = SR
        t = np.linspace(0, 1.0, n, endpoint=False)
        base = 0.5 * np.sin(2 * np.pi * 440 * t) + 0.05 * rng.standard_normal(n)
        rng_r = np.random.default_rng(12)
        rng_hf = np.random.default_rng(13)
        hf_l = 0.1 * np.sin(2 * np.pi * 3000 * t) + 0.02 * rng.standard_normal(n)
        hf_r = 0.1 * np.sin(2 * np.pi * 3100 * t) + 0.02 * rng_hf.standard_normal(n)
        l = base + hf_l
        r = base + 0.05 * rng_r.standard_normal(n) + hf_r
        return np.column_stack([l, r]).astype(np.float32)

    def test_flag_default_aus(self):
        assert _FLAG_DEFAULT is False

    def test_ohne_flag_keine_deckel_metriken_aktiv(self):
        audio = self._signale()
        result = PhaseCorrection().process(audio, sample_rate=SR, material_type=MaterialType.VINYL)
        assert result.metrics.get("korrelations_deckel_aktiv") is False
        assert result.metrics.get("korrelations_deckel_wet") == 1.0
        assert result.metrics.get("korrelations_deckel_max") == 0.0

    def test_mit_flag_deckel_metriken_konsistent(self, monkeypatch):
        monkeypatch.setattr("backend.core.music_model_flags.use_phase14_korrelations_deckel", True, raising=False)
        audio = self._signale()
        result = PhaseCorrection().process(audio, sample_rate=SR, material_type=MaterialType.VINYL)
        assert result.metrics.get("korrelations_deckel_aktiv") is True
        wet = float(result.metrics["korrelations_deckel_wet"])
        max_delta = float(result.metrics["korrelations_deckel_max"])
        # Helfer-Invariante: wet == 1.0 ⟺ Kandidaten-Zuwachs ≤ Deckel + Toleranz
        if wet >= 1.0:
            assert max_delta <= _KORRELATIONS_DECKEL_DEFAULT + 1e-4
        else:
            assert max_delta > _KORRELATIONS_DECKEL_DEFAULT + 1e-4

    def test_mit_flag_ausgang_unter_r5_deckel(self, monkeypatch):
        monkeypatch.setattr("backend.core.music_model_flags.use_phase14_korrelations_deckel", True, raising=False)
        audio = self._signale()
        result = PhaseCorrection().process(audio, sample_rate=SR, material_type=MaterialType.VINYL)
        corr_in = _pearson_lr(audio)
        corr_out = _pearson_lr(result.audio)
        assert corr_out <= min(0.995, corr_in + _KORRELATIONS_DECKEL_DEFAULT) + 1e-4
        assert np.isfinite(result.audio).all()

    def test_wiring_flag_steuert_helfer_aufruf(self, monkeypatch):
        import backend.core.phases.phase_14_phase_correction as p14

        calls: list[tuple[np.ndarray, np.ndarray, float]] = []

        def fake(original, kandidat, deckel):
            calls.append((np.asarray(original), np.asarray(kandidat), float(deckel)))
            return kandidat, 0.75, 0.25

        monkeypatch.setattr(p14, "_decke_korrelations_zuwachs", fake)
        monkeypatch.setattr("backend.core.music_model_flags.use_phase14_korrelations_deckel", False, raising=False)
        audio = self._signale()
        r1 = PhaseCorrection().process(audio, sample_rate=SR, material_type=MaterialType.VINYL)
        assert calls == []  # Flag AUS → Helfer wird nicht aufgerufen
        assert r1.metrics["korrelations_deckel_aktiv"] is False

        monkeypatch.setattr("backend.core.music_model_flags.use_phase14_korrelations_deckel", True, raising=False)
        r2 = PhaseCorrection().process(audio, sample_rate=SR, material_type=MaterialType.VINYL)
        assert len(calls) == 1
        orig_arg, kand_arg, deckel_arg = calls[0]
        assert deckel_arg == _KORRELATIONS_DECKEL_DEFAULT
        assert orig_arg.shape == kand_arg.shape == audio.shape
        assert r2.metrics["korrelations_deckel_aktiv"] is True
        assert r2.metrics["korrelations_deckel_wet"] == 0.75
        assert r2.metrics["korrelations_deckel_max"] == 0.25
