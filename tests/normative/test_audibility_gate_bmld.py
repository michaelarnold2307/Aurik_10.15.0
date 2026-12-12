"""test_audibility_gate_bmld.py — Norm-Suite der BMLD-Gate-Integration (D-K3-179).

Inventur 2026-12-12 (Tiefeninventur, Commit 53ac32e0): ``residual_audibility``
(masking_model, BMLD-fähig via D-K3-177) und ``defect_audibility(_from_signal)``
(audibility_gate.py, MPEG-1-Modell) sind ZWEI getrennte Audibility-Modelle —
die EC-Freisetzung (Durlach 1963, N0S0 0 dB, NuS0 ≈ 2,7 dB, NπS0 ≈ 15 dB)
erreichte den Produktions-Defekt-Audibility-Gate nicht. Diese Suite pinnt die
Integration hinter ``use_bmld_audibility`` (Default AUS ⇒ bit-identisch):

  * Default/Flag-AUS: Verdikte bit-identisch zum Bestandsverhalten.
  * Flag-AN: EC-Freisetzung senkt die Schwelle NUR nach unten (Cap 6 dB
    Breitband), konservative Regel — der lautere/audiblere Befund gewinnt
    (mono OR binaural).
  * Fail-closed (§V6 (copilot-instructions.md)): Mono, unbrauchbare Paare und
    Messfehler ⇒ Freisetzung 0 dB ⇒ Mono-Verdikt.

Synthetische Feeds (§G5 (copilot-instructions.md) Determinismus, rein
numpy/scipy, keine Modelle): diotischer 2-kHz-Masker + antiphasischer
500-Hz-Anteil ⇒ Lowband-Korrelation des Kontexts ≈ −1 (Nπ), diotischer
Defekt ⇒ Ziel-Korrelation ≈ +1 (S0).
"""

from __future__ import annotations

import numpy as np
import pytest

import backend.core.defect_audibility_gate as dag
import backend.core.dsp.audibility_gate as ag
import backend.core.music_model_flags as mflags

SR = 48_000


def _npis0_feed(defect_amp: float = 0.01, defect_hz: float = 2000.0, n_sec: float = 1.5):
    """NπS0-artiges Stereo (2, N): diotischer 2-kHz-Masker + antiphasischer 500-Hz-Anteil.

    L = masker(2 kHz) + anti(500 Hz), R = masker(2 kHz) − anti(500 Hz):
    das Mono-Mittel ist der diotische 2-kHz-Masker (MPEG-1-Bein sieht einen
    echten Masker, analog TestCanonicalConsolidation), die Lowband-Korrelation
    (250 Hz–1 kHz) des Kontexts ist ≈ −1 (nur der antiphasische Anteil liegt im
    Band). Der Defekt (diotischer Ton-Burst bei ``defect_hz``) ersetzt die
    Region 1.00 s–1.03 s in beiden Kanälen identisch ⇒ Ziel-Korrelation ≈ +1.
    """
    n = int(n_sec * SR)
    t = np.arange(n) / SR
    masker = 0.3 * np.sin(2.0 * np.pi * 2000.0 * t)
    anti = 0.9 * np.sin(2.0 * np.pi * 500.0 * t)
    left = masker + anti
    right = masker - anti
    d0, d1 = int(1.0 * SR), int(1.03 * SR)
    defect = defect_amp * np.sin(2.0 * np.pi * defect_hz * t[d0:d1])
    left[d0:d1] = defect
    right[d0:d1] = defect
    stereo = np.stack([left, right]).astype(np.float32)
    mono = stereo.mean(axis=0)
    return mono, stereo, d0, d1


@pytest.mark.timeout(120)
def test_default_use_bmld_off_bit_identical_core():
    """Default/`use_bmld=False` ist bit-identisch — auch gegen den explizit geravelten Mono-Eingang."""
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=0.01)
    default = ag.defect_audibility(stereo, SR, d0, d1)
    off = ag.defect_audibility(stereo, SR, d0, d1, use_bmld=False)
    raveled = ag.defect_audibility(stereo.ravel(), SR, d0, d1)
    assert default == off
    assert default == raveled
    assert set(default) == {"audible", "delta_db", "threshold_db", "skippable"}


@pytest.mark.timeout(120)
def test_from_signal_off_bit_identical_with_stereo_attached():
    """Ein angehängtes Stereo-Paar ohne Flag ändert nichts am Verdikt (D-K3-179)."""
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=0.01)
    sig_plain = ag.SanitizedSignal(mono)
    sig_st = ag.SanitizedSignal(mono, stereo=stereo)
    a = ag.defect_audibility_from_signal(sig_plain, SR, d0, d1)
    b = ag.defect_audibility_from_signal(sig_st, SR, d0, d1, use_bmld=False)
    assert a == b
    assert sig_st.stereo is not None


