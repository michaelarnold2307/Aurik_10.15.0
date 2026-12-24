#!/usr/bin/env python3
"""Erzeugt das Real-RIR-Manifest mit berechnetem GT-RT60 (SOTA-M15, KP-10).

Autonome Datenbeschaffung 2026-12-16 (User-Direktive): echte, gemessene RIRs
statt nur Simulationen. Quellen (beide CC-BY-4.0, lizenzkonform):
  * dEchorate (Zenodo 6576203) — kalibrierte Raumimpulsantworten, 48 kHz
  * BUT ReverbDB (rel_19_06 RIR-Only) — 660 gemessene RIRs

GT-RT60 wird deterministisch aus der Messung berechnet: Schroeder-Rückwärts-
Integration (EDC), lineare Anpassung im −5…−35-dB-Bereich (ISO-3382-T30-Verfahren),
GT = 2 × T30. Rauschboden-Behandlung: EDC-Auswertung stoppt am Max(Floor, −50 dB)
+ 5 dB Sicherheit. Simulierte RIRs (data/rir_korpus) bleiben der Volumen-Anteil;
dieses Skript liefert den Real-Anteil (§V6 (copilot-instructions.md): kein
Simulations-Ersatz, sondern die belegte Lücke D-K2-5).

Ausgabe:
  data/rir_korpus_real/wav/<quelle>__<id>.wav   (mono, float32→int16, 48 kHz)
  models/rt60/rir_real_manifest.json            (GT je Datei + Quelle + Lizenz)
"""

from __future__ import annotations

import argparse
import json
import sys
import tarfile
import wave
from pathlib import Path

import numpy as np

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
_RIR_DIR = _PROJECT_ROOT / "data" / "rir_korpus_real"
_WAV_DIR = _RIR_DIR / "wav"
_MANIFEST_OUT = _PROJECT_ROOT / "models" / "rt60" / "rir_real_manifest.json"


def schroeder_edc_db(x: np.ndarray) -> np.ndarray:
    """Schroeder-Rückwärtsintegration in dB (deterministisch)."""
    x = np.asarray(x, dtype=np.float64)
    tail = np.cumsum(x[::-1] ** 2)[::-1]
    tail = np.maximum(tail, 1e-20)
    return 10.0 * np.log10(tail / np.max(tail))


def gt_rt60_s(x: np.ndarray, sr: int) -> float:
    """GT-RT60 via ISO-3382-T30: Linienfit der EDC im −5…−35-dB-Bereich, ×2.

    Rauschboden: Ist das EDC-Minimum oberhalb −50 dB, wird nur bis
    min(EDC)+5 dB ausgewertet; zu kurze Bereiche ⇒ NaN (wird übersprungen).
    """
    edc = schroeder_edc_db(x)
    if edc.size < int(0.05 * sr):
        return float("nan")
    floor = float(np.min(edc))
    ober = -5.0
    unter = max(-35.0, floor + 5.0)
    if unter >= ober:
        return float("nan")
    idx = np.flatnonzero((edc <= ober) & (edc >= unter))
    if idx.size < int(0.02 * sr):
        return float("nan")
    t = idx / float(sr)
    a, b = np.polyfit(t, edc[idx], 1)
    if a >= 0.0:
        return float("nan")
    t30 = -30.0 / a
    return float(2.0 * t30)


def _wav_schreiben(path: Path, x: np.ndarray, sr: int) -> None:
    from backend.core.dsp.powr_dither import quantize_to_int

    pcm = quantize_to_int(x, 16, int(sr), seed=42)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sr))
        w.writeframes(pcm.tobytes())


def _resample_mono(x: np.ndarray, sr_quelle: int, sr_ziel: int) -> np.ndarray:
    """Linear-Interpolations-Resampling auf 48 kHz (RIRs sind bandbegrenzt)."""
    if sr_quelle == sr_ziel:
        return x.astype(np.float32)
    n_out = int(round(len(x) * sr_ziel / float(sr_quelle)))
    pos = np.arange(n_out) * (sr_quelle / float(sr_ziel))
    i0 = np.floor(pos).astype(np.int64)
    frac = pos - i0
    i1 = np.minimum(i0 + 1, len(x) - 1)
    i0 = np.minimum(i0, len(x) - 1)
    return ((1.0 - frac) * x[i0] + frac * x[i1]).astype(np.float32)


def _normalisiere_rir(x: np.ndarray) -> np.ndarray:
    """Spitze normieren (Skalierung ändert GT nicht, verhindert Clipping)."""
    peak = float(np.max(np.abs(x)))
    if peak <= 0.0:
        return x.astype(np.float32)
    return (x / peak * 0.9).astype(np.float32)


