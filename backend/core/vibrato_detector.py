"""
§0p Adaptiver Vibrato-Detektor — Aurik 10

Zweck: Robuste Erkennung von Vibrato-Raten (3–7 Hz) für historische Gesangsaufnahmen.
Historische Vibrato-Raten variieren je nach Ära und Stil (3 Hz barock, 5–7 Hz modern).

Nutzt adaptive Frequenzbandbreite basierend auf Material-Typ und Era-Decade.

Usage:
    from backend.core.vibrato_detector import detect_vibrato_rate, VibratoDetectionResult

    result = detect_vibrato_rate(audio, sr=48000, era_decade=1920)
    if result.rate_hz > 0:
        # Vibrato erkannt — Rate für Guard verwenden
        ...
"""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass

import numpy as np

from backend.core.audio_layout import mono_mix

logger = logging.getLogger(__name__)

_F0_MIN_HZ = 60.0
_F0_MAX_HZ = 1000.0
_F0_WINDOW_MS = 2000.0 / _F0_MIN_HZ
_F0_HOP_MS = 10.0
_NSDF_PEAK_RATIO = 0.9
_MIN_VOICED_SECONDS = 1.0
_COMPARISON_WINDOW_SECONDS = 4.0


# ── Historische Vibrato-Raten nach Ära (psychoakustisch kalibriert) ──────

_VIBRATO_RATES_BY_ERA: dict[str, tuple[float, float]] = {
    "baroque": (3.0, 4.5),  # Barock: langsames Vibrato
    "classical": (4.0, 5.5),  # Klassik: moderates Vibrato
    "romantic": (5.0, 6.5),  # Romantik: etwas schneller
    "modern": (5.5, 7.0),  # Modern: volles Vibrato
}


@dataclass
class VibratoDetectionResult:
    """Ergebnis der Vibrato-Erkennung.

    Attributes:
        rate_hz: Geschätzte Vibrato-Rate in Hz (0 wenn kein Vibrato).
        depth_hz: Peak-to-Peak-Hub der angepassten F0-Modulation in Hz.
        confidence: Spektraler Konzentrationszeuge [0, 1], keine Wahrscheinlichkeit.
        is_vibrato: True wenn rate_hz im erwarteten Bereich liegt.
    """

    rate_hz: float
    depth_hz: float
    confidence: float
    is_vibrato: bool
    voiced_frames: int = 0


@dataclass
class VibratoPreservationMeasurement:
    """Schlechtester gepaarter Fensterbefund; fehlende Messung bleibt None."""

    rate_error_hz: float | None = None
    depth_preservation: float | None = None
    depth_pre_hz: float | None = None
    depth_post_hz: float | None = None
    windows_checked: int = 0
    windows_measured: int = 0


