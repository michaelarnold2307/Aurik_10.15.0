"""§W3-Echtzeit (2026-12-12): Bit-Identitäts-Pinning der vektorisierten
Spectral-Centroid-Schleife in DefectScanner._flutter_base_features.

Die batch-weise rfft-Variante (sliding_window_view + rfft(axis=1)) ersetzt den
per-Frame-Python-Loop des FLUTTER-Hotspots (D-K3-40-Profil: Flutter ~2,5 s je
Scan). Das Loop-Original ist unten als Referenz konserviert — Vektorisierung ≡
Loop bit-exakt (§G5 (copilot-instructions.md)), modell-frei, CPU, deterministisch.

Muster: tests/unit/test_perf_r18_cache_equivalence.py
(Schleifen-Original als Referenz im Test).
"""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pytest

from backend.core.defect_scanner import DefectScanner

SR = 48000


def _reference_flutter_base_features(audio: np.ndarray, sample_rate: int) -> dict[str, Any]:
    """Referenz: _flutter_base_features VOR §W3-Echtzeit (unverändert kopiert,
    inkl. Dekadierung, Loop-Original und tonalem Zweig)."""
    if sample_rate > 12000:
        from scipy.signal import resample_poly as _rp_wf

        _g_wf = int(np.gcd(11025, int(sample_rate)))
        audio = _rp_wf(np.asarray(audio, dtype=np.float64), 11025 // _g_wf, int(sample_rate) // _g_wf)
        sample_rate = 11025
    n = len(audio)
    win_len = max(256, int(0.020 * sample_rate))
    hop = max(1, win_len // 2)
    n_frames = (n - win_len) // hop

    # Vectorized spectral centroid computation (Loop-Original)
    centroid_series = np.empty(n_frames, dtype=np.float64)
    freqs_stft = np.fft.rfftfreq(win_len, 1.0 / sample_rate)
    win_h = np.hanning(win_len)

    for fi in range(n_frames):
        start = fi * hop
        seg = audio[start : start + win_len] * win_h
        mag = np.abs(np.fft.rfft(seg))
        total_mag = float(np.sum(mag) + 1e-12)
        centroid_series[fi] = float(np.sum(freqs_stft * mag) / total_mag)

    # Tonaler Zweig (unverändert seit Nacht-Befund)
    _tonal = False
    if len(audio) >= 4096:
        _seg = audio[:4096] * np.hanning(4096)
        _spec = np.abs(np.fft.rfft(_seg)) ** 2
        if float(np.max(_spec) / (np.sum(_spec) + 1e-20)) > 0.6:
            _tonal = True
    if _tonal:
        _ctx = int(0.050 * sample_rate)
        for fi in range(n_frames):
            start = fi * hop
            _lo = max(0, start - _ctx)
            _hi = min(n, start + win_len + _ctx)
            seg = audio[_lo:_hi]
            _zc = np.where(np.diff(np.signbit(seg)))[0]
            if len(_zc) >= 2:
                _periods = np.diff(_zc) / sample_rate
                centroid_series[fi] = 1.0 / (2.0 * np.mean(_periods) + 1e-12)
            else:
                centroid_series[fi] = 0.0

    mean_c = float(np.mean(centroid_series) + 1e-6)
    centroid_norm = (centroid_series - mean_c) / mean_c

    frame_rate = sample_rate / hop
    nyquist_mod = frame_rate / 2.0
    centroid_win = np.hanning(len(centroid_norm))
    fft_c = np.abs(np.fft.rfft(centroid_norm * centroid_win)) ** 2
    freqs_mod = np.fft.rfftfreq(len(centroid_norm), d=1.0 / frame_rate)

    flutter_hi = min(200.0, nyquist_mod * 0.95)
    flutter_mask = (freqs_mod >= 0.5) & (freqs_mod <= flutter_hi)
    total_power = float(np.sum(fft_c[1:]) + 1e-12)
    flutter_power = float(np.sum(fft_c[flutter_mask])) if flutter_mask.any() else 0.0
    flutter_ratio = flutter_power / total_power

    _peak_mod = float(np.max(fft_c[flutter_mask])) if flutter_mask.any() else 0.0
    _coherence = _peak_mod / (flutter_power + 1e-12)

    return {
        "n": n,
        "win_len": win_len,
        "hop": hop,
        "n_frames": n_frames,
        "centroid_norm": centroid_norm,
        "frame_rate": frame_rate,
        "flutter_hi": flutter_hi,
        "flutter_mask": flutter_mask,
        "fft_c": fft_c,
        "freqs_mod": freqs_mod,
        "total_power": total_power,
        "flutter_power": flutter_power,
        "flutter_ratio": flutter_ratio,
        "coherence": _coherence,
        "tonal": _tonal,
    }


def _assert_features_equal(got: dict[str, Any], ref: dict[str, Any], label: str) -> None:
    """Feldweise Bit-Identität: Arrays exakt (np.array_equal), Skalare exakt (==)."""
    assert set(got.keys()) == set(ref.keys()), f"{label}: Schlüsselmenge weicht ab"
    for key in ref:
        a, b = got[key], ref[key]
        if isinstance(b, np.ndarray):
            assert np.array_equal(a, b), f"{label}: Array '{key}' nicht bit-identisch"
        else:
            assert a == b, f"{label}: Skalar '{key}' weicht ab ({a!r} != {b!r})"


def _noise(seconds: float = 3.0, seed: int = 20261212, sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return (0.3 * rng.standard_normal(int(seconds * sr))).astype(np.float64)


def _fm_tone(seconds: float = 3.0, seed: int = 4711, sr: int = SR) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * sr)) / sr
    carrier = 220.0 * (1.0 + 0.005 * np.sin(2.0 * np.pi * 6.0 * t))
    sig = 0.5 * np.sin(2.0 * np.pi * np.cumsum(carrier) / sr)
    sig = sig + 0.01 * rng.standard_normal(len(t))
    return np.asarray(sig, dtype=np.float64)


def _pure_tone(seconds: float = 3.0, sr: int = SR, freq: float = 440.0) -> np.ndarray:
    t = np.arange(int(seconds * sr)) / sr
    return (0.5 * np.sin(2.0 * np.pi * freq * t)).astype(np.float64)


@pytest.mark.unit
@pytest.mark.parametrize(
    "name,audio,sample_rate",
    [
        ("rauschen_48k", _noise(3.0), SR),
        ("fm_ton_48k", _fm_tone(3.0), SR),
        ("tonal_48k", _pure_tone(3.0), SR),
        ("rauschen_8k_kein_dezimierung", _noise(2.0, sr=8000), 8000),
        ("gestrided_eingabe", _noise(6.0)[::2], SR // 2),
    ],
)
def test_flutter_base_features_vectorized_bit_identical_to_loop_reference(
    name: str, audio: np.ndarray, sample_rate: int
) -> None:
    """Vektorisierte Centroid-Schleife ≡ Loop-Original — alle Dict-Felder bit-exakt."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)  # mean-of-empty im Kurzfall
        got = DefectScanner._flutter_base_features(audio, sample_rate)
        ref = _reference_flutter_base_features(audio, sample_rate)
    _assert_features_equal(got, ref, name)


@pytest.mark.unit
def test_flutter_base_features_kurzleerfall_raises_identisch() -> None:
    """Degenerierter Kurzfall (n < win_len, n_frames = 0): Produktion und
    Loop-Referenz werfen dieselbe ValueError (rfft der leeren Centroid-Reihe) —
    das Bestandsverhalten wird nicht stillschweigend geändert."""
    audio = _noise(0.0375, sr=8000)
    with pytest.raises(ValueError):
        DefectScanner._flutter_base_features(audio, 8000)
    with pytest.raises(ValueError):
        _reference_flutter_base_features(audio, 8000)


@pytest.mark.unit
def test_flutter_base_features_is_deterministic() -> None:
    """§G5 (copilot-instructions.md): gleicher Input ⇒ identischer Output."""
    audio = _fm_tone(3.0)
    a = DefectScanner._flutter_base_features(audio, SR)
    b = DefectScanner._flutter_base_features(audio, SR)
    _assert_features_equal(a, b, "determinismus")


@pytest.mark.unit
def test_flutter_base_features_float32_input_matches_float64_pipeline() -> None:
    """float32-Eingaben werden identisch wie im Legacy-Loop nach float64
    konvertiert (seg * win_h erzwingt float64) — keine dtype-Drift.
    Vertrag: Produktion(float32) ≡ Loop-Referenz(float32) auf DEMSELBEN Input;
    float32 gegen float64 kann wegen Quantisierung nie bit-identisch sein."""
    audio64 = _noise(2.0)
    audio32 = audio64.astype(np.float32)
    got32 = DefectScanner._flutter_base_features(audio32, SR)
    ref32 = _reference_flutter_base_features(audio32, SR)
    _assert_features_equal(got32, ref32, "float32_eingabe")
