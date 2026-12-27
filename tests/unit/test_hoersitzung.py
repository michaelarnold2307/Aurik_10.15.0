"""Tests für scripts/hoersitzung.py — die unterbrechungsfreie, verblindete Hörsitzung.

Alle Pakete entstehen synthetisch in ``tmp_path`` im Layout der echten Pakete. Der
„Orakel-Hörer“ ist ein reines Testwerkzeug: Er liest den versiegelten Schlüssel, läuft nur
in ``tmp_path``-Sitzungen und erzeugt nie einen Beleg im Repository.
"""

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

from scripts import hoersitzung as hs
from scripts.flag_freigabe import verdikt_ok

SR = 16000
DAUER_S = 6.0


# ── synthetische Pakete ──────────────────────────────────────────────────────


def _ton(seed: int, dauer: float = DAUER_S, klick: bool = False) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * dauer)) / SR
    x = (
        0.3 * np.sin(2 * np.pi * (220 + 7 * seed) * t)
        + 0.1 * np.sin(2 * np.pi * 3100 * t)
        + 0.02 * rng.standard_normal(t.size)
    )
    if klick:
        x[::4000] += 0.6
    return np.clip(x, -1, 1).astype(np.float32)


def _wav(pfad: Path, x: np.ndarray) -> Path:
    pfad.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(pfad), x, SR, subtype="PCM_24")
    return pfad


def _baue_pakete(proben: Path) -> Path:
    # C4/M5: manifest.json, A = Bestand, B = Kandidat (absolute Pfade wie im echten Paket)
    sets: dict[str, dict] = {}
    for name in ("c4_vocos", "m5_rekonstruktion"):
        eintraege = []
        for i in range(6):
            a = _wav(proben / name / f"s{i}__A.wav", _ton(10 + i, klick=True))
            b = _wav(proben / name / f"s{i}__B.wav", _ton(10 + i))
            eintraege.append({"stamm": f"{name}-{i}", "a": str(a), "b": str(b)})
        sets[name] = {"entscheidung": f"Entscheidung {name}", "proben": eintraege}
    (proben / "manifest.json").write_text(json.dumps({"sets": sets}), encoding="utf-8")

    # Declip: Schlüssel je Titel („A=flag_an“ → A ist Kandidat)
    declip = proben / "declip_produktionspfad"
    key = {}
    for i, zuordnung in enumerate(("A=flag_aus", "A=flag_an", "A=flag_aus")):
        stamm = f"Titel_{i}"
        a_ist_kandidat = zuordnung == "A=flag_an"
        _wav(declip / f"{stamm}_A.wav", _ton(40 + i) if a_ist_kandidat else _ton(40 + i, klick=True))
        _wav(declip / f"{stamm}_B.wav", _ton(40 + i, klick=True) if a_ist_kandidat else _ton(40 + i))
        key[stamm] = zuordnung
    (declip / "schluessel.json").write_text(json.dumps(key), encoding="utf-8")

    # Stereo: Schlüssel je Datei
    stereo = proben / "stereo_sinnbeweis"
    key = {}
    for i, (ka, kb) in enumerate((("restauriert", "schaden"), ("schaden", "restauriert"), ("restauriert", "schaden"))):
        stamm = f"Stereo {i}"
        _wav(stereo / f"{stamm}_A.wav", _ton(60 + i) if ka == "restauriert" else _ton(60 + i, klick=True))
        _wav(stereo / f"{stamm}_B.wav", _ton(60 + i) if kb == "restauriert" else _ton(60 + i, klick=True))
        key[f"{stamm}_A.wav"], key[f"{stamm}_B.wav"] = ka, kb
    (stereo / "schluessel.json").write_text(json.dumps(key), encoding="utf-8")

    # Witness: A = Schaden (Bestand), B = repariert (Kandidat); 2,5-s-Clips
    for klasse, n in (("clicks", 6), ("jitter_artifacts", 1)):
        ordner = proben / "witness_kopf" / klasse
        zeilen = []
        for i in range(1, n + 1):
            a = _wav(ordner / f"probe{i:02d}_a.wav", _ton(80 + i, 2.5, klick=True))
            b = _wav(ordner / f"probe{i:02d}_b.wav", _ton(80 + i, 2.5))
            zeilen.append(json.dumps({"probe": i, "a": str(a), "b": str(b), "titel": f"{klasse}-{i}"}))
        (ordner / "manifest.jsonl").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return proben


@pytest.fixture
def proben(tmp_path: Path) -> Path:
    return _baue_pakete(tmp_path / "proben")


def _plan(proben: Path, ziel: Path, **kw) -> dict:
    return hs.baue_plan(proben, ziel, **kw)


def _lade(ziel: Path) -> tuple[dict, dict]:
    plan = json.loads((ziel / "plan.json").read_text(encoding="utf-8"))
    key = json.loads((ziel / "versiegelt" / "schluessel.json").read_text(encoding="utf-8"))
    return plan, key


class Orakel:
    """Test-Hörer: urteilt nach dem versiegelten Schlüssel (nie im Produktionspfad)."""

    def __init__(self, ziel: Path, modus: str = "kandidat") -> None:
        self.key = json.loads((ziel / "versiegelt" / "schluessel.json").read_text(encoding="utf-8"))["versuche"]
        self.modus = modus
        self.aktuell = ""

    def spiele(self, pfad: Path) -> bool:
        self.aktuell = Path(pfad).stem
        return True

    def taste(self) -> str:
        e = self.key.get(self.aktuell)
        if e is None:  # Kalibrierung bzw. Runden-Pause: beliebige Taste
            return "x"
        if self.modus == "rate1":
            return "1"
        if e["art"] == "identisch":
            return "="
        if e["art"] == "anker":
            return "1" if e["erstes"] == "original" else "2"
        if self.modus == "rate1":
            return "1"
        if self.modus == "gleich":
            return "="
        wunsch_kandidat = self.modus == "kandidat"
        return "1" if (e["erstes"] == "kandidat") == wunsch_kandidat else "2"


def _hoere(ziel: Path, hoerer: str, modus: str = "kandidat") -> dict:
    o = Orakel(ziel, modus)
    return hs.hoeren(ziel, hoerer, spiele_fn=o.spiele, taste_fn=o.taste, ausgabe=lambda _t: None)


# ── Statistik ────────────────────────────────────────────────────────────────


def test_vorzeichentest_und_machbarkeit() -> None:
    assert hs.vorzeichentest_p(6, 6) == pytest.approx(0.03125)
    assert hs.vorzeichentest_p(3, 3) == pytest.approx(0.25)
    assert hs.vorzeichentest_p(5, 6) == pytest.approx(0.21875)
    assert hs.vorzeichentest_p(0, 0) == 1.0
    assert hs.p_minimal(3) == pytest.approx(0.25)
    assert hs.n_fuer_signifikanz() == 6
    assert hs.p_minimal(5) >= 0.05 > hs.p_minimal(6)


# ── Pakete laden / Auflösung Bestand vs. Kandidat ────────────────────────────


def test_pakete_werden_auf_bestand_und_kandidat_aufgeloest(proben: Path) -> None:
    bloecke = {b.id: b for b in hs.lade_bloecke(proben)}
    assert set(bloecke) == {
        "declip",
        "witness_clicks",
        "witness_jitter_artifacts",
        "stereo",
        "c4_vocos",
        "m5_rekonstruktion",
    }
    declip = {p.titel: p for p in bloecke["declip"].paare}
    assert declip["Titel_1"].kandidat.name == "Titel_1_A.wav"  # A=flag_an
    assert declip["Titel_0"].kandidat.name == "Titel_0_B.wav"  # A=flag_aus
    stereo = {p.titel: p for p in bloecke["stereo"].paare}
    assert stereo["Stereo 0"].kandidat.name == "Stereo 0_A.wav"
    assert stereo["Stereo 1"].kandidat.name == "Stereo 1_B.wav"
    w = bloecke["witness_clicks"].paare[0]
    assert w.bestand.name.endswith("_a.wav") and w.kandidat.name.endswith("_b.wav")
    assert bloecke["witness_clicks"].flag == "use_witness_kopf_clicks"
    assert bloecke["declip"].flag == "use_aspade_declipper"
    c4 = bloecke["c4_vocos"].paare[0]
    assert c4.bestand.name.endswith("__A.wav") and c4.kandidat.name.endswith("__B.wav")


