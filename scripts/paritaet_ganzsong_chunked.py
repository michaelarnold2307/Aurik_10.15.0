#!/usr/bin/env python3
"""Ganzsong-/Chunked-Paritätsmessung — D-K3-150, §G5 (copilot-instructions.md).

Belegt die Pfad-Parität der beiden UV3-Verarbeitungsmodi auf EINEM Titel:

* Pfad A (Chunked): Default-Dispatch `_should_use_chunked_path` (Audio > 120 s,
  `unified_restorer_v3.py` §v10.720) — der Produktionspfad für Volltitel.
* Pfad B (Ganzsong): `AURIK_WHOLE_SONG=1` (RAM-Preflight §v10.746 kann ihn bei
  knappem RAM auf Chunked zurückstufen — dann ist kein Vergleich möglich).

Jeder Lauf läuft in einem EIGENEN Kindprozess (D-K3-112-Muster: keine
In-Prozess-Zustandsleckage). Verglichen werden auf identischen Zeitfenstern
und identischem F0 (Protokoll D-K3-150: „denselben Titel, dieselbe Phase,
denselben F0, dieselben Zeitfenster“):

* PCM-Differenz bei 48 kHz nach derselben Importnormierung wie in der CLI
  (Anzahl abweichender Samples, max. Absolut-Delta; separate Quell- und Denker-Hashes),
* Phasen-Teilnahme (`phases_executed` als Menge und Liste),
* h5/h1 und HNR (`hnr_guard.compute_hnr`) an den festen Fenstern,
  Harmonik-Fingerabdruck mit fixem `f0_estimate_hz` (kein F0-Drift-Artefakt).

Report-only: keine Schwellen erzwungen, kein Flag-Flip, keine
Produktionsänderung. Beleg-Schema `aurik.paritaet_ganzsong_chunked/2`.
Exit 0 bedeutet vergleichbare Pfade, nicht Klangparität. Exit 2: ungültige
Vorgaben; Exit 3: Messung unbewiesen, kein Vergleich mit Ersatz-Audio.
Deterministisch (§G5 (copilot-instructions.md): Seeds nur wo nötig, fest).

Die eigentlichen Messläufe sind GPU-/CPU-schwer und laufen NACH dem
Wohlklang-Systemnachweis-Sweep (Parallel-Last-Verbot, Handover §3).

Nutzung:
  python scripts/paritaet_ganzsong_chunked.py --datei <volltitel.wav> \
      --fenster 60.0 180.0 --f0 173.3 --ausgang docs/reports/current/beleg.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np

WINDOW_S = 10.0
SCHEMA = "aurik.paritaet_ganzsong_chunked/2"


def _sha256_pcm(audio: np.ndarray) -> str:
    """SHA-256 über die float32-Bytes (kanonische PCM-Identität)."""
    return hashlib.sha256(np.ascontiguousarray(audio, dtype=np.float32).tobytes()).hexdigest()


def lade_wav(pfad: Path) -> tuple[int, np.ndarray]:
    """Lädt WAV; Stereo bleibt channels-first (C, N) — Layout-Invariante."""
    import soundfile as sf

    y, sr = sf.read(str(pfad), always_2d=True, dtype="float32")
    audio = np.ascontiguousarray(y.T)  # (C, N)
    return int(sr), audio


def _denker_eingang(audio: np.ndarray, sr: int) -> tuple[np.ndarray, np.ndarray]:
    from backend.api.bridge import normalize_frontend_audio
    from cli.aurik_cli import _resample_to_48k

    if audio.shape[0] not in (1, 2) or not np.isfinite(audio).all():
        raise ValueError("Paritätsmessung erfordert endliches Mono- oder Stereo-PCM")
    native = normalize_frontend_audio(audio.T)
    denker = _resample_to_48k(native, sr)
    if denker.shape[1:] != native.shape[1:] or not np.isfinite(denker).all():
        raise ValueError("Ungültiges 48-kHz-PCM")
    return native, denker


def _fenster_aus_mitte(n: int, sr: int, mitte_s: float, fenster_s: float) -> tuple[int, int]:
    """Sample-Fenster um eine Titelmitte-Position (deterministisch, geklemmt)."""
    mitte = int(mitte_s * sr)
    halb = int(fenster_s * sr / 2)
    start = max(0, mitte - halb)
    end = min(n, start + int(fenster_s * sr))
    return start, end


def messe_metriken(audio: np.ndarray, sr: int, fenster: tuple[int, int], f0_hz: float) -> dict[str, float]:
    """h5/h1 (fixes F0) + HNR auf einem Fenster; Mono-Mittel bei Stereo."""
    from backend.core.dsp.hnr_guard import compute_hnr
    from backend.core.dsp.tube_harmonic_fingerprint import detect_tube_harmonic_fingerprint

    if not math.isfinite(f0_hz) or not 40.0 < f0_hz <= 1200.0:
        raise ValueError("Kein gültiger Fest-F0-Anker")
    seg = audio[..., fenster[0] : fenster[1]]
    if seg.ndim == 2:
        seg = seg.mean(axis=0)
    if len(seg) < sr * 0.5 or not np.isfinite(seg).all():
        raise ValueError("Messfenster zu kurz oder nicht endlich")
    hnr = float(compute_hnr(seg, sr))
    profil = detect_tube_harmonic_fingerprint(seg, sr, f0_estimate_hz=f0_hz)
    if profil.f0_estimate_hz != f0_hz or not profil.voiced_frames_analyzed:
        raise ValueError("Fest-F0-Harmonik im Messfenster nicht belegt")
    werte = {"hnr_db": hnr, "h5h1": float(profil.h5_ratio), "h3h1": float(profil.h3_ratio)}
    if not all(math.isfinite(wert) for wert in werte.values()):
        raise ValueError("Nichtendliche Fenstermessung")
    return werte


def _render(pfad: Path, out_audio: Path, protokoll: Path) -> None:
    """Im Kindprozess: Mess-PCM ohne Integer-Quantisierung und separater Datei-IPC."""
    import soundfile as sf

    from backend.api.bridge import get_aurik_denker_instance, normalize_user_mode, run_pre_analysis
    from backend.core.audio_layout import normalize_channels_first
    from cli.aurik_cli import _TARGET_SR

    sr, audio = lade_wav(pfad)
    quelle = _sha256_pcm(audio)
    native, denker = _denker_eingang(audio, sr)
    pre = run_pre_analysis(
        audio_native=native, sr_native=sr, audio_48k=denker, file_path=str(pfad), store_in_bridge_cache=True
    )
    denker_hash = _sha256_pcm(denker)
    result = get_aurik_denker_instance().denke(
        denker,
        sr=_TARGET_SR,
        mode=normalize_user_mode("balanced"),
        no_rt_limit=True,
        input_path=f"{pfad}#paritaet",
        output_path="",
        pre_analysis_result=pre,
    )
    meta = result.metadata
    out, _ = normalize_channels_first(np.asarray(result.audio, dtype=np.float32))
    if out.shape != (audio.shape[0], len(denker)) or not np.isfinite(out).all():
        raise ValueError("Ungültiges Ausgabeformat oder nichtendliche Samples")
    sf.write(out_audio, out.T, _TARGET_SR, subtype="FLOAT")
    payload = {
        # Der Denker führt auch Erkennung und Planung in seiner Phasenliste.
        "phases_executed": meta.get("uv3_phases_executed"),
        "denker_phases_executed": list(result.phases_executed),
        "chunked_streaming": meta.get("chunked_streaming"),
        "chunks_completed": meta.get("chunks_completed", 0),
        "chunks_total": meta.get("chunks_total", 0),
        "quelle_pcm_sha256": quelle,
        "denker_pcm_sha256": denker_hash,
        "pcm_sha256": _sha256_pcm(out),
        "frames": int(out.shape[-1]),
        "rollback_triggered": bool(
            result.rollback_triggered or meta.get("drt10_rollback") or meta.get("drt10_teil_rollback")
        ),
        "degradation_status": result.degradation_status,
        "stage_error": meta.get("restaurierdenker_stage_error"),
    }
    protokoll.write_text(json.dumps(payload, allow_nan=False), encoding="utf-8")


def _inner_lauf(pfad: Path, ausgang_dir: Path, modus: str) -> dict[str, Any]:
    """Ein Verarbeitungslauf im Kindprozess; schreibt Ergebnis-Audio + JSON."""
    env = dict(os.environ)
    env.pop("AURIK_WHOLE_SONG", None)
    if modus == "ganzsong":
        env["AURIK_WHOLE_SONG"] = "1"
    code = "import sys; from pathlib import Path; from scripts.paritaet_ganzsong_chunked import _render; _render(*map(Path, sys.argv[1:]))"
    out_audio = ausgang_dir / f"{pfad.stem}_{modus}.wav"
    with tempfile.TemporaryDirectory(dir=ausgang_dir) as tmp:
        protokoll = Path(tmp) / "lauf.json"
        proc = subprocess.run(
            [sys.executable, "-B", "-c", code, str(pfad), str(out_audio), str(protokoll)],
            cwd=ROOT,
            env=env,
            timeout=8 * 3600,
            check=False,
        )
        if proc.returncode != 0:
            raise ValueError(f"{modus}: Exit {proc.returncode}")
        payload = json.loads(protokoll.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{modus}: ungültiges Protokoll")
    payload["modus"] = modus
    payload["audio_pfad"] = str(out_audio)
    return payload


def _pruefe_lauf(lauf: dict[str, Any], modus: str, quelle: str, sr: int, shape: tuple[int, ...]) -> np.ndarray:
    chunked = modus == "chunked"
    count = lauf.get("chunks_completed")
    if lauf.get("fehler") or lauf.get("stage_error") or lauf.get("degradation_status") not in ("ok", "degraded"):
        raise ValueError(
            f"{modus}: Verarbeitung fehlgeschlagen: {lauf.get('fehler') or lauf.get('stage_error') or lauf.get('degradation_status')}"
        )
    if lauf.get("modus") != modus or lauf.get("chunked_streaming") is not chunked:
        raise ValueError(f"{modus}: tatsächlicher UV3-Pfad nicht belegt (RAM-Ersatzpfad?)")
    if type(count) is not int or count != lauf.get("chunks_total") or (count < 2 if chunked else count != 0):
        raise ValueError(f"{modus}: Chunk-Zahl unvollständig oder unplausibel")
    phases = lauf.get("phases_executed")
    if (
        lauf.get("rollback_triggered") is not False
        or not isinstance(phases, list)
        or not phases
        or not all(isinstance(p, str) and p.strip() for p in phases)
    ):
        raise ValueError(f"{modus}: Rollback oder keine Phasen")
    if lauf.get("quelle_pcm_sha256") != quelle or not lauf.get("audio_pfad"):
        raise ValueError(f"{modus}: Quelle oder Ausgabepfad nicht belegt")
    rate, audio = lade_wav(Path(lauf["audio_pfad"]))
    if (
        rate != sr
        or audio.shape != shape
        or not np.isfinite(audio).all()
        or _sha256_pcm(audio) != lauf.get("pcm_sha256")
    ):
        raise ValueError(f"{modus}: Format oder PCM-Fingerabdruck stimmt nicht")
    return audio


def vergleiche(
    lauf_a: dict[str, Any], lauf_b: dict[str, Any], a_audio: np.ndarray, b_audio: np.ndarray
) -> dict[str, Any]:
    """PCM-/Phasen-Vergleich der beiden Läufe."""
    if a_audio.shape[:-1] != b_audio.shape[:-1]:
        raise ValueError("Unterschiedliche Kanalzahl")
    n = min(a_audio.shape[-1], b_audio.shape[-1])
    if not n or not np.isfinite(a_audio).all() or not np.isfinite(b_audio).all():
        raise ValueError("PCM leer oder nicht endlich")
    a, b = (np.ascontiguousarray(x[..., :n], dtype=np.float32) for x in (a_audio, b_audio))
    diff = np.abs(a.astype(np.float64) - b)
    gleiche_laenge = a_audio.shape[-1] == b_audio.shape[-1]
    set_a = set(lauf_a.get("phases_executed", []))
    set_b = set(lauf_b.get("phases_executed", []))
    return {
        "frames_gleich": bool(gleiche_laenge),
        "frames_a": int(a_audio.shape[-1]),
        "frames_b": int(b_audio.shape[-1]),
        "abweichende_samples": int(np.count_nonzero(a.view(np.uint32) != b.view(np.uint32))),
        "max_abs_delta": float(diff.max()),
        "mean_abs_delta": float(diff.mean()),
        "phasen_gleich": set_a == set_b,
        "phasenfolge_gleich": lauf_a["phases_executed"] == lauf_b["phases_executed"],
        "nur_in_a": sorted(set_a - set_b),
        "nur_in_b": sorted(set_b - set_a),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--datei", required=True)
    ap.add_argument("--fenster", type=float, nargs="+", default=[60.0, 180.0])
    ap.add_argument("--f0", type=float, required=True, help="Fester F0-Anker in Hz (D-K3-150-Protokoll)")
    ap.add_argument("--ausgang", default=str(ROOT / "docs" / "reports" / "current" / "paritaet_ganzsong_chunked.json"))
    ap.add_argument("--fenster-breite", type=float, default=WINDOW_S)
    args = ap.parse_args(argv)

    pfad = Path(args.datei).resolve()
    if not pfad.is_file():
        print(f"FEHLER: Eingabe fehlt: {pfad}")
        return 2

    import psutil

    from backend.core.unified_restorer_v3 import _should_use_chunked_path, _whole_song_ram_gib
    from cli.aurik_cli import _TARGET_SR

    sr, audio = lade_wav(pfad)
    n = audio.shape[-1]
    if not _should_use_chunked_path(n, sr, in_chunked=False, whole_song=False):
        print(
            "FEHLER: Titel ist <= 120 s — der Chunked-Dispatch greift nur über 120 s "
            "(§v10.720 (copilot-instructions.md)); Paritätsvergleich braucht einen Volltitel."
        )
        return 2
    if audio.shape[0] not in (1, 2) or not np.isfinite(audio).all() or not 40.0 < args.f0 <= 1200.0:
        print("FEHLER: Endliches Mono-/Stereo-PCM und Fest-F0-Anker (40 < Hz ≤ 1200) erforderlich")
        return 2
    if (
        not math.isfinite(args.fenster_breite)
        or args.fenster_breite < 0.5
        or any(not 0 <= mitte < n / sr for mitte in args.fenster)
    ):
        print("FEHLER: Fensterbreite unter 0,5 s oder Mitte außerhalb des Titels")
        return 2
    bedarf = _whole_song_ram_gib(n / sr)
    gesamt = psutil.virtual_memory().total / (1024**3)
    if gesamt < bedarf:
        print(f"UNBEWIESEN: Ganzsong benötigt {bedarf:.2f} GiB, installiert {gesamt:.2f} GiB — kein Pfadvergleich")
        return 3

    ausgang = Path(args.ausgang).resolve()
    if ausgang.exists():
        print(f"FEHLER: Belegpfad bereits belegt: {ausgang}")
        return 2
    ausgang.parent.mkdir(parents=True, exist_ok=True)
    audio_dir = ausgang.parent / f"{ausgang.stem}_audio"
    try:
        audio_dir.mkdir()
    except FileExistsError:
        print(f"FEHLER: Audio-Belegpfad bereits belegt: {audio_dir}")
        return 2

    quelle = _sha256_pcm(audio)
    try:
        native, denker = _denker_eingang(audio, sr)
        denker_hash = _sha256_pcm(denker)
        shape = (audio.shape[0], len(denker))
        del native, denker, audio
        lauf_a = _inner_lauf(pfad, audio_dir, "chunked")
        a_audio = _pruefe_lauf(lauf_a, "chunked", quelle, _TARGET_SR, shape)
        lauf_b = _inner_lauf(pfad, audio_dir, "ganzsong")
        b_audio = _pruefe_lauf(lauf_b, "ganzsong", quelle, _TARGET_SR, shape)
        if any(lauf.get("denker_pcm_sha256") != denker_hash for lauf in (lauf_a, lauf_b)):
            raise ValueError("Denker-Eingang nach 48-kHz-Normierung nicht identisch")
        metriken: dict[str, Any] = {}
        for mitte in args.fenster:
            fenster = _fenster_aus_mitte(shape[-1], _TARGET_SR, mitte, args.fenster_breite)
            metriken[f"fenster_{mitte}s"] = {
                "samples": list(fenster),
                "a": messe_metriken(a_audio, _TARGET_SR, fenster, args.f0),
                "b": messe_metriken(b_audio, _TARGET_SR, fenster, args.f0),
            }
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        print(f"UNBEWIESEN: {exc}")
        return 3

    beleg = {
        "schema": SCHEMA,
        "zweck": "D-K3-150: Ganzsong-/Chunked-Parität auf einem Volltitel (§v10.720-Dispatch)",
        "eingabe": {"datei": str(pfad), "sr": sr, "frames": n, "pcm_sha256": quelle},
        "denker_eingabe": {"sr": _TARGET_SR, "frames": shape[-1], "pcm_sha256": denker_hash},
        "f0_anker_hz": args.f0,
        "lauf_chunked": lauf_a,
        "lauf_ganzsong": lauf_b,
        "vergleich": vergleiche(lauf_a, lauf_b, a_audio, b_audio),
        "metriken": metriken,
        "hinweis": "Report-only: geprüfter Pfadvergleich (float32), keine Hörfreigabe oder Phasenattribution.",
    }
    with ausgang.open("x", encoding="utf-8") as f:
        json.dump(beleg, f, ensure_ascii=False, indent=1, allow_nan=False)
    print(f"Beleg: {ausgang}")
    print(
        f"chunked: phasen={len(lauf_a.get('phases_executed', []))} chunks={lauf_a.get('chunks_completed')} "
        f"| ganzsong: phasen={len(lauf_b.get('phases_executed', []))} chunks={lauf_b.get('chunks_completed')}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
