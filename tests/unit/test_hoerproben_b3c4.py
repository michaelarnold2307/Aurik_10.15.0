"""Vertragstests Hörproben-Erzeuger + Entscheidungs-Panel (B3/C4-Vorbereitung, 2026-11-09).

Modell-frei: Ausschnitt/Resampling/Argparse/Fail-closed — die ONNX-ladenden
Proben-Läufe sind bewusst skip-markiert (CPU-ONNX gehört ins freie Fenster;
die Exporte liegen nach dem Kette-Lauf vor).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.erstelle_hoerproben import _ausschnitt, _lade_48k


@pytest.mark.parametrize("error", [None, "incomplete", "skip", "unproven", "rollback", "wrong_count", "level_drop"])
def test_goosebumps_render_requires_both_paths(monkeypatch, error) -> None:
    from types import SimpleNamespace

    import numpy as np

    from backend.core import unified_restorer_v3
    from scripts.erstelle_hoerproben import _render_goosebumps_mdem, hearing_render_spec

    monkeypatch.delenv("AURIK_WHOLE_SONG", raising=False)
    spec = hearing_render_spec("goosebumps_mdem")
    assert "flag" not in spec.parameters
    sr = 1000
    audio = (0.2 * np.sin(2 * np.pi * 61 * np.arange(121 * sr) / sr)).astype(np.float32)
    calls = []

    def restore(signal, sample_rate, *, _p0_1_goosebumps_mdem_pullup):
        np.testing.assert_array_equal(signal, audio)
        on = _p0_1_goosebumps_mdem_pullup
        calls.append(on)
        n = 3 if on and error == "wrong_count" else 2
        report = {"evidence_state": "measured"}
        meta = {
            "chunked_streaming": True,
            "chunks_total": n,
            "chunks_completed": n,
            "p0_1_goosebumps_mdem_pullup": on,
            "chunk_emotion_runs": 0 if on else n,
            "chunk_emotion_deferred": n if on else 0,
            "mdem_executed": True,
            "goosebumps_song_level": report,
        }
        if on:
            report["stage"] = "selection_before_mdem"
            signal *= 0.98
            if error == "incomplete":
                meta["chunks_completed"] = 1
            elif error == "rollback":
                report["rollback"] = "vqi"
            elif error == "unproven":
                meta["chunk_emotion_deferred"] = 1
            elif error == "level_drop":
                signal[sr : 2 * sr] = 0.0
        elif error == "skip":
            meta["chunk_emotion_runs"] = 1
        return SimpleNamespace(audio=signal, metadata=meta)

    monkeypatch.setattr(unified_restorer_v3, "UnifiedRestorerV3", lambda: SimpleNamespace(restore=restore))
    if error:
        with pytest.raises(ValueError, match="D-K3-65"):
            _render_goosebumps_mdem(audio, sr, {}, spec.parameters)
    else:
        a, b = _render_goosebumps_mdem(audio, sr, {}, spec.parameters)
        assert calls == [False, True]
        np.testing.assert_array_equal(a, audio)
        np.testing.assert_array_equal(b, audio * 0.98)


def test_goosebumps_rejects_duplicate_source_before_render(tmp_path: Path) -> None:
    from scripts.erstelle_hoerproben import erzeuge_gebundene_proben

    with pytest.raises(ValueError, match="sechs verschiedene"):
        erzeuge_gebundene_proben("goosebumps_mdem", [tmp_path / "song.wav"] * 6, tmp_path)


@pytest.mark.parametrize(
    ("channel", "metric"),
    [
        ("declip", "musik_kopf_used"),
        ("declip", "aspade_class_used"),
        ("groove_echo", "witness_kopf_used"),
        ("tape_head_level_dip", "witness_kopf_tape_used"),
        ("transport_bump", "witness_kopf_transport_used"),
        ("tape_splice_artifact", "witness_kopf_tape_splice_used"),
        ("clicks", "witness_kopf_clicks_used"),
    ],
)
def test_phase07_render_braucht_genau_den_angeforderten_kopf(monkeypatch, channel, metric):
    import numpy as np

    from scripts import erstelle_hoerproben as gen

    spec = gen.hearing_render_spec(channel)
    render = gen._render_declip if channel == "declip" else gen._render_witness
    audio = np.ones(12000, dtype=np.float32) * 0.2
    control = {"declip_applied": True}
    candidate = {"aspade_used": True, "witness_kopf_wow_used": True}

    def phase(x, sr, flag, on):
        return (x * 0.91, candidate) if on else (x, control)

    monkeypatch.setattr(gen, "_phase07_flag_lauf", phase)
    with pytest.raises(ValueError, match="nicht angewandt"):
        render(audio, gen.SR, spec.models, spec.parameters)
    candidate[metric] = True
    before, after = render(audio, gen.SR, spec.models, spec.parameters)
    assert not np.array_equal(before, after)
    control.clear()
    control["reason"] = "no_clipping_detected"
    with pytest.raises(ValueError, match="Kontrolllauf"):
        render(audio, gen.SR, spec.models, spec.parameters)


def test_ausschnitt_10s_aus_mitte() -> None:
    import numpy as np

    x = np.zeros(48000 * 90, dtype=np.float32)
    mitte = slice(48000 * 41, 48000 * 49)  # klar innerhalb des 40–50-s-Ausschnitts
    x[mitte] = 1.0
    a = _ausschnitt(x, 10.0)
    assert len(a) == 48000 * 10
    assert float(a.max()) == 1.0, "markierter Mittelteil muss enthalten sein"
    assert float(a.sum()) == 48000 * 8.0, "Ausschnitt exakt 41–49 s ⇒ 8 s Marker"


def test_lade_48k_resampling(tmp_path: Path) -> None:
    import numpy as np
    import soundfile as sf

    p = tmp_path / "test.wav"
    sf.write(p, np.zeros(44100, dtype=np.float32), 44100)
    x = _lade_48k(p)
    assert len(x) == 48000, f"44100 → 48000 Samples erwartet, erhalten {len(x)}"


def test_erzeuge_c4_fail_closed_ohne_onnx(tmp_path: Path) -> None:
    """§V6 (copilot-instructions.md): fehlende ONNX ⇒ klare Fehlermeldung, kein Stummel."""
    from unittest import mock

    import numpy as np
    import soundfile as sf

    from scripts import erstelle_hoerproben as ep

    musik = tmp_path / "musik"
    musik.mkdir()
    sf.write(musik / "lied.wav", np.zeros(48000, dtype=np.float32), 48000)
    with mock.patch.object(ep, "BASE_ONNX", tmp_path / "fehlt.onnx"):
        with mock.patch.object(ep, "FT_ONNX", tmp_path / "fehlt2.onnx"):
            try:
                ep.erzeuge_c4_proben(musik, tmp_path / "out", anzahl=1)
                raise AssertionError("FileNotFoundError erwartet")
            except FileNotFoundError:
                pass


def test_entscheidung_status_ohne_proben() -> None:
    """Panel ohne Proben: Exit 0, klare Meldung statt Blockade."""
    r = subprocess.run(
        [sys.executable, "-B", "scripts/hoer_entscheidung.py"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == 0, r.stderr[-400:]
    assert "C4" in r.stdout and "B3" in r.stdout, "Status muss B3/C4 nennen"


def test_hoerproben_manifest_schema(tmp_path: Path) -> None:
    import json

    manifest = {"schema": "aurik.hoerproben/1", "sekunden": 10.0, "seed": 42, "sets": {}}
    p = tmp_path / "manifest.json"
    p.write_text(json.dumps(manifest), encoding="utf-8")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["schema"] == "aurik.hoerproben/1"
    assert d["sekunden"] == 10.0 and d["seed"] == 42


def test_trial_id_stabil_aus_stamm_und_position() -> None:
    from scripts.hoer_entscheidung import _trial_id

    tid = _trial_id("Elke Best - Sing ein neues Lied (1975)", 1)
    assert tid == "elke_best_sing_ein_neues_lied_1975__1"
    assert _trial_id("Elke Best - Sing ein neues Lied (1975)", 1) == tid
    assert _trial_id("Elke Best - Sing ein neues Lied (1975)", 2) != tid


def test_witness_class_parser_accepts_only_unique_mapped_classes() -> None:
    from scripts.erstelle_witness_kopf_hoerproben import _parse_klassen

    assert _parse_klassen("clicks, sibilance") == ["clicks", "sibilance"]
    assert _parse_klassen("dropouts, dropout_oxide, tape_splice_artifact, hum, wow") == [
        "dropouts",
        "dropout_oxide",
        "tape_splice_artifact",
        "hum",
        "wow",
    ]
    with pytest.raises(argparse.ArgumentTypeError):
        _parse_klassen("clicks,backend.core.dsp.unknown")
    with pytest.raises(argparse.ArgumentTypeError):
        _parse_klassen("clicks,clicks")


def test_witness_lader_skaliert_pcm16_ohne_rechteck_und_resampelt(tmp_path: Path) -> None:
    """D-K3-180 (SOTA_DEFICIT_REGISTER.md): PCM_16 darf nicht zum Rechtecksignal werden."""
    import numpy as np
    import soundfile as sf

    from scripts.erstelle_witness_kopf_hoerproben import SR_QUELLE, _lade_mono
    from scripts.pruefe_stimuli_gesundheit import ist_zerstoert, rechteck_signatur

    t = np.arange(44100 * 2) / 44100.0
    sinus = 0.1 * np.sin(2 * np.pi * 440.0 * t)
    p = tmp_path / "quelle.wav"
    sf.write(str(p), np.stack([sinus, sinus], axis=1), 44100, subtype="PCM_16")

    x = _lade_mono(str(p))
    assert x.dtype == np.float32
    assert len(x) == SR_QUELLE * 2, "44,1-kHz-Quelle muss auf 48 kHz umgerechnet werden"
    rms = float(np.sqrt(np.mean(np.square(x[4800:-4800]))))
    assert abs(rms - 0.1 / np.sqrt(2)) < 2e-3
    assert float(np.max(np.abs(x))) < 0.11
    assert not ist_zerstoert(rechteck_signatur(x))


def test_witness_schreiber_ist_deterministisch_gedithert(tmp_path: Path) -> None:
    import numpy as np
    from scipy.io import wavfile

    from scripts.erstelle_witness_kopf_hoerproben import SR, _schreibe_wav

    x = (0.2 * np.sin(2 * np.pi * 220.0 * np.arange(SR) / SR)).astype(np.float32)
    a, b = tmp_path / "a.wav", tmp_path / "b.wav"
    _schreibe_wav(a, x)
    _schreibe_wav(b, x)
    assert a.read_bytes() == b.read_bytes()
    sr, daten = wavfile.read(str(a))
    assert sr == SR and daten.dtype == np.int16
    assert abs(float(np.max(np.abs(daten))) / 32768.0 - 0.2) < 1e-3


def test_gegenprobe_generator_importiert_lader() -> None:
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
    try:
        import erstelle_gegenprobe_hoerpaare as gp
    finally:
        sys.path.remove(str(PROJECT_ROOT / "scripts"))
    assert callable(gp._lade_quelle)
    assert gp.gemeinsamer_pegel.__module__.endswith("erstelle_witness_kopf_hoerproben")
    assert not hasattr(gp, "_pegel_match"), "Gegenprobe nutzt den gemeinsamen Gain des Hauptgenerators"


def test_gemeinsamer_pegel_erhaelt_das_pegel_loch_der_reparatur() -> None:
    """Befund 2026-12-16: getrennte Gains hoben ein Pegel-Loch von B wieder an."""
    import numpy as np

    from scripts.erstelle_witness_kopf_hoerproben import PEAK_DECKEL, ZIEL_RMS, gemeinsamer_pegel

    t = np.arange(44100) / 44100.0
    a = (0.5 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
    b = a.copy()
    b[22050:] *= 0.1  # Reparatur mit −20-dB-Loch in der zweiten Hälfte
    a_n, b_n = gemeinsamer_pegel(a, b)
    assert abs(float(np.sqrt(np.mean(a_n.astype(np.float64) ** 2))) - ZIEL_RMS) < 1e-4
    np.testing.assert_allclose(b_n[:22050], a_n[:22050], rtol=0, atol=1e-7)
    np.testing.assert_allclose(b_n[22050:], 0.1 * a_n[22050:], rtol=1e-5, atol=1e-7)

    laut = np.concatenate([a, np.array([10.0], dtype=np.float32)])
    _, laut_n = gemeinsamer_pegel(np.concatenate([a, np.zeros(1, dtype=np.float32)]), laut)
    assert float(np.max(np.abs(laut_n))) <= PEAK_DECKEL + 1e-6, "Peak-Deckel gilt für beide Seiten"


def test_entferne_verwaiste_proben_und_checkpoint_identitaet(tmp_path: Path, monkeypatch) -> None:
    import hashlib

    import backend.core.dsp.witness_kopf_wow as modul
    from scripts.erstelle_witness_kopf_hoerproben import checkpoint_identitaet, entferne_verwaiste_proben

    for n in (1, 2, 3):
        for seite in ("a", "b"):
            (tmp_path / f"probe{n:02d}_{seite}.wav").write_bytes(b"x")
    (tmp_path / "manifest.jsonl").write_text("{}\n", encoding="utf-8")
    zeilen = [{"a": "irgendwo/probe01_a.wav", "b": "irgendwo/probe01_b.wav"}]
    entfernt = entferne_verwaiste_proben(tmp_path, zeilen)
    assert entfernt == ["probe02_a.wav", "probe02_b.wav", "probe03_a.wav", "probe03_b.wav"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["manifest.jsonl", "probe01_a.wav", "probe01_b.wav"]

    kopf = tmp_path / "kopf.pt"
    kopf.write_bytes(b"gewichte")
    monkeypatch.setattr(modul, "_KOPF_CKPT", kopf)
    monkeypatch.setattr(modul, "_WITNESS_CKPT", tmp_path / "fehlt.pt")
    assert checkpoint_identitaet("wow") == {
        "kopf_sha256": hashlib.sha256(b"gewichte").hexdigest(),
        "witness_sha256": "fehlt",
    }


def test_kopf_grund_zaehler_ordnet_modul_meldungen_zu() -> None:
    import logging

    from scripts.erstelle_witness_kopf_hoerproben import _KOPF_GRUENDE, KopfGrundZaehler

    # Wortlaut-Drift-Schutz: jedes Muster steht in allen 17 Kopfmodulen.
    module = sorted((PROJECT_ROOT / "backend" / "core" / "dsp").glob("witness_kopf_*.py"))
    assert len(module) == 17
    for muster, _grund in _KOPF_GRUENDE:
        fehlend = [m.name for m in module if muster not in m.read_text(encoding="utf-8")]
        assert not fehlend, (muster, fehlend)

    dsp = logging.getLogger("backend.core.dsp")
    level_vorher = dsp.level
    zaehler = KopfGrundZaehler()
    dsp.addHandler(zaehler)
    dsp.setLevel(logging.INFO)
    try:
        kopf = logging.getLogger("backend.core.dsp.witness_kopf_wow")
        kopf.info("Witness-Kopf wow: kein Schaden detektiert (P=%.3f)", 0.01)
        kopf.info("Witness-Kopf wow: Energie-Plausibilität verletzt (Pegel-Loch %.1f dB)", -7.0)
        kopf.info("Witness-Kopf wow: Kandidat abgelehnt (Never-worsen)")
        kopf.info("unbekannter Wortlaut")
        logging.getLogger("backend.core.dsp.masking_model").info("kein Schaden detektiert")
    finally:
        dsp.removeHandler(zaehler)
        dsp.setLevel(level_vorher)
    assert dict(zaehler.zaehler) == {
        "kein_trigger": 1,
        "pegel_loch_guard": 1,
        "never_worsen": 1,
        "sonstige_meldung": 1,
    }


def test_aggregiere_akkumuliert_und_nicht_signifikant() -> None:
    from scripts.hoer_entscheidung import _aggregiere

    trials = {
        "a__1": {"gewinner": "A"},
        "a__2": {"gewinner": "A"},
        "a__3": {"gewinner": "A"},
        "a__4": {"gewinner": "B"},
        "a__5": {"gewinner": None},
    }
    stats = _aggregiere(trials)
    assert stats["siege_a"] == 3
    assert stats["siege_b"] == 1
    assert stats["gleichstaende"] == 1
    assert stats["n_verdikte"] == 5
    assert stats["n_entscheidend"] == 4
    assert stats["signifikant"] is False


def test_aggregiere_9_1_signifikant() -> None:
    from scripts.hoer_entscheidung import _aggregiere

    trials = {f"a__{i}": {"gewinner": "A"} for i in range(1, 10)}
    trials["b__1"] = {"gewinner": "B"}
    stats = _aggregiere(trials)
    assert stats["signifikant"] is True
    assert stats["p_wert_vorzeichen_test"] < 0.05


def test_wiederholen_flag_im_parser() -> None:
    r = subprocess.run(
        [sys.executable, "-B", "scripts/hoer_entscheidung.py", "--help"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert r.returncode == 0, r.stderr[-400:]
    assert "--wiederholen" in r.stdout


def test_merge_set_haengt_nur_neue_staemme_an() -> None:
    from scripts.erstelle_hoerproben import _merge_set

    bestehende = [{"stamm": "lied_a", "a": "x", "b": "y"}]
    neu = [
        {"stamm": "lied_a", "a": "x2", "b": "y2"},
        {"stamm": "lied_b", "a": "z", "b": "w"},
    ]
    merged = _merge_set(bestehende, neu)
    assert [p["stamm"] for p in merged] == ["lied_a", "lied_b"]