@pytest.mark.timeout(120)
def test_bmld_npis0_cap_6db_flips_verdict():
    """BMLD-Formel vs. MPEG-1-Kurve: NπS0 senkt die Schwelle um den Breitband-Cap (6 dB);

    ein Defekt knapp unter der mono-auralen MPEG-1-Schwelle wird binaural hörbar
    (konservative Regel: der lautere/audiblere Befund gewinnt). Der Defekt liegt
    im Lowband (500 Hz), damit der Kontext ohne ausgenullte Defektstelle messbar
    bleibt (Selbstmaskierungs-Regel, audibility_gate-Muster).
    """
    probe_amp = 0.01
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=probe_amp, defect_hz=500.0)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    ref = ag.defect_audibility_from_signal(sig, SR, d0, d1, lo_hz=200.0)
    thr = float(ref["threshold_db"])
    delta0 = float(ref["delta_db"])
    assert delta0 < thr, f"Probe darf nicht bereits hörbar sein: {ref}"
    # Ziel: mono-Delta ≈ Schwelle − 3 dB (maskiert), binaural ≈ Schwelle + 3 dB (Cap 6 dB).
    target_delta = thr - 3.0
    amp = probe_amp * 10.0 ** ((target_delta - delta0) / 20.0)
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=amp, defect_hz=500.0)
    sig2 = ag.SanitizedSignal(mono, stereo=stereo)
    mono_v = ag.defect_audibility_from_signal(sig2, SR, d0, d1, lo_hz=200.0)
    bmld_v = ag.defect_audibility_from_signal(sig2, SR, d0, d1, lo_hz=200.0, use_bmld=True)
    assert mono_v["audible"] is False, f"Mono-Bein erwartet maskiert: {mono_v}"
    assert bmld_v["audible"] is True, f"Binaural-Bein erwartet hörbar: {bmld_v}"
    assert bmld_v["audible_bmld"] is True
    assert bmld_v["binaural_release_db"] == pytest.approx(6.0, abs=0.5)
    assert bmld_v["threshold_db_bmld"] == pytest.approx(thr - 6.0, abs=0.5)
    assert bmld_v["threshold_db"] == mono_v["threshold_db"]  # MPEG-1-Bein unverändert
    assert bmld_v["delta_db"] == mono_v["delta_db"]
    # Kontext-Korrelation ≈ −1 (Nπ), Ziel ≈ +1 (S0) — Defektstelle im Kontext ausgenullt.
    assert bmld_v["bmld_ctx_corr"] < -0.9
    assert bmld_v["bmld_rest_corr"] > 0.9
    # Determinismus (§G5 (copilot-instructions.md))
    bmld_v2 = ag.defect_audibility_from_signal(sig2, SR, d0, d1, lo_hz=200.0, use_bmld=True)
    assert bmld_v2 == bmld_v


@pytest.mark.timeout(120)
def test_bmld_n0s0_no_release():
    """Diotischer Kontext + diotischer Defekt ⇒ EC-Freisetzung 0 dB ⇒ Verdikt identisch zum Mono-Bein."""
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    tone = (0.3 * np.sin(2.0 * np.pi * 2000.0 * t)).astype(np.float32)
    d0, d1 = int(1.0 * SR), int(1.03 * SR)
    tone[d0:d1] = 0.5 * np.sin(2.0 * np.pi * 2000.0 * t[d0:d1])
    stereo = np.stack([tone, tone])
    mono = tone
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    base = ag.defect_audibility_from_signal(sig, SR, d0, d1)
    bmld = ag.defect_audibility_from_signal(sig, SR, d0, d1, use_bmld=True)
    assert bmld["binaural_release_db"] == 0.0
    assert bmld["audible_bmld"] == base["audible"]
    assert bmld["audible"] == base["audible"]
    assert bmld["threshold_db_bmld"] == base["threshold_db"]


