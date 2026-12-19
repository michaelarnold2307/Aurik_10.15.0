#!/usr/bin/env python3
"""Unabhängige Träger-/Vibrato-Kalibrierung (D-K3-176) — Gerüst, keine Messkampagne.

Zweck (SOTA-Defizit-Register D-K3-176, Status in-arbeit):
Der Produktions-Hüllkurvenindex ist kein Wow-/Flutter-Maß und die technischen
IF-Kernfehler sind behoben — es fehlt aber eine unabhängige Kalibrierung der
beiden Zeugen. Dieses Gerüst bereitet die spätere Kalibrierungs-Kampagne vor:

  * ZWEI Produktions-Zeugen, exakt nach Produktions-Definition gemessen:
      - Träger-Hüllkurvenindex  (forensics/medium_detector.py:1764-1771)
      - Tonhöhenzeuge (Pitch)   (forensics/medium_detector.py:1778-1782 über
                                 backend/core/dsp/if_wow_flutter_estimator.py)
  * Deterministische Synthetik-Sonden mit bekannter Wahrheit (§G5 (copilot-instructions.md)); kein RNG, kein Training, keine GPU.
  * Harte Kontrakte C1–C3 nur auf belegten Produktions-Ankern
    (docs/reports/spec_evidence/2026-12-12_sota_literatur_audit.md,
    tests/unit/test_warp_toolkit.py, tests/unit/test_forensics_medium_detector.py);
    C4 (Polyphonie) und C5 (Vibrato) werden gemessen und als „vorbereitet"
    (kalibriert=false) ausgewiesen — ihre Annahme-Schwellen liefert erst die
    Kampagne. Nichts wird erfunden.
  * Alle Cent-Werte sind REPORT-ONLY: historische Klassifikationsschwellen
    bleiben unverändert; dieses Skript kennt keine Klassifikationslogik.
  * --vorpruefung prüft einen Korpus (48-kHz-WAV, Kanäle, Mindestlänge,
    SHA-256) ohne jede Messung (Haus-Muster scripts/wohlklang_ordnungs_sweep.py).
  * --korpus OHNE --vorpruefung ist gesperrt (Exit 2): lange Messläufe sind
    der Kampagne vorbehalten und von diesem Gerüst ausdrücklich verboten.

Verwendung:
  .venv_aurik/bin/python -B scripts/traeger_vibrato_kalibrierung.py
  .venv_aurik/bin/python -B scripts/traeger_vibrato_kalibrierung.py --ausgang <pfad>
  .venv_aurik/bin/python -B scripts/traeger_vibrato_kalibrierung.py --vorpruefung --korpus <ordner>

Beleg: JSON-Report (Schema aurik.traeger_vibrato_kalibrierung/1); Default
docs/reports/current/<datum>_traeger_vibrato_kalibrierung.json.
Exit-Codes: 0 = alle harten Kontrakte erfüllt (bzw. Vorprüfung ok);
1 = Verletzung/Fehler (fail-closed); 2 = Korpus-Messsperre (kein --vorpruefung).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import wave
from datetime import date as _date
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

SR = 48000
SCHEMA = "aurik.traeger_vibrato_kalibrierung/1"
REGISTER_ID = "D-K3-176"

# ── Belegte Produktions-Anker (nicht geändert, nur zitiert) ────────────────
# docs/reports/spec_evidence/2026-12-12_sota_literatur_audit.md (1-kHz-Ton,
# 48 kHz, 4 s, Amplitude 0,4): stationär wow_flutter_index = 0,00000000;
# 2-Hz-FM (Hub 4 Hz) = 0,00025345; 2-Hz-AM (50 %) = 0,15494821.
# tests/unit/test_warp_toolkit.py::test_if_estimator_rejects_am_and_preserves_fm:
# stationär/AM: max|dev| < 0,1 cent, Median-Konfidenz > 0,9;
# 2-Hz-FM (Tiefe 0,004): corr > 0,99, std-Verhältnis rel 0,1.
# tests/unit/test_forensics_medium_detector.py (AM/FM-Fingerabdruck):
# AM: pitch_variation_cents_rms < 0,1; FM: > 4,0.


def _t(dauer_s: float) -> np.ndarray:
    """Deterministische Zeitachse (identisch zur Produktions-Testkonstruktion)."""
    times: np.ndarray = np.arange(int(dauer_s * SR), dtype=np.float64) / SR
    return times


# ── Synthetik-Sonden (deterministisch, kein RNG) ────────────────────────────


def sonde_stabiler_traeger(f0_hz: float = 1000.0, dauer_s: float = 2.0) -> np.ndarray:
    """C1: stationärer 1-kHz-Sinus (Amplitude 0,4) — Wahrheit: keine Modulation."""
    t = _t(dauer_s)
    audio: np.ndarray = 0.4 * np.sin(2.0 * np.pi * f0_hz * t)
    return audio


def sonde_wow_fm(f0_hz: float = 1000.0, dauer_s: float = 2.0) -> np.ndarray:
    """C2: 2-Hz-FM mit Tiefe 0,004 (Hub 4 Hz) — exakt die Produktions-Testkonstruktion."""
    t = _t(dauer_s)
    depth_hz = f0_hz * 0.004
    audio: np.ndarray = 0.4 * np.sin(2.0 * np.pi * f0_hz * t - depth_hz / 2 * np.cos(2.0 * np.pi * 2.0 * t))
    return audio


def sonde_am(f0_hz: float = 1000.0, dauer_s: float = 2.0) -> np.ndarray:
    """C3: 2-Hz-AM mit 50 % Tiefe OHNE Tonhöhenänderung — Wahrheit: keine FM."""
    t = _t(dauer_s)
    audio: np.ndarray = (
        sonde_stabiler_traeger(f0_hz, dauer_s) * (2.0 / 3.0) * (1.0 + 0.5 * np.sin(2.0 * np.pi * 2.0 * t))
    )
    return audio


def sonde_polyphonie(f0_hz: float = 220.0, dauer_s: float = 3.0) -> np.ndarray:
    """C4: harmonischer Komplex (1:2:3) mit GEMEINSAMER 2-Hz-FM (Tiefe 0,004).

    Alle Teiltöne eines Trägers tragen dieselbe relative Frequenzabweichung —
    der Harmonischen-Konsens des IF-Schätzers ist dafür gebaut. Die
    Annahme-Schwellen liefert erst die Kalibrierungskampagne (vorbereitet).
    """
    t = _t(dauer_s)
    audio = np.zeros_like(t)
    for partial, amp in ((1, 1.0), (2, 0.5), (3, 0.25)):
        f_p = f0_hz * partial
        depth_hz = f_p * 0.004
        audio += amp * np.sin(2.0 * np.pi * f_p * t - depth_hz / 2 * np.cos(2.0 * np.pi * 2.0 * t))
    normalized: np.ndarray = 0.4 * audio / np.max(np.abs(audio))
    return normalized


def sonde_vibrato(
    f0_hz: float = 440.0, rate_hz: float = 5.5, tiefe_cents: float = 50.0, dauer_s: float = 3.0
) -> np.ndarray:
    """C5: musikalisches Vibrato (5,5 Hz, ±50 Cent) — kein Defekt, report-only.

    Kumulative Phase aus der vorgegebenen Cent-Kurve; Wahrheit ist bekannt,
    die Annahme-Schwellen des 85-ms-Fensters liefert erst die Kampagne.
    """
    t = _t(dauer_s)
    cents = tiefe_cents * np.sin(2.0 * np.pi * rate_hz * t)
    f_inst = f0_hz * np.exp2(cents / 1200.0)
    phase = 2.0 * np.pi * np.cumsum(f_inst) / SR
    audio: np.ndarray = 0.4 * np.sin(phase)
    return audio


# ── Produktions-Zeugen (exakte Definitionen, file:line zitiert) ────────────


def huellkurven_index(audio: np.ndarray, sr: int) -> float:
    """Träger-Hüllkurvenindex — Definition forensics/medium_detector.py:1764-1771.

    std(diff(mittlere Hilbert-Hüllkurven benachbarter 100-ms-Fenster));
    Amplituden-Proxy, kein Pitch- oder WRMS-Messwert.
    """
    mono = np.asarray(audio, dtype=np.float64)
    if mono.ndim != 1:
        raise ValueError("Hüllkurvenindex-Sonde muss mono sein")
    from scipy.signal import hilbert

    frame_size = int(0.1 * sr)
    frame_envelopes: list[float] = []
    for start in range(0, len(mono) - frame_size, frame_size):
        frame = mono[start : start + frame_size]
        mean_e = float(np.mean(np.abs(hilbert(frame))))
        if mean_e > 1e-6:
            frame_envelopes.append(mean_e)
    if len(frame_envelopes) > 2:
        return float(np.std(np.diff(frame_envelopes)))
    return 0.0


def tonhoehen_zeuge(audio: np.ndarray, sr: int, f0_hz: float | None = None) -> dict:
    """Tonhöhenzeuge — Definition forensics/medium_detector.py:1778-1782.

    Konfidenzgewichteter RMS der IF-Abweichungskurve
    (backend/core/dsp/if_wow_flutter_estimator.py). Vibrato ist nicht
    automatisch ein Defekt; Cent-Werte sind report-only.
    """
    from backend.core.dsp.if_wow_flutter_estimator import estimate_wow_flutter

    deviation, times, confidence = estimate_wow_flutter(audio, sr, f0_hz=f0_hz)
    weight = float(np.sum(confidence))
    if weight > 0:
        rms_cents = float(np.sqrt(np.sum(confidence * deviation.astype(np.float64) ** 2) / weight))
        confidence_mean = float(np.mean(confidence))
    else:
        rms_cents, confidence_mean = 0.0, 0.0
    return {
        "deviation_cents": deviation,
        "times_s": times,
        "confidence": confidence,
        "rms_cents": rms_cents,
        "confidence_mean": confidence_mean,
    }


def _fm_erwartung(times_s: np.ndarray, tiefe: float = 0.004, rate_hz: float = 2.0) -> np.ndarray:
    """Analytische Cent-Kurve der injizierten FM (gleiche Konstruktion wie der Test-Anker)."""
    cents: np.ndarray = 1200.0 * np.log2(1.0 + tiefe * np.sin(2.0 * np.pi * rate_hz * times_s))
    return cents


def _verletzung(name: str, grund: str) -> dict:
    return {"name": name, "verletzt": True, "grund": grund}


# ── Kontrakte (hart nur auf belegten Ankern) ────────────────────────────────


def kontrakt_c1_stabiler_traeger() -> dict:
    """C1: stabiler Träger ⇒ Hüllkurvenindex ≈ 0 und Tonhöhenzeuge ≈ 0 Cent."""
    audio = sonde_stabiler_traeger()
    index = huellkurven_index(audio, SR)
    zeuge = tonhoehen_zeuge(audio, SR, f0_hz=1000.0)
    verletzungen: list[dict] = []
    # Audit: stationär 0,00000000 → 1e-4 mit großem Abstand zum FM-Wert 2,5e-4.
    if not np.isfinite(index) or index >= 1e-4:
        verletzungen.append(_verletzung("C1", f"Hüllkurvenindex {index:.6f} ≥ 1e-4 (stationär erwartet ≈ 0)"))
    if zeuge["deviation_cents"].size == 0:
        verletzungen.append(_verletzung("C1", "Tonhöhenzeuge liefert leere Messkurve"))
    else:
        if not np.isfinite(np.max(np.abs(zeuge["deviation_cents"]))) or np.max(np.abs(zeuge["deviation_cents"])) >= 0.1:
            verletzungen.append(
                _verletzung("C1", "max|dev| ≥ 0,1 cent (Test-Anker test_if_estimator_rejects_am_and_preserves_fm)")
            )
        if not np.isfinite(float(np.median(zeuge["confidence"]))) or np.median(zeuge["confidence"]) <= 0.9:
            verletzungen.append(_verletzung("C1", "Median-Konfidenz ≤ 0,9 (Test-Anker)"))
    return _kontrakt_ergebnis(
        "C1_stabiler_traeger",
        {"huellkurven_index": index, "rms_cents": zeuge["rms_cents"], "confidence_mean": zeuge["confidence_mean"]},
        verletzungen,
        "audit 2026-12-12 (0,00000000) + test_warp_toolkit (max|dev|<0,1; conf>0,9)",
    )


def kontrakt_c2_wow_fm() -> dict:
    """C2: bekannte 2-Hz-FM ⇒ Tonhöhenzeuge erholt die Kurve, Hüllkurvenindex bleibt blind."""
    audio = sonde_wow_fm()
    index = huellkurven_index(audio, SR)
    zeuge = tonhoehen_zeuge(audio, SR, f0_hz=1000.0)
    verletzungen: list[dict] = []
    if zeuge["deviation_cents"].size == 0:
        verletzungen.append(_verletzung("C2", "Tonhöhenzeuge liefert leere Messkurve"))
    else:
        expected = _fm_erwartung(zeuge["times_s"])
        dev = zeuge["deviation_cents"]
        corr = float(np.corrcoef(dev, expected)[0, 1])
        std_ratio = float(np.std(dev) / (np.std(expected) + 1e-30))
        if not np.isfinite(corr) or corr <= 0.99:
            verletzungen.append(_verletzung("C2", f"corr={corr:.4f} ≤ 0,99 (Test-Anker)"))
        if not np.isfinite(std_ratio) or abs(std_ratio - 1.0) > 0.1:
            verletzungen.append(_verletzung("C2", f"std-Verhältnis {std_ratio:.4f} außerhalb rel 0,1 (Test-Anker)"))
    # Audit: 2-Hz-FM ⇒ Index 0,00025345 → 1e-3 lässt FM-Blindheit mit 4× Abstand bestehen.
    if not np.isfinite(index) or index >= 1e-3:
        verletzungen.append(_verletzung("C2", f"Hüllkurvenindex {index:.6f} ≥ 1e-3 (FM soll ≈ 2,5e-4 bleiben)"))
    return _kontrakt_ergebnis(
        "C2_wow_fm",
        {"huellkurven_index": index, "rms_cents": zeuge["rms_cents"], "confidence_mean": zeuge["confidence_mean"]},
        verletzungen,
        "audit 2026-12-12 (0,00025345) + test_warp_toolkit (corr>0,99; std rel 0,1)",
    )


def kontrakt_c3_am_rejektion() -> dict:
    """C3: 50-%-AM ohne FM ⇒ Hüllkurvenindex spricht an, Tonhöhenzeuge lehnt ab.

    Das ist der Unabhängigkeits-Nachweis der beiden Zeugen: der Träger-Index
    misst Amplitudenmodulation, der Pitch-Zeuge weist reine AM zurück
    (max|dev| < 0,1 cent), statt sie als Wow/Flutter zu melden.
    """
    audio = sonde_am()
    index = huellkurven_index(audio, SR)
    zeuge = tonhoehen_zeuge(audio, SR, f0_hz=1000.0)
    verletzungen: list[dict] = []
    # Audit: 50-%-AM ⇒ Index 0,15494821 → 0,05 mit 3× Abstand nach unten.
    if not np.isfinite(index) or index <= 0.05:
        verletzungen.append(_verletzung("C3", f"Hüllkurvenindex {index:.6f} ≤ 0,05 (50-%-AM erwartet ≈ 0,155)"))
    if zeuge["deviation_cents"].size == 0:
        verletzungen.append(_verletzung("C3", "Tonhöhenzeuge liefert leere Messkurve"))
    elif not np.isfinite(np.max(np.abs(zeuge["deviation_cents"]))) or np.max(np.abs(zeuge["deviation_cents"])) >= 0.1:
        verletzungen.append(
            _verletzung("C3", "max|dev| ≥ 0,1 cent — AM darf keine Tonhöhenabweichung erzeugen (Test-Anker)")
        )
    return _kontrakt_ergebnis(
        "C3_am_rejektion",
        {"huellkurven_index": index, "rms_cents": zeuge["rms_cents"], "confidence_mean": zeuge["confidence_mean"]},
        verletzungen,
        "audit 2026-12-12 (0,15494821) + test_forensics_medium_detector (pitch_rms<0,1)",
    )


def _kontrakt_ergebnis(name: str, messwerte: dict, verletzungen: list[dict], anker: str) -> dict:
    return {
        "name": name,
        "status": "erfuellt" if not verletzungen else "verletzt",
        "report_only": True,
        "kalibriert": not verletzungen,
        "kontrakt_anker": anker,
        "messwerte": messwerte,
        "verletzungen": verletzungen,
    }


def sonde_vorbereitet(name: str, audio: np.ndarray, f0_hz: float | None, wahrheit: dict) -> dict:
    """C4/C5: Messung mit bekannter Wahrheit, aber NOCH OHNE Annahme-Schwellen.

    Strukturell fail-closed (leere/ nichtendliche Messung = Verletzung);
    numerische Annahme-Schwellen liefert erst die Kalibrierungskampagne.
    """
    zeuge = tonhoehen_zeuge(audio, SR, f0_hz=f0_hz)
    verletzungen: list[dict] = []
    dev = zeuge["deviation_cents"].astype(np.float64)
    times = zeuge["times_s"].astype(np.float64)
    confidence = zeuge["confidence"]
    if not dev.size or dev.shape != times.shape or dev.shape != confidence.shape:
        verletzungen.append(_verletzung(name, "Leere oder nicht zeitalignierte Messkurve"))
    elif not all(np.isfinite(a).all() for a in (dev, times, confidence)) or not np.any(confidence > 0):
        verletzungen.append(_verletzung(name, "Messkurve nicht endlich oder ohne Konfidenz"))
    elif not np.all(np.diff(times) > 0) or np.std(dev) == 0:
        verletzungen.append(_verletzung(name, "Zeitachse oder Modulationsverlauf degeneriert"))
    messwerte = {
        "huellkurven_index": huellkurven_index(audio, SR),
        "rms_cents": zeuge["rms_cents"] if not verletzungen else None,
        "confidence_mean": zeuge["confidence_mean"] if not verletzungen else None,
    }
    if not verletzungen:
        # C5 moduliert logarithmisch in Cent, C4 linear in Hz.
        if "tiefe_cents" in wahrheit:
            expected = wahrheit["tiefe_cents"] * np.sin(2.0 * np.pi * wahrheit["rate_hz"] * times)
        else:
            expected = _fm_erwartung(times, tiefe=wahrheit["tiefe"], rate_hz=wahrheit["rate_hz"])
        if np.std(expected) == 0:
            verletzungen.append(_verletzung(name, "Referenzmodulation nicht auflösbar"))
        else:
            messwerte["corr_zu_wahrheit"] = float(np.corrcoef(dev, expected)[0, 1])
            messwerte["wahrheit_rms_cents"] = float(np.sqrt(np.mean(expected**2)))
            messwerte["fehler_rms_cents"] = float(np.sqrt(np.mean((dev - expected) ** 2)))
            messwerte["tiefenverhaeltnis"] = float(np.std(dev) / np.std(expected))
    return {
        "name": name,
        "status": "verletzt" if verletzungen else "vorbereitet",
        "report_only": True,
        "kalibriert": False,
        "kontrakt_anker": "Annahme-Schwellen erst durch Kalibrierungskampagne (D-K3-176)",
        "messwerte": messwerte,
        "wahrheit": wahrheit,
        "verletzungen": verletzungen,
    }


# ── Korpus-Vorprüfung (Haus-Muster wohlklang_ordnungs_sweep --vorpruefung) ──


def korpus_vorpruefung(korpus: Path) -> tuple[bool, dict]:
    """Prüft einen Kalibrierungs-Korpus, ohne zu messen.

    Fail-closed: fehlende/unklare WAV, falsche Abtastrate, ungültige Kanalzahl
    oder < 1 s Mindestlänge ⇒ ok=False. Kein Messlauf, keine Pipeline.
    """
    fehler: list[str] = []
    eintraege: list[dict] = []
    dateien = sorted(p for p in korpus.glob("*.wav") if p.is_file())
    if not dateien:
        return False, {"ok": False, "fehler": [f"kein WAV im Korpus: {korpus}"]}
    for pfad in dateien:
        try:
            with wave.open(str(pfad), "rb") as w:
                sample_rate, kanaele, frames = w.getframerate(), w.getnchannels(), w.getnframes()
        except (wave.Error, OSError, EOFError) as exc:
            fehler.append(f"{pfad.name}: kein lesbares WAV ({exc})")
            continue
        if sample_rate != SR:
            fehler.append(f"{pfad.name}: Abtastrate {sample_rate} != 48000")
        if kanaele not in (1, 2):
            fehler.append(f"{pfad.name}: Kanalzahl {kanaele} außerhalb mono/stereo")
        if frames < SR:
            fehler.append(f"{pfad.name}: {frames} Frames < 1 s Mindestlänge")
        eintraege.append(
            {
                "datei": pfad.name,
                "sample_rate": int(sample_rate),
                "kanaele": int(kanaele),
                "frames": int(frames),
                "sha256": hashlib.sha256(pfad.read_bytes()).hexdigest(),
            }
        )
    return (not fehler), {"ok": not fehler, "fehler": fehler, "dateien": eintraege}


# ── Report / main ───────────────────────────────────────────────────────────


def _messbericht() -> dict:
    """Führt die schnellen Synthetik-Sonden aus (keine langen Messläufe)."""
    bericht = {
        "schema": SCHEMA,
        "register_id": REGISTER_ID,
        "modus": "synthetik-sonden",
        "klassifikationsschwellen_unveraendert": True,
        "hinweis": "Alle Cent-Werte sind report-only; dieses Gerüst enthält keine Klassifikationslogik.",
        "zeugen": {
            "huellkurvenindex": "forensics/medium_detector.py:1764-1771 (Amplituden-Proxy, kein Pitch-/WRMS-Maß)",
            "tonhoehenzeuge": "forensics/medium_detector.py:1778-1782 via backend/core/dsp/if_wow_flutter_estimator.py",
        },
    }
    sonden = [
        kontrakt_c1_stabiler_traeger(),
        kontrakt_c2_wow_fm(),
        kontrakt_c3_am_rejektion(),
        sonde_vorbereitet(
            "C4_polyphonie_konsens",
            sonde_polyphonie(),
            None,
            {
                "tiefe": 0.004,
                "rate_hz": 2.0,
                "teiltone": [220.0, 440.0, 660.0],
                "bedeutung": "gemeinsame relative FM aller Teiltöne",
            },
        ),
        sonde_vorbereitet(
            "C5_vibrato",
            sonde_vibrato(),
            440.0,
            {
                "rate_hz": 5.5,
                "tiefe_cents": 50.0,
                "bedeutung": "musikalisches Vibrato, kein Defekt",
            },
        ),
    ]
    bericht["sonden"] = sonden
    return bericht


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Unabhängige Träger-/Vibrato-Kalibrierung (D-K3-176) — Gerüst")
    ap.add_argument("--korpus", default=None, help="Ordner mit 48-kHz-WAVs (nur mit --vorpruefung; Messung gesperrt)")
    ap.add_argument(
        "--vorpruefung",
        action="store_true",
        help="Nur Korpus prüfen (Quellen, Hashes, Länge, Kanäle); kein Messlauf — Haus-Muster wohlklang_ordnungs_sweep.py",
    )
    ap.add_argument(
        "--ausgang",
        default=str(
            _ROOT / "docs" / "reports" / "current" / f"{_date.today().isoformat()}_traeger_vibrato_kalibrierung.json"
        ),
        help="JSON-Beleg (Default: docs/reports/current/<datum>_traeger_vibrato_kalibrierung.json)",
    )
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.vorpruefung:
        if not args.korpus:
            logger.error("Vorprüfung braucht --korpus (fail-closed)")
            return 1
        ok, befund = korpus_vorpruefung(Path(args.korpus))
        if not ok:
            for fehler in befund["fehler"]:
                logger.error("Korpus-Vorprüfung: %s", fehler)
            return 1
        print(
            f"TRAEGER_PREFLIGHT: {len(befund['dateien'])} WAV geprüft (48 kHz, mono/stereo, ≥ 1 s, SHA-256); "
            "keine Messung ausgeführt"
        )
        return 0

    if args.korpus:
        print(
            "MESSSPERRE: Korpus-Kalibrierungskampagne ist noch nicht freigegeben (D-K3-176); "
            "dieses Gerüst führt nur die schnellen Synthetik-Sonden aus. Für die Vorprüfung: --vorpruefung."
        )
        return 2

    try:
        bericht = _messbericht()
    except (ImportError, ValueError, RuntimeError) as exc:
        logger.error("Messung nicht verfügbar (fail-closed): %s", exc)
        return 1

    verletzungen = [v for sonde in bericht["sonden"] for v in sonde.get("verletzungen", [])]
    for sonde in bericht["sonden"]:
        print(f"{sonde['name']}: {sonde['status']} (report-only) {sonde['messwerte']}")

    ausgang = Path(args.ausgang)
    ausgang.parent.mkdir(parents=True, exist_ok=True)
    with ausgang.open("w", encoding="utf-8") as stream:
        json.dump(bericht, stream, ensure_ascii=False, indent=2, default=float)
    print(f"Beleg: {ausgang}")

    if verletzungen:
        print(f"KALIBRIERUNG: {len(verletzungen)} VERLETZUNG(EN) — harte Kontrakte nicht erfüllt")
        for v in verletzungen:
            print(f"  ❌ {v['name']}: {v['grund']}")
        return 1
    print("KALIBRIERUNG: alle harten Kontrakte erfüllt; C4/C5 vorbereitet (noch nicht kalibriert).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
