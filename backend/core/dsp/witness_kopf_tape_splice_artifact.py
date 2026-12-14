"""Witness-Kopf tape_splice_artifact — Produktions-DSP für den Reparatur-Kopf (DRT-7-Verdrahtung).

D-K3-95-Folge (2026-11-21). Der Kopf `models/klassen_koepfe/witness_tape_splice_artifact_best.pt`
wurde defekt-spezifisch auf k398-Regionen trainiert (leak-frei). Das
Produktions-Pfad-Gate (DRT-7, Spec 26: alle Reparatur-Kandidaten brauchen den
Gate-Lauf über den PRODUKTIONS-Pfad — Trigger-Maske + Never-worsen-Guard) wird
mit diesem Modul gemessen; der Beleg wird nach Bestehen in
`docs/reports/current/<datum>_witness_kopf_gate_tape_splice_artifact.json`
gebucht. Kurz-Regionen (0,15 s → Zero-Pad auf 1 s) sind der Grund für die
Produktions-Verdrahtung VOR dem Roh-Kopf-Never-worsen-Nachweis: der rohe
Kopf-auf-clean bestraft auf gepaddeten Regionen ein Mess-Artefakt, das in der
Produktion nie passiert (kein Trigger auf clean ⇒ Passthrough).

Sicherheits-Vertrag (Muster `witness_kopf_groove_echo.py`, Musikschutz AGENTS.md):
- Fail-closed: fehlendes Checkpoint/Witness ⇒ None (Aufrufer = Pass-Through,
  §V6 (copilot-instructions.md) mit logger.warning).
- Trigger-Maske: der Kopf wirkt NUR dort, wo der gelernte Witness
  tape_splice-Schaden detektiert (P > threshold) — außerhalb bit-identischer
  Passthrough.
- Soft-Fades: 200 ms Hann-Kanten (§III (copilot-instructions.md): 6 dB/200 ms
  Soft-Knee) statt harter Masken-Kanten.
- Never-worsen-Guard: Kandidat wird nur übernommen, wenn der Witness strikt
  besser wird (P_kandidat ≤ P_input − margin); sonst None.
- NaN/Inf-Schutz, Layout: Mono (N,) float32; Stereo verarbeitet der Aufrufer
  kanalweise.
- Deterministisch: feste Seeds nirgends nötig (reine Inferenz, kein Zufall).
- Aktivierung NUR über `music_model_flags.use_witness_kopf_tape_splice_artifact`
  (Default AUS); der Flip ist klangwirksam und läuft über §4.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import torch

_KOPF_CKPT = _ROOT / "models" / "klassen_koepfe" / "witness_tape_splice_artifact_best.pt"
_WITNESS_CKPT = _ROOT / "models" / "witness_tape_splice_artifact" / "witness.pt"
_TARGET_SR = 44100
_FENSTER = 44100  # 1 s
_HOP = 22050  # 0,5 s OLA-Schritt
# Trainings-Normalisierung (KEINE Produktions-Schwelle): der Wert lebt im Trainer
# (scripts/train_witness_kopf.py::RMS_ZIEL) und wird für die Training→Produktion-
# Parität IMPORTIERT statt dupliziert (§V25 (copilot-instructions.md): kein
# hartcodierter Schwellwert; §G5 (copilot-instructions.md)-Determinismus: eine Quelle der Wahrheit).
from scripts.train_witness_detektor import witness_rms_tensor
from scripts.train_witness_kopf import RMS_ZIEL as _RMS_ZIEL

_FADE = 8820  # 200 ms @ 44,1 kHz (§III 6 dB/200 ms)
_DEFAULT_THRESHOLD = 0.5
_NW_MARGIN = 0.02
_MAX_TRIGGER_ANTEIL = 0.5  # DRT-11: breiter Trigger = Material-Kontext (Befund Rezept-Titel 0,75-0,78)
_MIN_FENSTER_KONTEXT = 3  # DRT-11: Sperre erst ab mehreren Fenstern — k398-Regionen sind 1 Fenster


def _masken_regionen(maske: np.ndarray, schwelle: float = 0.5) -> list[tuple[int, int]]:
    """Kontinuierliche Trigger-Regionen (maske > schwelle) als (start, ende)."""
    oben = np.asarray(maske, dtype=np.float32) > schwelle
    if not np.any(oben):
        return []
    oben_i = np.where(oben, 1, 0)
    diff = np.diff(np.concatenate(([0], oben_i, [0])))
    starts = list(np.flatnonzero(diff == 1))
    ends = list(np.flatnonzero(diff == -1))
    return [(int(s), int(e)) for s, e in zip(starts, ends)]


def _maske_auslauf_fade(maske: np.ndarray, fade: int) -> np.ndarray:
    """Weiche Auslauf-Kante an jedem Trigger-Regionen-Ende (§III (copilot-instructions.md) 6 dB/200 ms).

    Die Trigger-Schleife fadet nur Fenster-ANFÄNGE ein — isolierte Regionen
    enden mit einer harten 1→0-Kante (Click-Risiko, Widerspruch zum Soft-Fade-
    Vertrag dieses Moduls). Diese Nachbearbeitung erzwingt einen gespiegelten
    Hann-Auslauf an jedem Regionen-Ende VOR dem Signal-Ende; Regionen, die
    exakt am Signal-Ende enden, bleiben unverändert (Gate-Parität: k398-
    1-s-Regionen enden am Signal-Ende). Deterministisch (§G5 (copilot-instructions.md)).
    """
    aus = np.asarray(maske, dtype=np.float32).copy()
    for rs, re in _masken_regionen(aus):
        if re >= len(aus) or (re - rs) <= fade:
            continue
        n = min(fade, re - rs)
        rampe = 0.5 * (1.0 + np.cos(np.pi * np.arange(n) / fade)).astype(np.float32)
        aus[re - n : re] = np.minimum(aus[re - n : re], rampe)
    return aus  # type: ignore[no-any-return]  # np-Wert; Gate nutzt --follow-imports=skip


def _never_worsen_guard(
    p_in_werte: list[float],
    p_out_werte: list[float],
    trigger_indizes: list[int],
    margin: float,
) -> tuple[bool, float, float]:
    """Never-worsen auf der TRIGGER-Fenster-Domäne (W4-Fix 2026-12-12).

    Außerhalb der Trigger-Maske ist der Kandidat bit-identisch zum Eingang —
    der alte Guard mittelte den Witness-Gewinn über ALLE Fenster und verdünnte
    lokale Reparaturen dadurch um den Faktor Trigger-Anteil (Befund: lokaler
    Gewinn 0,9→0,3 wird bei 10 % Trigger-Anteil abgelehnt → Unter-Reparatur).
    Der Guard vergleicht Ein-/Ausgangs-P jetzt NUR auf den Trigger-Fenstern;
    bei einem Fenster (k398-Gate) identisch zur alten Semantik. Fail-closed
    bei leeren/ungültigen Indizes. Rückgabe: (akzeptiert, P_in, P_out).
    """
    n = min(len(p_in_werte), len(p_out_werte))
    idx = [i for i in trigger_indizes if 0 <= i < n]
    if not idx:
        return False, 0.0, 0.0
    pin = float(np.mean([p_in_werte[i] for i in idx]))
    pout = float(np.mean([p_out_werte[i] for i in idx]))
    return pout <= pin - float(margin), pin, pout


def _mel_torch(audio: torch.Tensor) -> torch.Tensor:
    """Produktions-konsistente differenzierbare Mel (slaney + power_to_db, 64 Frames).

    Identisch zum Trainer `scripts/train_witness_kopf.py` — die Parität der
    Witness-Eingabe zwischen Training, Gate und Produktion ist der Kern des
    D-K3-95-Kanals (Befund 2026-11-15: ohne slaney/10·log10 sättigt das Witness).
    """
    import librosa.filters  # pylint: disable=import-outside-toplevel

    window = torch.hann_window(2048, dtype=audio.dtype, device=audio.device)
    stft = torch.stft(audio, n_fft=2048, hop_length=512, window=window, center=True, return_complex=True)
    mag = stft.abs().pow(2.0)
    mel_basis = (
        torch.from_numpy(
            librosa.filters.mel(sr=_TARGET_SR, n_fft=2048, n_mels=128, fmin=0.0, fmax=None, norm="slaney")  # type: ignore[attr-defined]
        )
        .to(audio.dtype)
        .to(audio.device)
    )
    mel = 10.0 * torch.log10(torch.clamp(torch.matmul(mel_basis, mag), min=1e-10))
    mel = mel[..., :64] if mel.shape[-1] >= 64 else torch.nn.functional.pad(mel, (0, 64 - mel.shape[-1]))
    return mel


def _witness_p(witness: Any, x: np.ndarray) -> float:
    rms = float(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-8)
    t = torch.from_numpy((x / rms * _RMS_ZIEL).astype(np.float32))[None]
    with torch.no_grad():
        rms_global = (
            witness_rms_tensor(torch.from_numpy(np.asarray(x, np.float32))[None])
            if getattr(witness, "rms_skip", False)
            else None
        )
        return float(torch.sigmoid(witness(_mel_torch(t)[:, None], rms_global=rms_global)).mean())


def _kopf_out(kopf: Any, x: np.ndarray) -> np.ndarray:
    """OLA-Inferenz des Kopfs (Muster _kopf_ola des Musik-Declip-Kopfs)."""
    win = np.hanning(_FENSTER).astype(np.float32)
    xf = np.asarray(x, dtype=np.float32)
    pad = np.pad(xf, (_HOP, _HOP), mode="reflect")
    out = np.zeros(len(pad), dtype=np.float64)
    norm = np.zeros(len(pad), dtype=np.float64)
    with torch.no_grad():
        for start in range(0, len(pad) - _FENSTER + 1, _HOP):
            seg = pad[start : start + _FENSTER]
            rms = float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)) + 1e-8)
            t = torch.from_numpy((seg / rms * _RMS_ZIEL).astype(np.float32))[None, None]
            rec = kopf(t).cpu().numpy()[0, 0, :].astype(np.float64) * rms / _RMS_ZIEL
            out[start : start + _FENSTER] += rec * win
            norm[start : start + _FENSTER] += win * win
    out = out / np.maximum(norm, 1e-6)
    aus: np.ndarray = np.asarray(out[_HOP : _HOP + len(xf)], dtype=np.float32)
    return aus


def witness_kopf_tape_splice_artifact(
    audio: np.ndarray,
    sample_rate: int,
    threshold: float = _DEFAULT_THRESHOLD,
) -> np.ndarray | None:
    """tape_splice_artifact-Reparatur via Witness-Kopf; None = Pass-Through (fail-closed).

    Args:
        audio: Mono-Waveform (N,) float32.
        sample_rate: Abtastrate (44,1 kHz erwartet; sonst Ersatzpfad).
        threshold: Witness-Detektionsschwelle (P > threshold ⇒ Kopf aktiv).

    Returns:
        Repariertes Mono-Signal (N,) float32 — oder None (Ersatzpfad).
    """
    from scipy.signal import resample_poly  # pylint: disable=import-outside-toplevel

    if not _KOPF_CKPT.is_file():
        logger.warning("Witness-Kopf tape_splice_artifact: Checkpoint fehlt (%s) — Ersatzpfad.", _KOPF_CKPT)
        return None
    if not _WITNESS_CKPT.is_file():
        logger.warning("Witness-Kopf tape_splice_artifact: Witness-Checkpoint fehlt (%s) — Ersatzpfad.", _WITNESS_CKPT)
        return None
    if int(sample_rate) <= 0:
        logger.warning("Witness-Kopf tape_splice_artifact: sr=%d ungültig — Ersatzpfad.", sample_rate)
        return None
    try:
        from scripts.train_witness_detektor import (  # pylint: disable=import-outside-toplevel
            WitnessCRNN,
            lade_witness,
            witness_rms_tensor,
        )
        from scripts.train_witness_kopf import WitnessKopf  # pylint: disable=import-outside-toplevel

        x = np.asarray(audio, dtype=np.float32)
        x = np.nan_to_num(x, nan=0.0, posinf=0.0, neginf=0.0)
        sr = int(sample_rate)
        if sr != _TARGET_SR:
            g = int(np.gcd(sr, _TARGET_SR))
            x = resample_poly(x.astype(np.float64), _TARGET_SR // g, sr // g).astype(np.float32)
        laenge_in = len(x)
        # Training-Parität (§G5 (copilot-instructions.md)): Trainer/Gate padden kurze
        # k398-Regionen (0,1 s) mit Nullen auf 1 s — ohne dieses Pad sieht das Witness
        # in der Produktion eine andere Repräsentation (Befund 2026-11-15: P=0,0 statt 0,92).
        if len(x) < _FENSTER:
            x = np.pad(x, (0, _FENSTER - len(x)))

        ckpt = torch.load(str(_KOPF_CKPT), map_location="cpu", weights_only=False)
        kopf = WitnessKopf(int(ckpt.get("hidden", 64)), int(ckpt.get("stufen", 4)))
        kopf.load_state_dict(ckpt["state_dict"])
        kopf.eval()
        wd = torch.load(str(_WITNESS_CKPT), map_location="cpu", weights_only=False)
        witness = lade_witness(wd)
        witness.load_state_dict(wd["state_dict"])
        witness.eval()

        theta = float(np.clip(threshold, 0.05, 0.999))
        kopf_signal = _kopf_out(kopf, x)

        # Trigger-Maske: Witness-Detektion je 1-s-Fenster (0,5 s Hop) + 200 ms Fades.
        maske = np.zeros(len(x), dtype=np.float32)
        win = 0.5 * (1 - np.cos(np.pi * np.arange(_FADE) / _FADE)).astype(np.float32)
        p_werte: list[float] = []
        for start in range(0, max(1, len(x) - _FENSTER + 1), _HOP):
            seg = x[start : start + _FENSTER]
            if len(seg) < _FENSTER:
                break
            p = _witness_p(witness, seg)
            p_werte.append(p)
            if p > theta:
                lo = max(0, start)
                hi = min(len(x), start + _FENSTER)
                fade = _FADE if start > 0 else 0
                if fade:
                    maske[lo : lo + fade] = np.maximum(maske[lo : lo + fade], win[: min(fade, hi - lo)])
                    maske[lo + fade : hi] = 1.0
                else:
                    maske[lo:hi] = 1.0

        # Weiche Auslauf-Kante (W4 2026-12-12): isolierte Trigger-Regionen enden
        # sonst mit einer harten 1→0-Kante (§III (copilot-instructions.md) Soft-Knee-Verstoß, Click-Risiko).
        maske = _maske_auslauf_fade(maske, _FADE)

        # DRT-11 (Spec 26, 2026-11-15): Kontext-Sperre — ein breiter, homogener Trigger
        # ist Material-Kontext (vinyl/kassette-Rauschen, Befund: 75-78 % triggernde Fenster
        # auf Rezept-Titeln), kein lokaler k398-Defekt (0,1-s-Regionen). Sperre ⇒ Bypass.
        anteil_trigger = sum(1 for p in p_werte if p > theta) / max(1, len(p_werte))
        if len(p_werte) >= _MIN_FENSTER_KONTEXT and anteil_trigger > _MAX_TRIGGER_ANTEIL:
            logger.info(
                "Witness-Kopf tape_splice_artifact: Kontext-Sperre (Trigger-Anteil %.2f > %.2f) — Umgehung (DRT-11).",
                anteil_trigger,
                _MAX_TRIGGER_ANTEIL,
            )
            return None
        if not np.any(maske > 0):
            logger.info(
                "Witness-Kopf tape_splice_artifact: kein Schaden detektiert (max P=%.4f) — Durchreichung.",
                max(p_werte) if p_werte else 0.0,
            )
            return None

        kandidat = maske * kopf_signal + (1.0 - maske) * x

        # Energie-Plausibilitäts-Guard (Befund 2026-12-14, Kanal-Probe):
        # kein Aussetzer — > 6 dB Energie-Loch im Nicht-Pad-Anteil ⇒ Eingang bleibt.
        from backend.core.dsp.witness_detektor import energie_plausibel  # pylint: disable=import-outside-toplevel

        if not energie_plausibel(x[:laenge_in], kandidat[:laenge_in], maske[:laenge_in]):
            logger.info(
                "Witness-Kopf tape_splice_artifact: Energie-Plausibilität verletzt "
                "(Regions-Energie um > 6 dB gesenkt) — Eingang bleibt."
            )
            return None

        # Never-worsen-Guard: nur bei striktem Witness-Gewinn übernehmen —
        # auf der TRIGGER-Fenster-Domäne (W4 2026-12-12, Unter-Reparatur-Fix).
        _trigger_indizes = [i for i, p in enumerate(p_werte) if p > theta]
        _p_out_werte: list[float] = []
        for start in range(0, max(1, len(kandidat) - _FENSTER + 1), _HOP):
            seg = kandidat[start : start + _FENSTER]
            if len(seg) < _FENSTER:
                break
            _p_out_werte.append(_witness_p(witness, seg))
        _ok_nw, _p_in_nw, _p_out_nw = _never_worsen_guard(p_werte, _p_out_werte, _trigger_indizes, _NW_MARGIN)
        if not _ok_nw:
            logger.info(
                "Witness-Kopf tape_splice_artifact: Kandidat abgelehnt (Witness P_out=%.4f nicht strikt < P_in=%.4f − %.2f, Trigger-Fenster) — Eingang bleibt",
                _p_out_nw,
                _p_in_nw,
                _NW_MARGIN,
            )
            return None

        # Rückgabe auf die Eingangslänge schneiden — das 1-s-Pad ist nur
        # Inferenz-Parität, kein Ausgabe-Artefakt (Phase 07 erwartet dieselbe Shape).
        kandidat = kandidat[:laenge_in]
        if sr != _TARGET_SR:
            g = int(np.gcd(sr, _TARGET_SR))
            kandidat = resample_poly(kandidat.astype(np.float64), sr // g, _TARGET_SR // g)[: len(audio)]
        aus: np.ndarray = np.asarray(np.clip(kandidat, -1.0, 1.0), dtype=np.float32)
        return aus
    except Exception as exc:
        logger.warning("Witness-Kopf tape_splice_artifact fehlgeschlagen (%s) — Ersatzpfad.", exc)
        return None