@pytest.mark.timeout(120)
def test_bmld_fail_closed_mono_and_invalid_pairs():
    """Mono-Eingang und unbrauchbare Stereo-Paare ⇒ Freisetzung 0 dB ⇒ Mono-Verdikt (§V6 (copilot-instructions.md))."""
    mono, _, d0, d1 = _npis0_feed(defect_amp=0.01)
    base = ag.defect_audibility(mono, SR, d0, d1)
    on = ag.defect_audibility(mono, SR, d0, d1, use_bmld=True)
    assert on["audible"] == base["audible"]
    assert on["binaural_release_db"] == 0.0
    # 3-Kanal-Paar wird verworfen (Layout-Invariante: channels-first (2, N)).
    bad3 = np.zeros((3, SR), dtype=np.float32)
    sig3 = ag.SanitizedSignal(mono, stereo=bad3)
    assert sig3.stereo is None
    v3 = ag.defect_audibility_from_signal(sig3, SR, d0, d1, use_bmld=True)
    assert v3["binaural_release_db"] == 0.0
    assert v3["audible"] == base["audible"]
    # Kein Paar: identisch.
    v_none = ag.defect_audibility_from_signal(ag.SanitizedSignal(mono), SR, d0, d1, use_bmld=True)
    assert v_none["binaural_release_db"] == 0.0
    assert v_none["audible"] == base["audible"]


@pytest.mark.timeout(120)
def test_bmld_measurement_error_fail_closed(monkeypatch):
    """Messfehler im BMLD-Bein ⇒ fail-closed 0 dB, Verdikt = Mono-Bein (§V6 (copilot-instructions.md))."""
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=0.01)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    base = ag.defect_audibility_from_signal(sig, SR, d0, d1)

    def _boom(*_args, **_kwargs):
        raise RuntimeError("simulierter BMLD-Messfehler")

    monkeypatch.setattr(ag, "_binaural_release", _boom)
    v = ag.defect_audibility_from_signal(sig, SR, d0, d1, use_bmld=True)
    assert v["binaural_release_db"] == 0.0
    assert v["audible"] == base["audible"]
    assert v["audible_bmld"] == base["audible"]


@pytest.mark.timeout(120)
def test_oder_regel_lauterer_befund_gewinnt():
    """Konservative OR-Regel: mono hörbar ⇒ hörbar; beide unhörbar ⇒ unhörbar."""
    # Mono-Bein bereits hörbar (lauter Defekt): bleibt hörbar, nie unhörbarer.
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=1.0)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    base = ag.defect_audibility_from_signal(sig, SR, d0, d1)
    bmld = ag.defect_audibility_from_signal(sig, SR, d0, d1, use_bmld=True)
    assert base["audible"] is True
    assert bmld["audible"] is True
    assert bmld["audible"] == bool(base["audible"] or bmld["audible_bmld"])
    # N0S0: beide unhörbar (leiser Defekt, keine Freisetzung).
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    tone = (0.3 * np.sin(2.0 * np.pi * 2000.0 * t)).astype(np.float32)
    d0, d1 = int(1.0 * SR), int(1.03 * SR)
    tone[d0:d1] = 0.01 * np.sin(2.0 * np.pi * 2000.0 * t[d0:d1])
    sig2 = ag.SanitizedSignal(tone, stereo=np.stack([tone, tone]))
    base2 = ag.defect_audibility_from_signal(sig2, SR, d0, d1)
    bmld2 = ag.defect_audibility_from_signal(sig2, SR, d0, d1, use_bmld=True)
    assert base2["audible"] is False
    assert bmld2["audible"] is False


@pytest.mark.timeout(120)
def test_bmld_zwicker_path_merges():
    """Der Zwicker-Pfad (ISO 532-1) führt die BMLD-Freisetzung ebenfalls aus; ohne Flag bit-identisch."""
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=0.01)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    base = ag.defect_audibility_from_signal(sig, SR, d0, d1, model="zwicker")
    v = ag.defect_audibility_from_signal(sig, SR, d0, d1, model="zwicker", use_bmld=True)
    assert v["binaural_release_db"] == pytest.approx(6.0, abs=0.5)
    assert v["audible"] == bool(base["audible"] or v["audible_bmld"])  # OR-Semantik
    off = ag.defect_audibility_from_signal(sig, SR, d0, d1, model="zwicker", use_bmld=False)
    assert off == base


@pytest.mark.timeout(120)
def test_bmld_empty_defect_skippable():
    """Leere Defektregion: unverändert skippable, keine BMLD-Schlüssel (Bestandsverhalten)."""
    mono, stereo, _, _ = _npis0_feed(defect_amp=0.01)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    v = ag.defect_audibility_from_signal(sig, SR, 100, 100, use_bmld=True)
    assert v == {"audible": False, "delta_db": 0.0, "threshold_db": 0.0, "skippable": True}