def test_widerspruechlicher_schluessel_wird_abgelehnt(proben: Path) -> None:
    schluessel = proben / "stereo_sinnbeweis" / "schluessel.json"
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    key["Stereo 0_B.wav"] = "restauriert"  # beide „restauriert“
    schluessel.write_text(json.dumps(key), encoding="utf-8")
    with pytest.raises(ValueError, match="nicht eindeutig"):
        hs.lade_bloecke(proben)


def test_unbekannte_declip_zuordnung_wird_abgelehnt(proben: Path) -> None:
    schluessel = proben / "declip_produktionspfad" / "schluessel.json"
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    key["Titel_0"] = "A=irgendwas"
    schluessel.write_text(json.dumps(key), encoding="utf-8")
    with pytest.raises(ValueError, match="unbekannte Zuordnung"):
        hs.lade_bloecke(proben)


# ── Plan: Machbarkeit, Verblindung, Balance, Pegel, Kontrollen ───────────────


def test_unentscheidbare_bloecke_werden_vor_dem_hoeren_zurueckgestellt(proben: Path, tmp_path: Path) -> None:
    r = _plan(proben, tmp_path / "s")
    zurueck = {z["block"]: z for z in r["zurueckgestellt"]}
    assert set(zurueck) == {"declip", "stereo", "witness_jitter_artifacts"}
    assert zurueck["declip"]["p_minimal"] == pytest.approx(0.25)
    assert zurueck["witness_jitter_artifacts"]["p_minimal"] == pytest.approx(1.0)
    assert set(r["bloecke"]) == {"witness_clicks", "c4_vocos", "m5_rekonstruktion"}
    assert r["machbarkeit"]["declip"]["fehlende_paare"] == 3
    assert r["machbarkeit"]["c4_vocos"]["entscheidbar"] is True


def test_zu_kurze_proben_werden_nicht_zum_hoeren_angeboten(proben: Path, tmp_path: Path) -> None:
    # Befund 2026-11-22: reale Witness-Proben sind 0,05–0,4 s Defektregionen ohne Musik — kein Wohlklang-Urteil möglich.
    for i in range(1, 7):
        for seite, klick in (("a", True), ("b", False)):
            _wav(proben / "witness_kopf" / "clicks" / f"probe{i:02d}_{seite}.wav", _ton(80 + i, 0.1, klick=klick))
    r = _plan(proben, tmp_path / "s")
    z = {x["block"]: x for x in r["zurueckgestellt"]}
    assert "zu kurz" in z["witness_clicks"]["grund"] and "witness_clicks" not in r["bloecke"]
    assert r["machbarkeit"]["witness_clicks"]["hoerbar"] is False
    # auch mit --auch-nicht-entscheidbare bleibt „zu kurz“ ausgeschlossen (Kürze ist kein Statistik-, sondern ein Hörproblem)
    assert "witness_clicks" not in _plan(proben, tmp_path / "s2", mit_nicht_entscheidbaren=True)["bloecke"]


