"""Vertragstests für das Witness-Kopf-Gate (D-K3-95, 2026-11-15). Modell-frei."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import scripts.trenne_spreu_weizen as spreu
import scripts.verify_witness_kopf_gate as gate


def test_schwellen_pin() -> None:
    assert gate.Q_MIN == 0.5
    assert gate.NW_TOL == 0.02
    assert gate.NW_ANTEIL_MIN == 0.95
    assert gate.SCHEMA == "aurik.witness_kopf_gate/2"


def test_gate_logik_beide_arme() -> None:
    """Gate = Median-Q ≥ 0,5 UND Never-worsen-Anteil ≥ 0,95 — beide Bedingungen."""
    assert gate.messe is not None
    gut = {"q_median": 0.6, "never_worsen_anteil": 0.98}
    assert gut["q_median"] >= gate.Q_MIN and gut["never_worsen_anteil"] >= gate.NW_ANTEIL_MIN
    schlecht = {"q_median": 0.6, "never_worsen_anteil": 0.9}
    assert not (schlecht["q_median"] >= gate.Q_MIN and schlecht["never_worsen_anteil"] >= gate.NW_ANTEIL_MIN)


def test_messe_berichtet_rohwerte_fuer_reproduzierbare_aggregate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gate, "_lade_mono", lambda pfad: np.ones(600, dtype=np.float32))
    # Reihenfolge der _p-Aufrufe: p_s, p_c, p_out_s, p_c_ref (clean-eigene RMS),
    # p_out_c (Kopf auf clean-eigener RMS) — DRT-4-Parität des Schutz-Arms.
    messwerte = iter([0.9, 0.1, 0.4, 0.1, 0.1])
    monkeypatch.setattr(gate, "_p", lambda _witness, _signal: next(messwerte))
    result = gate.messe(
        lambda audio: audio,
        object(),
        [("title", Path("damaged.wav"), Path("clean.wav"))],
    )
    assert result["q_values"] == pytest.approx([0.625])
    assert result["never_worsen_flags"] == [True]
    assert result["n_q_bewertbar"] == 1
    assert result["n_never_worsen_bewertbar"] == 1


def test_produktions_semantik_mapping_liefert_exakte_dsp_funktionen() -> None:
    for klasse, (modul_name, funktions_name) in gate.PRODUKTIONS_SEMANTIK.items():
        modul = importlib.import_module(f"backend.core.dsp.{modul_name}")
        name, modul_fn, status = gate._lade_produktions_semantik(
            klasse,
            Path(modul._KOPF_CKPT),
            Path(modul._WITNESS_CKPT),
        )
        assert name == modul_name
        assert modul_fn is getattr(modul, funktions_name)
        assert status == "verifiziert"


def test_produktions_semantik_lehnt_fremdes_checkpoint_ab(tmp_path: Path) -> None:
    modul_name, modul_fn, status = gate._lade_produktions_semantik(
        "dropout_head_contact",
        tmp_path / "anderer-kopf.pt",
        tmp_path / "anderer-witness.pt",
    )
    assert modul_name == "witness_kopf_dropout_head"
    assert modul_fn is None
    assert status == "kopf_checkpoint_abweichend"


def test_rohkopf_diagnostik_kann_produktions_gate_nicht_bestehen() -> None:
    result = gate._belege_produktions_semantik({"gate_bestanden": True}, None, None, "nicht_zugeordnet")
    assert result["gate_qualitaet_bestanden"] is True
    assert result["produktions_semantik_verifiziert"] is False
    assert result["schutz_arm_semantik"] == "roher_kopf_diagnostisch"
    assert result["gate_bestanden"] is False


def test_volltitel_schranke_fail_closed_ohne_paare() -> None:
    """D-K3-161 Punkt 4: fehlende Volltitel-gepaarte Messung blockt die Annahme auch dann,
    wenn Qualität, Hörbefund und Schutz-Arm stehen (Pflicht-Schranke)."""
    alles_ausser_volltitel = gate._belege_produktions_semantik(
        {"gate_bestanden": True},
        "witness_kopf_groove_echo",
        lambda audio, sr: audio,
        "verifiziert",
        perzeptiv_bestanden=True,
        perzeptiv_status="ok",
    )
    assert alles_ausser_volltitel["volltitel_bestanden"] is False
    assert "--volltitel-paare" in alles_ausser_volltitel["volltitel_status"]
    assert alles_ausser_volltitel["gate_bestanden"] is False

    komplett = gate._belege_produktions_semantik(
        {"gate_bestanden": True},
        "witness_kopf_groove_echo",
        lambda audio, sr: audio,
        "verifiziert",
        perzeptiv_bestanden=True,
        perzeptiv_status="ok",
        volltitel_bestanden=True,
        volltitel_status="bestanden: 3 Titel",
    )
    assert komplett["gate_bestanden"] is True


def test_fail_closed_ohne_checkpoint(tmp_path: Path) -> None:
    """Fehlendes Kopf-Checkpoint ⇒ Exit 2 vor jeder Messung."""
    rc = gate.main(["--klasse", "groove_echo", "--checkpoint", str(tmp_path / "fehlt.pt")])
    assert rc == 2


def test_messe_modul_zweig_misst_produktions_konvention_auch_ohne_rms_skip(monkeypatch: pytest.MonkeyPatch) -> None:
    """Der Modul-Zweig des Schutz-Arms muss für ALLE Witnesses die Produktions-
    Konvention nutzen: Modul-Ausgang mit EIGENER RMS renormiert, Referenz clean
    mit EIGENER RMS — die frühere RAW-Messung driftete bei leisen clean-Regionen
    über die 0,02-Toleranz (dce-Befund 2026-11-23: p_raw vs p_norm bis 0,046)."""
    aufrufe: list[tuple[float | None, np.ndarray]] = []
    werte = iter([0.9, 0.1, 0.4, 0.1, 0.1])

    def fake_p(_witness, x, raw_db=None):
        arr = x.detach().cpu().numpy() if isinstance(x, torch.Tensor) else np.asarray(x)
        aufrufe.append((raw_db, np.asarray(arr, dtype=np.float64)))
        return next(werte)

    monkeypatch.setattr(gate, "_lade_mono", lambda pfad: np.ones(600, dtype=np.float32))
    monkeypatch.setattr(gate, "_p", fake_p)
    # Modul-Funktion: Bypass (None) — wie der dce-Produktionspfad auf clean.
    result = gate.messe(
        lambda audio: audio,
        _FakeWitnessAlt(),
        [("title", Path("damaged.wav"), Path("clean.wav"))],
        modul_fn=lambda audio, sr: None,
    )
    assert result["never_worsen_flags"] == [True]
    assert len(aufrufe) == 5  # p_s, p_c, p_out_s, p_c_ref, p_out_c
    # p_out_c (5. Aufruf) und p_c_ref (4. Aufruf) müssen EIGENE-RMS-normalisiert sein.
    for idx in (3, 4):
        rms = float(np.sqrt(np.mean(aufrufe[idx][1] ** 2)))
        assert rms == pytest.approx(gate.RMS_ZIEL, rel=1e-5)


def test_quelltext_pin_kein_flag() -> None:
    quelltext = Path(gate.__file__).read_text(encoding="utf-8")
    assert "music_model_flags" not in quelltext
    assert "flippe_flag" not in quelltext
    assert "cuda()" not in quelltext


# ---------------------------------------------------------------------------
# rms_skip-Parität (D-K3-95-Nacharbeit, 2026-11-22) — Produktions-Konvention
# ---------------------------------------------------------------------------


class _FakeWitnessSkip(torch.nn.Module):
    rms_skip = True


class _FakeWitnessAlt(torch.nn.Module):
    rms_skip = False


def test_p_fuehrt_wahren_pegel_an_rms_skip_witness() -> None:
    """Bei rms_skip-Witness muss das Gate den wahren RAW-Pegel übergeben — nicht
    den konstanten Normalisierungs-Pegel (Befund 2026-11-22)."""
    import torch

    gesehen: dict[str, object] = {}

    class Aufzeichner(_FakeWitnessSkip):
        def forward(self, x, rms_global=None):
            gesehen["rms"] = rms_global.detach().cpu().numpy().tolist()
            return torch.zeros(x.shape[0])

    w = Aufzeichner()
    x = torch.zeros(1, 1, 44100)
    p = gate._p(w, x, raw_db=-5.25)
    assert p == pytest.approx(0.5)  # sigmoid(0)
    assert gesehen["rms"] == pytest.approx([-5.25])


def test_p_alt_ohne_rms_skip_uebergibt_keinen_pegel() -> None:
    """Ohne rms_skip-Witness bleibt der Aufruf ohne rms_global (bit-identisch)."""
    import torch

    gesehen: dict[str, object] = {}

    class Aufzeichner(_FakeWitnessAlt):
        def forward(self, x, rms_global=None):
            gesehen["rms"] = rms_global
            return torch.zeros(x.shape[0])

    w = Aufzeichner()
    x = torch.zeros(1, 1, 44100)
    assert gate._p(w, x) == pytest.approx(0.5)
    assert gesehen["rms"] is None


def test_messe_rms_skip_misst_produktions_konvention(monkeypatch: pytest.MonkeyPatch) -> None:
    """Im rms_skip-Pfad misst das Gate exakt wie die Produktions-Inferenz
    `_witness_p`: clean-Referenz mit EIGENER RMS + wahrem Pegel, Kopf-Ausgang
    denormalisiert und mit eigener RMS renormiert."""
    import torch

    aufrufe: list[tuple[float | None, np.ndarray]] = []
    werte = iter([0.9, 0.1, 0.4, 0.1, 0.1])

    def fake_p(_witness, x, raw_db=None):
        arr = x.detach().cpu().numpy() if isinstance(x, torch.Tensor) else np.asarray(x)
        aufrufe.append((raw_db, np.asarray(arr, dtype=np.float64)))
        return next(werte)

    monkeypatch.setattr(gate, "_lade_mono", lambda pfad: np.ones(600, dtype=np.float32))
    monkeypatch.setattr(gate, "_p", fake_p)
    result = gate.messe(
        lambda audio: audio,
        _FakeWitnessSkip(),
        [("title", Path("damaged.wav"), Path("clean.wav"))],
    )
    assert result["q_values"] == pytest.approx([0.625])
    assert result["never_worsen_flags"] == [True]
    assert len(aufrufe) == 5  # p_s, p_c, p_out_s, p_c_ref, p_out_c
    s_w = gate._fenster(np.ones(600, dtype=np.float32))
    db_s = gate._roh_db(s_w)
    # p_s: wahrer Pegel des Schaden-Fensters
    assert aufrufe[0][0] == pytest.approx(db_s, rel=1e-5)
    # p_c: clean mit EIGENER RMS (≈ RMS_ZIEL) + wahrem Pegel
    assert aufrufe[1][0] == pytest.approx(db_s, rel=1e-5)
    assert float(np.sqrt(np.mean(aufrufe[1][1] ** 2))) == pytest.approx(gate.RMS_ZIEL, rel=1e-5)
    # p_out_s: denormalisiert → renormiert (RMS ≈ RMS_ZIEL)
    assert float(np.sqrt(np.mean(aufrufe[2][1] ** 2))) == pytest.approx(gate.RMS_ZIEL, rel=1e-5)
    # p_c_ref (Schutz-Arm): clean-eigene RMS + wahrer Pegel
    assert aufrufe[3][0] == pytest.approx(db_s, rel=1e-5)
    assert float(np.sqrt(np.mean(aufrufe[3][1] ** 2))) == pytest.approx(gate.RMS_ZIEL, rel=1e-5)


def test_kopf_v2_untrainiert_ist_exakt_identitaet() -> None:
    """D-K3-183: null-initialisierte Ausgangs-Conv + Residual ⇒ Standard-Eingriff = 0."""
    from scripts.train_witness_kopf import ARCH_RESIZE, WitnessKopf

    torch.manual_seed(0)
    x = torch.randn(2, 1, 44_101)
    with torch.no_grad():
        y = WitnessKopf(16, 4, ARCH_RESIZE).eval()(x)
    assert y.shape == x.shape
    assert torch.equal(y, x)


def test_kopf_v2_ohne_schachbrett_linien_bei_konstantem_eingang() -> None:
    """ConvTranspose k9 s4 moduliert einen Gleichanteil periodisch; Resize-Conv nicht."""
    from scripts.train_witness_kopf import ARCH_LEGACY, ARCH_RESIZE, WitnessKopf

    spannweite = {}
    for arch in (ARCH_LEGACY, ARCH_RESIZE):
        torch.manual_seed(1)
        kopf = WitnessKopf(16, 4, arch).eval()
        if arch == ARCH_RESIZE:
            torch.nn.init.normal_(kopf.dec[-1].weight, std=0.05)
        with torch.no_grad():
            innen = kopf(torch.full((1, 1, 44_100), 0.1))[0, 0, 5_000:-5_000]
        spannweite[arch] = float(innen.max() - innen.min())
    assert spannweite[ARCH_RESIZE] < 1e-5
    assert spannweite[ARCH_LEGACY] > 1e-3


def test_kopf_aus_checkpoint_altbestand_und_unbekannte_architektur() -> None:
    from scripts.train_witness_kopf import ARCH_LEGACY, ARCH_RESIZE, WitnessKopf

    alt = WitnessKopf(16, 3)
    geladen = WitnessKopf.aus_checkpoint({"hidden": 16, "stufen": 3})
    assert geladen.arch == ARCH_LEGACY
    geladen.load_state_dict(alt.state_dict())
    neu = WitnessKopf.aus_checkpoint({"hidden": 16, "stufen": 3, "arch": ARCH_RESIZE})
    with pytest.raises(RuntimeError):
        neu.load_state_dict(alt.state_dict())
    with pytest.raises(ValueError, match="unbekannte Architektur"):
        WitnessKopf(16, 3, "gibt_es_nicht")


def _musik_clean(_pfad: object) -> np.ndarray:
    t = np.arange(44_100) / 44_100.0
    huellkurve = 0.6 + 0.4 * np.sin(2 * np.pi * 2.0 * t)
    ton = sum(np.sin(2 * np.pi * f * t) / (k + 1) for k, f in enumerate((220.0, 440.0, 660.0, 1_320.0)))
    return (0.1 * huellkurve * ton).astype(np.float32)


@pytest.mark.parametrize(
    ("kopf", "erwartet"),
    [(lambda audio: audio, True), (lambda audio: -audio, False), (lambda audio: audio * 0.0, False)],
)
def test_treue_arm_ist_report_only_und_erkennt_untreue_koepfe(
    monkeypatch: pytest.MonkeyPatch, kopf: object, erwartet: bool
) -> None:
    """D-K3-183: der Treue-Zeuge erkennt invertierende/löschende Köpfe, die der
    Witness-P-Schutz-Arm durchlässt; das DRT-5-Gate-Urteil bleibt unverändert."""
    monkeypatch.setattr(gate, "_lade_mono", _musik_clean)
    regionen = [("title", Path("damaged.wav"), Path("clean.wav"))]
    werte = [0.9, 0.1, 0.4, 0.1, 0.1]
    folge_ohne, folge_mit = iter(werte * 2), iter(werte * 2)
    monkeypatch.setattr(gate, "_p", lambda _witness, _signal, _db=None: next(folge_ohne))
    ohne = gate.messe(kopf, object(), regionen)
    monkeypatch.setattr(gate, "_p", lambda _witness, _signal, _db=None: next(folge_mit))
    mit = gate.messe(kopf, object(), regionen, treue_messen=True)
    assert not any(schluessel.startswith("treue_") for schluessel in ohne)
    assert mit["gate_bestanden"] == ohne["gate_bestanden"]
    assert mit["treue_flags"] == [erwartet]
    assert mit["treue_bestanden"] is erwartet
    if erwartet:
        assert mit["treue_r_median"] == pytest.approx(1.0)


def test_teilmessung_verdraengt_keinen_gate_beleg(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Teilläufe (--max-regionen < MAX_REGIONEN) schreiben in den Diagnose-
    Namensraum; trenne_spreu_weizen liest je Klasse weiter den Vollbeleg."""
    voll, voll_teil = gate._beleg_ziel("clicks", gate.MAX_REGIONEN, "2026-11-23")
    teil, teil_teil = gate._beleg_ziel("clicks", 40, "2026-12-16")
    assert (voll_teil, teil_teil) == (False, True)
    assert "_witness_kopf_gate_" in voll.name and "_witness_kopf_gate_" not in teil.name
    (tmp_path / voll.name).write_text(json.dumps({"klasse": "clicks", "n_regionen": 200}), encoding="utf-8")
    (tmp_path / teil.name).write_text(json.dumps({"klasse": "clicks", "n_regionen": 40}), encoding="utf-8")
    belege = spreu._lade_letzte_belege(tmp_path)
    assert belege["clicks"]["n_regionen"] == 200