def _estimate_f0_temporal(
    mono: np.ndarray,
    sr: int,
    window_ms: float = _F0_WINDOW_MS,
    hop_ms: float = _F0_HOP_MS,
) -> tuple[np.ndarray, np.ndarray]:
    """F0 aus normalisierter Differenzfunktion mit zyklusadaptiver Verfeinerung.

    Args:
        mono: Mono-Audio (float64).
        sr: Sample-Rate in Hz.
        window_ms: Fensterlänge in ms.
        hop_ms: Hop-Schrittweite in ms.

    Returns:
        (f0_frames, times) — F0-Werte und Zeitstempel in Sekunden.
    """
    from scipy.signal import find_peaks

    if sr <= 0 or window_ms <= 0 or hop_ms <= 0:
        raise ValueError("F0-Messung benötigt positive Abtast- und Fensterparameter")
    win_len = max(1, int(window_ms / 1000.0 * sr))
    hop_len = max(1, int(hop_ms / 1000.0 * sr))
    n = len(mono)
    n_frames = max(0, (n - win_len) // hop_len + 1)

    f0s = np.zeros(n_frames, dtype=np.float64)
    times = (np.arange(n_frames) * hop_len + win_len / 2.0) / sr

    for i in range(n_frames):
        start = i * hop_len
        frame = mono[start : start + win_len]

        if len(frame) < 64:
            continue

        # Energie-Check
        if float(np.abs(frame).max()) < 1e-4:
            continue

        frame_f64 = frame.astype(np.float64) - np.mean(frame)
        fft_len = 2 * len(frame_f64)
        spectrum = np.fft.rfft(frame_f64, n=fft_len)
        acf = np.fft.irfft(np.abs(spectrum) ** 2, n=fft_len)[: len(frame_f64)]
        energy = np.concatenate(([0.0], np.cumsum(frame_f64**2)))
        lags = np.arange(len(frame_f64))
        denominator = energy[len(frame_f64) - lags] + energy[-1] - energy[lags]
        nsdf = 2.0 * acf / np.maximum(denominator, np.finfo(float).tiny)

        peaks, _ = find_peaks(nsdf)
        peaks = peaks[(peaks > int(sr / _F0_MAX_HZ)) & (peaks < int(sr / _F0_MIN_HZ))]
        if not len(peaks):
            continue
        strongest = float(np.max(nsdf[peaks]))
        if strongest <= 0.3:
            continue
        period = int(peaks[nsdf[peaks] >= _NSDF_PEAK_RATIO * strongest][0])

        # Zwei Perioden vermeiden die ratenabhängige Glättung des früheren 150-ms-Fensters.
        length = min(len(frame_f64), 2 * (period + 1))
        offset = (len(frame_f64) - length) // 2
        local = frame_f64[offset : offset + length]
        values = []
        for lag in (period - 1, period, period + 1):
            left, right = local[:-lag], local[lag:]
            norm = float(np.dot(left, left) + np.dot(right, right))
            values.append(2.0 * float(np.dot(left, right)) / max(norm, float(np.finfo(float).tiny)))
        left_peak, center_peak, right_peak = values
        curvature = left_peak - 2.0 * center_peak + right_peak
        correction = float(np.clip(0.5 * (left_peak - right_peak) / curvature, -0.5, 0.5)) if curvature < 0.0 else 0.0
        f0s[i] = sr / (period + correction)

    return f0s, times


def _estimate_vibrato_rate(
    f0_frames: np.ndarray,
    sr: int,
    expected_lo_hz: float = 3.0,
    expected_hi_hz: float = 7.0,
) -> tuple[float, float, float]:
    """Schätzt Vibrato-Rate aus F0-Modulation via spektrale Analyse.

    Nutzt FFT der F0-Kurve im erwarteten Vibrato-Bereich (3–7 Hz).

    Returns:
        (rate_hz, depth_hz, confidence)
    """
    f0_sr = sr / max(1, int(_F0_HOP_MS / 1000.0 * sr))
    voiced = np.isfinite(f0_frames) & (f0_frames > 50.0)
    min_voiced = (_MIN_VOICED_SECONDS - _F0_WINDOW_MS / 1000.0) * f0_sr
    if np.count_nonzero(voiced) < min_voiced:
        return 0.0, 0.0, 0.0

    times = np.arange(len(f0_frames)) / f0_sr
    centered_times = times - np.mean(times)
    trend = np.column_stack((np.ones(len(times)), centered_times))
    coefficients, *_ = np.linalg.lstsq(trend[voiced], f0_frames[voiced], rcond=None)
    f0_detrended = np.zeros(len(f0_frames), dtype=np.float64)
    f0_detrended[voiced] = f0_frames[voiced] - trend[voiced] @ coefficients
    window = np.hanning(len(f0_frames))
    f0_windowed = f0_detrended * window

    spectrum = np.abs(np.fft.rfft(f0_windowed))
    freqs = np.fft.rfftfreq(len(f0_windowed), d=1.0 / f0_sr)

    # Suche Peak im Vibrato-Bereich (3–7 Hz)
    vibrato_mask = (freqs >= expected_lo_hz) & (freqs <= expected_hi_hz)
    if not np.any(vibrato_mask):
        return 0.0, 0.0, 0.0

    vibrato_spectrum = spectrum[vibrato_mask]
    vibrato_freqs = freqs[vibrato_mask]

    peak_idx = int(np.argmax(vibrato_spectrum))
    rate_hz = float(vibrato_freqs[peak_idx])
    peak_magnitude = float(vibrato_spectrum[peak_idx])
    peak_bin = int(np.flatnonzero(vibrato_mask)[peak_idx])
    if 0 < peak_bin < len(spectrum) - 1:
        # FFT-Bin-Rundung darf eine erlaubte 0.2-Hz-Änderung nicht über die L1-Grenze heben.
        left, center, right = np.log(np.maximum(spectrum[peak_bin - 1 : peak_bin + 2], np.finfo(float).tiny))
        curvature = float(left - 2.0 * center + right)
        if curvature < 0.0:
            offset = float(np.clip(0.5 * (left - right) / curvature, -0.5, 0.5))
            rate_hz = float(np.clip(rate_hz + offset * (freqs[1] - freqs[0]), expected_lo_hz, expected_hi_hz))

    # Originalzeitachse: Voicing-Lücken weder komprimieren noch als F0=0 anpassen.
    angle = 2.0 * np.pi * rate_hz * times
    design = np.column_stack((np.sin(angle), np.cos(angle), trend))
    weights = np.sqrt(window[voiced])
    coefficients, *_ = np.linalg.lstsq(design[voiced] * weights[:, None], f0_frames[voiced] * weights, rcond=None)
    depth_hz = float(2.0 * np.hypot(coefficients[0], coefficients[1]))

    # Konfidenz: normalisierte Peak-Magnitude vs. Gesamte Energie
    total_energy = float(np.sum(spectrum**2))
    confidence = float(np.clip(peak_magnitude**2 / (total_energy + 1e-10), 0.0, 1.0))

    return rate_hz, depth_hz, confidence


def detect_vibrato_rate(
    audio: np.ndarray,
    sr: int,
    era_decade: int | None = None,
) -> VibratoDetectionResult:
    """Detektiert Vibrato-Rate mit adaptiver Frequenzbandbreite.

    Args:
        audio: Audio-Signal (float32/float64, Mono oder Stereo).
        sr: Sample-Rate in Hz.
        era_decade: Ära in Jahrzehnten (z. B. 1920). None → Default 3–7 Hz.

    Returns:
        VibratoDetectionResult mit Rate, Tiefe und Konfidenz.
    """
    # NaN/Inf-Schutz (§0a)
    audio = np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

    # Mono
    mono = mono_mix(audio).astype(np.float64)

    # Adaptive Frequenzbandbreite basierend auf Era-Decade
    if era_decade is not None:
        if era_decade < 1750:
            expected_lo, expected_hi = _VIBRATO_RATES_BY_ERA["baroque"]
        elif era_decade < 1820:
            expected_lo, expected_hi = _VIBRATO_RATES_BY_ERA["classical"]
        elif era_decade < 1900:
            expected_lo, expected_hi = _VIBRATO_RATES_BY_ERA["romantic"]
        else:
            expected_lo, expected_hi = _VIBRATO_RATES_BY_ERA["modern"]
    else:
        expected_lo, expected_hi = 3.0, 7.0

    # F0-Schätzung
    f0_frames, _times = _estimate_f0_temporal(mono, sr)

    # Vibrato-Rate schätzen
    rate_hz, depth_hz, confidence = _estimate_vibrato_rate(f0_frames, sr, expected_lo, expected_hi)

    is_vibrato = (expected_lo <= rate_hz <= expected_hi) and (depth_hz > 0.3) and (confidence > 0.15)

    result = VibratoDetectionResult(
        rate_hz=round(rate_hz, 2),
        depth_hz=round(depth_hz, 2),
        confidence=round(confidence, 3),
        is_vibrato=is_vibrato,
        voiced_frames=int(np.count_nonzero(f0_frames > 50.0)),
    )

    if is_vibrato:
        logger.debug(
            "§0p Vibrato-Detektor: Rate=%.1f Hz Tiefe=%.2f Hz Konfidenz=%.3f (era=%d)",
            rate_hz,
            depth_hz,
            confidence,
            era_decade or -1,
        )

    return result


def measure_vibrato_preservation(pre: np.ndarray, post: np.ndarray, sr: int) -> VibratoPreservationMeasurement:
    """Vergleicht alle ausgerichteten Vier-Sekunden-Fenster statt einer Titelstichprobe."""
    if sr <= 0:
        raise ValueError("Vibrato-Vergleich benötigt eine positive Abtastrate")
    before_audio = mono_mix(np.asarray(pre, dtype=np.float64))
    after_audio = mono_mix(np.asarray(post, dtype=np.float64))
    if (
        before_audio.shape != after_audio.shape
        or not np.isfinite(before_audio).all()
        or not np.isfinite(after_audio).all()
    ):
        raise ValueError("Vibrato-Vergleich benötigt endliche, gleich lange Audios")
    result = VibratoPreservationMeasurement()
    window = max(1, int(_COMPARISON_WINDOW_SECONDS * sr))
    last = max(0, len(before_audio) - window)
    starts = list(range(0, last + 1, window))
    if starts[-1] != last:
        starts.append(last)
    min_voiced = (_MIN_VOICED_SECONDS - _F0_WINDOW_MS / 1000.0) * sr / max(1, int(_F0_HOP_MS * sr / 1000.0))
    for start in starts:
        before = detect_vibrato_rate(before_audio[start : start + window], sr)
        after = detect_vibrato_rate(after_audio[start : start + window], sr)
        result.windows_checked += 1
        if not before.is_vibrato or before.depth_hz <= 0 or after.voiced_frames < min_voiced:
            continue
        result.windows_measured += 1
        if after.is_vibrato:
            error = abs(before.rate_hz - after.rate_hz)
            result.rate_error_hz = max(result.rate_error_hz or 0.0, error)
        ratio = after.depth_hz / before.depth_hz
        if result.depth_preservation is None or ratio < result.depth_preservation:
            result.depth_preservation = ratio
            result.depth_pre_hz = before.depth_hz
            result.depth_post_hz = after.depth_hz
    return result


# ── Thread-safe Singleton ────────────────────────────────────────────────

_detector_lock = threading.Lock()


def get_vibrato_detector():
    """Gibt die Vibrato-Detektor-Funktion zurück (stateless, §0p).

    Returns:
        Callable[[np.ndarray, int | None, int | None], VibratoDetectionResult]:
            detect_vibrato_rate-Funktion.
    """
    return detect_vibrato_rate
