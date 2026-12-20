"""Vertragstests für das Schadens-Bewertungswerkzeug (2026-11-11).

Deckt die drei Fehlerklassen ab, die ein Sinn-Beweis falsch machen kann:
(1) Pegel-Artefakt (die Ziel-Lautheit der Pipeline statt Reparatur messen),
(2) Richtungs-Fehler (defektlast niedriger = besser, musik_mos höher = besser),
(3) Aggregat-/Zähl-Fehler („besser" bei nur einer gekippten Metrik).

Modellfrei: `_metriken` ist gefälscht — geprüft wird die Logik, nicht das Netz.
"""

from __future__ import annotations

import numpy as np
import pytest


def _fake_metric(monkeypatch, werte):
    """Ersetzt die Metrik-Auswertung durch eine feste, reihenfolgeabhängige Liste."""
    import scripts.bewerte_schadens_proben as mod

    aufrufe = iter(werte)

    def _f(audio):
        return dict(next(aufrufe))

    monkeypatch.setattr(mod, "_metriken", _f)


def test_pegel_matching_entfernt_die_ziel_lautheit_als_stoergroesse() -> None:
    """Die Pipeline regelt auf Ziel-Lautheit; ohne Matching misst man den
    Regelkreis. Mit Matching muss der Pegel dem Schaden entsprechen."""
    from scripts.bewerte_schadens_proben import _pegel_matching

    x = np.full(1000, 0.5, dtype=np.float32)
    y = _pegel_matching(x, 0.1)
    assert float(np.sqrt((y.astype(np.float64) ** 2).mean())) == pytest.approx(0.1, abs=1e-6)


def test_bewerte_paar_erkennt_echte_verbesserung(monkeypatch) -> None:
    """defektlast sinkt über die JND UND musik_mos steigt ⇒ besser."""
    import scripts.bewerte_schadens_proben as mod

    _fake_metric(
        monkeypatch,
        [
            {"defektlast": 0.20, "musik_mos": 4.8},  # clean
            {"defektlast": 0.50, "musik_mos": 4.0},  # schaden
            {"defektlast": 0.30, "musik_mos": 4.4},  # restauriert
        ],
    )
    r = mod.bewerte_paar(np.zeros(10), np.zeros(10), np.zeros(10))
    assert r["besser"] is True
    assert r["delta_defektlast"] == pytest.approx(-0.20, abs=1e-6)
    assert r["delta_musik_mos"] == pytest.approx(0.4, abs=1e-6)


def test_bewerte_paar_verlangt_dass_keine_metrik_kippt(monkeypatch) -> None:
    """Nur eine Metrik besser, die andere deutlich schlechter ⇒ NICHT besser.

    Das ist die Lehre aus den B3-Einzel-Flips: eine Verbesserung auf einer
    Achse darf eine Verschlechterung auf der anderen nicht verdecken.
    """
    import scripts.bewerte_schadens_proben as mod

    _fake_metric(
        monkeypatch,
        [
            {"defektlast": 0.20, "musik_mos": 4.8},
            {"defektlast": 0.50, "musik_mos": 4.0},
            {"defektlast": 0.30, "musik_mos": 3.0},  # MOS kippt
        ],
    )
    r = mod.bewerte_paar(np.zeros(10), np.ones(10), np.ones(10))
    assert r["besser"] is False


def test_aggregat_zaehlt_je_rezept_und_ignoriert_unbekannte() -> None:
    from scripts.bewerte_schadens_proben import aggregat

    zeilen = [
        {"rezept": "vinyl", "delta_defektlast": -0.10, "delta_musik_mos": 0.02, "besser": True},
        {"rezept": "vinyl", "delta_defektlast": 0.10, "delta_musik_mos": -0.02, "besser": False},
        {"rezept": "clipping", "delta_defektlast": 0.30, "delta_musik_mos": -0.10, "besser": False},
        {"rezept": "unbekannt", "delta_defektlast": 9.0, "delta_musik_mos": 9.0, "besser": True},
    ]
    agg = aggregat(zeilen)
    assert set(agg) == {"vinyl", "clipping"}
    assert agg["vinyl"]["n"] == 2
    assert agg["vinyl"]["besser"] == 1
    assert agg["vinyl"]["delta_defektlast"] == pytest.approx(0.0, abs=1e-9)


def test_main_fail_closed_ohne_manifest(tmp_path, capsys) -> None:
    """Fehlendes Manifest ⇒ Exit 2 mit klarer Meldung (kein stiller Leererfolg, §V6 (copilot-instructions.md))."""
    from scripts.bewerte_schadens_proben import main

    assert main(["--verzeichnis", str(tmp_path)]) == 2
    assert "FEHLT" in capsys.readouterr().out