@pytest.mark.timeout(120)
def test_canonical_gate_off_bit_identical():
    """Kanonische Verdikte: Mono- und Stereo-Eingang mit Flag AUS sind identisch."""
    mono, stereo, _, _ = _npis0_feed(defect_amp=0.01)
    locs = {"clicks": [(1.0, 1.03)]}
    a = dag.canonical_audibility_verdicts(mono, SR, locs)
    b = dag.canonical_audibility_verdicts(stereo, SR, locs, use_bmld=False)
    assert a == b


@pytest.mark.timeout(120)
def test_canonical_gate_bmld_on_reaches_production(monkeypatch):
    """Produktions-Gate (evaluate_defect_audibility): Flag AN lässt die EC-Freisetzung
    in den Status einfließen — ein mono-aural maskierter Restdefekt wird binaural
    hörbar (masked → audible); Flag AUS bleibt bit-identisch zum Bestandsverhalten.
    """
    # Kalibrierung über die Kern-Instanz mit dem kanonischen Band von "clicks" (1200–16000 Hz).
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=0.01, defect_hz=2000.0)
    sig = ag.SanitizedSignal(mono, stereo=stereo)
    ref = ag.defect_audibility_from_signal(sig, SR, d0, d1, lo_hz=1200.0, hi_hz=16000.0)
    thr = float(ref["threshold_db"])
    delta0 = float(ref["delta_db"])
    amp = 0.01 * 10.0 ** ((thr - 3.0 - delta0) / 20.0)
    mono, stereo, d0, d1 = _npis0_feed(defect_amp=amp, defect_hz=2000.0)
    sig2 = ag.SanitizedSignal(mono, stereo=stereo)
    mono_v = ag.defect_audibility_from_signal(sig2, SR, d0, d1, lo_hz=1200.0, hi_hz=16000.0)
    bmld_v = ag.defect_audibility_from_signal(sig2, SR, d0, d1, lo_hz=1200.0, hi_hz=16000.0, use_bmld=True)
    assert mono_v["audible"] is False, f"Mono-Bein erwartet maskiert: {mono_v}"
    assert bmld_v["audible"] is True, f"Binaural-Bein erwartet hörbar: {bmld_v}"

    data = {"clicks": {"pre": 0.5, "post": 0.20}}  # post 0.2 ≥ thr 0.06 (vinyl) ⇒ kanonischer Kandidat
    locs = {"clicks": [(1.0, 1.03)]}
    rep_off = dag.evaluate_defect_audibility(
        data, material_key="vinyl", audio=stereo, sample_rate=SR, defect_locations=locs
    )
    assert rep_off.per_type["clicks"]["status"] == "masked"
    assert rep_off.per_type["clicks"]["evidence"] == "canonical_masking"
    assert rep_off.gate_passed is True
    rep_off_again = dag.evaluate_defect_audibility(
        data, material_key="vinyl", audio=stereo, sample_rate=SR, defect_locations=locs
    )
    assert rep_off_again.to_metadata() == rep_off.to_metadata()  # Determinismus (§G5 (copilot-instructions.md))

    monkeypatch.setattr(mflags, "use_bmld_audibility", True)
    rep_on = dag.evaluate_defect_audibility(
        data, material_key="vinyl", audio=stereo, sample_rate=SR, defect_locations=locs
    )
    assert rep_on.per_type["clicks"]["status"] == "audible"
    assert rep_on.per_type["clicks"]["canon_audible"] is True
    assert rep_on.gate_passed is False
    assert rep_on.n_audible_unmasked == 1
    assert rep_on.improvable_types == ["clicks"]


@pytest.mark.timeout(120)
def test_canonical_gate_explicit_off_not_overridden_by_flag(monkeypatch):
    """Explizites `use_bmld=False` bleibt fail-closed, auch wenn das Modul-Flag AN steht."""
    _, stereo, _, _ = _npis0_feed(defect_amp=0.01)
    locs = {"clicks": [(1.0, 1.03)]}
    baseline = dag.canonical_audibility_verdicts(stereo, SR, locs, use_bmld=False)
    monkeypatch.setattr(mflags, "use_bmld_audibility", True)
    off = dag.canonical_audibility_verdicts(stereo, SR, locs, use_bmld=False)
    on = dag.canonical_audibility_verdicts(stereo, SR, locs)  # liest das Flag
    assert off == baseline
    # Schwacher Probe-Defekt (amp 0.01) bleibt auch binaural maskiert —
    # Verdikt-Form und -Werte sind mit Flag AN identisch.
    assert on == baseline
