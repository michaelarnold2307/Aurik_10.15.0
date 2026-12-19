"""D-K3-176: Fail-closed-Vertragstests des Träger-/Vibrato-Kalibrierungs-Gerüsts.

Modellfrei, deterministisch (§G5 (copilot-instructions.md)), CPU-only, ohne
lange Messläufe: nur die schnellen Synthetik-Sonden des Gerüsts. Belegt

  * die harten Kontrakte C1–C3 gegen die Produktions-Anker
    (docs/reports/spec_evidence/2026-12-12_sota_literatur_audit.md,
    tests/unit/test_warp_toolkit.py, tests/unit/test_forensics_medium_detector.py),
  * die Unabhängigkeit der beiden Zeugen (Hüllkurvenindex = AM,
    Tonhöhenzeuge = FM),
  * den Vorbereitungsstatus von C4/C5 (kalibriert=false, report-only),
  * die fail-closed-Semantik (Verletzung ⇒ rot; Vorprüfung weist ungültige
    Eingaben ab; Korpus-Messung ohne --vorpruefung ist gesperrt) und
  * die Klassifikations-Abstinenz des Skripts (Quelltext-Pin).
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
import pytest

import scripts.traeger_vibrato_kalibrierung as tk

_ROOT = Path(__file__).resolve().parents[2]
_SKRIPT = _ROOT / "scripts" / "traeger_vibrato_kalibrierung.py"


def _wav(pfad: Path, sr: int, kanaele: int, sekunden: float) -> None:
    """Schreibt ein deterministisches 440-Hz-WAV (kein RNG)."""
    t = np.arange(int(sr * sekunden)) / sr
    mono = (0.1 * np.sin(2.0 * np.pi * 440.0 * t) * 32767.0).astype(np.int16)
    daten = np.column_stack([mono, mono]).ravel() if kanaele == 2 else mono
    with wave.open(str(pfad), "wb") as w:
        w.setnchannels(kanaele)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(daten.tobytes())


# ── Sonden: deterministisch und endlich ────────────────────────────────────


@pytest.mark.parametrize(
    ("sonde", "samples"),
    [
        (tk.sonde_stabiler_traeger, 2 * tk.SR),
        (tk.sonde_wow_fm, 2 * tk.SR),
        (tk.sonde_am, 2 * tk.SR),
        (tk.sonde_polyphonie, 3 * tk.SR),
        (tk.sonde_vibrato, 3 * tk.SR),
    ],
)
def test_sonden_sind_deterministisch_endlich_und_skaliert(sonde, samples: int) -> None:
    a = sonde()
    b = sonde()
    np.testing.assert_array_equal(a, b)
    assert a.shape == (samples,)
    assert np.all(np.isfinite(a))
    assert float(np.max(np.abs(a))) <= 0.4 + 1e-12  # keine Übersteuerung der Sonden


# ── Harte Kontrakte C1–C3 (belegte Produktions-Anker) ───────────────────────


def test_kontrakt_c1_stabiler_traeger_erfuellt() -> None:
    """Stabiler 1-kHz-Träger: Index ≈ 0 (Audit 0,00000000), max|dev| < 0,1 Cent, Konfidenz > 0,9."""
    ergebnis = tk.kontrakt_c1_stabiler_traeger()
    assert ergebnis["status"] == "erfuellt", ergebnis["verletzungen"]
    assert ergebnis["report_only"] is True
    assert ergebnis["kalibriert"] is True
    assert ergebnis["messwerte"]["huellkurven_index"] < 1e-4
    assert ergebnis["messwerte"]["rms_cents"] < 0.1


def test_kontrakt_c2_wow_fm_erfuellt() -> None:
    """Bekannte 2-Hz-FM: Tonhöhenzeuge erholt die Kurve (corr>0,99, std rel 0,1), Index bleibt blind."""
    ergebnis = tk.kontrakt_c2_wow_fm()
    assert ergebnis["status"] == "erfuellt", ergebnis["verletzungen"]
    assert ergebnis["report_only"] is True
    assert ergebnis["messwerte"]["huellkurven_index"] < 1e-3  # Audit-FM: 0,00025345
    assert ergebnis["messwerte"]["rms_cents"] > 0.5  # erwartete FM-RMS ≈ 2,4 Cent


def test_kontrakt_c3_am_rejektion_und_zeugen_unabhaengigkeit() -> None:
    """50-%-AM: Index spricht an (Audit 0,155), Tonhöhenzeuge lehnt ab (< 0,1 Cent).

    Zusätzlich die Unabhängigkeit der beiden Zeugen: AM bewegt den
    Hüllkurvenindex, FM nicht — und nur FM bewegt den Tonhöhenzeugen.
    """
    c1 = tk.kontrakt_c1_stabiler_traeger()
    c2 = tk.kontrakt_c2_wow_fm()
    c3 = tk.kontrakt_c3_am_rejektion()
    assert c3["status"] == "erfuellt", c3["verletzungen"]
    assert c3["messwerte"]["huellkurven_index"] > 0.05
    assert c3["messwerte"]["rms_cents"] < 0.1
    # AM >> stationär; FM bleibt praktisch stationär (Hüllkurvenzeuge misst AM, nicht FM).
    assert c3["messwerte"]["huellkurven_index"] > c1["messwerte"]["huellkurven_index"]
    assert c2["messwerte"]["huellkurven_index"] < c3["messwerte"]["huellkurven_index"]
    # Pitch-Zeuge: FM >> AM (FM ist Tonhöhenmodulation, AM nicht).
    assert c2["messwerte"]["rms_cents"] > c3["messwerte"]["rms_cents"]


def test_kontraktverletzung_ist_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ein stationäres Signal darf den FM-Kontrakt nicht bestehen (Fail-closed-Beweis)."""
    monkeypatch.setattr(tk, "sonde_wow_fm", lambda: tk.sonde_stabiler_traeger())
    ergebnis = tk.kontrakt_c2_wow_fm()
    assert ergebnis["status"] == "verletzt"
    assert ergebnis["verletzungen"], "Verletzung muss gemeldet werden, nicht stillschweigend bestehen"