def test_schaden_rezepte_bleiben_unter_vollaussteuerung() -> None:
    """D-K3-187-Wurzel: Klicker/Rauschen dürfen heiße Quellen nicht übersteuern.

    Gemessen 2026-12-20: 4/13 Sweep-Korpus-Titel hatten Peak 1,12–1,27 —
    übersteuerte Stimuli. Die End-Peak-Decke (0,99, lineare Skalierung) in
    `schaden_rezept` muss für alle Rezepte gelten, ohne das kalibrierte
    Clipping-Rezept (Peak exakt 0,9) zu verändern.
    """
    from scripts.erstelle_schadens_proben import schaden_rezept

    sr = 48000
    t = np.arange(sr * 8, dtype=np.float32) / sr
    heiss = (0.9 * np.sin(2 * np.pi * 220 * t) + 0.8 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    heiss *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t)).astype(np.float32)
    for rezept in (
        "vinyl",
        "kassette",
        "clipping",
        "hum",
        "wowflutter",
        "kompression",
        "kammfilter",
        "verzerrung",
        "clicks",
        "pitch_drift",
        "dropout",
        "raum",
        "amp_drift",
    ):
        y = schaden_rezept(heiss.copy(), rezept, np.random.default_rng(7))
        peak = float(np.max(np.abs(y)))
        assert peak <= 0.9905, f"{rezept} übersteuert: Peak {peak:.3f}"
    # Clipping-Rezept behält seine kalibrierte Decke (0,9) — Pin gegen Regression
    y_clip = schaden_rezept(heiss.copy(), "clipping", np.random.default_rng(7))
    assert float(np.max(np.abs(y_clip))) == pytest.approx(0.9, abs=1e-6)


def test_clipping_severe_hat_schwere_flat_top_laeufe() -> None:
    """D-K4-1-Trigger-Material: `clipping_severe` muss einen durchgehenden
    Clip-Lauf ≥ 50 ms (0,05·SR Samples) erzeugen — Eingangsbedingung
    `has_severe_runs` der A-SPADE-Klassen-/Musik-Challenger in Phase 07
    (Trigger-Analyse 2026-12-20). Die Fenster werden exakt auf das
    Basis-Plateau gepinnt (float32-identisch — Literal 0,9 läge mit
    0,89999998 UNTER der Histogramm-Schwelle 0,900024). Determinismus über
    rng (§G5 (copilot-instructions.md)); das Basis-Rezept `clipping` bleibt
    unverändert (keine schweren Läufe, kalibrierte Decke 0,9).
    """
    from scripts.erstelle_schadens_proben import schaden_rezept

    sr = 48000
    t = np.arange(sr * 8, dtype=np.float32) / sr
    heiss = (0.9 * np.sin(2 * np.pi * 220 * t) + 0.8 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    heiss *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t)).astype(np.float32)

    def laengster_lauf(signal: np.ndarray) -> int:
        plateau = float(np.max(np.abs(signal)))
        mask = np.abs(signal) >= plateau - 1e-6
        laengster, lauf = 0, 0
        for m in mask:
            lauf = lauf + 1 if m else 0
            laengster = max(laengster, lauf)
        return laengster

    y = schaden_rezept(heiss.copy(), "clipping_severe", np.random.default_rng(11))
    y2 = schaden_rezept(heiss.copy(), "clipping_severe", np.random.default_rng(11))
    assert np.array_equal(y, y2), "Determinismus verletzt (§G5 (copilot-instructions.md))"
    # Plateau-Decke 0,9 (float32-Rundung erlaubt; End-Peak-Decke 0,99 hält)
    assert float(np.max(np.abs(y))) == pytest.approx(0.9, abs=1e-4)
    assert laengster_lauf(y) >= int(0.05 * sr), "kein schwerer Clip-Lauf ≥ 50 ms erzeugt"
    # Basis-Rezept unverändert: keine schweren Läufe, Decke 0,9
    y_basis = schaden_rezept(heiss.copy(), "clipping", np.random.default_rng(11))
    assert laengster_lauf(y_basis) < int(0.05 * sr), "Basis-Rezept darf keine schweren Läufe bekommen"
    assert float(np.max(np.abs(y_basis))) == pytest.approx(0.9, abs=1e-6)


