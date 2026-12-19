"""
test_audibility_targets.py — Norm-Suite der Reparatur-Zielabnahme.

Hörordnung Ebene 2 (`.github/instructions/hoerordnung.instructions.md`):
Eine Reparatur gilt erst als abgeschlossen, wenn ihr Rest UNTER der
psychoakustischen Maskierungsschwelle liegt — nie bei Messwert 0.

Verankerte Messsemantik (audibility_targets):
  audible       = über der Maskierungsschwelle (Gate-konform, ab Maske hörbar)
  target_db     = threshold_db − margin_db (Sicherheitsziel unter der Maske)
  objective_met = delta_db <= target_db (sicher unter der Hörbarkeitsschwelle)

Klick-Feeds: 1-Sample-Spike (klassischer Declick-Fall des Kerns) und
48-Sample-Klick (1 ms, Spec v10.306 §3.1 „Impulse < 5 ms") für
Hörbarkeitsmessungen. Deterministisch (§G5 (copilot-instructions.md)), fail-closed.
"""

from __future__ import annotations

import numpy as np
import pytest

SR = 48_000


def _tone(freq: float = 440.0, amp: float = 0.5, n: int = SR) -> np.ndarray:
    t = np.arange(n) / SR
    return (amp * np.sin(2 * np.pi * freq * t)).astype(np.float64)


def _click(sig: np.ndarray, pos: int = 3000, samples: int = 48, amp: float = 0.5) -> np.ndarray:
    """Klick-Feed; samples=1 = klassischer Spike, 48 = 1-ms-Impuls (§3.1)."""
    out = sig.copy()
    out[pos : pos + samples] = amp
    return out


@pytest.mark.timeout(120)
def test_residual_unter_maske_unhoerbar():
    """Schwaches Residual in lauter Umgebung liegt sicher unter Ziel."""
    from backend.core.dsp.audibility_targets import residual_audibility

    context = _tone(amp=0.5)
    residual = _tone(amp=0.002)  # ≈ −48 dB unter dem Masker, gleiche Frequenz
    report = residual_audibility(residual, context, SR, margin_db=6.0)
    assert report["objective_met"] is True, f"unerwartet nicht erreicht: {report}"
    assert report["audible"] is False


@pytest.mark.timeout(120)
def test_klick_ab_maske_hoerbar():
    """Ein 1-ms-Klick über der Tonalmaske ist hörbar — ab Maske, nicht erst ab Maske+Marge."""
    from backend.core.dsp.audibility_targets import residual_audibility

    context = _tone(amp=0.02)  # leise Tonalmaske
    residual = _click(np.zeros(SR), pos=3000, samples=48, amp=0.5)
    report = residual_audibility(residual, context, SR, margin_db=6.0)
    assert report["overshoot_db"] > 0, f"Klick nicht über Maske: {report}"
    assert report["audible"] is True, f"hörbarer Klick übersehen: {report}"
    assert report["objective_met"] is False


@pytest.mark.timeout(120)
def test_marge_ist_sicherheitsziel_nach_unten():
    """Größere Marge senkt das Ziel (strengere Abnahme), ändert die Maske nicht."""
    from backend.core.dsp.audibility_targets import residual_audibility

    context = _tone(amp=0.5)
    residual = _tone(amp=0.01)
    lax = residual_audibility(residual, context, SR, margin_db=0.0)
    strict = residual_audibility(residual, context, SR, margin_db=24.0)
    assert strict["threshold_db"] == pytest.approx(lax["threshold_db"])
    assert strict["target_db"] == pytest.approx(lax["target_db"] - 24.0)
    assert bool(lax["objective_met"]) >= bool(strict["objective_met"])


@pytest.mark.timeout(120)
def test_repair_objective_saubere_declick_reparatur():
    """AR-Reparatur des Declick-Kerns besteht die Doppelabnahme."""
    from backend.core.dsp.audibility_targets import verify_declick_repair
    from backend.core.dsp.declick_core import detect_click_mask, repair_clicks

    sig = _tone(amp=0.3).copy()
    sig[5000] = 0.9  # klassischer 1-Sample-Klick
    mask = detect_click_mask(sig, strictness_k=6.0)
    assert mask[5000], "Klick nicht detektiert"
    repaired = repair_clicks(sig, mask)
    report = verify_declick_repair(sig, repaired, mask, SR)
    assert report["material_preserved"] is True, f"Material verändert: {report}"
    assert report["rest_subaudible"] is True, f"hörbarer Restdefekt: {report}"
    assert report["objective_met"] is True