def test_m5_mit_ungefuellter_luecke_wird_ausgeschlossen(proben: Path, tmp_path: Path) -> None:
    # Befund 2026-11-22: der Vocoder-Kandidat ließ die 2-s-Lücke leer (−25…−28 dB) — das Paket prüfte keine Synthese.
    for i in range(6):
        k = _ton(10 + i, 10.0)
        k[4000 * 3 : 4000 * 7] = 0.0  # Lücke (2 s bei 16 kHz = 32000 Samples, mittig)
        n = k.size
        k[n // 2 - SR : n // 2 + SR] = 0.0
        _wav(proben / "m5_rekonstruktion" / f"s{i}__B.wav", k)
    r = _plan(proben, tmp_path / "s", mit_nicht_entscheidbaren=True)
    assert "m5_rekonstruktion" not in r["bloecke"]
    gruende = [a["grund"] for a in r["ausgeschlossen"] if a["block"] == "m5_rekonstruktion"]
    assert len(gruende) == 6 and all("Lücke im Kandidaten nicht gefüllt" in g for g in gruende)


def test_nicht_entscheidbare_koennen_bewusst_mitgehoert_werden(proben: Path, tmp_path: Path) -> None:
    r = _plan(proben, tmp_path / "s", mit_nicht_entscheidbaren=True)
    assert set(r["bloecke"]) == {
        "declip",
        "stereo",
        "witness_clicks",
        "witness_jitter_artifacts",
        "c4_vocos",
        "m5_rekonstruktion",
    }
    assert r["zurueckgestellt"] == []


def test_plan_ist_deterministisch_und_seed_abhaengig(proben: Path, tmp_path: Path) -> None:
    a, b = _plan(proben, tmp_path / "a"), _plan(proben, tmp_path / "b")
    assert a["sitzung_id"] == b["sitzung_id"]
    assert (tmp_path / "a" / "plan.json").read_text() == (tmp_path / "b" / "plan.json").read_text()
    assert _plan(proben, tmp_path / "c", seed=7)["sitzung_id"] != a["sitzung_id"]


def test_oeffentlicher_plan_verraet_nichts(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    text = (ziel / "plan.json").read_text(encoding="utf-8").lower()
    for verboten in (
        "kandidat",
        "bestand",
        "witness",
        "c4_vocos",
        "m5_",
        "declip",
        "stereo",
        "clicks",
        "block",
        "erstes",
    ):
        assert verboten not in text, verboten
    plan, _ = _lade(ziel)
    assert all(set(v) == {"nr", "id", "datei", "dauer_s", "runde", "sha256_audio"} for v in plan["versuche"])


def test_position_ist_je_block_exakt_ausgewogen(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _, key = _lade(ziel)
    je_block: dict[str, list[str]] = {}
    for e in key["versuche"].values():
        if e["art"] == "paar":
            je_block.setdefault(e["block"], []).append(e["erstes"])
    assert set(je_block) == {"witness_clicks", "c4_vocos", "m5_rekonstruktion"}
    for erstes in je_block.values():
        assert erstes.count("kandidat") == erstes.count("bestand") == 3


def test_pegelunterschied_wird_nur_abgeschwaecht(proben: Path, tmp_path: Path) -> None:
    b = _ton(5)
    laut = np.clip(b * 2.0, -1, 1).astype(np.float32)  # +6 dB
    g_b, g_k, status = hs.pegel_gains(b, laut)
    assert status == "kandidat_abgeschwaecht"
    assert g_b == 0.0 and g_k == pytest.approx(-6.0, abs=0.3)
    g_b2, g_k2, status2 = hs.pegel_gains(laut, b)
    assert status2 == "bestand_abgeschwaecht" and g_k2 == 0.0 and g_b2 < 0.0
    assert hs.pegel_gains(b, b * 1.02)[2] == "ausgeglichen"
    assert hs.pegel_gains(np.zeros(100, np.float32), b)[2] == "pegel_nicht_bestimmbar"


def test_gerenderter_versuch_hat_ausgeglichene_pegel(proben: Path, tmp_path: Path) -> None:
    for i in range(6):  # Kandidat durchgehend +6 dB lauter
        k = proben / "c4_vocos" / f"s{i}__B.wav"
        x, _ = sf.read(str(k), dtype="float32")
        sf.write(str(k), np.clip(x * 2.0, -1, 1), SR, subtype="PCM_24")
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    plan, key = _lade(ziel)
    gesehen = 0
    for v in plan["versuche"]:
        e = key["versuche"][v["id"]]
        if e["art"] == "paar" and e["block"] == "c4_vocos":
            assert e["gain_kandidat_db"] == pytest.approx(-6.0, abs=0.4) and e["gain_bestand_db"] == 0.0
            gesehen += 1
    assert gesehen == 6


def test_kontrollen_sind_vorhanden_verteilt_und_nie_zuerst(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    r = _plan(proben, ziel)
    plan, key = _lade(ziel)
    arten = [key["versuche"][v["id"]]["art"] for v in plan["versuche"]]
    assert arten.count("anker") >= hs.KONTROLL_MIN and arten.count("identisch") >= hs.KONTROLL_MIN
    assert r["n_kontrollen"] == arten.count("anker") + arten.count("identisch")
    assert arten[0] == "paar"
    positionen = [i for i, a in enumerate(arten) if a != "paar"]
    assert max(positionen) > len(arten) // 2 and min(positionen) < len(arten) // 2  # über die Sitzung verteilt


def test_anker_ist_dunkler_als_das_original(proben: Path, tmp_path: Path) -> None:
    x, sr = hs._lade_audio(proben / "c4_vocos" / "s0__B.wav")
    anker = hs.anker_tiefpass(x, sr)
    assert anker.shape == x.shape
    ab_5khz = int(len(x) * 5000 / sr)
    hoch = lambda y: float(np.sum(np.abs(np.fft.rfft(y[:, 0])[ab_5khz:]) ** 2))
    assert hoch(anker) < 0.001 * hoch(x)
    with pytest.raises(ValueError):
        hs.anker_tiefpass(x, 6000)


def test_defekte_pakete_werden_mit_grund_ausgewiesen(proben: Path, tmp_path: Path) -> None:
    (proben / "c4_vocos" / "s0__B.wav").unlink()  # fehlt
    _wav(proben / "c4_vocos" / "s1__B.wav", _ton(11, klick=True))  # identisch zu A → kein Unterschied
    sf.write(str(proben / "c4_vocos" / "s2__B.wav"), np.zeros(SR, np.float32), 8000)  # andere Abtastrate
    r = _plan(proben, tmp_path / "s", mit_nicht_entscheidbaren=True)
    gruende = {a["paar"]: a["grund"] for a in r["ausgeschlossen"]}
    assert "Datei fehlt" in gruende["c4_vocos__1"]
    assert "identisch" in gruende["c4_vocos__2"]
    assert "Format verschieden" in gruende["c4_vocos__3"]
    assert r["bloecke"]["c4_vocos"] == 3


def test_ohne_hoerbare_bloecke_wird_laut_abgebrochen(tmp_path: Path) -> None:
    leer = tmp_path / "leer"
    leer.mkdir()
    with pytest.raises(ValueError, match="Keine hörbaren Blöcke"):
        _plan(leer, tmp_path / "s")


def test_runden_respektieren_die_dauergrenze(proben: Path, tmp_path: Path) -> None:
    r = _plan(proben, tmp_path / "s", runde_min=1.0)
    plan, _ = _lade(tmp_path / "s")
    assert r["n_runden"] == plan["n_runden"] > 1
    for runde in range(1, plan["n_runden"] + 1):
        summe = sum(v["dauer_s"] + hs.ANTWORTZEIT_S for v in plan["versuche"] if v["runde"] == runde)
        assert summe <= 60.0 + max(v["dauer_s"] for v in plan["versuche"]) + hs.ANTWORTZEIT_S


# ── Sitzung: Bedienung, Wiederaufnahme, Zurück ───────────────────────────────


def test_session_ausgabe_zeigt_nur_fortschritt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    zeilen: list[str] = []
    o = Orakel(ziel)
    hs.hoeren(ziel, "ich", spiele_fn=o.spiele, taste_fn=o.taste, ausgabe=zeilen.append)
    text = "\n".join(zeilen).lower()
    for verboten in ("kandidat", "bestand", "witness", "c4_vocos", "declip", "stereo", ".wav", "anker"):
        assert verboten not in text, verboten
    assert "Probe 1/" in "\n".join(zeilen)


def test_abbruch_und_wiederaufnahme_verlieren_nichts(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    o = Orakel(ziel)
    zaehler = {"n": 0}

    def taste() -> str:
        if o.aktuell.startswith("t"):
            zaehler["n"] += 1
            if zaehler["n"] > 4:
                return "q"
        return o.taste()

    erst = hs.hoeren(ziel, "ich", spiele_fn=o.spiele, taste_fn=taste, ausgabe=lambda _t: None)
    assert erst["status"] == "abgebrochen" and erst["beantwortet"] == 4
    zweit = _hoere(ziel, "ich")
    assert zweit["abgeschlossen"] and zweit["beantwortet"] == zweit["gesamt"]
    assert hs._lade_antworten(ziel / "antworten" / "ich.jsonl").keys() == {
        v["id"] for v in json.loads((ziel / "plan.json").read_text())["versuche"]
    }
    assert _hoere(ziel, "ich")["status"] == "fertig"  # nichts mehr offen


def test_zurueck_nimmt_die_letzte_antwort_zurueck_und_fragt_erneut(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    o = Orakel(ziel)
    skript = iter(["x", "1", "z", "2"])  # Kalibrierung, antworten, zurück, neu antworten
    gespielt: list[str] = []

    def spiele(pfad: Path) -> bool:
        gespielt.append(Path(pfad).stem)
        return o.spiele(pfad)

    def taste() -> str:
        try:
            return next(skript)
        except StopIteration:
            return "q"

    ergebnis = hs.hoeren(ziel, "ich", spiele_fn=spiele, taste_fn=taste, ausgabe=lambda _t: None)
    assert ergebnis["status"] == "abgebrochen"
    antworten = hs._lade_antworten(ziel / "antworten" / "ich.jsonl")
    assert antworten["t001"]["antwort"] == "2"  # die widerrufene „1“ zählt nicht, gültig ist die neue Antwort
    assert gespielt.count("t001") == 2  # nach „zurück“ erneut gespielt
    zeilen = (ziel / "antworten" / "ich.jsonl").read_text().splitlines()
    assert any(json.loads(z).get("widerrufen") for z in zeilen)


def test_wiederholen_pause_und_ungueltige_tasten(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    o = Orakel(ziel)
    skript = iter(["x", "q"[:0] or "9", "w", "p", "x", "2"])
    gespielt: list[str] = []

    def spiele(pfad: Path) -> bool:
        gespielt.append(Path(pfad).stem)
        return o.spiele(pfad)

    def taste() -> str:
        return next(skript, "q")

    hs.hoeren(ziel, "ich", spiele_fn=spiele, taste_fn=taste, ausgabe=lambda _t: None)
    eintrag = hs._lade_antworten(ziel / "antworten" / "ich.jsonl")["t001"]
    assert eintrag["antwort"] == "2" and eintrag["wiederholungen"] == 1
    assert gespielt.count("t001") == 3  # erstes Spielen, nach „w“, nach „p“; „9“ spielt nicht neu


def test_player_fehler_wird_gemeldet_nicht_verschluckt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    meldungen: list[str] = []
    r = hs.hoeren(ziel, "ich", spiele_fn=lambda _p: False, taste_fn=lambda: "x", ausgabe=meldungen.append)
    assert r["status"] == "player_fehler"


@pytest.mark.parametrize("name", ["", "a b", "../x", "x" * 41, "ä"])
def test_hoerer_kennung_wird_validiert(proben: Path, tmp_path: Path, name: str) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    with pytest.raises(ValueError):
        hs.hoeren(ziel, name, spiele_fn=lambda _p: True, taste_fn=lambda: "q", ausgabe=lambda _t: None)


# ── Auswertung: Richtung, Validität, Vollständigkeit, Schnittstelle zu flag_freigabe ──


def test_signifikanz_ohne_gegenprobe_und_renderbindung_ist_nicht_buchbar(proben: Path, tmp_path: Path) -> None:
    """Befund 2026-12-14: Alt-WAVs ohne Renderziel und ohne Gegenprobe sind kein buchbarer Hörbeleg."""
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "ich", "kandidat")
    erg = hs.auswerten(ziel)
    assert erg["gueltige_hoerer"] == ["ich"] and not erg["simuliert"]
    v = erg["verdikte"]["witness_clicks"]
    assert (v["siege_kandidat"], v["siege_bestand"], v["gleichstaende"]) == (6, 0, 0)
    assert v["p_wert_vorzeichen_test"] == pytest.approx(0.03125) and v["signifikant"] and not v["buchbar"]
    assert v["buchungs_luecken"] and v["buchungs_luecken"][0].startswith("Gegenprobe fehlt")
    assert erg["verdikte"]["c4_vocos"]["buchungs_luecken"] == ["kein Produktionsflag am Hörblock"]
    statistik = json.loads((ziel / "ergebnis" / "hoer_verdikt_witness_clicks.json").read_text())
    assert statistik["schema"] == "aurik.ab_stats/2" and statistik["buchungs_luecken"] == v["buchungs_luecken"]
    assert not list((ziel / "ergebnis").glob("signoff_entwurf_*.md"))
    bericht = (ziel / "ergebnis" / "bericht.md").read_text(encoding="utf-8")
    assert "aber nicht buchbar" in bericht and "**witness_clicks**: Gegenprobe fehlt" in bericht


def _gebundenes_set(proben: Path, set_name: str, kanal: str, parameter: dict, seed0: int, n: int = 6) -> list[dict]:
    """Render-gebundenes Set im Layout von ``erstelle_hoerproben.py --gebunden`` (echte Hashes)."""
    from scripts.beleg_identity import pcm_sha256, stable_file_sha256

    target = {"schema": "aurik.hearing_render_target/1", "channel": kanal, "parameters": parameter}
    eintraege = []
    for i in range(n):
        ordner = proben / "gebunden" / set_name / f"paar_{i:03d}"
        quelle = _wav(proben / "quellen" / set_name / f"{set_name}-{i}.wav", _ton(seed0 + i, klick=True))
        bestand = _wav(ordner / "bestand.wav", _ton(seed0 + i, klick=True))
        kandidat = _wav(ordner / "kandidat.wav", _ton(seed0 + i))
        quelle_pcm, _ = sf.read(quelle, dtype="float64")
        receipt = {
            "schema": "aurik.hearing_render/1",
            "execution": "fresh_spawned_interpreter",
            "target": target,
            "source": {
                "path": str(quelle),
                "sha256": stable_file_sha256(quelle),
                "pcm_sha256": pcm_sha256(quelle_pcm, SR),
            },
        }
        for rolle, pfad in (("bestand", bestand), ("kandidat", kandidat)):
            daten, sr = sf.read(pfad, dtype="float64")
            receipt[f"sha256_{rolle}"] = stable_file_sha256(pfad)
            receipt[f"pcm_sha256_{rolle}"] = pcm_sha256(daten, sr)
        (ordner / "render.json").write_text(json.dumps(receipt), encoding="utf-8")
        eintraege.append(
            {"stamm": quelle.stem, "a": str(bestand), "b": str(kandidat), "render_beleg": str(ordner / "render.json")}
        )
    manifest_pfad = proben / "manifest.json"
    manifest = json.loads(manifest_pfad.read_text(encoding="utf-8"))
    manifest["sets"][set_name] = {"entscheidung": f"{kanal}: gebundener Komponentenvergleich", "proben": eintraege}
    manifest_pfad.write_text(json.dumps(manifest), encoding="utf-8")
    return eintraege


_CLICKS_ZIEL = {"class": "clicks", "stage": "phase_07", "flag": "use_witness_kopf_clicks"}


@pytest.fixture
def gebunden(proben: Path) -> Path:
    _gebundenes_set(proben, "clicks", "clicks", _CLICKS_ZIEL, 100)
    _gebundenes_set(proben, "clicks_gegenprobe", "clicks", _CLICKS_ZIEL, 200)
    return proben


def test_gebundene_sets_ersetzen_alt_pakete_mit_dem_flag_des_renderziels(
    gebunden: Path, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("WARNING", logger=hs.logger.name):
        bloecke = {b.id: b for b in hs.lade_bloecke(gebunden)}
    haupt, gegen = bloecke["witness_clicks"], bloecke["witness_clicks_gegenprobe"]
    assert all(p.render_beleg is not None for p in (*haupt.paare, *gegen.paare))
    assert haupt.flag == "use_witness_kopf_clicks" and gegen.flag is None
    assert "--gebunden clicks --gegenprobe" in gegen.nachbau
    assert bloecke["witness_jitter_artifacts"].paare[0].render_beleg is None  # nicht überdeckt: bleibt
    assert "Alt-Paket witness_clicks verworfen" in caplog.text


def test_gebundener_kandidat_mit_gegenprobe_ist_buchbar(gebunden: Path, tmp_path: Path) -> None:
    from scripts.perzeptive_schranke import pruefe_hoerbeleg

    ziel = tmp_path / "s"
    _plan(gebunden, ziel)
    _hoere(ziel, "ich", "kandidat")
    erg = hs.auswerten(ziel)
    v, gp = erg["verdikte"]["witness_clicks"], erg["verdikte"]["witness_clicks_gegenprobe"]
    assert v["buchbar"] and v["buchungs_luecken"] == []
    assert gp["signifikant"] and not gp["buchbar"]
    entwurf = (ziel / "ergebnis" / "signoff_entwurf_witness_clicks.md").read_text(encoding="utf-8")
    assert "hoerbeleg_clicks.json" in entwurf and "--flag use_witness_kopf_clicks" in entwurf
    assert "--system-abnahme" in entwurf and "keine Gesamtketten- und keine Panelfreigabe" in entwurf
    assert not (ziel / "ergebnis" / "signoff_entwurf_witness_clicks_gegenprobe.md").exists()
    ok, status = pruefe_hoerbeleg(ziel / "ergebnis" / "hoerbeleg_clicks.json", "clicks")
    assert ok, status
    bericht = (ziel / "ergebnis" / "bericht.md").read_text(encoding="utf-8")
    assert "- **witness_clicks**:" not in bericht and "- **witness_clicks_gegenprobe**:" not in bericht


def test_renderbindung_mit_fremdem_flag_ist_nicht_buchbar(proben: Path, tmp_path: Path) -> None:
    fremd = {**_CLICKS_ZIEL, "flag": "use_witness_kopf_crackle"}
    _gebundenes_set(proben, "clicks", "clicks", fremd, 100)
    _gebundenes_set(proben, "clicks_gegenprobe", "clicks", fremd, 200)
    bloecke = [b for b in hs.lade_bloecke(proben) if b.id.startswith("witness_clicks")]
    bloecke[0] = hs.Block(bloecke[0].id, bloecke[0].name, "use_witness_kopf_clicks", bloecke[0].paare)
    ziel = tmp_path / "s"
    _plan(proben, ziel, bloecke=bloecke)
    _hoere(ziel, "ich", "kandidat")
    v = hs.auswerten(ziel)["verdikte"]["witness_clicks"]
    assert v["signifikant"] and not v["buchbar"]
    assert v["buchungs_luecken"] == ["Renderziel trägt nicht das Flag use_witness_kopf_clicks"]


@pytest.mark.parametrize("fall", ["gemischt", "ziel", "kanal"])
def test_uneinheitliches_gebundenes_set_wird_abgelehnt(proben: Path, fall: str) -> None:
    eintraege = _gebundenes_set(proben, "clicks", "clicks", _CLICKS_ZIEL, 100)
    manifest_pfad = proben / "manifest.json"
    manifest = json.loads(manifest_pfad.read_text(encoding="utf-8"))
    if fall == "gemischt":
        del manifest["sets"]["clicks"]["proben"][0]["render_beleg"]
    elif fall == "ziel":
        receipt_pfad = Path(eintraege[0]["render_beleg"])
        receipt = json.loads(receipt_pfad.read_text(encoding="utf-8"))
        receipt["target"]["parameters"] = {**_CLICKS_ZIEL, "stage": "phase_08"}
        receipt_pfad.write_text(json.dumps(receipt), encoding="utf-8")
    else:
        manifest["sets"]["crackle"] = manifest["sets"].pop("clicks")
    manifest_pfad.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match={"gemischt": "mischt", "ziel": "weichen", "kanal": "Renderkanal"}[fall]):
        hs.lade_bloecke(proben)


def test_defekter_renderbeleg_schliesst_nur_das_paar_aus(gebunden: Path, tmp_path: Path) -> None:
    receipt_pfad = gebunden / "gebunden" / "clicks" / "paar_000" / "render.json"
    receipt = json.loads(receipt_pfad.read_text(encoding="utf-8"))
    receipt["pcm_sha256_kandidat"] = "0" * 64
    receipt_pfad.write_text(json.dumps(receipt), encoding="utf-8")
    r = _plan(gebunden, tmp_path / "s")
    grund = next(a["grund"] for a in r["ausgeschlossen"] if a["block"] == "witness_clicks")
    assert grund.startswith("Renderbindung ungültig: Render-Audio verändert")
    assert "witness_clicks_gegenprobe" in r["bloecke"]


@pytest.mark.parametrize(
    ("haupt", "gegen", "grund"),
    [
        ("ab", "cd", None),
        ("aa", "cd", "keine unabhängigen Hörpaare"),
        ("ab", "bc", "dieselbe Renderquelle"),
    ],
)
def test_renderbindung_verlangt_unabhaengige_quellen(haupt: str, gegen: str, grund: str | None) -> None:
    from scripts.perzeptive_schranke import renderbindung_luecke

    ziel = {"channel": "clicks", "parameters": {"flag": "use_witness_kopf_clicks"}}

    def arm(quellen: str) -> list[dict]:
        return [{"render_evidence": {"target": ziel, "source": {"pcm_sha256": q * 64}}} for q in quellen]

    luecke = renderbindung_luecke(arm(haupt), arm(gegen), "clicks", flag="use_witness_kopf_clicks")
    if grund is None:
        assert luecke is None
    else:
        assert luecke is not None and grund in luecke


def test_gegenprobe_mit_material_des_hauptblocks_wird_nicht_erzeugt(tmp_path: Path, monkeypatch) -> None:
    from scripts import erstelle_hoerproben as generator

    ausgang = tmp_path / "out"
    ausgang.mkdir()
    manifest = {"sets": {"clicks": {"proben": [{"stamm": "lied-1"}]}}}
    (ausgang / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(generator, "hearing_render_spec", lambda *a, **kw: None)
    monkeypatch.setattr("scripts.beleg_identity.hearing_render_identity", lambda _spec: {})
    with pytest.raises(ValueError, match="verschiedenes Material.*lied-1"):
        generator.erzeuge_gebundene_proben(
            "clicks", [tmp_path / "lied-1.wav", tmp_path / "lied-2.wav"], ausgang, counterprobe=True
        )


def test_votum_fuer_den_bestand_ist_nie_buchbar(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "ich", "bestand")
    erg = hs.auswerten(ziel)
    v = erg["verdikte"]["witness_clicks"]
    assert (v["siege_kandidat"], v["siege_bestand"]) == (0, 6) and v["richtung"] == "bestand"
    assert v["signifikant"] and not v["buchbar"]
    beleg = json.loads((ziel / "ergebnis" / "hoer_verdikt_witness_clicks.json").read_text())
    ok, grund = verdikt_ok(beleg)
    assert not ok and "Kandidat" in grund
    assert "Signifikant **für den Bestand**" in (ziel / "ergebnis" / "bericht.md").read_text(encoding="utf-8")


def test_unaufmerksamer_hoerer_wird_ueber_die_anker_ausgeschlossen(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "rater", "rate1")
    erg = hs.auswerten(ziel)
    assert erg["gueltige_hoerer"] == [] and "rater" in erg["ausgeschlossene_hoerer"]
    v = erg["verdikte"]["witness_clicks"]
    assert v["gueltig"] is False and v["buchbar"] is False
    assert not verdikt_ok(json.loads((ziel / "ergebnis" / "hoer_verdikt_witness_clicks.json").read_text()))[0]


def test_gleichstaende_verbessern_nichts(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "ich", "gleich")
    v = hs.auswerten(ziel)["verdikte"]["witness_clicks"]
    assert (v["siege_kandidat"], v["siege_bestand"], v["gleichstaende"]) == (0, 0, 6)
    assert v["richtung"] == "unentschieden" and not v["signifikant"] and not v["buchbar"]


def test_unvollstaendige_sitzung_ist_nicht_buchbar(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    o = Orakel(ziel)
    n = {"n": 0}

    def taste() -> str:
        if o.aktuell.startswith("t"):
            n["n"] += 1
            if n["n"] > 20:
                return "q"
        return o.taste()

    hs.hoeren(ziel, "ich", spiele_fn=o.spiele, taste_fn=taste, ausgabe=lambda _t: None)
    erg = hs.auswerten(ziel)
    unvollstaendig = [b for b, v in erg["verdikte"].items() if not v["vollstaendig"]]
    assert unvollstaendig  # mindestens ein Block ist nicht komplett beurteilt
    assert all(not erg["verdikte"][b]["buchbar"] for b in unvollstaendig)


def test_mehrere_hoerer_zaehlen_je_paar_per_mehrheit(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "eins", "kandidat")
    _hoere(ziel, "zwei", "bestand")
    v = hs.auswerten(ziel)["verdikte"]["witness_clicks"]
    assert v["hoerer"] == ["eins", "zwei"]
    assert (v["siege_kandidat"], v["siege_bestand"], v["gleichstaende"]) == (0, 0, 6)  # je Paar Patt → Gleichstand
    assert not v["signifikant"]


def test_simulierter_lauf_ist_nie_buchbar(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel, simuliert=True)
    _hoere(ziel, "ich", "kandidat")
    erg = hs.auswerten(ziel)
    assert erg["simuliert"] and not erg["verdikte"]["witness_clicks"]["buchbar"]
    beleg = json.loads((ziel / "ergebnis" / "hoer_verdikt_witness_clicks.json").read_text())
    ok, grund = verdikt_ok(beleg)
    assert not ok and "simuliert" in grund
    assert "SIMULIERTER LAUF" in (ziel / "ergebnis" / "bericht.md").read_text(encoding="utf-8")


def test_manipulierter_plan_wird_bei_der_auswertung_abgelehnt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    plan = json.loads((ziel / "plan.json").read_text())
    plan["plan_sha256"] = "0" * 64
    (ziel / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    with pytest.raises(ValueError, match="plan_sha256"):
        hs.auswerten(ziel)


def test_geaenderte_zuordnung_trotz_gleichem_hash_wird_abgelehnt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "test")
    _, key = _lade(ziel)
    eintrag = next(e for e in key["versuche"].values() if e["art"] == "paar")
    eintrag["erstes"] = "bestand" if eintrag["erstes"] == "kandidat" else "kandidat"
    (ziel / "versiegelt" / "schluessel.json").write_text(json.dumps(key), encoding="utf-8")
    with pytest.raises(ValueError, match="plan_sha256"):
        hs.auswerten(ziel)


def test_abgespieltes_audio_ist_an_die_auswertung_gebunden(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "test")
    plan, _ = _lade(ziel)
    pfad = ziel / plan["versuche"][0]["datei"]
    _wav(pfad, _ton(999))
    with pytest.raises(ValueError, match="Audio"):
        hs.auswerten(ziel)


def test_antwort_einer_anderen_sitzung_wird_abgelehnt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "test")
    pfad = ziel / "antworten" / "test.jsonl"
    zeilen = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]
    zeilen[0]["sitzung_id"] = "fremde_sitzung"
    pfad.write_text("\n".join(json.dumps(z) for z in zeilen) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Antwort"):
        hs.auswerten(ziel)


def test_kopierte_audiopaare_sind_keine_unabhaengigen_belege(proben: Path, tmp_path: Path) -> None:
    for i in range(1, 6):
        for seite in ("A", "B"):
            quelle = proben / "c4_vocos" / f"s0__{seite}.wav"
            (proben / "c4_vocos" / f"s{i}__{seite}.wav").write_bytes(quelle.read_bytes())
    r = _plan(proben, tmp_path / "s")
    assert "c4_vocos" not in r["bloecke"]
    assert any("doppelt" in e["grund"] for e in r["ausgeschlossen"])


def test_deklarierte_signifikanz_ohne_rohurteile_ist_kein_beleg(tmp_path: Path) -> None:
    from scripts.perzeptive_schranke import pruefe_hoerbeleg

    daten = {
        "schema": "aurik.hoerbeleg/1",
        "kanal": "clicks",
        "n": 6,
        "kandidat": 4,
        "bestand": 2,
        "signifikant": True,
        "richtung": "kandidat",
    }
    daten["gegenprobe"] = dict(daten)
    pfad = tmp_path / "behauptung.json"
    pfad.write_text(json.dumps(daten), encoding="utf-8")
    assert not pruefe_hoerbeleg(pfad, "clicks")[0]


@pytest.mark.parametrize(
    "fall", ["gueltig", "stimmen", "rohantwort", "simuliert", "gleicher_titel", "modellbindung_fehlt"]
)
def test_hoerbeleg_vom_player_bis_zum_annahme_gate(tmp_path: Path, fall: str) -> None:
    from scripts.beleg_identity import HearingRenderSpec
    from scripts.perzeptive_schranke import pruefe_hoerbeleg

    ziel = tmp_path / "s"
    bloecke = []
    for j, block in enumerate(("witness_clicks", "witness_clicks_gegenprobe")):
        paare = []
        for i in range(6):
            titel = f"Titel-{i}" if fall == "gleicher_titel" else f"Titel-{j}-{i}"
            bestand = _wav(tmp_path / block / f"{i}_a.wav", _ton(10 + 20 * j + i, klick=True))
            kandidat = _wav(tmp_path / block / f"{i}_b.wav", _ton(10 + 20 * j + i))
            paare.append(hs.Paar(block, f"p{i}", titel, bestand, kandidat))
        bloecke.append(hs.Block(block, block, None, paare))
    _plan(tmp_path, ziel, bloecke=bloecke, simuliert=fall == "simuliert")
    _hoere(ziel, "test")
    hs.auswerten(ziel)
    beleg = ziel / "ergebnis" / "hoerbeleg_clicks.json"
    if fall == "stimmen":
        daten = json.loads(beleg.read_text(encoding="utf-8"))
        daten["kandidat"], daten["bestand"] = 5, 1
        beleg.write_text(json.dumps(daten), encoding="utf-8")
    elif fall == "rohantwort":
        _, key = _lade(ziel)
        vid = next(k for k, e in key["versuche"].items() if e["art"] == "paar")
        pfad = ziel / "antworten" / "test.jsonl"
        zeilen = [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines()]
        antwort = next(z for z in zeilen if z["id"] == vid)
        antwort["antwort"] = "2" if antwort["antwort"] == "1" else "1"
        pfad.write_text("\n".join(json.dumps(z) for z in zeilen) + "\n", encoding="utf-8")
    spec = HearingRenderSpec("clicks", "unavailable:unused", {}, {}) if fall == "modellbindung_fehlt" else None
    ok, status = pruefe_hoerbeleg(beleg, "clicks", render_spec=spec)
    assert ok is (fall == "gueltig"), status
    if ok:
        assert "keine Modell- oder Panelfreigabe" in status


_SYNTHETIC_MODEL_CACHE: float | None = None


def _synthetic_render(audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict):
    """Nur Test-Signalpfad: der Prozesscache darf kein altes Modell tragen."""
    global _SYNTHETIC_MODEL_CACHE
    if _SYNTHETIC_MODEL_CACHE is None:
        _SYNTHETIC_MODEL_CACHE = float(models["candidate"].read_text(encoding="utf-8"))
    if parameters.get("rewrite_model"):
        models["candidate"].write_text(str(_SYNTHETIC_MODEL_CACHE), encoding="utf-8")
    out = audio.copy()
    out[:: parameters["step"]] *= _SYNTHETIC_MODEL_CACHE
    if parameters.get("randomize"):
        import torch

        out += 0.001 * torch.randn(len(out)).numpy()
    return audio, out


def _synthetic_render_spec(tmp_path: Path):
    import inspect
    import subprocess

    from scripts.beleg_identity import HearingRenderSpec

    root = tmp_path / "code"
    (root / "backend").mkdir(parents=True)
    (root / "backend" / "component.py").write_text("VALUE = 1\n", encoding="utf-8")
    (root / "_aurik_test_render.py").write_text(
        "from pathlib import Path\nimport numpy as np\n_SYNTHETIC_MODEL_CACHE = None\n"
        + inspect.getsource(_synthetic_render),
        encoding="utf-8",
    )
    subprocess.run(["git", "init", "--quiet", str(root)], check=True, capture_output=True)
    model = tmp_path / "model.weights"
    model.write_text("0.25", encoding="utf-8")
    return HearingRenderSpec(
        "clicks",
        "_aurik_test_render:_synthetic_render",
        {"candidate": model},
        {"step": 4000},
        sample_rate=SR,
        root=root,
    )


@pytest.mark.parametrize("change", ["weights", "code", "parameters", "renderer", "audio", "forged_audio"])
def test_renderbindung_erkennt_drift_und_nachtraegliche_etiketten(tmp_path: Path, change: str) -> None:
    from dataclasses import replace

    from scripts.beleg_identity import check_hearing_render, pcm_sha256, stable_file_sha256, write_hearing_render

    spec = _synthetic_render_spec(tmp_path)
    source = _wav(tmp_path / "source.wav", _ton(10, klick=True))
    pair = write_hearing_render(spec, source, tmp_path / "render")
    evidence = json.loads(Path(pair["render_beleg"]).read_text(encoding="utf-8"))
    before, after = Path(pair["a"]), Path(pair["b"])
    if change == "weights":
        spec.models["candidate"].write_text("0.5", encoding="utf-8")
    elif change == "code":
        (spec.root / "backend" / "component.py").write_text("VALUE = 2\n", encoding="utf-8")
    elif change == "parameters":
        spec = replace(spec, parameters={"step": 2000})
    elif change == "renderer":
        spec = replace(spec, renderer="_aurik_test_render:_anderer_renderpfad")
    else:
        changed = _ton(15)
        sf.write(after, changed, SR, subtype="FLOAT")
        if change == "forged_audio":
            evidence["sha256_kandidat"] = stable_file_sha256(after)
            evidence["pcm_sha256_kandidat"] = pcm_sha256(changed, SR)
    with pytest.raises(ValueError, match="weicht|verändert|nicht exakt"):
        check_hearing_render(evidence, before, after, spec)


def test_render_laedt_neue_gewichte_ohne_alten_prozesscache(tmp_path: Path) -> None:
    from scripts.beleg_identity import check_hearing_render, write_hearing_render

    spec = _synthetic_render_spec(tmp_path)
    source = _wav(tmp_path / "source.wav", _ton(10, klick=True))
    first = write_hearing_render(spec, source, tmp_path / "first")
    spec.models["candidate"].write_text("0.5", encoding="utf-8")
    second = write_hearing_render(spec, source, tmp_path / "second")
    a, _ = sf.read(first["b"])
    b, _ = sf.read(second["b"])
    np.testing.assert_allclose(b[::4000], 2.0 * a[::4000], rtol=0, atol=0)
    evidence = json.loads(Path(second["render_beleg"]).read_text(encoding="utf-8"))
    check_hearing_render(evidence, Path(second["a"]), Path(second["b"]), spec)
    with pytest.raises(FileExistsError):
        write_hearing_render(spec, source, tmp_path / "second")


def test_render_verwirft_modellwechsel_waehrend_der_ausfuehrung(tmp_path: Path) -> None:
    from dataclasses import replace

    from scripts.beleg_identity import write_hearing_render

    spec = replace(_synthetic_render_spec(tmp_path), parameters={"step": 4000, "rewrite_model": True})
    source = _wav(tmp_path / "source.wav", _ton(10, klick=True))
    with pytest.raises(ValueError, match="während des Renderns"):
        write_hearing_render(spec, source, tmp_path / "render")
    assert not (tmp_path / "render").exists()


def test_render_seed_covers_lazy_torch_import(tmp_path: Path) -> None:
    from dataclasses import replace

    from scripts.beleg_identity import run_hearing_render

    spec = replace(_synthetic_render_spec(tmp_path), parameters={"step": 4000, "randomize": True})
    source = _wav(tmp_path / "source.wav", _ton(10, klick=True))
    _, first, _ = run_hearing_render(spec, source)
    _, second, _ = run_hearing_render(spec, source)
    np.testing.assert_array_equal(first, second)


def test_render_rejects_an_import_from_another_checkout(tmp_path: Path, monkeypatch) -> None:
    import sys
    from types import ModuleType

    from scripts.beleg_identity import _hearing_render_worker

    spec = _synthetic_render_spec(tmp_path)
    foreign_module = ModuleType("_aurik_test_render")
    foreign_module.__file__ = __file__
    monkeypatch.setitem(sys.modules, "_aurik_test_render", foreign_module)
    source = _wav(tmp_path / "source.wav", _ton(10, klick=True))
    with pytest.raises(ValueError, match="Codeverzeichnis"):
        _hearing_render_worker(spec, source)


def test_parallel_hearing_blocks_do_not_lose_manifest_entries(tmp_path: Path, monkeypatch) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace
    from threading import Barrier

    from scripts import erstelle_hoerproben as generator
    from scripts.beleg_identity import hearing_render_identity

    spec = _synthetic_render_spec(tmp_path)
    rendezvous = Barrier(2)
    monkeypatch.setattr(generator, "hearing_render_spec", lambda channel, *a, **kw: replace(spec, channel=channel))

    def write_pair(render_spec, source, directory):
        directory.mkdir(parents=True)
        receipt = directory / "render.json"
        receipt.write_text(
            json.dumps({"target": hearing_render_identity(render_spec), "source": {"pcm_sha256": source.stem}}),
            encoding="utf-8",
        )
        rendezvous.wait(timeout=10)
        return {"render_beleg": str(receipt), "a": str(directory / "a.wav"), "b": str(directory / "b.wav")}

    monkeypatch.setattr("scripts.beleg_identity.write_hearing_render", write_pair)
    output = tmp_path / "blocks"
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(generator.erzeuge_gebundene_proben, name, [tmp_path / f"{i}.wav" for i in range(6)], output)
            for name in ("clicks", "crackle")
        ]
        for future in futures:
            future.result(timeout=30)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["sets"]) == {"clicks", "crackle"}
    for block in manifest["sets"].values():
        assert all(Path(pair["render_beleg"]).is_file() for pair in block["proben"])


def test_gebundener_block_verwirft_umbenannte_pcm_kopien_ohne_teilveroeffentlichung(tmp_path, monkeypatch):
    from scripts import erstelle_hoerproben as generator

    monkeypatch.chdir(tmp_path)
    output = Path("blocks")
    spec = _synthetic_render_spec(tmp_path)
    monkeypatch.setattr(generator, "hearing_render_spec", lambda *a, **kw: spec)
    monkeypatch.setattr("scripts.beleg_identity.hearing_render_identity", lambda s: {"channel": s.channel})

    def write_pair(render_spec, source, directory):
        directory.mkdir(parents=True)
        receipt = directory / "render.json"
        receipt.write_text(json.dumps({"target": {"channel": "clicks"}, "source": {"pcm_sha256": source.stem[-1]}}))
        return {"render_beleg": str(receipt)}

    monkeypatch.setattr("scripts.beleg_identity.write_hearing_render", write_pair)
    sources = [tmp_path / f"{i}.wav" for i in range(6)]
    with pytest.raises(ValueError, match="derselben Quelle"):
        generator.erzeuge_gebundene_proben("clicks", [*sources[:-1], tmp_path / "kopie0.wav"], output)
    assert not (output / "clicks").exists()
    assert not (output / "manifest.json").exists()
    manifest = generator.erzeuge_gebundene_proben("clicks", sources, output)
    monkeypatch.chdir(output)
    output = manifest.parent
    assert all(Path(p["render_beleg"]).is_file() for p in json.loads(manifest.read_text())["sets"]["clicks"]["proben"])
    vorher = manifest.read_bytes()
    with pytest.raises(ValueError, match="dieselbe Renderquelle"):
        generator.erzeuge_gebundene_proben(
            "clicks", [tmp_path / f"kopie{i}.wav" for i in range(6)], output, counterprobe=True
        )
    assert manifest.read_bytes() == vorher
    assert not (output / "clicks_gegenprobe").exists()


def test_gebundener_render_verwirft_zerstoerte_wav_vor_publikation(tmp_path):
    from scripts.beleg_identity import write_hearing_render

    spec = _synthetic_render_spec(tmp_path)
    source = _wav(tmp_path / "rechteck.wav", np.sign(_ton(10)))
    with pytest.raises(ValueError, match="zerstörter Hörstimulus"):
        write_hearing_render(spec, source, tmp_path / "render")
    assert not (tmp_path / "render").exists()


def test_uv3_render_prueft_phase0_bei_jedem_identitaetsvergleich(tmp_path, monkeypatch):
    from dataclasses import replace

    from scripts.beleg_identity import hearing_render_identity

    spec = replace(_synthetic_render_spec(tmp_path), channel="goosebumps_mdem")
    binding = {"schema": "aurik.phase0_render_binding/1", "digest": "vorher"}
    monkeypatch.setattr("plugins.apollo_phase0_integration.phase0_render_binding", lambda: binding)
    before = hearing_render_identity(spec)
    binding["digest"] = "nachher"
    assert hearing_render_identity(spec) != before
    binding.clear()
    with pytest.raises(ValueError, match="Phase-0-Bindung"):
        hearing_render_identity(spec)


def test_onnx_begleitgewichte_gehoeren_zur_renderidentitaet(tmp_path: Path) -> None:
    from dataclasses import replace

    import onnx
    from onnx import helper, numpy_helper

    from scripts.beleg_identity import hearing_render_identity

    spec = _synthetic_render_spec(tmp_path)
    path = tmp_path / "external.onnx"
    tensor = numpy_helper.from_array(np.array([1.0, 2.0], dtype=np.float32), name="weight")
    model = helper.make_model(helper.make_graph([], "external", [], [], initializer=[tensor]))
    onnx.save_model(
        model, path, save_as_external_data=True, all_tensors_to_one_file=True, location="weights.bin", size_threshold=0
    )
    spec = replace(spec, models={"candidate": path})
    before = hearing_render_identity(spec)
    (tmp_path / "weights.bin").write_bytes(np.array([1.0, 3.0], dtype=np.float32).tobytes())
    after = hearing_render_identity(spec)
    assert before["models"]["candidate"]["model"] == after["models"]["candidate"]["model"]
    assert before["models"]["candidate"]["external:weights.bin"] != after["models"]["candidate"]["external:weights.bin"]
    (tmp_path / "weights.bin").unlink()
    with pytest.raises(FileNotFoundError):
        hearing_render_identity(spec)


@pytest.mark.integration
@pytest.mark.timeout(300)  # 12 Paare + 12 Neurender, jeweils ein frischer Torch-Prozess.
def test_modellgebundener_render_vom_player_bis_zum_neurender_gate(tmp_path: Path) -> None:
    from scripts.beleg_identity import write_hearing_render
    from scripts.perzeptive_schranke import pruefe_hoerbeleg

    spec = _synthetic_render_spec(tmp_path)
    blocks = []
    for j, block in enumerate(("witness_clicks", "witness_clicks_gegenprobe")):
        pairs = []
        for i in range(6):
            source = _wav(tmp_path / block / f"source_{i}.wav", _ton(10 + 20 * j + i, klick=True))
            pair = write_hearing_render(spec, source, tmp_path / block / f"pair_{i}")
            pairs.append(
                hs.Paar(block, f"p{i}", f"Titel-{j}-{i}", Path(pair["a"]), Path(pair["b"]), Path(pair["render_beleg"]))
            )
        blocks.append(hs.Block(block, block, None, pairs))
    target = tmp_path / "session"
    _plan(tmp_path, target, bloecke=blocks)
    _hoere(target, "test")
    hs.auswerten(target)
    ok, status = pruefe_hoerbeleg(target / "ergebnis" / "hoerbeleg_clicks.json", "clicks", render_spec=spec)
    assert ok, status
    assert "exakter Neurender bestanden" in status


def test_unbeantwortete_kontrollen_ergeben_keinen_gueltigkeitsbeleg():
    key = {"versuche": {"a": {"art": "anker", "erstes": "original"}, "i": {"art": "identisch"}}}
    answers = {"a": {"antwort": "1"}}
    result = hs._hoerer_validitaet(key, answers, hs.ANKER_MIN_RICHTIG)
    assert result["anker_quote"] == 1.0
    assert not result["gueltig"]
    assert result["fehlende_versuche"] == ["i"]
    answers["i"] = {"antwort": "="}
    assert hs._hoerer_validitaet(key, answers, hs.ANKER_MIN_RICHTIG)["gueltig"]


def test_identische_kontrollarme_bleiben_nach_dither_identisch(tmp_path: Path) -> None:
    x = _ton(17)[:, None]
    pfad = tmp_path / "kontrolle.wav"
    hs._schreibe_wav(pfad, x, x, SR)
    pcm, _ = sf.read(pfad, dtype="float64", always_2d=True)
    np.testing.assert_array_equal(pcm[: len(x)], pcm[-len(x) :])
    assert abs(float(np.mean(pcm[: len(x)] - x)) / 2**-23) < 0.1


def test_bericht_nennt_zurueckgestellte_bloecke_mit_naechstem_schritt(proben: Path, tmp_path: Path) -> None:
    ziel = tmp_path / "s"
    _plan(proben, ziel)
    _hoere(ziel, "ich")
    hs.auswerten(ziel)
    bericht = (ziel / "ergebnis" / "bericht.md").read_text(encoding="utf-8")
    assert "Zurückgestellt" in bericht and "declip" in bericht and "kleinstmögliches p=0.25" in bericht
    assert "erstelle_aspade_hoerpaare.py" in bericht


# ── CLI ──────────────────────────────────────────────────────────────────────


def test_cli_bauen_und_status(proben: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ziel = tmp_path / "s"
    assert hs.main(["bauen", "--proben", str(proben), "--sitzung", str(ziel)]) == 0
    ausgabe = capsys.readouterr().out
    assert "Zurückgestellt" in ausgabe and "declip" in ausgabe
    assert hs.main(["status", "--sitzung", str(ziel)]) == 0
    assert "Proben" in capsys.readouterr().out


def test_cli_los_ohne_hoerer_antworten_bricht_sauber_ab(
    proben: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ziel = tmp_path / "s"
    monkeypatch.setattr(hs, "spiele", lambda _p, _pl=None: True)
    monkeypatch.setattr(hs, "lese_taste", lambda: "q")
    assert hs.main(["los", "--proben", str(proben), "--sitzung", str(ziel), "--hoerer", "ich"]) == 0
    assert (ziel / "plan.json").is_file()
    assert not list((ziel / "ergebnis").glob("*.json"))  # abgebrochen ⇒ keine Auswertung


def test_hoerbeleg_schreiber_gegenprobe_und_kanal(tmp_path: Path) -> None:
    """D-K3-155/161: je Block ein aurik.hoerbeleg/1; ``<block>_gegenprobe`` wird beigelegt, sonst null."""

    def _v(block: str, **kw: object) -> dict:
        basis = {
            "n_entscheidend": 8,
            "siege_kandidat": 8,
            "siege_bestand": 0,
            "signifikant": True,
            "richtung": "kandidat",
            "gueltig": True,
            "vollstaendig": True,
            "simuliert": False,
            "hoerer": ["h"],
            "sitzung_id": "s",
        }
        basis.update(kw)
        return basis

    verdikte = {
        "witness_clicks": _v("witness_clicks"),
        "witness_clicks_gegenprobe": _v("witness_clicks_gegenprobe"),
        "cantus": _v("cantus"),
        "dereverb": _v("dereverb", simuliert=True),
    }
    namen = hs._schreibe_hoerbelege(verdikte, tmp_path)
    assert sorted(namen) == ["hoerbeleg_cantus.json", "hoerbeleg_clicks.json", "hoerbeleg_dereverb.json"]
    clicks = json.loads((tmp_path / "hoerbeleg_clicks.json").read_text(encoding="utf-8"))
    assert clicks["schema"] == hs.SCHEMA_HOERBELEG and clicks["kanal"] == "clicks"
    assert clicks["gegenprobe"]["richtung"] == "kandidat"
    assert json.loads((tmp_path / "hoerbeleg_cantus.json").read_text(encoding="utf-8"))["gegenprobe"] is None
    assert json.loads((tmp_path / "hoerbeleg_dereverb.json").read_text(encoding="utf-8"))["signifikant"] is False


def test_pruefe_paar_schliesst_rechteck_stimulus_aus(tmp_path: Path) -> None:
    """D-K3-180 (SOTA_DEFICIT_REGISTER.md): zerstörte Stimuli dürfen nie in eine Sitzung gelangen."""
    sr = 48000
    t = np.arange(sr * 2) / sr
    rng = np.random.default_rng(42)
    musik = (
        0.1
        * (0.5 + 0.5 * np.sin(2 * np.pi * 2.0 * t) ** 2)
        * (np.sin(2 * np.pi * 220.0 * t) + 0.3 * rng.standard_normal(t.size))
    )
    rechteck = np.clip(np.round(musik * 32767.0), -1.0, 1.0) * 0.9
    bestand, kandidat = tmp_path / "b.wav", tmp_path / "k.wav"
    sf.write(str(bestand), rechteck, sr, subtype="PCM_24")
    sf.write(str(kandidat), musik, sr, subtype="PCM_24")
    audio, grund = hs._pruefe_paar(hs.Paar("w", "p1", "t", bestand, kandidat))
    assert audio is None and grund.startswith("Bestand zerstört")
    sf.write(str(bestand), 0.8 * musik, sr, subtype="PCM_24")
    audio, grund = hs._pruefe_paar(hs.Paar("w", "p1", "t", bestand, kandidat))
    assert audio is not None and grund == ""
    # Hörsitzung b50c8cd3280c (2026-12-16): Witness-Kandidat mit lokalem Musik-Aussetzer ⇒ gesperrt.
    loch = musik.copy()
    loch[sr // 2 : sr] *= 0.1
    sf.write(str(kandidat), loch, sr, subtype="PCM_24")
    audio, grund = hs._pruefe_paar(hs.Paar("witness_wow", "p1", "t", bestand, kandidat))
    assert audio is None and grund.startswith("Kandidat mit Pegel-Loch")
    audio, grund = hs._pruefe_paar(hs.Paar("dereverb", "p1", "t", bestand, kandidat))
    assert audio is not None and grund == ""  # Nicht-Witness-Blöcke: report-only


@pytest.fixture(autouse=True)
def _gebundene_render_umgebung(monkeypatch: pytest.MonkeyPatch) -> None:
    """Determinismus-ENVs fuer gebundene Render (beleg_identity.py).

    AURIK_FORCE_CPU=1 + AURIK_MODEL_DOWNLOAD=0 — der Guard in
    _hearing_render_worker verlangt sie (§G5 (copilot-instructions.md)).
    """
    monkeypatch.setenv("AURIK_FORCE_CPU", "1")
    monkeypatch.setenv("AURIK_MODEL_DOWNLOAD", "0")