def test_float32_paket_haelt_schwere_laeufe_ganz(tmp_path) -> None:
    """D-K4-1-Trigger-Material: PCM_16-Quantisierung spaltet das 0,9-Plateau
    (±0,9·32767 → 29489/29490) und zerstückelt die schweren Flat-Top-Läufe
    (gemessen 2026-12-20: 5,6 ms statt 190 ms auf int16-Dateien). `--float32`
    muss die Pins exakt halten, damit der längste Lauf an der Phasen-Schwelle
    (p99,5) die Fensterlänge behält.
    """
    import subprocess
    import sys
    from pathlib import Path

    import soundfile as sf

    sr = 48000
    t = np.arange(sr * 2, dtype=np.float32) / sr
    heiss = (0.9 * np.sin(2 * np.pi * 220 * t) + 0.8 * np.sin(2 * np.pi * 440 * t)).astype(np.float32)
    heiss *= (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t)).astype(np.float32)
    quell = tmp_path / "quelle.wav"
    sf.write(str(quell), heiss, sr)
    aus = tmp_path / "aus"
    skript = Path(__file__).resolve().parents[2] / "scripts" / "erstelle_schadens_proben.py"
    r = subprocess.run(
        [
            sys.executable,
            "-B",
            str(skript),
            "--verzeichnis",
            str(tmp_path),
            "--ausgang",
            str(aus),
            "--rezepte",
            "clipping_severe",
            "--nur-schaden",
            "--sekunden",
            "0",
            "--songs",
            "1",
            "--seed",
            "42",
            "--float32",
        ],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert r.returncode == 0, r.stderr[-600:]
    datei = next(aus.glob("*.wav"))
    a, _ = sf.read(str(datei), dtype="float64", always_2d=True)
    x = a.mean(axis=1)
    p995 = float(np.percentile(np.abs(x), 99.5))
    mask = np.abs(x) >= p995 - 1e-6
    lauf = laengster = 0
    for m in mask:
        lauf = lauf + 1 if m else 0
        laengster = max(laengster, lauf)
    assert laengster >= int(0.05 * sr), f"Float32-Datei zerstückelt den schweren Lauf: {laengster} Samples"
    # Int16-Warnung (Befund 2026-12-20): PCM_16 + Clipping-Rezept muss warnen,
    # damit Trigger-Material nicht stillschweigend fragmentiert wird.
    aus_pcm = tmp_path / "aus_pcm"
    r_warn = subprocess.run(
        [
            sys.executable,
            "-B",
            str(skript),
            "--verzeichnis",
            str(tmp_path),
            "--ausgang",
            str(aus_pcm),
            "--rezepte",
            "clipping_severe",
            "--nur-schaden",
            "--sekunden",
            "0",
            "--songs",
            "1",
            "--seed",
            "42",
        ],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert r_warn.returncode == 0
    assert "PCM_16-Ausgabe kann Flat-Top" in r_warn.stderr, "Warnung fehlt bei PCM_16 + Clipping-Rezept"


def test_declip_trigger_preflight_filtert_fragmentierte_dateien(tmp_path) -> None:
    """D-K4-1-Lauf-Vermeidung: das statische Preflight muss fragmentierte
    (int16-) Dateien OHNE Modell-Lauf erkennen und Float32-Dateien bestehen
    lassen — bevor Probe/Render Minuten verbrennen (Befundkette 2026-12-20)."""
    import subprocess
    import sys
    from pathlib import Path

    import numpy as np
    import soundfile as sf

    from scripts.declip_trigger_preflight import pruefe_datei

    sr = 48000
    # 30 s: die 3 schweren Fenster decken sonst ~20 % eines Kurzsignals ab und
    # drücken den Crest unter 2,0 — auf echten Titeln sind es <0,2 %.
    t = np.arange(sr * 30, dtype=np.float32) / sr
    # Musik-ähnliche Quelle: bandbegrenztes Rauschen mit Laut/Leise-Hüllkurve.
    # Ein Sinus wäre ungeeignet: seine Hüllkurve drückt das 93. Perzentil weit
    # unter den Peak → der 0,9-Normierungsfaktor verstärkt das Gesamtsignal →
    # Ausgangs-Crest kollabiert (gemessen: 1,97). Rauschform ergibt Crest 2,18.
    rng_src = np.random.default_rng(7)
    heiss = rng_src.normal(0, 1, sr * 30).astype(np.float32)
    heiss = np.convolve(heiss, np.ones(64, dtype=np.float32) / 64, mode="same")
    env = (0.1 + 0.9 * np.sin(2 * np.pi * 0.1 * t) ** 2).astype(np.float32)
    heiss = (heiss * env).astype(np.float32)
    heiss = (heiss / np.max(np.abs(heiss)) * 0.9).astype(np.float32)
    sf.write(str(tmp_path / "quelle.wav"), heiss, sr)
    skript = str(Path(__file__).resolve().parents[2] / "scripts" / "erstelle_schadens_proben.py")

    def generiere(aus: Path, float32: bool) -> Path:
        cmd = [
            sys.executable,
            "-B",
            skript,
            "--verzeichnis",
            str(tmp_path),
            "--ausgang",
            str(aus),
            "--rezepte",
            "clipping_severe",
            "--nur-schaden",
            "--sekunden",
            "0",
            "--songs",
            "1",
            "--seed",
            "42",
        ]
        if float32:
            cmd.append("--float32")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300, check=False)
        assert r.returncode == 0, r.stderr[-500:]
        return next(aus.glob("*.wav"))

    gut = pruefe_datei(generiere(tmp_path / "aus_f32", True))
    assert gut["ok"], f"Float32-Datei muss bestehen: {gut['fehler']}"
    assert gut["lauf_max_ms"] >= 50.0
    schlecht = pruefe_datei(generiere(tmp_path / "aus_pcm16", False))
    assert not schlecht["ok"], "int16-Datei muss durchfallen"
    # int16 ergibt exakt 2 Nachbar-Level (29489/29490) — der Lauf-Kriterium-Check
    # fängt die Zerstückelung (Fenster < 50 ms), nicht der >2-Ebenen-Check.
    assert any("Lauf" in f for f in schlecht["fehler"]), schlecht["fehler"]