@pytest.mark.timeout(120)
def test_repair_objective_materialfresser_faellt_durch():
    """Fehlender Oberton neben dem Rest ist hörbarer Materialverlust (Never-worsen).

    (Kalibrierung: gleichfrequente Pegeländerung ist korrekt maskiert —
    Materialverlust zeigt sich an ANDERFREQUENTem fehlendem Material.)
    """
    from backend.core.dsp.audibility_targets import verify_declick_repair

    sig = _tone(440.0, 0.4) + _tone(2000.0, 0.25)  # Grundton + Oberton
    mask = np.zeros(SR, dtype=bool)
    mask[3000] = True  # winzige Defektstelle — Rechtfertigung fürs Anfassen
    repaired = _tone(440.0, 0.4)  # „Reparatur" verschluckt den Oberton komplett
    report = verify_declick_repair(sig, repaired, mask, SR)
    assert report["material_preserved"] is False, f"Materialverlust nicht erkannt: {report}"
    assert report["objective_met"] is False


@pytest.mark.timeout(120)
def test_repair_strength_dosierung():
    """Stärke ∝ Hörbarkeits-Marge, geclippt auf [0.25, 1.0] (Hörordnung §4)."""
    from backend.core.dsp.audibility_targets import repair_strength_for

    assert repair_strength_for(0.0) == 0.25
    assert repair_strength_for(6.0) == 0.5
    assert repair_strength_for(12.0) == 1.0
    assert repair_strength_for(48.0) == 1.0


@pytest.mark.timeout(180)
def test_repair_until_inaudible_minimaler_eingriff_und_determinismus():
    """Kleinstes Stärke-Rung mit Zielerreichung gewinnt; zweiter Lauf identisch."""
    from backend.core.dsp.audibility_targets import repair_until_inaudible
    from backend.core.dsp.declick_core import detect_click_mask, repair_clicks

    sig = _tone(amp=0.3).copy()
    sig[7000] = 0.9  # klassischer 1-Sample-Klick
    mask = detect_click_mask(sig, strictness_k=6.0)

    def fn(signal: np.ndarray, strength: float) -> np.ndarray:
        # Schwache Stärke repariert nur die Hauptstelle, starke die ganze Maske
        m = mask.copy()
        if strength < 0.6:
            m = np.zeros_like(mask)
            m[7000] = True
        return repair_clicks(signal, m)

    out1, rep1 = repair_until_inaudible(fn, sig, mask, SR, margin_db=6.0)
    out2, rep2 = repair_until_inaudible(fn, sig, mask, SR, margin_db=6.0)
    assert np.array_equal(out1, out2), "Repair-Iteration nicht deterministisch (§G5 (copilot-instructions.md))"
    assert rep1 == rep2
    assert rep1["iterations"] <= 5, "Iteration nicht begrenzt"
    assert rep1["objective_met"] is True, f"Ziel verfehlt: {rep1}"
    assert rep1["strength_used"] <= 1.0


@pytest.mark.timeout(120)
def test_fail_closed_ohne_kontext():
    """Ohne gültigen Kontext gilt konservativ 'nicht erreicht' (fail-closed)."""
    from backend.core.dsp.audibility_targets import residual_audibility

    report = residual_audibility(np.ones(1024), np.zeros(0), SR)
    assert report["objective_met"] is False, "Fail-closed verletzt"
    empty = residual_audibility(np.zeros(1024), np.ones(1024) * 0.1, SR)
    assert empty["objective_met"] is True


@pytest.mark.timeout(120)
def test_temporal_masking_zone_hebt_schwelle():
    """Hörordnung §4 (2026-11-08): liegt der Residual-Schwerpunkt in einer
    Forward-Masking-Zone des Kontexts, wird die effektive Schwelle angehoben
    (zeitlich UND spektral lokal); ohne Transient keine Anhebung.
    """
    from backend.core.dsp.audibility_targets import residual_audibility

    rng = np.random.default_rng(7)
    ctx = (rng.standard_normal(SR * 6) * 0.01).astype(np.float64)
    ctx[int(SR * 3.0) : int(SR * 3.0) + 96] += 0.9  # 2-ms-Klick (starker Masker)
    res = np.zeros(SR * 6)
    res[int(SR * 3.05) : int(SR * 3.05) + 480] = 0.05 * rng.standard_normal(480)
    rep = residual_audibility(res, ctx, SR)
    assert rep["in_forward_mask_zone"] is True, "Impuls 50 ms nach Klick muss in der Zone liegen"
    assert rep["temporal_boost_db"] > 0.0
    assert rep["threshold_db_eff"] > rep["threshold_db"]
    # Gleicher Impuls, Kontext ohne Klick: keine Zone, keine Anhebung.
    ctx_plain = (rng.standard_normal(SR * 6) * 0.01).astype(np.float64)
    rep2 = residual_audibility(res, ctx_plain, SR)
    assert rep2["in_forward_mask_zone"] is False
    assert rep2["temporal_boost_db"] == 0.0
    assert rep2["threshold_db_eff"] == rep2["threshold_db"]
    # Determinismus (§G5 (copilot-instructions.md))
    rep3 = residual_audibility(res, ctx, SR)
    assert rep3["threshold_db_eff"] == rep["threshold_db_eff"]


