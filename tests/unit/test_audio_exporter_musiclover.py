"""Unit-Tests für musiclover-Exportoptimierung im AudioExporter.

Testet _apply_musiclover_export_optimizations direkt — keine sf.write-Mocks nötig.
"""

from __future__ import annotations

import numpy as np
import pytest

from backend.core.audio_exporter import _apply_musiclover_export_optimizations


def _anti_phase_stereo(n: int = 128) -> np.ndarray:
    return np.column_stack([np.ones(n, dtype=np.float32), -np.ones(n, dtype=np.float32)])


@pytest.mark.unit
def test_mono_guard_applies_side_softening() -> None:
    """Anti-Phasen-Stereo: Side-Pegel wird reduziert (kein harter Mono-Downmix)."""
    audio = _anti_phase_stereo(96)
    metadata = {
        "quality_gate_musiclover_mono_warning": "True",
        "quality_gate_musiclover_mono_softened": "False",
        "quality_gate_musiclover_vqi": "1.0",
        "quality_gate_musiclover_temporal_hotspots": "0",
        "quality_gate_musiclover_remaining_goals": "0",
    }

    result = _apply_musiclover_export_optimizations(audio, metadata, None)

    assert result.shape == audio.shape
    # Side softening: Links > 0.92 (original 1.0 minus side_scale), Rechts < -0.92
    assert float(result[:, 0].mean()) == pytest.approx(0.92, abs=1e-6)
    assert float(result[:, 1].mean()) == pytest.approx(-0.92, abs=1e-6)


def test_mono_guard_skipped_when_already_softened() -> None:
    """Bereits gemildertes Audio wird nicht erneut modifiziert (Passthrough)."""
    audio = _anti_phase_stereo(96)
    metadata = {
        "quality_gate_musiclover_mono_warning": "True",
        "quality_gate_musiclover_mono_softened": "True",
        "quality_gate_musiclover_vqi": "1.0",
    }

    result = _apply_musiclover_export_optimizations(audio, metadata, None)

    assert result.shape == audio.shape
    # Keine Änderung — already_softened=True → Passthrough
    assert float(result[:, 0].mean()) == pytest.approx(1.0, abs=1e-6)
    assert float(result[:, 1].mean()) == pytest.approx(-1.0, abs=1e-6)


def test_mono_input_unchanged() -> None:
    """Mono-Audio wird nicht verändert."""
    audio = np.ones((96, 1), dtype=np.float32) * 0.5
    metadata = {"quality_gate_musiclover_mono_warning": "True"}

    result = _apply_musiclover_export_optimizations(audio, metadata, None)

    np.testing.assert_array_almost_equal(result, audio)


def test_no_warning_passthrough() -> None:
    """Ohne Mono-Warnung: Passthrough."""
    audio = _anti_phase_stereo(96)
    metadata: dict[str, str] = {}

    result = _apply_musiclover_export_optimizations(audio, metadata, None)

    np.testing.assert_array_almost_equal(result, audio)


# ---------------------------------------------------------------------------
# Regression (§V5 (copilot-instructions.md) / §IV / §G5 (GEBOTE.md)): Dither-Kette des Produktions-Exporters
# ---------------------------------------------------------------------------
# Produktionsbefund (empirisch gemessen):
#   * bit_depth=24 (CLI-Default UND GUI-Default "FLAC 24-bit") erhielt GAR
#     KEINEN Dither → unditherte Quantisierung, §V5-Verstoß.
#   * bit_depth=16 erhielt ZWEI Dither-Durchläufe auf demselben Pfad
#     (_apply_dither_16bit + apply_powr_dither) → +3 dB Rauschboden und
#     Reihenfolgeverstoß gegen §IV (4 → 3 → 4).
#   * Beide Pfade nutzten ungesäte Zufallsgeneratoren → §G5 (GEBOTE.md) gebrochen.


