"""Tests für die Flag-Freigabe-Kette (Pfeiler 1: Verdikt → Flag-Flip → Commit)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.flag_freigabe import (
    buche_register,
    finde_register_zeile,
    flippe_flag,
    gleiche_tests_an,
    verdikt_ok,
)

_REG = (
    "# Register\n"
    "| ID | Artefakt | Klasse | Domäne | Evidenz | Status | Blocker | Beleg |\n"
    "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
    "| D-K4-1 | `x.py` | K4 | Musik | 4/4 | in-arbeit | Flag | use_aspade_declipper offen |\n"
    "| D-K4-2 | `y.py` | K4 | Musik | 4/4 | in-arbeit | Flag | use_tf_gridnet_quality offen |\n"
)


def test_verdikt_ok_fit_json() -> None:
    ok, grund = verdikt_ok(
        {
            "verdict": "HOERBAR_BELEGT",
            "pooled": {"above_chance_ci95": True, "trials_sufficient": True, "trials": 24},
        }
    )
    assert ok and "HOERBAR_BELEGT" in grund
    ok2, g2 = verdikt_ok({"verdict": "ZU_WENIGE_TRIALS", "pooled": {"trials_sufficient": False}})
    assert not ok2 and "kein Beleg" in g2
    ok3, _ = verdikt_ok(
        {
            "verdict": "HOERBAR_BELEGT",
            "pooled": {"above_chance_ci95": False, "trials_sufficient": True},
        }
    )
    assert not ok3, "CI unter Zufallspegel ist kein Beleg"


def test_verdikt_ok_ab_stats_und_unbekannt() -> None:
    ok, grund = verdikt_ok(
        {
            "schema": "aurik.ab_stats/1",
            "signifikant": True,
            "siege_a": 15,
            "siege_b": 5,
            "p_wert_vorzeichen_test": 0.041389,
        },
        kandidat_seite="A",
    )
    assert ok and "signifikant" in grund
    ok2, _ = verdikt_ok(
        {"schema": "aurik.ab_stats/1", "signifikant": False, "siege_a": 6, "siege_b": 4}, kandidat_seite="A"
    )
    assert not ok2
    ok3, g3 = verdikt_ok({"irgendwas": 1})
    assert not ok3 and "unbekannt" in g3


def test_ab_stats_1_ohne_richtung_ist_nicht_buchbar() -> None:
    """Befund 2026-11-22: /1 wurde richtungsblind akzeptiert (siege_a=15 > siege_b=5 reichte)."""
    daten = {"schema": "aurik.ab_stats/1", "signifikant": True, "siege_a": 15, "siege_b": 5}
    ok, grund = verdikt_ok(daten)
    assert not ok and "Richtung" in grund


def test_ab_stats_auf_zerstoerten_stimuli_ist_nie_buchbar() -> None:
    """D-K3-180: ein sonst buchbares Votum verliert seine Gültigkeit mit den Stimuli."""
    daten = {
        "schema": "aurik.ab_stats/2",
        "signifikant": True,
        "siege_kandidat": 6,
        "siege_bestand": 0,
        "p_wert_vorzeichen_test": 0.03125,
    }
    assert verdikt_ok(daten)[0]
    ok, grund = verdikt_ok({**daten, "stimuli_gueltig": False})
    assert not ok and "zerstörten Stimuli" in grund


def test_ab_stats_1_votum_fuer_den_bestand_ist_nie_buchbar() -> None:
    daten = {"schema": "aurik.ab_stats/1", "signifikant": True, "siege_a": 15, "siege_b": 5}
    ok, grund = verdikt_ok(daten, kandidat_seite="B")  # B = Kandidat hat nur 5 von 20
    assert not ok and "kein Vorteil des Kandidaten" in grund
    ok_a, _ = verdikt_ok(daten, kandidat_seite="A")
    assert ok_a


def test_ab_stats_1_seitenangabe_im_beleg_und_widerspruch() -> None:
    mit_seite = {"schema": "aurik.ab_stats/1", "signifikant": True, "siege_a": 3, "siege_b": 12, "kandidat_seite": "B"}
    assert verdikt_ok(mit_seite)[0]
    ok, grund = verdikt_ok(mit_seite, kandidat_seite="A")
    assert not ok and "widerspricht" in grund


def test_ab_stats_2_traegt_die_richtung_explizit() -> None:
    basis = {"schema": "aurik.ab_stats/2", "signifikant": True, "p_wert_vorzeichen_test": 0.03}
    assert verdikt_ok({**basis, "siege_kandidat": 6, "siege_bestand": 0})[0]
    for kandidat, bestand in ((0, 6), (3, 3)):
        ok, grund = verdikt_ok({**basis, "siege_kandidat": kandidat, "siege_bestand": bestand})
        assert not ok and "Kandidat" in grund
    assert not verdikt_ok({**basis, "siege_kandidat": None, "siege_bestand": 0})[0]


@pytest.mark.parametrize(
    ("feld", "wert", "erwartet"),
    [("simuliert", True, "simuliert"), ("gueltig", False, "Validität"), ("vollstaendig", False, "unvollständig")],
)
def test_ab_stats_2_simuliert_ungueltig_unvollstaendig_nie_buchbar(feld: str, wert: object, erwartet: str) -> None:
    daten = {
        "schema": "aurik.ab_stats/2",
        "signifikant": True,
        "siege_kandidat": 6,
        "siege_bestand": 0,
        feld: wert,
    }
    ok, grund = verdikt_ok(daten)
    assert not ok and erwartet in grund


def test_register_buchung_behaelt_8_zellen() -> None:
    ziel = finde_register_zeile(_REG, "use_aspade_declipper")
    assert ziel is not None and "D-K4-1" in ziel[1]
    assert finde_register_zeile(_REG, "use_unbekannt") is None
    neu = buche_register(_REG, "use_aspade_declipper", Path("docs/a.json"), Path("docs/b.md"))
    zeilen = [z for z in neu.splitlines() if z.startswith("| D-K4-1")]
    assert len(zeilen) == 1
    cells = zeilen[0].strip().strip("|").split("|")
    assert len(cells) == 8, "8 Zellen bleiben 8 Zellen"
    assert cells[5].strip() == "geschlossen"
    assert "docs/a.json" in cells[7] and "docs/b.md" in cells[7]
    assert "use_tf_gridnet_quality offen" in neu, "andere Zeilen bleiben unberührt"


def test_register_buchung_ambiguitaet_abgelehnt() -> None:
    doppelt = _REG.replace("| in-arbeit |", "| offen |")
    assert finde_register_zeile(doppelt, "use_aspade_declipper") is not None
    try:
        buche_register(
            doppelt + "| D-K4-9 | `z.py` | K4 | Musik | 1/1 | in-arbeit | F | use_aspade_declipper x |",
            "use_aspade_declipper",
            Path("a"),
            Path("b"),
        )
    except ValueError as exc:
        assert "eindeutige" in str(exc)
    else:
        raise AssertionError("Doppelbelegung muß abgelehnt werden")


def test_flag_flip_und_test_angleichung() -> None:
    flags = "use_x: bool = False  # Alt-Kommentar\nuse_y: bool = True  # bleibt\n"
    neu = flippe_flag(flags, "use_x", "fit.json")
    assert "use_x: bool = True" in neu
    assert "Alt-Kommentar" in neu and "AKTIV nach Hör-Sign-off" in neu and "fit.json" in neu
    assert "use_y: bool = True" in neu
    try:
        flippe_flag(neu, "use_x", "fit.json")
    except ValueError as exc:
        assert "nicht gefunden" in str(exc)
    else:
        raise AssertionError("zweiter Flip muß abgelehnt werden")
    t = "assert flags.use_x is False, 'gated'\nassert mmf.use_x is False\nassert other.use_z is False\n"
    nt, n = gleiche_tests_an(t, "use_x")
    assert n == 2
    assert "flags.use_x is True" in nt and "mmf.use_x is True" in nt
    assert "other.use_z is False" in nt, "fremde Flags bleiben unangetastet"


def test_objektivbeschluss_validierung(tmp_path: Path) -> None:
    from scripts.flag_freigabe import objektivbeschluss_ok

    messung = tmp_path / "messung.json"
    messung.write_text("{}", encoding="utf-8")
    gueltig = {
        "schema": "aurik.objektivbeschluss/1",
        "flag": "use_x",
        "referenz_songs": 3,
        "never_worsen": True,
        "signifikant": True,
        "defekt_fallbacks": 0,
        "blind_ausgewertet": True,
        "messung": str(messung),
        "zielmetrik": {"name": "G-2"},
    }
    ok, grund = objektivbeschluss_ok(gueltig, "use_x")
    assert ok and "G-2" in grund and "Vorbehalt" in grund

    for feld, wert in (
        ("referenz_songs", 2),
        ("never_worsen", False),
        ("signifikant", False),
        ("defekt_fallbacks", 1),
        ("blind_ausgewertet", False),
        ("schema", "falsch"),
        ("flag", "use_y"),
    ):
        kaputt = dict(gueltig)
        kaputt[feld] = wert
        ok2, grund2 = objektivbeschluss_ok(kaputt, "use_x")
        assert not ok2, f"{feld}={wert} muss abgelehnt werden"
        assert grund2

    ohne = dict(gueltig)
    ohne["messung"] = str(tmp_path / "fehlt.json")
    ok3, grund3 = objektivbeschluss_ok(ohne, "use_x")
    assert not ok3 and "fehlt" in grund3, "Provenienz-Pflicht"


def test_buchung_mit_objektivbeschluss_text() -> None:
    from scripts.flag_freigabe import buche_register, flippe_flag

    zeile = "| D-K4-1 | `x.py` | K4 | Musik | 4/4 | in-arbeit | F | use_x |"
    reg = (
        "# R\n| ID | Artefakt | Klasse | Domäne | Evidenz | Status | Blocker | Beleg |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        + zeile
        + "\n"
    )
    neu = buche_register(
        reg, "use_x", Path("docs/a.json"), Path("docs/b.json"), verfahren="Objektivbeschluss B3, Hör-Vorbehalt"
    )
    assert "Objektivbeschluss B3" in neu and "Hör-Vorbehalt" in neu
    flags = "use_x: bool = False  # Alt\n"
    geflippt = flippe_flag(flags, "use_x", "fit.json", verfahren="Objektivbeschluss B3, Hör-Vorbehalt")
    assert "AKTIV nach Objektivbeschluss B3" in geflippt


# --- Gebundene Hörverdikte (2026-12-14): Flag-Flip nur mit render-gebundenem Hörbeleg ---


def _sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flag: str) -> dict[str, Path]:
    """Register, Flag-Datei und Testbaum als tmp-Kopien — der echte Baum bleibt unberührt."""
    import scripts.flag_freigabe as ff

    reg = tmp_path / "REGISTER.md"
    reg.write_text(
        "# R\n| ID | Artefakt | Klasse | Domäne | Evidenz | Status | Blocker | Beleg |\n"
        "| --- | --- | --- | --- | --- | --- | --- | --- |\n"
        f"| D-K4-1 | `x.py` | K4 | Musik | 4/4 | in-arbeit | Flag | {flag} offen |\n",
        encoding="utf-8",
    )
    flags = tmp_path / "flags.py"
    flags.write_text(f"{flag}: bool = False  # Challenger\n", encoding="utf-8")
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_x.py").write_text(f"assert mmf.{flag} is False\n", encoding="utf-8")
    signoff = tmp_path / "signoff.md"
    signoff.write_text("Sign-off\n", encoding="utf-8")
    monkeypatch.setattr(ff, "REGISTER", reg)
    monkeypatch.setattr(ff, "FLAGS_PY", flags)
    monkeypatch.setattr(ff, "TESTS_DIR", tests)
    return {"reg": reg, "flags": flags, "tests": tests / "test_x.py", "signoff": signoff}


def _unveraendert(pfade: dict[str, Path], flag: str) -> bool:
    return (
        "in-arbeit" in pfade["reg"].read_text(encoding="utf-8")
        and f"{flag}: bool = False" in pfade["flags"].read_text(encoding="utf-8")
        and "is False" in pfade["tests"].read_text(encoding="utf-8")
    )


@pytest.mark.parametrize(
    "verdikt",
    [
        {"verdict": "HOERBAR_BELEGT", "pooled": {"above_chance_ci95": True, "trials_sufficient": True, "trials": 24}},
        {
            "schema": "aurik.ab_stats/2",
            "signifikant": True,
            "siege_kandidat": 10,
            "siege_bestand": 1,
            "simuliert": False,
            "gueltig": True,
            "vollstaendig": True,
        },
    ],
    ids=["fit_json", "ab_stats_2"],
)
def test_main_lehnt_ungebundene_verdikte_ab(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, verdikt: dict) -> None:
    import json

    import scripts.flag_freigabe as ff

    flag = "use_aspade_declipper"
    pfade = _sandbox(tmp_path, monkeypatch, flag)
    monkeypatch.setattr(ff.subprocess, "run", lambda *a, **k: pytest.fail("Nach-Gate/Commit darf nicht laufen"))
    datei = tmp_path / "verdikt.json"
    datei.write_text(json.dumps(verdikt), encoding="utf-8")
    rc = ff.main(["--flag", flag, "--verdikt", str(datei), "--signoff", str(pfade["signoff"])])
    assert rc == 2
    assert _unveraendert(pfade, flag)


@pytest.mark.parametrize(
    ("flag", "erwartet"),
    [
        ("use_tf_gridnet_quality", "Komponentenvergleich"),
        ("use_bigvgan_f3_studio", "Produktionspfad"),
        ("use_unbekannt_xyz", "kein gebundener Hörkanal"),
        ("use_scnet_music", "kein gebundener Hörkanal"),
    ],
)
def test_nicht_buchbare_flags_fail_closed(tmp_path: Path, flag: str, erwartet: str) -> None:
    import json

    from scripts.flag_freigabe import hoerverdikt_buchbar

    datei = tmp_path / "hoerbeleg.json"
    datei.write_text(json.dumps({"schema": "aurik.hoerbeleg/1", "kanal": "m9"}), encoding="utf-8")
    ok, grund = hoerverdikt_buchbar(datei, flag)
    assert not ok and erwartet in grund


def test_hoerbeleg_wird_render_gebunden_geprueft(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    import scripts.perzeptive_schranke as ps
    from scripts.flag_freigabe import hoerverdikt_buchbar

    aufrufe: list[tuple[str, object]] = []

    def _fake(beleg: Path, kanal: str, min_n: int = 6, *, render_spec: object = None) -> tuple[bool, str]:
        aufrufe.append((kanal, render_spec))
        return True, "bestanden"

    monkeypatch.setattr(ps, "pruefe_hoerbeleg", _fake)
    datei = tmp_path / "hoerbeleg_clicks.json"
    datei.write_text(json.dumps({"schema": "aurik.hoerbeleg/1", "kanal": "clicks"}), encoding="utf-8")
    ok, _ = hoerverdikt_buchbar(datei, "use_witness_kopf_clicks")
    assert ok
    kanal, spec = aufrufe[-1]
    assert kanal == "clicks" and spec is not None
    assert spec.parameters["flag"] == "use_witness_kopf_clicks" and spec.parameters["stage"] == "phase_07"
    ok2, _ = hoerverdikt_buchbar(datei, "use_aspade_declipper")
    assert ok2 and aufrufe[-1][0] == "declip"
    assert aufrufe[-1][1].parameters["flag"] == "use_aspade_declipper"


def test_hoerbeleg_ohne_gegenprobe_oder_fremder_kanal_abgelehnt(tmp_path: Path) -> None:
    import json

    from scripts.flag_freigabe import hoerverdikt_buchbar

    datei = tmp_path / "hoerbeleg.json"
    datei.write_text(
        json.dumps(
            {"schema": "aurik.hoerbeleg/1", "kanal": "clicks", "n": 8, "signifikant": True, "richtung": "kandidat"}
        ),
        encoding="utf-8",
    )
    ok, grund = hoerverdikt_buchbar(datei, "use_aspade_declipper")
    assert not ok and "Kanal" in grund
    ok2, grund2 = hoerverdikt_buchbar(datei, "use_witness_kopf_clicks")
    assert not ok2 and "Gegenprobe" in grund2


def test_main_commit_staged_explizit_mit_abnahme_tier(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    import scripts.flag_freigabe as ff
    import scripts.perzeptive_schranke as ps

    flag = "use_aspade_declipper"
    pfade = _sandbox(tmp_path, monkeypatch, flag)
    monkeypatch.setattr(ps, "pruefe_hoerbeleg", lambda *a, **k: (True, "bestanden"))
    aufrufe: list[list[str]] = []

    class _R:
        returncode = 0

    def _run(cmd: list[str], **_: object) -> _R:
        aufrufe.append([str(c) for c in cmd])
        return _R()

    monkeypatch.setattr(ff.subprocess, "run", _run)
    beleg = tmp_path / "hoerbeleg_declip.json"
    beleg.write_text(json.dumps({"schema": "aurik.hoerbeleg/1", "kanal": "declip"}), encoding="utf-8")
    basis = ["--flag", flag, "--verdikt", str(beleg), "--signoff", str(pfade["signoff"]), "--commit"]
    assert ff.main(basis) == 2, "--commit ohne System-Abnahme-Beleg ist unzulässig"
    assert _unveraendert(pfade, flag)

    system = tmp_path / "system_abnahme.json"
    system.write_text("{}", encoding="utf-8")
    assert ff.main([*basis, "--system-abnahme", str(system)]) == 0
    assert f"{flag}: bool = True" in pfade["flags"].read_text(encoding="utf-8")
    add = next(c for c in aufrufe if c[:2] == ["git", "add"])
    assert "-A" not in add and str(pfade["flags"]) in add and str(pfade["reg"]) in add and str(pfade["tests"]) in add
    commit = next(c for c in aufrufe if c[:2] == ["git", "commit"])
    text = "\n".join(commit)
    assert "Abnahme-Tier: 1" in text and f"System-Abnahme: {system}" in text