@pytest.mark.timeout(120)
def test_temporal_masking_kippt_audible_konservativ():
    """Wirkungs-Invariante: ein Defekt, dessen Pegel zwischen spektraler und
    effektiver Schwelle liegt, ist in der Forward-Masking-Zone unhörbar
    (audible=False), ohne zeitliche Maskierung aber hörbar (audible=True).
    """
    from backend.core.dsp.audibility_targets import residual_audibility

    rng = np.random.default_rng(7)
    ctx = (rng.standard_normal(SR * 6) * 0.01).astype(np.float64)
    ctx[int(SR * 3.0) : int(SR * 3.0) + 96] += 0.9
    res_ref = np.zeros(SR * 6)
    res_ref[int(SR * 3.05) : int(SR * 3.05) + 480] = 0.05 * rng.standard_normal(480)
    rep_ref = residual_audibility(res_ref, ctx, SR, temporal_masking=False)
    rep_tm = residual_audibility(res_ref, ctx, SR)
    boost_db = float(rep_tm["temporal_boost_db"])
    assert boost_db > 0.0
    # Ziel-Pegel: knapp ÜBER der spektralen Schwelle, UNTER der effektiven.
    target_delta = float(rep_ref["threshold_db"]) + boost_db / 2.0
    gain = 10.0 ** ((target_delta - float(rep_ref["delta_db"])) / 20.0)
    res_new = res_ref * gain
    a_no = residual_audibility(res_new, ctx, SR, temporal_masking=False)
    a_tm = residual_audibility(res_new, ctx, SR)
    assert a_no["audible"] is True, f"ohne temporal: {a_no}"
    assert a_tm["audible"] is False, f"mit temporal: {a_tm}"


@pytest.mark.timeout(120)
def test_cross_ear_bmld_release():
    """Hörordnung §4 (L3, Modell korrigiert 2026-12-12, D-K3-169 C5): BMLD senkt die Schwelle nur,
    wenn sich die interaurale Konfiguration von Rest (Ziel) und Kontext (Maskierer) unterscheidet
    (EC-Modell). N0S0 (diotischer Rest, diotischer Kontext) ⇒ 0 dB; NuS0 ⇒ ~2–3 dB;
    NπS0 ⇒ Breitband-Cap 6 dB; nie eine Schwellenanhebung.
    """
    from backend.core.dsp.audibility_targets import residual_audibility

    rng = np.random.default_rng(7)
    ctx = (rng.standard_normal(SR * 6) * 0.01).astype(np.float64)
    ctx_r = (np.random.default_rng(9).standard_normal(SR * 6) * 0.01).astype(np.float64)
    res = np.zeros(SR * 6)
    res[SR * 3 : SR * 3 + 480] = 0.05 * rng.standard_normal(480)
    dio = np.stack([res, res])
    n0 = np.stack([ctx, ctx])
    nu = np.stack([ctx, ctx_r])
    npi = np.stack([ctx, -ctx])
    n0s0 = residual_audibility(res, ctx, SR, temporal_masking=False, stereo_pair=(dio, n0))
    nus0 = residual_audibility(res, ctx, SR, temporal_masking=False, stereo_pair=(dio, nu))
    npis0 = residual_audibility(res, ctx, SR, temporal_masking=False, stereo_pair=(dio, npi))
    assert n0s0["binaural_release_db"] == 0.0 and n0s0["binaural_boost_db"] == 0.0, n0s0
    assert 1.5 < nus0["binaural_release_db"] < 4.0, nus0
    assert npis0["binaural_release_db"] == 6.0, npis0
    assert nus0["binaural_boost_db"] == -nus0["binaural_release_db"] <= 0.0
    assert npis0["threshold_db_eff"] < nus0["threshold_db_eff"] < n0s0["threshold_db_eff"]
    assert n0s0["bmld_ctx_corr"] > 0.95 and npis0["bmld_ctx_corr"] < -0.95
    # Rückwärtskompatibilität: ohne stereo_pair keine Freisetzung.
    c = residual_audibility(res, ctx, SR, temporal_masking=False)
    assert c["binaural_boost_db"] == 0.0
    # Determinismus (§G5 (copilot-instructions.md))
    nus0_b = residual_audibility(res, ctx, SR, temporal_masking=False, stereo_pair=(dio, nu))
    assert nus0_b["binaural_boost_db"] == nus0["binaural_boost_db"]