def _fade_stereo(n: int = 48000, sr: int = 48000) -> np.ndarray:
    """Leises, tonales Ausklang-Material (der Fall, in dem Dither hörbar wird)."""
    t = np.arange(n) / sr
    env = np.linspace(1.0, 5e-4, n)
    return np.column_stack(
        [
            0.02 * np.sin(2 * np.pi * 440 * t) * env,
            0.02 * np.sin(2 * np.pi * 445 * t) * env,
        ]
    ).astype(np.float32)


@pytest.mark.parametrize("archive", [False, True])
def test_export_layouts_produce_identical_stereo_pcm(tmp_path, archive):
    import soundfile as sf

    from backend.core.audio_exporter import AudioExporter

    source = _fade_stereo(4096)
    exporter = AudioExporter()
    decoded = []
    for name, data in (("nc", source), ("cn", source.T)):
        path = tmp_path / (name + ".flac")
        if archive:
            exporter.export_bitperfect(data, 48_000, path)
        else:
            exporter.export(data, 48_000, path, reference_audio=data, bit_depth=24)
        samples, sr = sf.read(path, dtype="int32")
        assert samples.shape == source.shape and sr == 48_000
        decoded.append(samples)
    np.testing.assert_array_equal(decoded[0], decoded[1])


@pytest.mark.unit
@pytest.mark.parametrize("bit_depth", [16, 24])
def test_export_applies_exactly_one_dither(bit_depth: int, monkeypatch, tmp_path) -> None:
    """Genau EIN Dither-Schritt pro Export, auch bei 24 bit (§V5 (copilot-instructions.md), §IV)."""
    import backend.core.dsp.powr_dither as _pd
    from backend.core.audio_exporter import AudioExporter

    calls: list[object] = []
    real = _pd.apply_powr_dither

    def _spy(audio, sample_rate, bit_depth=16, seed=None):
        calls.append(seed)
        return real(audio, sample_rate, bit_depth=bit_depth, seed=seed)

    monkeypatch.setattr(_pd, "apply_powr_dither", _spy)

    AudioExporter().export(_fade_stereo(), 48000, tmp_path / f"d{bit_depth}.flac", bit_depth=bit_depth)

    assert len(calls) == 1, f"bit_depth={bit_depth}: {len(calls)} Dither-Durchläufe statt 1"
    assert calls[0] is not None, "Dither lief ohne Seed (§G5 (GEBOTE.md))"


@pytest.mark.unit
@pytest.mark.parametrize("bit_depth", [16, 24])
def test_export_is_bit_identical_for_identical_input(bit_depth: int, tmp_path) -> None:
    """§G5 (GEBOTE.md): gleicher Input ⇒ bit-identischer Output (auch mit Dither)."""
    import hashlib

    from backend.core.audio_exporter import AudioExporter

    audio = _fade_stereo()
    exp = AudioExporter()
    first = exp.export(audio, 48000, tmp_path / f"a{bit_depth}.flac", bit_depth=bit_depth)
    second = exp.export(audio, 48000, tmp_path / f"b{bit_depth}.flac", bit_depth=bit_depth)

    assert hashlib.sha256(first.read_bytes()).hexdigest() == hashlib.sha256(second.read_bytes()).hexdigest()


@pytest.mark.unit
def test_dither_seed_depends_on_content() -> None:
    """Verschiedene Signale müssen verschiedene Dither-Seeds erhalten."""
    from backend.core.audio_exporter import _deterministic_dither_seed

    a = _fade_stereo(4800)
    b = a.copy()
    b[1234] += 1e-3
    assert _deterministic_dither_seed(a) != _deterministic_dither_seed(b)
    assert _deterministic_dither_seed(a) == _deterministic_dither_seed(a.copy())