# ── C4/C5: gemessen, aber vorbereitet (noch nicht kalibriert) ───────────────


@pytest.mark.parametrize("flat", [False, True])
def test_vibrato_gegen_eingespeiste_cent_kurve_statt_linearer_fm(monkeypatch, flat):
    times = np.array([0, 0.25, 0.5, 0.75, 1.0, 1.25])
    cents = 50 * np.sin(2 * np.pi * times)
    zeuge = {
        "deviation_cents": np.zeros_like(times) if flat else cents,
        "times_s": times,
        "confidence": np.ones_like(times),
        "confidence_mean": 1.0,
        "rms_cents": float(np.sqrt(np.mean(cents**2))),
    }
    monkeypatch.setattr(tk, "tonhoehen_zeuge", lambda *a, **kw: zeuge)
    result = tk.sonde_vorbereitet("C5_vibrato", tk.sonde_vibrato(rate_hz=1), 440, {"tiefe_cents": 50, "rate_hz": 1})
    if flat:
        assert result["status"] == "verletzt" and result["verletzungen"]
    else:
        assert result["messwerte"]["wahrheit_rms_cents"] == pytest.approx(zeuge["rms_cents"])
        assert result["messwerte"]["fehler_rms_cents"] == pytest.approx(0)
        assert result["messwerte"]["tiefenverhaeltnis"] == pytest.approx(1)


def test_kontrakt_c4_c5_sind_vorbereitet_nicht_kalibriert() -> None:
    """Polyphonie/Vibrato werden gemessen, aber niemals als kalibriert ausgewiesen."""
    bericht = tk._messbericht()
    vorbereitet = [s for s in bericht["sonden"] if s["name"].startswith(("C4", "C5"))]
    assert [s["name"] for s in vorbereitet] == ["C4_polyphonie_konsens", "C5_vibrato"]
    for sonde in vorbereitet:
        assert sonde["status"] == "vorbereitet"
        assert sonde["kalibriert"] is False
        assert sonde["report_only"] is True
        assert sonde["verletzungen"] == []
        assert np.isfinite(sonde["messwerte"]["rms_cents"])
        assert np.isfinite(sonde["messwerte"]["huellkurven_index"])