def test_repair_objective_met_bmld_off_identical():
    """use_bmld=False muss zum bisherigen Mono-Verhalten identisch sein (D-K3-177)."""
    import numpy as np

    from backend.core.dsp.audibility_targets import repair_objective_met

    rng = np.random.default_rng(7)
    sig = rng.normal(0, 0.01, (2, 4096)).astype(np.float64)
    mask = np.zeros(4096, dtype=bool)
    mask[1000:1060] = True
    rep = sig.copy()
    rep[:, 1000:1060] *= 0.02  # Rest in der Defektregion

    base = repair_objective_met(sig, rep, mask, 48000)
    off = repair_objective_met(sig, rep, mask, 48000, use_bmld=False)
    assert base == off


def test_repair_objective_met_bmld_forwards_stereo_pair(monkeypatch):
    """use_bmld=True reicht bei Stereo-Eingang ein Stereo-Paar an residual_audibility (D-K3-177)."""
    import numpy as np

    import backend.core.dsp.audibility_targets as at

    rng = np.random.default_rng(11)
    sig = rng.normal(0, 0.01, (2, 4096)).astype(np.float64)
    mask = np.zeros(4096, dtype=bool)
    mask[1000:1060] = True
    rep = sig.copy()
    rep[:, 1000:1060] *= 0.02

    captured: dict = {}
    real = at.residual_audibility

    def _spy(*args, **kwargs):
        captured["stereo_pair"] = kwargs.get("stereo_pair")
        return real(*args, **kwargs)

    monkeypatch.setattr(at, "residual_audibility", _spy)
    at.repair_objective_met(sig, rep, mask, 48000, use_bmld=True)

    assert captured.get("stereo_pair") is not None
    rest_st, ctx_st = captured["stereo_pair"]
    assert rest_st.ndim == 2 and rest_st.shape[0] == 2
    assert ctx_st.ndim == 2 and ctx_st.shape[0] == 2


def test_repair_objective_met_bmld_mono_fail_closed():
    """Mono-Eingang + use_bmld=True bleibt fail-closed (kein Paar, Ergebnis identisch)."""
    import numpy as np

    from backend.core.dsp.audibility_targets import repair_objective_met

    rng = np.random.default_rng(13)
    sig = rng.normal(0, 0.01, 4096).astype(np.float64)
    mask = np.zeros(4096, dtype=bool)
    mask[1000:1060] = True
    rep = sig.copy()
    rep[1000:1060] *= 0.02

    base = repair_objective_met(sig, rep, mask, 48000)
    on = repair_objective_met(sig, rep, mask, 48000, use_bmld=True)
    assert base == on


def _stationaer(n: int = 2 * SR, seed: int = 7) -> np.ndarray:
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    return 0.2 * np.sin(2 * np.pi * 440 * t) + 0.05 * np.sin(2 * np.pi * 3000 * t) + rng.normal(0, 0.01, n)


@pytest.mark.timeout(120)
def test_schwerpunkt_frame_selbe_domaene_wie_schwelle():
    """D-K3-184: Delta eines stationären Rests = Median der Kontext-Frames (±1 dB).

    Vorher lag der 512er-Ausschnitt am Rand des Hann-Frames und unterschätzte
    das Delta um 16–28 dB gegenüber der voll gewichteten Schwellen-Domäne.
    Seit D-K3-185 wird am berichteten kritischen Band verglichen.
    """
    from backend.core.dsp.audibility_targets import residual_audibility
    from backend.core.dsp.masking_model import _frame_band_energies

    ctx = _stationaer()
    e_db, _ = _frame_band_energies(ctx, SR)
    report = residual_audibility(ctx, ctx, SR)
    median_db = float(np.median(np.asarray(e_db)[:, report["critical_band"]]))
    assert abs(report["delta_db"] - median_db) <= 1.0, (report["delta_db"], median_db)


def _ton(freq: float, amp: float, n: int = 2 * SR) -> np.ndarray:
    return amp * np.sin(2 * np.pi * freq * np.arange(n) / SR)


