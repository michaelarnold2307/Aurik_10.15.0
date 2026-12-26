"""backend/core/dsp/witness_detektor.py — gelerntes Schadens-Witness je Q≈0-Klasse.

SOTA-Antwort auf die Metrik-Blindheit der §G13-Q≈0-Klassen (Handover
Punkte 25/29): die handgefertigten gain-invarianten Features sehen den
Schaden nicht (Q0-Witness-Forschung 2026-11-14, Δ ≈ 0), ein kleiner
CRNN-Detektor auf trainingsgleichen Mel-Merkmalen soll clean/schaden
leak-frei unterscheiden. Die erreichte Guete und Gate-Entscheidung stehen
je Klasse in ``models/witness_<klasse>/report.json``; Registrierung oder
erfolgreiche Inferenz belegen kein bestandenes Qualitaets-Gate.

Dieses Modul ist die **Report-only-Inferenz**: P(schaden) in 0..1, höher =
mehr Schaden. Kein Gate, kein Flag, kein Sample-Eingriff — Zeuge, kein
Richter (§G191 (GEBOTE.md)). CPU-only per Konstruktion (kein CUDA-Aufruf).

Kanonische Checkpoints: ``models/witness_<klasse>/witness.pt`` (state_dict +
n_mels + frames + seed), trainiert mit
``scripts/train_witness_detektor.py`` (leak-frei, Seed 42, §G5 (copilot-instructions.md)).
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[3]  # backend/core/dsp/witness_detektor.py → Repo-Root
MODELS_DIR = _ROOT / "models"
FRAMES = 64
FLAT_TOP_SCALE = 100.0  # Feature-Skalierung (identisch zu scripts/train_witness_detektor.py, §V25-Parität)

# Kanonische Klassen→Checkpoint-Zuordnung. Die LITERALEN Pfadnamen sind
# zugleich der Verdrahtungs-Nachweis des Modell-Audits (§G9 (copilot-instructions.md)):
# jedes models/witness_<klasse>-Verzeichnis hat hier seinen statischen Konsumenten.
WITNESS_CHECKPOINT_PFADE: dict[str, str] = {
    "clicks": "models/witness_clicks/witness.pt",
    "dropout_head_contact": "models/witness_dropout_head_contact/witness.pt",
    "dropout_oxide": "models/witness_dropout_oxide/witness.pt",
    "dropouts": "models/witness_dropouts/witness.pt",
    "dynamic_compression_excess": "models/witness_dynamic_compression_excess/witness.pt",
    "hum": "models/witness_hum/witness.pt",
    "jitter_artifacts": "models/witness_jitter_artifacts/witness.pt",
    "phase_rotation": "models/witness_phase_rotation/witness.pt",
    "tape_head_clog": "models/witness_tape_head_clog/witness.pt",
    "tape_splice_artifact": "models/witness_tape_splice_artifact/witness.pt",
    "wow": "models/witness_wow/witness.pt",
    "groove_echo": "models/witness_groove_echo/witness.pt",
    "sticky_shed_residue": "models/witness_sticky_shed_residue/witness.pt",
    "tape_head_level_dip": "models/witness_tape_head_level_dip/witness.pt",
    "sibilance": "models/witness_sibilance/witness.pt",
    "compression_artifacts": "models/witness_compression_artifacts/witness.pt",
    "transport_bump": "models/witness_transport_bump/witness.pt",
    "clipping": "models/witness_clipping/witness.pt",
    # 2026-12-26 (Kette-6): Detektoren der datenlückigen Klassen — Checkpoints
    # frisch trainiert, Verdrahtung für die Kopf-Treue- und DRT-5-Arme.
    "bandwidth_loss": "models/witness_bandwidth_loss/witness.pt",
    "vocal_harshness": "models/witness_vocal_harshness/witness.pt",
    # Kanal-Gerüst Master-Finish/Lautheit (Disziplin OFFEN, .kun/research/w2-dynamik-master-kanal.md):
    # Klasse registriert, Checkpoint steht aus — Paar-Erzeugung (data/klassen_paare) und
    # Training sind spätere Schritte; bis dahin fail-closed 0.0 mit §V6-Warnung.
    "lautheit": "models/witness_lautheit/witness.pt",
    # Kanal-Gerüste der OFFEN-Disziplinen Pitch/Speed und Phasen/Kammfilter
    # (WETTBEWERBS_PARITAET.md, 2026-12-12): Klassen registriert, Checkpoints
    # noch nicht trainiert — `witness_kanal_verfuegbar` bleibt fail-closed False
    # und `witness_schaden_kanal` liefert 0.0 mit §V6-Warnung, bis der
    # Trainingslauf (scripts/train_witness_detektor.py) die Modelle erzeugt.
    "pitch_drift": "models/witness_pitch_drift/witness.pt",
    "kammfilter": "models/witness_kammfilter/witness.pt",
}

_cache: dict[str, Any] = {}


def _lade_model(klasse: str) -> Any | None:
    """Geladene Modelle cachen; spaeter installierte Checkpoints erneut pruefen."""
    if klasse in _cache:
        return _cache[klasse]
    if klasse not in WITNESS_CHECKPOINT_PFADE:
        logger.warning("Unbekannte Witness-Klasse: %s — Kanal nicht verfügbar (§V6 (copilot-instructions.md))", klasse)
        return None
    import torch

    checkpoint = _ROOT / WITNESS_CHECKPOINT_PFADE[klasse]
    if not checkpoint.is_file():
        logger.warning(
            "Witness-Checkpoint fehlt: %s — Kanal nicht verfügbar (§V6 (copilot-instructions.md))", checkpoint
        )
        return None
    from scripts.train_witness_detektor import lade_witness

    daten = torch.load(str(checkpoint), map_location="cpu", weights_only=True)
    if "abs_mel" not in daten:
        report_path = checkpoint.with_name("report.json")
        if report_path.is_file():
            report = json.loads(report_path.read_text(encoding="utf-8"))
            if "abs_mel" in report:
                daten["abs_mel"] = report["abs_mel"]
        if "abs_mel" not in daten:
            logger.warning(
                "Witness %s: Legacy-Checkpoint ohne Mel-Metadaten/Report — relative Legacy-Mel, "
                "Repräsentationsnachweis offen (§V6 (copilot-instructions.md))",
                klasse,
            )
            daten["abs_mel"] = False
    if not isinstance(daten["abs_mel"], bool):
        raise ValueError(f"Witness {klasse}: abs_mel muss bool sein")
    with torch.random.fork_rng(devices=[]):
        model = lade_witness(daten)
    model.load_state_dict(daten["state_dict"])
    model.eval()
    _cache[klasse] = model
    return model


def _flat_top_ratio(x: np.ndarray) -> float:
    """Anteil der an der Pegel-Decke gepinnten Samples (M1-Erkennung: identische
    Samples am Plateau). Formel-identisch zu `scripts/train_witness_detektor.py`
    (Paritäts-Pflicht — Training und Inferenz müssen dasselbe Feature sehen,
    inkl. `FLAT_TOP_SCALE`).
    """
    a = np.abs(np.asarray(x, dtype=np.float64).reshape(-1))
    if a.size == 0:
        return 0.0
    top = float(np.quantile(a, 0.999))
    tol = max(1e-5, top * 1e-3)
    return min(1.0, float(np.sum(a >= top - tol)) / float(a.size)) * FLAT_TOP_SCALE


def witness_schaden_kanal(audio: Any, sample_rate: int, klasse: str) -> float:
    """P(schaden) je Klasse in 0..1 (report-only, höher = mehr Schaden).

    Gibt 0.0 zurück, wenn das Checkpoint fehlt oder die Eingabe zu kurz ist
    (§V6 (copilot-instructions.md)-Warnung beim Fehlen des Checkpoints).
    """
    import torch

    model = _lade_model(klasse)
    if model is None:
        return 0.0
    x = np.asarray(audio)
    if x.ndim == 2:
        if x.shape[0] <= 8 and x.shape[-1] > 8:
            x = x.T
        x = x.mean(axis=1)
    mono = np.asarray(x, dtype=np.float32).reshape(-1)
    if mono.size < 512:
        return 0.0
    from scripts.train_witness_detektor import SR, _mel_fest, _mel_fest_abs_normiert, _rms_pad

    abs_mel = getattr(model, "abs_mel", False)
    rms_skip = getattr(model, "rms_skip", False)
    aligned = mono
    if (abs_mel or rms_skip) and sample_rate != SR:
        import librosa

        aligned = librosa.resample(mono, orig_sr=sample_rate, target_sr=SR).astype(np.float32)
    m = _mel_fest_abs_normiert(aligned, SR) if abs_mel else _mel_fest(mono, int(sample_rate))
    x_t = torch.from_numpy(m.astype(np.float32)[None, None, :, :])
    rms_global = torch.tensor([_rms_pad(aligned)], dtype=torch.float32) if rms_skip else None
    flat_top = None
    if getattr(model, "flat_top", False):
        flat_top = torch.tensor([_flat_top_ratio(mono)], dtype=torch.float32)
    with torch.no_grad():
        logit = model(x_t, rms_global=rms_global, flat_top=flat_top)
        p = float(torch.sigmoid(logit).item())
    return round(p, 4)


def witness_kanal_verfuegbar(klasse: str) -> bool:
    """Fail-closed-Prüfung, ob das Checkpoint der Klasse lokal liegt."""
    if klasse not in WITNESS_CHECKPOINT_PFADE:
        return False
    return (_ROOT / WITNESS_CHECKPOINT_PFADE[klasse]).is_file()


ENERGIE_FAKTOR = 0.5  # −6 dB: Vorbelegung, Hörpanel offen (Befund 2026-12-14)
PEGEL_FENSTER_S = 0.25  # Lokal-Fenster für anhaltende Pegel-Löcher
PEGEL_FRAME_S = 0.01  # Median über 10-ms-Frames: kurze Ereignisse (Klicks) zählen nicht als Pegel
PEGEL_AKTIV_DB = 10.0  # nur Fenster mit Musik (≥ Median − 10 dB, ≥ −70 dBFS) — Pausen-Rauschen bleibt frei
PEGEL_BODEN_DBFS = -70.0


def lokale_pegel_db(x: np.ndarray, sr: int, fenster_s: float = PEGEL_FENSTER_S) -> np.ndarray:
    """Pegelverlauf in dB je ``fenster_s``-Fenster: Median der 10-ms-Frame-Energien.

    Der Median macht die Größe robust gegen kurze Ereignisse: ein entfernter
    Klick senkt die Fenster-RMS, aber nicht den Median — nur ein anhaltendes
    Loch (mehr als die Hälfte des Fensters) senkt ihn.
    """
    arr = np.asarray(x, dtype=np.float64)
    if arr.ndim == 2:
        arr = arr.mean(axis=0) if arr.shape[0] <= 8 and arr.shape[0] < arr.shape[1] else arr.mean(axis=1)
    frame = max(1, round(PEGEL_FRAME_S * sr))
    n_frames = len(arr) // frame
    pro_fenster = max(1, round(fenster_s / PEGEL_FRAME_S))
    n_fenster = n_frames // pro_fenster
    pegel: np.ndarray
    if n_fenster == 0:
        pegel = np.empty(0, dtype=np.float64)
    else:
        frames_db = 10.0 * np.log10(np.mean(arr[: n_frames * frame].reshape(n_frames, frame) ** 2, axis=1) + 1e-20)
        pegel = np.median(frames_db[: n_fenster * pro_fenster].reshape(n_fenster, pro_fenster), axis=1)
    return pegel


def tiefstes_pegel_loch_db(
    x: np.ndarray,
    kandidat: np.ndarray,
    sr: int,
    *,
    gain_angleich: bool = False,
    fenster_s: float = PEGEL_FENSTER_S,
) -> float | None:
    """Tiefster lokaler Pegel-Abfall des Kandidaten gegenüber ``x`` in dB (≤ 0 = Abfall).

    Befund 2026-12-16 (Hörsitzung b50c8cd3280c, „Rechtecksignal“): die
    regionsweite RMS-Prüfung ließ anhaltende Musik-Aussetzer durch — wow
    −10…−12 dB über ~0,7 s, Gegenproben −17…−42 dB über die ganze
    Reparatur-Sekunde. Gemessen wird je Fenster mit Musik; ``gain_angleich``
    zieht den Median-Pegelversatz ab (getrennt normierte Hörpaare).
    ``None``: keine vergleichbaren Fenster (Länge/Format verschieden, Stille).
    """
    lx = lokale_pegel_db(x, sr, fenster_s)
    lk = lokale_pegel_db(kandidat, sr, fenster_s)
    if lx.size == 0 or lx.shape != lk.shape:
        return None
    hoerbar = lx > PEGEL_BODEN_DBFS
    if not hoerbar.any():
        return None
    aktiv = hoerbar & (lx >= float(np.median(lx[hoerbar])) - PEGEL_AKTIV_DB)
    if not aktiv.any():
        return None
    diff = lk[aktiv] - lx[aktiv]
    if gain_angleich:
        diff = diff - float(np.median(diff))
    return float(np.min(diff))


def energie_plausibel(
    x: np.ndarray,
    kandidat: np.ndarray,
    maske: np.ndarray,
    faktor: float = ENERGIE_FAKTOR,
    sr: int | None = None,
) -> bool:
    """Energie-Plausibilitäts-Guard der Witness-Köpfe (Befund 2026-12-14, lokal 2026-12-16).

    Hörsitzung 5bdf8dd63b67: die groove_echo-Reparatur senkte die Energie der
    Trigger-Region auf 6 % (−24 dB) — ein hörbarer Musik-Dropout (0:6 gegen den
    Kandidaten). Eine Reparatur, die die maskierte Regions-Energie um mehr als
    6 dB senkt (Faktor < 0,5), ist kein chirurgischer Eingriff, sondern ein
    Aussetzer — ``False`` (Vorbelegung, Hörpanel offen). Muster: D-K3-160
    Pegel-Plausibilität. Mit ``sr`` gilt dieselbe Grenze zusätzlich je
    0,25-s-Musikfenster (``tiefstes_pegel_loch_db``): ein lokales Loch darf
    sich nicht hinter einer unauffälligen Regions-RMS verstecken.
    """
    x_arr = np.asarray(x, dtype=np.float64)
    k_arr = np.asarray(kandidat, dtype=np.float64)
    m = np.asarray(maske, dtype=np.float64) > 0.5
    if not m.any() or k_arr.shape != x_arr.shape:
        return True
    e_in = float(np.sqrt(np.mean(x_arr[m] ** 2)) + 1e-12)
    e_out = float(np.sqrt(np.mean(k_arr[m] ** 2)) + 1e-12)
    if e_out < faktor * e_in:
        return False
    if sr is None:
        return True
    loch = tiefstes_pegel_loch_db(x_arr, k_arr, int(sr))
    return bool(loch is None or loch >= 20.0 * np.log10(faktor))
