"""Stimuli-Gesundheitsprüfung (D-K3-180, SOTA_DEFICIT_REGISTER.md): Rechteck-Signatur und Sitzungs-Zuordnung."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.pruefe_stimuli_gesundheit import (
    ist_uebersteuert,
    ist_zerstoert,
    main,
    pruefe_sitzung,
    rechteck_signatur,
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
    assert json.loads((tmp_path / "out.json").read_text())["schema"] == "aurik.stimuli_gesundheit/1"