@pytest.mark.timeout(120)
@pytest.mark.parametrize(
    "rest",
    [
        pytest.param(lambda: _ton(8000.0, 0.003), id="hf_ton_8k_-50dBFS"),
        pytest.param(lambda: np.random.default_rng(3).normal(0, 1e-4, 2 * SR), id="weissrauschen_-80dBFS"),
    ],
)
def test_rest_in_anderem_band_wird_nicht_vom_masker_band_verdeckt(rest):
    """D-K3-185: Ein Rest weitab vom Masker ist hörbar (alt: Schwelle des 440-Hz-Bands deckte ihn ab).

    Alt: 8-kHz-Ton −50 dBFS neben 440 Hz −6 dBFS ⇒ Überschuss −2,9 dB (unhörbar);
    Weißrauschen −80 dBFS ⇒ −39,6 dB. Bandweise mit Ruhehörschwellen-Boden beide hörbar.
    """
    from backend.core.dsp.audibility_targets import residual_audibility

    report = residual_audibility(rest(), _ton(440.0, 0.5), SR)
    assert report["audible"] is True, report
    assert report["objective_met"] is False, report
    assert report["critical_band_hz"] > 1000.0, report


@pytest.mark.timeout(120)
@pytest.mark.parametrize(
    ("rest", "masker"),
    [
        pytest.param(lambda: _ton(1000.0, 0.002), lambda: _ton(1000.0, 0.5), id="gleiche_frequenz_-48dB_unter_masker"),
        pytest.param(
            lambda: np.random.default_rng(4).normal(0, 1e-7, 2 * SR), lambda: _ton(440.0, 0.5), id="float32_boden"
        ),
    ],
)
def test_bandweise_bleibt_maskierter_rest_unhoerbar(rest, masker):
    """D-K3-185 Gegenpin: im Masker-Band verdeckt bzw. unter der Ruhehörschwelle bleibt unhörbar."""
    from backend.core.dsp.audibility_targets import residual_audibility

    report = residual_audibility(rest(), masker(), SR)
    assert report["audible"] is False, report


@pytest.mark.timeout(120)
def test_ath_boden_bindet_in_stillen_baendern():
    """D-K3-185: Die Ruhehörschwelle ist die Untergrenze, nicht die nackte 1e-12-Energie."""
    from backend.core.dsp.audibility_targets import residual_audibility
    from backend.core.dsp.masking_model import ath_band_floor_db

    report = residual_audibility(np.random.default_rng(5).normal(0, 1e-6, 2 * SR), _ton(440.0, 0.5), SR)
    assert report["ath_limited"] is True, report
    assert report["threshold_db"] == pytest.approx(float(ath_band_floor_db(SR)[report["critical_band"]]), abs=0.01)
    assert report["audible"] is False, report


@pytest.mark.timeout(120)
@pytest.mark.parametrize("faktor", [-1.0, 0.0])
def test_totalverlust_oder_inversion_hoerbar(faktor):
    """D-K3-184: Ein Ausgang = −Clean bzw. 0 (Rest = 2·bzw. 1·Kontext) ist hörbar."""
    from backend.core.dsp.audibility_targets import residual_audibility

    ctx = _stationaer()
    report = residual_audibility(faktor * ctx - ctx, ctx, SR)
    assert report["audible"] is True, report
    assert report["objective_met"] is False, report


@pytest.mark.timeout(120)
def test_impuls_delta_positionsinvariant():
    """D-K3-184: Die Frame-Lage hängt nicht mehr von der Position im Hop-Raster ab."""
    from backend.core.dsp.audibility_targets import residual_audibility

    ctx = _tone(amp=0.02)
    deltas = [
        residual_audibility(_click(np.zeros(SR), pos=pos, samples=48, amp=0.5), ctx, SR)["delta_db"]
        for pos in (1000, 20_000, 47_000)
    ]
    assert max(deltas) - min(deltas) <= 0.5, deltas


@pytest.mark.timeout(120)
def test_golden_ear_rueckfuehrung_konvergiert():
    """D-K3-184: inject_at_margin trifft die Ziel-Marge (vorher Echo von margin_db = 6,0)."""
    from backend.core.golden_ear_corpus import DEFECT_CLASSES, calibration_report

    rows = calibration_report(_stationaer(), SR)
    assert {r["defect_class"] for r in rows} == set(DEFECT_CLASSES)
    for row in rows:
        assert abs(row["drift_db"]) <= 1.0, row
        assert row["audible"] is (row["target_margin_db"] > 0.0), row
