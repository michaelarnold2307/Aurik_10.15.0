"""§SOTA-PSY-A1: Audibility-Gate — „Ist der Defekt über der Maskierungsschwelle hörbar?“

Hörordnung §4: Reparatur gilt als abgeschlossen, wenn ein Defekt UNTER der
psychoakustischen Maskierungsschwelle liegt — nicht wenn sein Messwert Null
ist. Dieses Modul ist die wiederverwendbare Gate-Funktion für die
reparierenden Phasen (Rollout gemäß Roadmap-Expansionsmatrix PSY-A1):

  - `defect_audibility(...)`: Masker = Kontext um den Defekt (links+rechts),
    Defekt-Energie = Δ gegen die Kontext-Schätzung; Bark-Band-Maskierung
    nach masking_model.band_audibility (ISO 11172-3-Modell).
  - Phasen-Konvention: `audible=False` ⇒ Defekt überspringen (keine
    Reparatur nötig, Never-worsen durch Nichtstun gewahrt) und im
    Metadaten-Zähler `subaudible_defects_skipped` führen.
  - BMLD (D-K3-179, Hörordnung §4 L3): optional — hinter ``use_bmld`` bzw.
    dem Produktions-Flag ``use_bmld_audibility`` (Default AUS ⇒
    bit-identisch zum Bestandsverhalten) senkt die EC-Freisetzung
    (interaural_cues.bmld_release_db, Durlach 1963, NπS0 ≈ 15 dB,
    Breitband-Cap 6 dB) die Schwelle NUR nach unten (Defekt hörbarer, nie
    unhörbarer); konservative Regel: der lautere/audiblere der beiden
    Befunde gewinnt (mono OR binaural).

Deterministisch (§G5 (GEBOTE.md)); rein numpy/scipy.
"""

from __future__ import annotations

import logging

import numpy as np

logger = logging.getLogger(__name__)

_DEFAULT_LO_HZ = 800.0
_DEFAULT_HI_HZ = 10000.0
_DEFAULT_CONTEXT_MS = 250.0


def _threshold_with_jnd_floor(threshold_db: float) -> float:
    """§4 Hörordnung (hoerordnung.instructions.md, „10-Log-Summen Masking JND"):
    die Hörbarkeits-Schwelle ist die ENERGIESUMME aus Maskierungsschwelle und
    generischer Pegel-JND (hearing_jnd `level_broadband` = 1 dB, Mills 1960).

    SOTA-Konsistenz (2026-09-25): Auch ohne Maskierung (Stille) bleibt ein
    Defekt unter der JND unhoerbar — eine Hör-Instanz, eine Wahrheit.

    Domänen-Vertrag (Befund 2026-09-25): Der Floor gilt nur im dB-SPL-Domäne
    (Zwicker-Pfad, ISO 532-1) — dort ist die Pegel-JND physikalisch definiert.
    Der MPEG-1-Pfad misst in relativen Energie-Einheiten; eine JND-Summe dort
    verschiebt kalibrierte Aktivierungen um mehrere dB (Test-Befund:
    `test_psy_a1_real_band_does_not_deactivate_phase`) und verstoesst gegen
    §G5 (copilot-instructions.md) Bestandsverhalten (Default `mpeg1`).
    """
    from backend.core.dsp.hearing_jnd import jnd as _jnd

    try:
        _jnd_db = float(_jnd("level_broadband"))
    except Exception:  # §V6 (copilot-instructions.md): Floor nie blockierend
        logger.warning(
            "audibility_gate: JND(level_broadband) nicht verfügbar -> Floor unverändert (%.2f dB) (§V6, copilot-instructions.md)",
            threshold_db,
        )
        return float(threshold_db)
    return float(10.0 * np.log10(10.0 ** (float(threshold_db) / 10.0) + 10.0 ** (_jnd_db / 10.0)))