def verarbeite_but(manifest: list[dict]) -> None:
    tgz = _RIR_DIR / "BUT_ReverbDB_rel_19_06_RIR-Only.tgz"
    if not tgz.is_file():
        print("WARNUNG: BUT-tgz fehlt — übersprungen")
        return
    with tarfile.open(tgz, "r:gz") as tf:
        members = [m for m in tf.getmembers() if m.isfile() and m.name.lower().endswith(".wav")]
        members.sort(key=lambda m: m.name)
        for i, m in enumerate(members):
            data = tf.extractfile(m)
            if data is None:
                continue
            with wave.open(data, "rb") as w:
                sr = w.getframerate()
                ch = w.getnchannels()
                raw = w.readframes(w.getnframes())
            x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            if ch > 1:
                x = x.reshape(-1, ch).mean(axis=1)
            x = _resample_mono(x, sr, 48000)
            x = _normalisiere_rir(x)
            gt = gt_rt60_s(x, 48000)
            if not np.isfinite(gt) or gt < 0.05 or gt > 6.0:
                continue
            name = f"but__{m.name.replace('/', '_')}"[:90]
            _wav_schreiben(_WAV_DIR / name, x, 48000)
            manifest.append(
                {
                    "file": name,
                    "gt_rt60_s": round(gt, 6),
                    "quelle": "BUT_ReverbDB_rel_19_06",
                    "lizenz": "CC-BY-4.0",
                }
            )


def verarbeite_dechorate(manifest: list[dict]) -> None:
    h5 = _RIR_DIR / "dEchorate_rirs_gzip7.hdf5"
    if not h5.is_file():
        print("WARNUNG: dEchorate-HDF5 fehlt — übersprungen")
        return
    if h5.stat().st_size < 3_500_000_000:  # 3,9 GB erwartet — Teil-Download überspringen
        print(f"WARNUNG: dEchorate-HDF5 unvollständig ({h5.stat().st_size} Bytes) — übersprungen")
        return
    import h5py  # pylint: disable=import-outside-toplevel

    with h5py.File(h5, "r") as f:
        keys: list[str] = []

        def sammle(name: str, obj) -> None:  # pylint: disable=unused-argument
            if isinstance(obj, h5py.Dataset):
                keys.append(name)

        f.visititems(sammle)
        keys.sort()
        n_exportiert = 0
        for key in keys:
            ds = f[key]
            if ds.dtype.kind not in ("f", "i") or ds.ndim != 1:
                continue
            x = np.asarray(ds, dtype=np.float64)
            if x.size < 4800 or x.size > 48000 * 10:  # 0,1–10 s RIR-Fenster
                continue
            sr_quelle = int(ds.attrs.get("sr", ds.attrs.get("sample_rate", 48000)))
            x = np.asarray(x, dtype=np.float32)
            x = _resample_mono(x, sr_quelle, 48000)
            x = _normalisiere_rir(x)
            gt = gt_rt60_s(x, 48000)
            if not np.isfinite(gt) or gt < 0.05 or gt > 6.0:
                continue
            name = f"dechorate__{key.replace('/', '_')}"[:90]
            _wav_schreiben(_WAV_DIR / name, x, 48000)
            manifest.append(
                {
                    "file": name,
                    "gt_rt60_s": round(gt, 6),
                    "quelle": "dEchorate_Zenodo6576203",
                    "lizenz": "CC-BY-4.0",
                }
            )
            n_exportiert += 1
            if n_exportiert >= 4000:
                break
        print(f"dEchorate: {n_exportiert} RIRs exportiert")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-rirs", type=int, default=6000)
    args = ap.parse_args()

    _WAV_DIR.mkdir(parents=True, exist_ok=True)
    manifest: list[dict] = []
    # Quellen-unabhängig: der Ausfall einer Quelle darf die andere nicht blockieren
    # (Befund 2026-12-16: korruptes dEchorate-HDF5 brach die BUT-Verarbeitung ab).
    for name, verarbeite in (("dEchorate", verarbeite_dechorate), ("BUT", verarbeite_but)):
        try:
            verarbeite(manifest)
        except Exception as exc:  # pragma: no cover - §V6 (copilot-instructions.md)
            print(f"WARNUNG: {name}-Verarbeitung fehlgeschlagen: {exc}", file=sys.stderr)
    manifest = manifest[: args.max_rirs]
    manifest.sort(key=lambda e: e["file"])
    payload = {
        "tool": "scripts/erstelle_rir_manifest_real.py",
        "sota_measure": "SOTA-M15 (KP-10)",
        "n_rirs": len(manifest),
        "gt_verfahren": "Schroeder-EDC, ISO-3382-T30-Linienfit (-5..-35 dB), GT = 2*T30, Rauschboden-begrenzt",
        "lizenz": "CC-BY-4.0 (dEchorate, BUT ReverbDB)",
        "entries": manifest,
    }
    _MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)
    _MANIFEST_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"MANIFEST: {_MANIFEST_OUT} ({len(manifest)} RIRs)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
