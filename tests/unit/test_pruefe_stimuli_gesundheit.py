"""Stimuli-Gesundheitsprüfung (D-K3-180, SOTA_DEFICIT_REGISTER.md): Rechteck-Signatur und Sitzungs-Zuordnung."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.pruefe_stimuli_gesundheit import (
    DECKE_GRENZE,
    FRAC_GRENZE,
    SCHMALBAND_DOMINANZ,
    SCHMALBAND_STATIONAER,
    hat_pegel_loch,
    hat_schmalband_artefakt,
    ist_uebersteuert,
    ist_zerstoert,
    main,
    pegel_loch_db,
    pruefe_sitzung,
    rechteck_signatur,
    schmalband_artefakt,
    teile_versuch,
)

SR = 48000


def _musik(seed: int = 42, n: int = SR * 2) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    huelle = 0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t) ** 2
    return (0.1 * huelle * (np.sin(2 * np.pi * 220.0 * t) + 0.3 * rng.standard_normal(n))).astype(np.float64)


def _rechteck(x: np.ndarray) -> np.ndarray:
    """Reproduktion des Lade-Defekts: int16-Werte als float, dann clip(±1)."""
    return np.clip(np.round(x * 32767.0), -1.0, 1.0)


def test_signatur_trennt_musik_und_rechteck() -> None:
    musik = _musik()
    assert not ist_zerstoert(rechteck_signatur(musik))
    assert ist_zerstoert(rechteck_signatur(_rechteck(musik)))
    # Ein gesunder Sinus hat Crest < 2, aber keine Median-Häufung.
    sinus = np.sin(2 * np.pi * 440.0 * np.arange(SR) / SR)
    assert not ist_zerstoert(rechteck_signatur(sinus))
    assert rechteck_signatur(np.zeros(SR)) is None


def test_dauer_clip_arm_ohne_median_haeufung() -> None:
    """D-K3-181: 40 % Plateau entgeht dem Median-Arm; ein bewusster Clip-Defekt (~10 %) bleibt zulässig."""
    musik = _musik(5)
    betrag = np.sort(np.abs(musik))
    schwer = np.clip(musik, -betrag[int(0.6 * betrag.size)], betrag[int(0.6 * betrag.size)])
    sig = rechteck_signatur(schwer)
    assert sig is not None and sig["frac"] < 0.3 < sig["plateau"] and sig["crest"] < 2
    assert ist_zerstoert(sig)
    leicht = np.clip(musik, -betrag[int(0.9 * betrag.size)], betrag[int(0.9 * betrag.size)])
    sig_leicht = rechteck_signatur(leicht)
    assert sig_leicht is not None and 0.05 < sig_leicht["plateau"] < 0.3
    assert not ist_zerstoert(sig_leicht)
    assert ist_uebersteuert(sig_leicht) and not ist_uebersteuert(sig)
    assert not ist_uebersteuert(rechteck_signatur(musik))


def test_komprimiertes_material_ist_kein_rechteck() -> None:
    """D-K4-Kompressions-Kanäle-Befund 2026-12-16: harte Kompression erzeugt
    niedrigen Crest + Median-Häufung (frac > 0,3), aber KEINE ±1,0-Decke —
    das ist legitimer Schaden, nicht der int16-Cast-Bug."""
    t = np.arange(SR, dtype=np.float64) / SR
    signal = (
        0.6 * np.sin(2 * np.pi * 220.0 * t)
        + 0.3 * np.sin(2 * np.pi * 440.0 * t + 0.7)
        + 0.15 * np.sin(2 * np.pi * 880.0 * t + 1.3)
    )
    komprimiert = np.tanh(5.0 * signal) * 0.25  # Limiter-Kennlinie, kein Clipping an ±1
    sig = rechteck_signatur(komprimiert)
    assert sig is not None
    assert sig["crest"] < 2.0 and sig["frac"] > FRAC_GRENZE, "Fixture bildet Kompressions-Material nicht ab"
    assert sig["decke"] < DECKE_GRENZE
    assert not ist_zerstoert(sig), "Kompressions-Material darf nicht als Rechteck zählen"
    # Der echte Cast-Bug (Decke ≈ 1) bleibt zerstört.
    bug = _rechteck(signal)
    assert ist_zerstoert(rechteck_signatur(bug))


def test_teile_versuch_an_der_luecke() -> None:
    a, b = _musik(1), _musik(2)
    voll = np.concatenate([a, np.zeros(int(0.8 * SR)), b])[:, None]
    teile = teile_versuch(voll, SR)
    assert teile is not None
    assert teile[0].shape[0] == a.shape[0] and teile[1].shape[0] == b.shape[0]
    assert teile_versuch(a[:, None], SR) is None


def test_sitzung_ordnet_zerstoerte_seite_zu(tmp_path: Path) -> None:
    sitzung = tmp_path / "sitzung_x"
    (sitzung / "versiegelt").mkdir(parents=True)
    (sitzung / "cache").mkdir()
    gesund, kaputt = _musik(3), _rechteck(_musik(4))
    luecke = np.zeros(int(0.8 * SR))
    sf.write(str(sitzung / "cache" / "t001.wav"), np.concatenate([kaputt, luecke, gesund]), SR, subtype="PCM_24")
    sf.write(str(sitzung / "cache" / "t002.wav"), np.concatenate([gesund, luecke, gesund]), SR, subtype="PCM_24")
    versuche = {
        "t001": {"art": "paar", "block": "w", "erstes": "kandidat"},
        "t002": {"art": "paar", "block": "w", "erstes": "bestand"},
        "t003": {"art": "paar", "block": "w", "erstes": "bestand"},
    }
    (sitzung / "versiegelt" / "schluessel.json").write_text(
        json.dumps({"sitzung_id": "abc", "versuche": versuche}), encoding="utf-8"
    )
    befund = pruefe_sitzung(sitzung)["bloecke"]["w"]
    assert (befund["n"], befund["gesund"], befund["zerstoert"], befund["unbelegt"]) == (3, 1, 1, 1)
    assert befund["versuche_zerstoert"][0]["seiten"] == ["kandidat"]
    assert main(["--sitzung", str(sitzung), "--json", str(tmp_path / "out.json")]) == 3
    assert json.loads((tmp_path / "out.json").read_text())["schema"] == "aurik.stimuli_gesundheit/3"


def test_sitzung_pegel_loch_nur_fuer_witness_fail_closed(tmp_path: Path) -> None:
    """Befund 2026-12-16 (b50c8cd3280c): Witness-Kandidaten mit Musik-Aussetzer sind kein Flag-Vergleich."""
    sitzung = tmp_path / "sitzung_y"
    (sitzung / "versiegelt").mkdir(parents=True)
    (sitzung / "cache").mkdir()
    bestand = _musik(5)
    kandidat = 0.5 * bestand  # getrennt normiert: globaler Versatz ist kein Loch
    kandidat[SR // 2 : SR] *= 10 ** (-20.0 / 20.0)
    luecke = np.zeros(int(0.8 * SR))
    for tid in ("t001", "t002"):
        sf.write(str(sitzung / "cache" / f"{tid}.wav"), np.concatenate([bestand, luecke, kandidat]), SR, "PCM_24")
    sf.write(str(sitzung / "cache" / "t003.wav"), np.concatenate([bestand, luecke, 0.5 * bestand]), SR, "PCM_24")
    versuche = {
        "t001": {"art": "paar", "block": "witness_wow", "erstes": "bestand"},
        "t002": {"art": "paar", "block": "dereverb", "erstes": "bestand"},
        "t003": {"art": "paar", "block": "witness_hum", "erstes": "bestand"},
    }
    (sitzung / "versiegelt" / "schluessel.json").write_text(
        json.dumps({"sitzung_id": "def", "versuche": versuche}), encoding="utf-8"
    )
    bloecke = pruefe_sitzung(sitzung)["bloecke"]
    wow = bloecke["witness_wow"]["versuche_pegel_loch"]
    assert len(wow) == 1 and wow[0]["fail_closed"] is True and wow[0]["loch_db"] == pytest.approx(-20.0, abs=1.0)
    assert bloecke["dereverb"]["versuche_pegel_loch"][0]["fail_closed"] is False  # report-only
    assert bloecke["witness_hum"]["pegel_loch"] == 0
    assert main(["--sitzung", str(sitzung)]) == 3
    assert pegel_loch_db(bestand[:, None], 0.5 * bestand[:, None], SR) == pytest.approx(0.0, abs=0.1)
    assert hat_pegel_loch(None) is False


# ── Schmalband-Arm (D-K3-113 Folge-Schritt ②, kalibriert 2026-12-19) ──


def test_schmalband_buzz_wird_erkannt() -> None:
    """Injizierter stationärer Ton im Delta ohne Bestand-Gegenstück flaggt — auch leise."""
    bestand = _musik(7, n=SR * 6)
    t = np.arange(bestand.shape[0]) / SR
    for db in (-32.0, -40.0):
        buzz = (10 ** (db / 20.0)) * np.sin(2 * np.pi * 180.0 * t)
        artef = schmalband_artefakt(bestand, bestand + buzz, SR)
        assert artef is not None
        assert artef["f_anteil"] >= SCHMALBAND_STATIONAER, artef
        assert artef["s_med"] >= SCHMALBAND_DOMINANZ, artef
        assert artef["bestand_anteil"] <= 0.10, artef
        assert hat_schmalband_artefakt(artef)


def test_schmalband_gesundes_musikpaar_flaggt_nicht() -> None:
    """Verschiedene Musik = kein stationärer Einzel-Bin im Delta (Kalibrier-Nullfall)."""
    bestand = _musik(7, n=SR * 6)
    kandidat = _musik(8, n=SR * 6)
    artef = schmalband_artefakt(bestand, kandidat, SR)
    assert not hat_schmalband_artefakt(artef)


def test_schmalband_hum_entfernung_ist_kein_artefakt() -> None:
    """Delta = entferntes Bestand-Gegenstück (Hum) ⇒ legitim, kein Artefakt."""
    bestand = _musik(7, n=SR * 6)
    t = np.arange(bestand.shape[0]) / SR
    hum = (10 ** (-26.0 / 20.0)) * np.sin(2 * np.pi * 50.0 * t)
    artef = schmalband_artefakt(bestand + hum, bestand, SR)
    assert artef is not None and artef["f_anteil"] >= SCHMALBAND_STATIONAER, artef
    assert not hat_schmalband_artefakt(artef), "Bestand-Gegenstück muss den Arm unterdrücken"


def test_schmalband_durchreichung_kein_befund() -> None:
    """Kandidat == Bestand: Delta ist Stille ⇒ kein Fenster messbar, kein Befund."""
    bestand = _musik(7, n=SR * 6)
    assert schmalband_artefakt(bestand, bestand, SR) is None
    assert hat_schmalband_artefakt(None) is False


def test_dateien_modus_gesund_exit_0(tmp_path: Path) -> None:
    """Regression: --dateien-Modus mit gesunden Dateien darf nicht an n_schmalband scheitern (Bug 2026-12-19)."""
    p = tmp_path / "gesund.wav"
    sf.write(str(p), _musik(11), SR, subtype="PCM_24")
    assert main(["--dateien", str(p)]) == 0
    kaputt = tmp_path / "kaputt.wav"
    sf.write(str(kaputt), _rechteck(_musik(12)), SR, subtype="PCM_24")
    assert main(["--dateien", str(kaputt)]) == 3


def test_sitzung_schmalband_nur_fuer_witness_fail_closed(tmp_path: Path) -> None:
    """D-K3-180-Muster: Schmalband-Artefakt sperrt witness_*-Paare, sonst report-only."""
    sitzung = tmp_path / "sitzung_z"
    (sitzung / "versiegelt").mkdir(parents=True)
    (sitzung / "cache").mkdir()
    bestand = _musik(5)
    t = np.arange(bestand.shape[0]) / SR
    buzz = (10 ** (-32.0 / 20.0)) * np.sin(2 * np.pi * 180.0 * t)
    luecke = np.zeros(int(0.8 * SR))
    for tid in ("t001", "t002", "t003"):
        sf.write(str(sitzung / "cache" / f"{tid}.wav"), np.concatenate([bestand, luecke, bestand + buzz]), SR, "PCM_24")
    versuche = {
        "t001": {"art": "paar", "block": "witness_wow", "erstes": "bestand"},
        "t002": {"art": "paar", "block": "dereverb", "erstes": "bestand"},
        "t003": {"art": "paar", "block": "witness_hum", "erstes": "bestand"},
    }
    (sitzung / "versiegelt" / "schluessel.json").write_text(
        json.dumps({"sitzung_id": "ghi", "versuche": versuche}), encoding="utf-8"
    )
    bloecke = pruefe_sitzung(sitzung)["bloecke"]
    wow = bloecke["witness_wow"]["versuche_schmalband"]
    assert len(wow) == 1 and wow[0]["fail_closed"] is True
    assert wow[0]["artefakt"]["s_med"] >= SCHMALBAND_DOMINANZ
    assert bloecke["dereverb"]["versuche_schmalband"][0]["fail_closed"] is False  # report-only
    assert bloecke["witness_hum"]["schmalband"] == 1
    assert main(["--sitzung", str(sitzung)]) == 3