class SanitizedSignal:
    """§PERF-R6 (2026-09-19): defekt-unabhängige Signal-Sanitisierung EINMAL je Signal.

    ``defect_audibility`` saniert je Aufruf das KOMPLETTE Signal
    (``nan_to_num`` + float32-Konvertierung + ``ravel``) — bei 7426
    Klick-Verdikten je 30-s-Chunk (phase_27, Test-Material) waren das
    gemessen 30 s ``nan_to_num`` + 15 s Konvertierungs-Kopien von 52 s
    Gesamtlaufzeit. Die Sanitisierung hängt nicht vom Defekt ab ⇒ einmal
    je Signal; die Verdikte bleiben bit-identisch (gleiche Operationen,
    gleiche Werte).

    ``stereo`` (D-K3-179): optionales channels-first-Paar (2, N) desselben
    Signals — nur belegt, wenn der Aufrufer es explizit mitgibt (BMLD-
    Freisetzung hinter ``use_bmld_audibility``). ``arr`` bleibt in jedem
    Fall exakt die bisherige Mono-Kollabierung (bit-identisches
    Bestandsverhalten); unbrauchbare Paare werden verworfen (fail-closed).
    """

    __slots__ = ("arr", "n", "stereo")

    def __init__(self, x: np.ndarray, *, stereo: np.ndarray | None = None) -> None:
        self.arr = np.nan_to_num(np.asarray(x, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0).ravel()
        self.n = len(self.arr)
        self.stereo = None
        if stereo is not None:
            _st = np.nan_to_num(np.asarray(stereo, dtype=np.float32), nan=0.0, posinf=0.0, neginf=0.0)
            if _st.ndim == 2 and _st.shape[0] == 2 and _st.shape[1] > 0:
                self.stereo = _st


def defect_audibility(
    x: np.ndarray,
    sr: int,
    defect_start: int,
    defect_end: int,
    lo_hz: float = _DEFAULT_LO_HZ,
    hi_hz: float = _DEFAULT_HI_HZ,
    context_ms: float = _DEFAULT_CONTEXT_MS,
    model: str = "mpeg1",
    use_bmld: bool = False,
) -> dict[str, float | bool]:
    """Verdikt über die Hörbarkeit eines Defekts oberhalb der Maskierungsschwelle.

    Args:
        x: Mono-Signal (float), Defekt unverändert enthalten.
        sr: Abtastrate.
        defect_start/defect_end: Defektgrenzen in Samples.
        lo_hz/hi_hz: relevante Bandgrenzen (Default 800 Hz–10 kHz).
        context_ms: Kontextbreite links/rechts als Masker-Schätzung.
        model: Maskierungsmodell — "mpeg1" (ISO 11172-3, Default) oder
            "zwicker" (§SOTA-PSY-A2/Q9, ISO 532-1). Default "mpeg1" ändert
            das Bestandsverhalten NICHT (§G5 (GEBOTE.md) Determinismus);
            bei Import-/Berechnungsfehlern des Zwicker-Pfades wird auf
            MPEG-1 zurückgefallen (fail-open §V6 (copilot-instructions.md)).
        use_bmld: D-K3-179 (Hörordnung §4 L3) — bei Stereo-Eingang (2, N)
            wird das channels-first-Paar mitgereicht, damit die
            EC-Freisetzung (Durlach 1963) die effektive Schwelle nur SENKEN
            kann (fail-closed boost=0). Default AUS ⇒ bit-identisch zum
            Bestandsverhalten; Aktivierung nur über
            ``music_model_flags.use_bmld_audibility`` (§4-Sign-off vor Flip).

    Returns:
        {"audible", "delta_db", "threshold_db", "skippable"} — deterministisch.
        skippable = True, wenn der Defekt unter der Schwelle liegt (keine
        Reparatur nötig — §4-Vertrag). Bei ``use_bmld=True`` zusätzlich
        ``binaural_release_db``, ``threshold_db_bmld``, ``audible_bmld``,
        ``bmld_ctx_corr``, ``bmld_rest_corr``.
    """
    _st: np.ndarray | None = None
    if use_bmld:
        _x = np.asarray(x, dtype=np.float32)
        if _x.ndim == 2 and _x.shape[0] == 2 and _x.shape[1] > 0:
            _st = _x
    return defect_audibility_from_signal(
        SanitizedSignal(x, stereo=_st),
        sr,
        defect_start,
        defect_end,
        lo_hz,
        hi_hz,
        context_ms,
        model,
        use_bmld=use_bmld,
    )


def defect_audibility_from_signal(
    sig: SanitizedSignal,
    sr: int,
    defect_start: int,
    defect_end: int,
    lo_hz: float = _DEFAULT_LO_HZ,
    hi_hz: float = _DEFAULT_HI_HZ,
    context_ms: float = _DEFAULT_CONTEXT_MS,
    model: str = "mpeg1",
    use_bmld: bool = False,
) -> dict[str, float | bool]:
    """§PERF-R6: Verdikt auf vorbereitetem Signal — identische Semantik/Werte zu
    ``defect_audibility`` (bit-identisch), aber ohne erneute Vollsignal-
    Sanitisierung je Aufruf.

    ``use_bmld`` (D-K3-179): nutzt ``sig.stereo`` für die EC-Freisetzung
    (nur Schwellensenkung, fail-closed boost=0) — s. ``_apply_bmld_verdict``.
    """
    arr = sig.arr
    n = sig.n
    d0 = max(0, int(defect_start))
    d1 = min(n, int(defect_end))
    if d1 <= d0:
        return {"audible": False, "delta_db": 0.0, "threshold_db": 0.0, "skippable": True}
    ctx = int(context_ms * sr / 1000.0)
    w0 = max(0, d0 - ctx)
    w1 = min(n, d1 + ctx)
    before = arr[w0:w1].copy()
    before[d0 - w0 : d1 - w0] = 0.0
    if model == "zwicker":
        try:
            _zv = _defect_audibility_zwicker(arr, sr, d0, d1, before, lo_hz, hi_hz)
            return _apply_bmld_verdict(
                bool(_zv["audible"]),
                float(_zv["delta_db"]),
                float(_zv["threshold_db"]),
                sig,
                sr,
                d0,
                d1,
                w0,
                w1,
                use_bmld,
            )
        except Exception as _exc:  # §V6 (copilot-instructions.md): Rückfall MPEG-1
            logger.debug(
                "Zwicker-Gate fehlgeschlagen (%s) — Rückfall auf MPEG-1 (§V6 (copilot-instructions.md)).", _exc
            )
            # durchfallen zum MPEG-1-Pfad unten
    try:
        from backend.core.dsp.masking_model import bark_band_edges, compute_masking_threshold_db

        # Masker = Kontext (Defekt-Region im „Vorher“ genullt); Schwelle über
        # das 75. Perzentil der Frame-Schwellen je Band (robust gegen
        # einzelne Ausreißer-Frames).
        thr, _ = compute_masking_threshold_db(before, sr)
        edges = bark_band_edges(sr)
        band_idx = np.where((edges[:-1] < hi_hz) & (edges[1:] > lo_hz))[0]
        if len(band_idx) == 0:
            return {"audible": False, "delta_db": 0.0, "threshold_db": 0.0, "skippable": True}
        threshold_db = float(np.max(np.percentile(thr[:, band_idx], 75, axis=0)))
        # KEIN JND-Floor im MPEG-1-Pfad (§G5 (copilot-instructions.md)
        # Bestandsverhalten; rel. Energie-Einheiten) — s. _threshold_with_jnd_floor.

        # Defekt-Energie: ZENTRIERT auf den Defekt (512-Punkt-Hann), damit das
        # Verdikt nicht von der globalen Frame-Ausrichtung abhängt
        # (Befund 2026-09-14: band_audibility ist mit hop=n_fft
        # ausrichtungsabhängig und für Impuls-Gates ungeeignet).
        n_fft_d = 512
        seg = arr[d0:d1].astype(np.float64)
        if len(seg) < n_fft_d:
            pad_l = (n_fft_d - len(seg)) // 2
            seg = np.pad(seg, (pad_l, n_fft_d - len(seg) - pad_l))
        else:
            # ZENTRUM statt Anfang: lange Defekt-Regionen (z. B. gepaddete
            # Splice-Fenster) tragen die Defekt-Energie meist in der Mitte —
            # der Anfang wäre reiner Kontext (Befund 2026-09-14, phase_56).
            off = (len(seg) - n_fft_d) // 2
            seg = seg[off : off + n_fft_d]
        win = np.hanning(n_fft_d)
        spec_d = np.abs(np.fft.rfft(seg * win, n=n_fft_d)) ** 2
        freqs = np.fft.rfftfreq(n_fft_d, d=1.0 / sr)
        e_d = np.array(
            [np.sum(spec_d[(freqs >= edges[b]) & (freqs < edges[b + 1])]) for b in band_idx], dtype=np.float64
        )
        delta_db = float(10.0 * np.log10(np.max(e_d) + 1e-12))
        audible = bool(delta_db > threshold_db)
        return _apply_bmld_verdict(audible, delta_db, threshold_db, sig, sr, d0, d1, w0, w1, use_bmld)
    except Exception as _exc:  # §V6 (copilot-instructions.md): nie blockieren
        logger.warning(
            "Audibility-Gate fehlgeschlagen (%s) — Reparatur freigegeben (§V6 (copilot-instructions.md)).", _exc
        )
        return {"audible": True, "delta_db": 0.0, "threshold_db": 0.0, "skippable": False}


def _binaural_release(rest_st: np.ndarray, ctx_st: np.ndarray, sr: int) -> tuple[float, float, float]:
    """EC-Freisetzung (Durlach 1963) aus den Lowband-Korrelationen (250 Hz–1 kHz).

    Argument-Reihenfolge wie in ``audibility_targets.residual_audibility``
    (D-K3-177): Masker = Kontext, Ziel = Rest. Breitband-Cap identisch zur
    Zielabnahme (``audibility_targets._BINAURAL_RELEASE_MAX_DB`` = 6 dB) — die
    vollen ~15 dB gelten bei ~500 Hz, oberhalb ~1,5 kHz fällt der Effekt auf
    wenige dB (Durlach & Colburn 1978). Fehler propagieren zum Aufrufer
    (dort fail-closed 0 dB, §V6 (copilot-instructions.md)).
    """
    from backend.core.dsp.interaural_cues import bmld_release_db, compute_interaural_profile

    rest_corr = float(compute_interaural_profile(rest_st, sr).lowband_corr)
    ctx_corr = float(compute_interaural_profile(ctx_st, sr).lowband_corr)
    try:
        from backend.core.dsp.audibility_targets import _BINAURAL_RELEASE_MAX_DB

        _cap_db = float(_BINAURAL_RELEASE_MAX_DB)
    except Exception:  # fail-closed: lokaler Konstanten-Fallback (6 dB)
        _cap_db = 6.0
    release_db = float(min(float(_cap_db), bmld_release_db(ctx_corr, rest_corr)))
    return release_db, ctx_corr, rest_corr


def _apply_bmld_verdict(
    audible: bool,
    delta_db: float,
    threshold_db: float,
    sig: SanitizedSignal,
    sr: int,
    d0: int,
    d1: int,
    w0: int,
    w1: int,
    use_bmld: bool,
) -> dict[str, float | bool]:
    """D-K3-179: EC-Freisetzung in der Gate-Entscheidung (nur bei ``use_bmld``).

    Ohne Flag: exakt das bisherige 4-Schlüssel-Verdikt (bit-identisch zum
    Bestandsverhalten). Mit Flag wird die binaurale Maskierungs-Freisetzung
    (Durlach 1963, NπS0 ≈ 15 dB, Breitband-Cap 6 dB) von der MPEG-1-/
    Zwicker-Schwelle ABGEZOGEN — die Freisetzung kann die Schwelle nur SENKEN
    (Defekt hörbarer, nie unhörbarer), nie anheben. Konservative Regel: der
    lautere/audiblere der beiden Befunde gewinnt (mono OR binaural).
    Fail-closed (§V6 (copilot-instructions.md)): fehlendes/unbrauchbares Paar
    oder Messfehler ⇒ Freisetzung 0 dB ⇒ Mono-Verdikt.
    """
    base: dict[str, float | bool] = {
        "audible": audible,
        "delta_db": round(delta_db, 2),
        "threshold_db": round(threshold_db, 2),
        "skippable": not audible,
    }
    if not use_bmld:
        return base
    release_db = 0.0
    ctx_corr = 0.0
    rest_corr = 0.0
    if sig.stereo is not None:
        try:
            _st = sig.stereo
            _rest_st = _st[:, d0:d1]
            _ctx_st = _st[:, w0:w1].copy()
            _ctx_st[:, d0 - w0 : d1 - w0] = 0.0  # Masker ohne Ziel (kein Selbst-Maskieren)
            release_db, ctx_corr, rest_corr = _binaural_release(_rest_st, _ctx_st, sr)
        except Exception as _exc:  # §V6 (copilot-instructions.md): fail-closed 0 dB
            logger.debug("audibility_gate: BMLD-Freisetzung nicht berechenbar (fail-closed 0 dB): %s", _exc)
            release_db = 0.0
    thr_bmld = threshold_db - release_db
    audible_bmld = bool(delta_db > thr_bmld)
    out = dict(base)
    out["audible"] = bool(audible or audible_bmld)
    out["skippable"] = not bool(out["audible"])
    out["threshold_db_bmld"] = round(thr_bmld, 2)
    out["binaural_release_db"] = round(release_db, 2)
    out["audible_bmld"] = audible_bmld
    out["bmld_ctx_corr"] = round(ctx_corr, 3)
    out["bmld_rest_corr"] = round(rest_corr, 3)
    return out


def _defect_audibility_zwicker(
    arr: np.ndarray,
    sr: int,
    d0: int,
    d1: int,
    before: np.ndarray,
    lo_hz: float,
    hi_hz: float,
) -> dict[str, float | bool]:
    """Zwicker-Pfad des Audibility-Gates (§SOTA-PSY-A2/Q9, ISO 532-1).

    Maskierungsschwelle aus ``zwicker_masking_threshold_db`` (dB SPL) statt
    des MPEG-1-Bark-Modells. Der Defekt-Delta wird in derselben dB-SPL-Domäne
    gemessen (Kurzform im 1/3-Oktav-Band des relevanten Bereichs), damit
    ``audible = delta_db > threshold_db`` semantisch konsistent bleibt.

    Fehler propagieren nach oben (dort Rückfall auf MPEG-1 gemäß
    §V6 (copilot-instructions.md)). Deterministisch, layout-sicher.
    """
    from backend.core.dsp.zwicker_loudness import zwicker_masking_threshold_db

    thr_spl, freq_hz = zwicker_masking_threshold_db(before, sr)
    # Schwelle auf [lo,hi] beschränkt; 75. Perzentil wie im MPEG-1-Pfad als
    # robuste Zusammenfassung gegen Ausreißer.
    band = (freq_hz >= lo_hz) & (freq_hz <= hi_hz)
    if not band.any():
        return {"audible": False, "delta_db": 0.0, "threshold_db": 0.0, "skippable": True}
    threshold_db = float(np.max(np.percentile(thr_spl[band], 75)))
    threshold_db = _threshold_with_jnd_floor(threshold_db)  # §4 Hörordnung: + Pegel-JND

    # Defekt-Delta: dB SPL des lautesten 1/3-Oktav-Bands im zentrierten Signal
    # (analog zur defekt-zentrierten Messung des MPEG-1-Pfades).
    from backend.core.dsp.zwicker_loudness import _third_octave_levels_db_spl

    seg = arr[d0:d1].astype(np.float64)
    n_fft_d = 512
    if len(seg) < n_fft_d:
        pad_l = (n_fft_d - len(seg)) // 2
        seg = np.pad(seg, (pad_l, n_fft_d - len(seg) - pad_l))
    else:
        off = (len(seg) - n_fft_d) // 2
        seg = seg[off : off + n_fft_d]
    levels = _third_octave_levels_db_spl(seg, sr)
    delta_db = float(np.max(levels))
    delta_db = max(delta_db, -200.0)

    audible = bool(delta_db > threshold_db)
    return {
        "audible": audible,
        "delta_db": round(delta_db, 2),
        "threshold_db": round(threshold_db, 2),
        "skippable": not audible,
    }


def reparatur_energie_plausibel(
    eingang: np.ndarray,
    ausgang: np.ndarray,
    start: int,
    end: int,
    faktor: float = 0.5,
) -> bool:
    """Energie-Plausibilitäts-Guard für Region-Reparaturen (Befund 2026-12-14).

    Hörsitzung 5bdf8dd63b67 + Kanal-Probe: 13 von 17 Witness-Köpfen senkten die
    Regions-Energie auf 0,5–14 % (−17…−46 dB) — hörbare Musik-Dropouts. Eine
    Reparatur, die die Energie der Reparatur-Region um mehr als 6 dB senkt
    (Faktor < 0,5), ist kein chirurgischer Eingriff, sondern ein Aussetzer —
    ``False`` (Vorbelegung, Hörpanel offen; Muster D-K3-160 Pegel-Plausibilität).

    Kanonischer Ort für ALLE Region-Reparaturen (Witness-Köpfe nutzen die
    maskenbasierte Variante in ``witness_detektor``; die Pipeline-Verdrahtung
    im chirurgischen Reparatur-Loop folgt separat — D-K3-184-Vorbereitung).
    """
    e = np.asarray(eingang, dtype=np.float64)
    a = np.asarray(ausgang, dtype=np.float64)
    if a.shape != e.shape or start < 0 or end <= start or end > len(e):
        return True
    seg_e = e[start:end]
    seg_a = a[start:end]
    rms_e = float(np.sqrt(np.mean(seg_e**2)) + 1e-12)
    rms_a = float(np.sqrt(np.mean(seg_a**2)) + 1e-12)
    return bool(rms_a >= faktor * rms_e)