# ── main: Synthetik-Rundschreiben (Report + Exit) ───────────────────────────


def test_main_synthetik_sonden_report_schema_und_exit_0(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    ausgang = tmp_path / "bericht.json"
    assert tk.main(["--ausgang", str(ausgang)]) == 0
    beleg = json.loads(ausgang.read_text(encoding="utf-8"))
    assert beleg["schema"] == tk.SCHEMA
    assert beleg["register_id"] == "D-K3-176"
    assert beleg["modus"] == "synthetik-sonden"
    assert beleg["klassifikationsschwellen_unveraendert"] is True
    namen = [s["name"] for s in beleg["sonden"]]
    assert namen == ["C1_stabiler_traeger", "C2_wow_fm", "C3_am_rejektion", "C4_polyphonie_konsens", "C5_vibrato"]
    assert all(s["report_only"] for s in beleg["sonden"])
    assert "KALIBRIERUNG: alle harten Kontrakte erfüllt" in capsys.readouterr().out


# ── Vorprüfung (Haus-Muster --vorpruefung) und Messsperre ───────────────────


def test_vorpruefung_akzeptiert_gueltigen_korpus(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    korpus = tmp_path / "korpus"
    korpus.mkdir()
    _wav(korpus / "a.wav", 48000, 1, 2.0)
    _wav(korpus / "b.wav", 48000, 2, 3.0)
    assert tk.main(["--vorpruefung", "--korpus", str(korpus)]) == 0
    ausgabe = capsys.readouterr().out
    assert "TRAEGER_PREFLIGHT" in ausgabe
    assert "keine Messung ausgeführt" in ausgabe


@pytest.mark.parametrize("fehlerfall", ["leer", "kein_wav", "falsche_abtastrate", "zu_kurz"])
def test_vorpruefung_weist_ungueltige_eingaenge_zurueck(fehlerfall: str, tmp_path: Path) -> None:
    korpus = tmp_path / "korpus"
    korpus.mkdir()
    if fehlerfall == "kein_wav":
        (korpus / "a.wav").write_text("kein WAV", encoding="utf-8")
    elif fehlerfall == "falsche_abtastrate":
        _wav(korpus / "a.wav", 44100, 1, 2.0)
    elif fehlerfall == "zu_kurz":
        _wav(korpus / "a.wav", 48000, 1, 0.5)
    assert tk.main(["--vorpruefung", "--korpus", str(korpus)]) == 1


def test_vorpruefung_ohne_korpus_ist_fail_closed() -> None:
    assert tk.main(["--vorpruefung"]) == 1


def test_korpus_ohne_vorpruefung_ist_gesperrt(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    """Keine langen Messläufe: Korpus-Kampagne nur mit --vorpruefung, sonst Exit 2."""
    korpus = tmp_path / "korpus"
    korpus.mkdir()
    _wav(korpus / "a.wav", 48000, 1, 2.0)
    assert tk.main(["--korpus", str(korpus)]) == 2
    assert "MESSSPERRE" in capsys.readouterr().out


# ── Klassifikations-Abstinenz (Quelltext-Pin) ───────────────────────────────


def test_skript_enthaelt_keine_klassifikationslogik() -> None:
    """Das Gerüst darf keine historischen Klassifikationsschwellen kennen oder ändern."""
    source = _SKRIPT.read_text(encoding="utf-8")
    for verboten in ("_cass_flutter_thresh", "cassette_conf", "tape_conf", "sources.append", "rotation_strength"):
        assert verboten not in source, f"Klassifikationslogik im Kalibrierungs-Gerüst: {verboten}"
    assert '"report_only": True' in source
    assert "klassifikationsschwellen_unveraendert" in source