@pytest.mark.parametrize("bit_depth", [16, 24])
@pytest.mark.parametrize("failure", [ImportError, RuntimeError])
def test_dither_failure_still_exports_deterministic_tpdf(bit_depth, failure, monkeypatch, tmp_path, caplog):
    import soundfile as sf

    import backend.core.dsp.powr_dither as dither
    from backend.core.audio_exporter import AudioExporter

    def fail_dither(*args, **kwargs):
        raise failure("Dither-Kern nicht verfügbar")

    monkeypatch.setattr(dither, "apply_powr_dither", fail_dither)
    audio = np.zeros((8192, 2), dtype=np.float32)
    original = audio.copy()
    exporter = AudioExporter()
    paths = [exporter.export(audio, 48000, tmp_path / f"fallback_{i}.flac", bit_depth=bit_depth) for i in range(2)]
    decoded, sr = sf.read(paths[0])
    assert decoded.shape == audio.shape and sr == 48000
    lsb = 2.0 ** (1 - bit_depth)
    assert 0.4 < float(np.std(decoded)) / lsb < 0.6
    assert not np.array_equal(decoded[:, 0], decoded[:, 1])
    assert paths[0].read_bytes() == paths[1].read_bytes()
    np.testing.assert_array_equal(audio, original)
    assert "TPDF-Ersatzpfad" in caplog.text


def test_opus_export_uses_native_codec_when_available(tmp_path, monkeypatch):
    import soundfile as sf

    import backend.core.dsp.powr_dither as dither
    from backend.core.audio_exporter import AudioExporter

    if "OPUS" not in sf.available_subtypes("OGG"):
        pytest.skip("libsndfile ohne Opus-Encoder")

    def unexpected_dither(*args, **kwargs):
        pytest.fail("Der verlustbehaftete Opus-Pfad darf keinen PCM-Dither erhalten")

    monkeypatch.setattr(dither, "apply_powr_dither", unexpected_dither)
    path = tmp_path / "native.opus"
    assert AudioExporter().export(_fade_stereo(4800), 48000, path) == path
    info = sf.info(path)
    assert info.format == "OGG" and info.subtype == "OPUS"
    assert info.frames == 4800 and info.channels == 2


@pytest.mark.parametrize("bit_depth", [16, 24, 32])
@pytest.mark.parametrize("failure", [ValueError, RuntimeError])
def test_opus_fallback_dithers_actual_pcm16_once(bit_depth, failure, monkeypatch, tmp_path, caplog):
    import soundfile as sf

    import backend.core.cd_noise_profile as cd_profile
    import backend.core.dsp.powr_dither as dither
    from backend.core.audio_exporter import AudioExporter

    real_write = sf.write
    real_dither = dither.apply_powr_dither
    calls = []
    cd_calls = []

    def track_cd_profile(audio, sample_rate, *, bit_depth):
        cd_calls.append((bit_depth, audio.copy()))
        return audio + np.float32(1e-5)

    def reject_opus(file, data, samplerate, *, format, subtype):
        if subtype == "OPUS":
            raise failure("Opus-Encoder nicht verfügbar")
        return real_write(file, data, samplerate, format=format, subtype=subtype)

    def track_dither(audio, sample_rate, bit_depth=16, *, seed=None):
        calls.append(bit_depth)
        return real_dither(audio, sample_rate, bit_depth=bit_depth, seed=seed)

    monkeypatch.setattr(sf, "write", reject_opus)
    monkeypatch.setattr(dither, "apply_powr_dither", track_dither)
    monkeypatch.setattr(cd_profile, "inject_cd_noise_profile", track_cd_profile)
    path = AudioExporter().export(_fade_stereo(4096), 48000, tmp_path / "fallback.opus", bit_depth=bit_depth)
    assert path.suffix == ".flac"
    assert calls == [16], "Der tatsächliche PCM-Ersatzpfad braucht genau einen passenden Dither"
    assert cd_calls[-1][0] == 16
    np.testing.assert_array_equal(cd_calls[0][1], cd_calls[-1][1])
    info = sf.info(path)
    assert info.subtype == "PCM_16" and info.frames == 4096 and info.channels == 2
    assert "Opus-Encoder nicht verfügbar" in caplog.text
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("bit_depth", [8, 20, 64])
def test_invalid_pcm_depth_does_not_silently_export_pcm16(bit_depth, tmp_path):
    from backend.core.audio_exporter import AudioExporter

    path = tmp_path / "invalid.wav"
    with pytest.raises(ValueError, match="bit_depth"):
        AudioExporter().export(_fade_stereo(4096), 48000, path, bit_depth=bit_depth)
    assert not path.exists()
