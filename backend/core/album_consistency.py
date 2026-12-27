"""AlbumConsistency — §INCREMENTAL #2: Track-übergreifende Konsistenz.

Stellt sicher: Alle Tracks eines Albums haben dieselbe Loudness,
Tonal-Balance und Stereo-Breite.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, cast

import numpy as np
from scipy import signal as scipy_signal

from backend.core.audio_layout import to_samples_first

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Konstanten
# ---------------------------------------------------------------------------

_LUFS_MAX_CORRECTION_DB: float = 6.0
# Maximale LUFS-Korrektur in dB (positiv/negativ).

_LUFS_OUTLIER_THRESHOLD_LU: float = 2.0
# Schwellwert in LU: Songs außerhalb des Median ± Threshold werden korrigiert.

_MIN_SONGS: int = 3
# Mindestanzahl Songs für Album-Analyse.

_TILT_MAX_CORRECTION_DB: float = 3.0
# Maximale Tilt-Korrektur in dB.

_PEAK_SAFETY: float = 0.98
# Peak-Safety-Ceiling nach Gain-Korrektur.

# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class SongConsistencyProfile:
    """Pro Song: gemessene Werte + berechnete Korrekturen."""

    file_path: str = ""
    lufs: float = -23.0
    spectral_tilt: float = -3.0
    dynamic_range_db: float = 12.0
    lufs_correction_db: float = 0.0
    tilt_correction_db: float = 0.0
    stereo_width: float = 0.5
    rms_dbfs: float = -20.0
    correction_applied: bool = False
    # True ⇔ die Korrektur wurde tatsächlich in die Datei zurückgeschrieben
    # (Konsumenten-API process_output_files; v9.11.24-Semantik).


@dataclass
class AlbumConsistencyReport:
    """Ergebnis der Album-Analyse."""

    n_songs: int = 0
    album_lufs_median: float = -23.0
    album_tilt_median: float = -3.0
    album_dr_median: float = 12.0
    corrections_applied: int = 0
    songs: list[SongConsistencyProfile] = field(default_factory=list)
    skipped_insufficient_songs: bool = False
    elapsed_seconds: float = 0.0
    # Laufzeit des Passes (Konsumenten-API process_output_files; bridge/batch
    # berichten den Wert unverändert durch).


@dataclass
class TrackProfile:
    """Legacy Track-Profile (für Abwärtskompatibilität)."""

    path: str = ""
    integrated_lufs: float = -23.0
    spectral_centroid_hz: float = 2000.0
    stereo_width: float = 0.5
    rms_dbfs: float = -20.0


@dataclass
class AlbumTarget:
    """Legacy Album-Target (für Abwärtskompatibilität)."""

    target_lufs: float = -16.0
    target_centroid_hz: float = 2000.0
    target_stereo_width: float = 0.5
    tolerance_lu: float = 2.0


# ---------------------------------------------------------------------------
# AlbumConsistencyPass
# ---------------------------------------------------------------------------


class AlbumConsistencyPass:
    """Track-übergreifende Album-Konsistenz: LUFS + Tilt + Gain."""

    def __init__(self) -> None:
        self.enabled = True

    # -- Messung --

    def _measure_lufs(self, audio: np.ndarray, sr: int) -> float:
        """Schätzt Integrated LUFS aus RMS (leichtgewichtig, kein echtes EBU R128)."""
        _a = audio.ravel() if audio.ndim == 1 else audio.reshape(-1)
        rms = float(np.sqrt(np.mean(np.square(_a))) + 1e-12)
        return float(20.0 * np.log10(rms))

    def _measure_spectral_tilt(self, audio: np.ndarray, sr: int) -> float:
        """Schätzt Spectral Tilt (dB/Oktave) via FFT-Linreg."""
        mono = audio.ravel() if audio.ndim == 1 else audio.reshape(-1)
        n = min(len(mono), sr * 2)  # max 2s
        seg = mono[:n]
        n_fft = min(4096, n)
        spec = np.abs(np.fft.rfft(seg, n=n_fft))
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)

        # Nur Bereich 200 Hz – 8 kHz
        mask = (freqs >= 200) & (freqs <= 8000)
        if mask.sum() < 4:
            return 0.0

        log_f = np.log2(freqs[mask] + 1e-12)
        log_s = np.log10(spec[mask] + 1e-12)

        # Lineare Regression: log_s ≈ a * log_f + b
        # Tilt = a * 10 (dB pro Oktave? Nein: dB pro Verdopplung)
        # Hier: Steigung in log10-Amplitude pro log2-Frequenz
        A = np.column_stack([log_f, np.ones_like(log_f)])
        slope, _ = np.linalg.lstsq(A, log_s, rcond=None)[0]
        # slope ist log10(A) / log2(Hz) → dB/Oktave = slope * 20 (da 20*log10)
        # Umrechnung: 1 Oktave = Frequenzverdopplung = 1 in log2
        # Also: dB/Oktave = slope * 20
        return float(np.clip(slope * 20.0, -12.0, 2.0))

    # -- Analyse --

    def analyze(
        self,
        audios: list[np.ndarray],
        srs: list[int],
        file_paths: list[str],
    ) -> AlbumConsistencyReport:
        """Analysiert Album-Songs und berechnet Korrekturen."""
        n = len(audios)
        if n < _MIN_SONGS:
            return AlbumConsistencyReport(
                n_songs=n,
                skipped_insufficient_songs=True,
            )

        profiles: list[SongConsistencyProfile] = []
        for audio, sr, fp in zip(audios, srs, file_paths):
            lufs = self._measure_lufs(audio, sr)
            tilt = self._measure_spectral_tilt(audio, sr)
            profiles.append(
                SongConsistencyProfile(
                    file_path=fp,
                    lufs=lufs,
                    spectral_tilt=tilt,
                )
            )

        # Median-Targets
        lufs_vals = [p.lufs for p in profiles]
        tilt_vals = [p.spectral_tilt for p in profiles]
        album_lufs = float(np.median(lufs_vals))
        album_tilt = float(np.median(tilt_vals))

        corrections_applied = 0
        for p in profiles:
            lufs_dev = p.lufs - album_lufs
            if abs(lufs_dev) > _LUFS_OUTLIER_THRESHOLD_LU:
                p.lufs_correction_db = float(np.clip(-lufs_dev, -_LUFS_MAX_CORRECTION_DB, _LUFS_MAX_CORRECTION_DB))
                corrections_applied += 1
            else:
                p.lufs_correction_db = 0.0

            tilt_dev = p.spectral_tilt - album_tilt
            if abs(tilt_dev) > 1.0:
                p.tilt_correction_db = float(
                    np.clip(-tilt_dev * 0.5, -_TILT_MAX_CORRECTION_DB, _TILT_MAX_CORRECTION_DB)
                )
                corrections_applied += 1
            else:
                p.tilt_correction_db = 0.0

        return AlbumConsistencyReport(
            n_songs=n,
            album_lufs_median=album_lufs,
            album_tilt_median=album_tilt,
            corrections_applied=corrections_applied,
            songs=profiles,
            skipped_insufficient_songs=False,
        )

    # -- Audio-Processing --

    def _apply_gain(self, audio: np.ndarray, gain_db: float) -> np.ndarray:
        """Wendet Gain (dB) auf Audio an, mit Peak-Safety."""
        if abs(gain_db) < 1e-6:
            return cast(np.ndarray, (np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)))

        gain_linear = float(10.0 ** (gain_db / 20.0))
        out = audio * gain_linear
        out = np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)

        # Peak-Safety
        peak = float(np.percentile(np.abs(out), 99.9))
        if peak > _PEAK_SAFETY:
            out = out * (_PEAK_SAFETY / peak)

        return cast(np.ndarray, (np.clip(out, -1.0, 1.0).astype(np.float32)))

    def _build_shelf_sos(self, gain_db: float, freq_hz: float, sr: int) -> np.ndarray:
        """Baut High-Shelf SOS-Filter (identity bei gain_db=0)."""
        if abs(gain_db) < 1e-6:
            return cast(np.ndarray, (np.array([[1.0, 0.0, 0.0, 1.0, 0.0, 0.0]], dtype=np.float64)))

        # Manuelle High-Shelf biquad per RBJ-Audio-EQ-Kochrezept
        A = 10.0 ** (gain_db / 40.0)  # sqrt(gain_linear)
        w0 = 2.0 * np.pi * freq_hz / sr
        alpha = np.sin(w0) / 2.0 * np.sqrt((A + 1.0 / A) * (1.0 / 0.707 - 1.0) + 2.0)  # Q ≈ 0.707
        cos_w0 = np.cos(w0)

        # High-shelf coefficients
        b0 = A * ((A + 1.0) + (A - 1.0) * cos_w0 + 2.0 * np.sqrt(A) * alpha)
        b1 = -2.0 * A * ((A - 1.0) + (A + 1.0) * cos_w0)
        b2 = A * ((A + 1.0) + (A - 1.0) * cos_w0 - 2.0 * np.sqrt(A) * alpha)
        a0 = (A + 1.0) - (A - 1.0) * cos_w0 + 2.0 * np.sqrt(A) * alpha
        a1 = 2.0 * ((A - 1.0) - (A + 1.0) * cos_w0)
        a2 = (A + 1.0) - (A - 1.0) * cos_w0 - 2.0 * np.sqrt(A) * alpha

        return cast(np.ndarray, (np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)))

    def _apply_tilt_correction(self, audio: np.ndarray, correction_db: float, sr: int) -> np.ndarray:
        """Korrigiert Spectral Tilt via High-Shelf-Filter."""
        if abs(correction_db) < 1e-6:
            return audio.copy()

        # V11: zero-phase (sosfiltfilt) statt kausalem sosfilt — keine
        # Phasendrehung/destruktive Interferenz. Halbe Gain-Designierung
        # kompensiert die doppelte Anwendung (|H|²), Gesamtkorrektur ≈ correction_db.
        sos = self._build_shelf_sos(correction_db / 2.0, 3000.0, sr)

        was_1d = audio.ndim == 1
        work = np.atleast_2d(audio)
        transposed = work.shape[0] > work.shape[-1]
        if transposed:
            work = work.T  # (N, C) → (C, N): Zeit auf der letzten Achse

        import scipy.signal as _sig

        try:
            out = _sig.sosfiltfilt(sos, work, axis=-1)
        except ValueError:
            # Kurzsignal (z.B. Test-Segmente): filtfilt-Padding nicht möglich —
            # kausale Phase ist bei dieser Länge vernachlässigbar.
            out = _sig.sosfilt(sos, work, axis=-1)
        if transposed:
            out = out.T  # zurück in die Eingangs-Lage
        if was_1d:
            out = out.flatten()

        return cast(np.ndarray, (np.asarray(out, dtype=np.float32)))

    def apply(
        self,
        audio: np.ndarray,
        sr: int,
        profile: SongConsistencyProfile,
    ) -> tuple[np.ndarray, dict[str, Any]]:
        """Wendet LUFS- und Tilt-Korrektur auf ein einzelnes Lied an."""
        correction_applied = False
        corrected = np.asarray(audio, dtype=np.float32).copy()

        # LUFS correction
        if abs(profile.lufs_correction_db) > 0.01:
            corrected = self._apply_gain(corrected, profile.lufs_correction_db)
            correction_applied = True

        # Tilt correction
        if abs(profile.tilt_correction_db) > 0.01:
            corrected = self._apply_tilt_correction(corrected, profile.tilt_correction_db, sr)
            correction_applied = True

        corrected = np.nan_to_num(corrected, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

        meta: dict[str, Any] = {
            "correction_applied": correction_applied,
            "lufs_correction_db": profile.lufs_correction_db,
            "tilt_correction_db": profile.tilt_correction_db,
        }
        return corrected, meta

    # -- Datei-API --

    def process_output_files(
        self,
        output_files: list[str],
        sr: int = 48000,
        dry_run: bool = False,
    ) -> AlbumConsistencyReport:
        """Datei-basierte Album-Konsistenz über fertige Ausgaben (bridge/batch-API).

        Misst alle Ausgaben (``analyze``) und wendet die Outlier-Korrekturen
        (``apply``) an — außer bei ``dry_run`` werden die korrigierten Songs
        atomar in-place zurückgeschrieben (Original-Subtyp).
        §V5 (copilot-instructions.md): bei Integer-Subtypen < 32 bit genau ein
        Dither-Schritt vor der Re-Quantisierung.

        Args:
            output_files: Ausgabedateien der Restaurierung.
            sr: Annahme-Sample-Rate (Fallback, wenn eine Datei keine meldet).
            dry_run: Nur analysieren, nichts schreiben.

        Returns:
            ``AlbumConsistencyReport``; ``corrections_applied`` zählt die
            tatsächlich zurückgeschriebenen Songs (trocken immer 0),
            ``elapsed_seconds`` die Laufzeit.
        """
        import time

        t0 = time.monotonic()
        audios: list[np.ndarray] = []
        srs: list[int] = []
        pfade: list[str] = []
        for fp in output_files:
            try:
                # R02 (Export-Sicherheit): Audio ausschließlich über load_audio_file()
                # (backend.file_import) laden — direkter soundfile-Read ist verboten.
                from backend.file_import import load_audio_file

                _res = load_audio_file(str(fp), do_carrier_analysis=False)
                if _res is None or _res.get("error") or _res.get("audio") is None:
                    raise RuntimeError(str((_res or {}).get("error") or "kein Audio im Import-Ergebnis"))
                data = _res["audio"]
                file_sr = int(_res.get("sr") or 0)
            except Exception as exc:
                # §V6 (copilot-instructions.md): übersprungene Songs begründet melden.
                logger.warning("AlbumConsistencyPass: %s nicht lesbar (%s) — Song übersprungen", fp, exc)
                continue
            audios.append(np.nan_to_num(np.asarray(data, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0))
            srs.append(file_sr if file_sr > 0 else int(sr))
            pfade.append(str(fp))

        report = self.analyze(audios, srs, pfade)
        if dry_run or report.skipped_insufficient_songs:
            # Nichts geschrieben ⇒ Semantik „tatsächlich angewendete Songs" = 0;
            # die abgeleiteten Korrekturen stehen in ``songs``.
            report.corrections_applied = 0
            report.elapsed_seconds = time.monotonic() - t0
            return report

        for profile, audio, file_sr in zip(report.songs, audios, srs):
            if abs(profile.lufs_correction_db) <= 0.01 and abs(profile.tilt_correction_db) <= 0.01:
                continue
            corrected, meta = self.apply(audio, file_sr, profile)
            try:
                self._rewrite_in_place(profile.file_path, corrected, file_sr)
            except Exception as exc:
                logger.warning(
                    "AlbumConsistencyPass: %s konnte nicht zurückgeschrieben werden (%s)",
                    profile.file_path,
                    exc,
                )
                continue
            profile.correction_applied = bool(meta.get("correction_applied", False))

        report.corrections_applied = sum(1 for p in report.songs if p.correction_applied)
        report.elapsed_seconds = time.monotonic() - t0
        return report

    @staticmethod
    def _rewrite_in_place(path: str, corrected: np.ndarray, file_sr: int) -> None:
        """Schreibt einen korrigierten Song atomar zurück (Original-Subtyp)."""
        import hashlib
        import os

        import soundfile as sf

        info = sf.info(str(path))
        subtype = str(info.subtype) if info.subtype else "PCM_16"
        bits = {"PCM_S8": 8, "PCM_U8": 8, "PCM_16": 16, "PCM_24": 24, "PCM_32": 32}.get(subtype.upper())
        data: np.ndarray = corrected
        if bits is not None and bits < 32:
            # §V5 (copilot-instructions.md): genau ein Dither-Schritt auf dem
            # PCM-Raster vor der Re-Quantisierung (Kern: powr_dither; Seed aus
            # dem Audio-Hash ⇒ deterministisch, §G5 (copilot-instructions.md)).
            seed = int(
                hashlib.sha256(np.asarray(corrected, dtype=np.float32).tobytes()[:4096]).hexdigest()[:16],
                16,
            ) % (2**31)
            try:
                from backend.core.dsp.powr_dither import apply_powr_dither

                data = apply_powr_dither(corrected, file_sr, bit_depth=bits, seed=seed)
            except Exception as exc:
                logger.warning(
                    "§V6 (copilot-instructions.md) powr_dither fehlgeschlagen (%s) — TPDF-Ersatzpfad (bit_depth=%d)",
                    exc,
                    bits,
                )
                rng = np.random.default_rng(seed)
                full = float(2 ** (bits - 1))
                noise = rng.uniform(-0.5, 0.5, corrected.shape) + rng.uniform(-0.5, 0.5, corrected.shape)
                data = (
                    np.rint(np.clip(np.asarray(corrected, dtype=np.float64) * full + noise, -full, full - 1.0)) / full
                ).astype(np.float32)
        tmp = str(path) + ".tmp"
        try:
            sf.write(tmp, data, file_sr, format=str(info.format), subtype=subtype)
            os.replace(tmp, str(path))
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_album_consistency_pass: AlbumConsistencyPass | None = None


def get_album_consistency_pass() -> AlbumConsistencyPass:
    """Gibt den globalen AlbumConsistencyPass-Singleton zurück."""
    global _album_consistency_pass
    if _album_consistency_pass is None:
        _album_consistency_pass = AlbumConsistencyPass()
    return _album_consistency_pass


# ---------------------------------------------------------------------------
# Legacy-Funktionen (für Abwärtskompatibilität)
# ---------------------------------------------------------------------------


def analyze_track(audio: np.ndarray, sr: int, path: str = "") -> TrackProfile:
    """Legacy: Analysiert einen einzelnen Track."""
    mono = np.mean(audio, axis=-1) if audio.ndim > 1 else np.asarray(audio, dtype=np.float32)
    n_fft = min(4096, len(mono))
    spec = np.abs(np.fft.rfft(mono[: n_fft * 8], n=n_fft))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    centroid = float(np.sum(freqs * spec) / max(np.sum(spec), 1e-10))
    rms = float(np.sqrt(np.mean(mono**2)))
    stereo = 0.5
    # §V7 (copilot-instructions.md): layout-sicher — shape[-1]==2 setzte (N,2)
    # voraus; channels-first (2,N) wurde stillschweigend als Mono gewertet.
    if audio.ndim == 2:
        _st = to_samples_first(audio)
        if _st.shape[1] >= 2:
            l, r = _st[:, 0], _st[:, 1]
            corr = float(np.corrcoef(l, r)[0, 1])
            stereo = float(np.clip(1.0 - abs(corr), 0.0, 1.0))
    return TrackProfile(
        path=path,
        spectral_centroid_hz=centroid,
        stereo_width=stereo,
        rms_dbfs=20.0 * np.log10(max(rms, 1e-10)),
        integrated_lufs=-23.0,
    )


def compute_album_target(tracks: list[TrackProfile]) -> AlbumTarget:
    """Legacy: Berechnet Album-Target aus Track-Profilen."""
    if not tracks:
        return AlbumTarget()
    lufs_vals = [t.integrated_lufs for t in tracks if t.integrated_lufs < -5]
    cent_vals = [t.spectral_centroid_hz for t in tracks]
    stereo_vals = [t.stereo_width for t in tracks]
    return AlbumTarget(
        target_lufs=float(np.median(lufs_vals)) if lufs_vals else -16.0,
        target_centroid_hz=float(np.median(cent_vals)),
        target_stereo_width=float(np.median(stereo_vals)),
    )


def normalize_track(audio: np.ndarray, sr: int, target: AlbumTarget) -> np.ndarray:
    """Legacy: Normalisiert einen Track auf Album-Target."""
    mono = np.mean(audio, axis=-1) if audio.ndim > 1 else np.asarray(audio, dtype=np.float32)
    rms = float(np.sqrt(np.mean(mono**2))) + 1e-10
    target_rms = 10.0 ** (target.target_lufs / 20.0)
    gain = target_rms / rms
    gain = float(np.clip(gain, 0.1, 10.0))
    logger.info("AlbumConsistency: gain=%.1f dB", 20.0 * np.log10(gain))
    return np.clip(audio * gain, -1.0, 1.0).astype(np.float32)  # type: ignore[no-any-return]
