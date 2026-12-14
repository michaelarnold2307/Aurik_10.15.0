#!/usr/bin/env python3
"""erstelle_hoerproben — repräsentative 10-s-Hörproben für B3/C4 (2026-11-09).

Erzeugt JETZT (CPU-ONNX, stört die laufende GPU-Kette nicht) die Proben, die
für die menschlichen Entscheidungen gebraucht werden — damit beim freien
GPU-Fenster KEINE Wartezeit fürs Anhören entsteht:

* ``c4_vocos`` — Studio-Finisher-Teilentscheidung (C4, D-K2-3):
  A = vocos-48k-Base (Sprach-Korpus), B = Musik-Finetune
  (`vocos_48khz_music_ft.onnx`, Export 2026-11-09). Beide ONNX, CPU.
* ``m5_rekonstruktion`` — Lücken-Synthese (M5): destruierte Passage
  (künstliche 2-s-Lücke) — A = lineare Interpolation, B = Finetune-Resynthese.

Quelle: `--verzeichnis` (Default ~/Musik — IHRE repräsentative Musik);
deterministische Auswahl (Seed 42, §G5 (copilot-instructions.md)),
10-s-Mittel-Ausschnitt je Stück. Kein Flag-Flip, kein Deploy.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from scripts.beleg_identity import HearingRenderSpec

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BASE_ONNX = ROOT / "models" / "vocos_48khz" / "vocos_48khz.onnx"
FT_ONNX = ROOT / "models" / "vocos_48khz" / "finetune" / "vocos_48khz_music_ft.onnx"
SR = 48000
N_FFT = 2048
HOP = 256
N_MELS = 128


def hearing_render_spec(
    channel: str,
    candidate: Path | None = None,
    baseline: Path | None = None,
    *,
    seed: int = 42,
) -> HearingRenderSpec:
    """Gemeinsamer Rendervertrag für Erzeuger und die fünf Annahme-Gates."""
    from scripts.beleg_identity import HearingRenderSpec

    models: dict[str, Path]
    parameters: dict[str, Any] = {}
    rate = SR
    if channel == "cantus":
        from scripts.verify_cantus_gate import MATERIAL, RESTORABILITY

        if candidate is None:
            raise ValueError("Cantus-Render benötigt den konkreten Kandidatenpfad")
        models = {"candidate": candidate}
        parameters = {"material": MATERIAL, "restorability_score": RESTORABILITY}
        renderer = "_render_cantus"
    elif channel == "m9":
        if candidate is None:
            raise ValueError("M9-Render benötigt den konkreten Kandidatenpfad")
        models = {"candidate": candidate}
        renderer = "_render_m9"
    elif channel == "bigvgan_d3":
        if candidate is None or baseline is None:
            raise ValueError("BigVGAN-Render benötigt Basis- und Kandidatencheckpoint")
        models = {"candidate": candidate, "baseline": baseline}
        parameters = {"mel_mode": "prod", "stage": "hr_v1_additive"}
        renderer = "_render_bigvgan"
    elif channel == "declip":
        models = _phase07_modelle()
        parameters = {
            "stage": "phase_07",
            "flag": "use_aspade_declipper",
            "baseline_flag": False,
            "candidate_flag": True,
        }
        renderer = "_render_declip"
    else:
        import importlib

        import backend.core.music_model_flags as mmf
        from scripts.verify_witness_kopf_gate import PRODUKTIONS_SEMANTIK

        if channel not in PRODUKTIONS_SEMANTIK:
            raise ValueError(f"Kein gebundener Hör-Render für Kanal {channel!r}")
        flag = f"use_witness_kopf_{channel}"
        if not isinstance(getattr(mmf, flag, None), bool):
            raise ValueError(f"Witness-Kanal {channel!r} besitzt kein Produktionsflag {flag}")
        module = importlib.import_module(f"backend.core.dsp.{PRODUKTIONS_SEMANTIK[channel][0]}")
        # Produktionsparität (2026-12-14): Die Köpfe wirken produktiv nur in
        # Phase 07 hinter ihrem Flag — gerendert wird deshalb derselbe
        # Phasen-Toggle bei Pipeline-Rate, nicht der rohe Kopf.
        models = {
            **_phase07_modelle(),
            "candidate": candidate or Path(module._KOPF_CKPT),
            "witness": Path(module._WITNESS_CKPT),
        }
        parameters = {
            "class": channel,
            "stage": "phase_07",
            "flag": flag,
            "baseline_flag": False,
            "candidate_flag": True,
        }
        renderer = "_render_witness"
    return HearingRenderSpec(
        channel,
        f"scripts.erstelle_hoerproben:{renderer}",
        {name: path.resolve() for name, path in models.items()},
        parameters,
        sample_rate=rate,
        seed=seed,
    )


def _phase07_modelle() -> dict[str, Path]:
    """Modellartefakte, die ein Phase-07-Lauf bei Pipeline-Rate laden kann."""
    from backend.core.dsp.musik_declip_kopf import MODELL_PFAD
    from plugins.aspade_declipper_plugin import DEFAULT_MODEL_SUBPATH
    from plugins.cqtdiff_plus_plugin import CQTdiffPlusPlugin

    return {
        "music_declip": MODELL_PFAD,
        "aspade": ROOT / DEFAULT_MODEL_SUBPATH,
        "cqtdiff": CQTdiffPlusPlugin.MODELS_DIR,
    }


def _phase07_flag_lauf(audio: np.ndarray, sr: int, flag: str, wert: bool) -> tuple[np.ndarray, dict[str, Any]]:
    """Ein Produktions-Phase-07-Lauf mit genau einem umgeschalteten Flag."""
    import backend.core.music_model_flags as mmf
    from backend.core.phases.phase_07_declipper import DeclipperPhase

    alt = getattr(mmf, flag)
    if not isinstance(alt, bool):
        raise ValueError(f"Kein boolesches Produktionsflag: {flag}")
    setattr(mmf, flag, bool(wert))
    try:
        ergebnis = DeclipperPhase().process(audio, sample_rate=int(sr))
        return np.asarray(ergebnis.audio, dtype=np.float32), dict(ergebnis.metrics)
    finally:
        setattr(mmf, flag, alt)


def _render_cantus(
    audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    from plugins.cantus_plugin import CantusPlugin

    plugin = CantusPlugin(model_path=models["candidate"])
    result = plugin.enhance(audio, sr, **parameters)
    if not result.applied or result.model_used != "cantus":
        raise ValueError(f"Cantus-Kandidat nicht angewandt: {result.model_used}, {result.metadata}")
    return CantusPlugin._dsp_fallback(audio, sr), np.asarray(result.audio, dtype=np.float32)


def _render_m9(
    audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    from backend.core.dsp.tf_gridnet_denoiser import TFGridNetDenoiser

    model = TFGridNetDenoiser(model_path=models["candidate"])
    result = model.denoise(audio, sr)
    if result is None:
        raise ValueError("M9-Kandidat nicht angewandt")
    return audio, np.asarray(result, dtype=np.float32)


def _render_bigvgan(
    audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    from scripts.verify_bigvgan_d3_gate import Kandidat, _volltitel_lauf

    baseline = Kandidat("baseline", models["baseline"], parameters["mel_mode"])
    candidate = Kandidat("candidate", models["candidate"], parameters["mel_mode"])
    before = _volltitel_lauf(audio.copy(), sr, baseline)
    after = _volltitel_lauf(audio.copy(), sr, candidate)
    if not baseline.statistik.calls or not candidate.statistik.calls:
        raise ValueError("BigVGAN nicht in beiden Renderarmen ausgeführt")
    return before, after


def _render_declip(
    audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    before, _ = _phase07_flag_lauf(audio.copy(), sr, parameters["flag"], parameters["baseline_flag"])
    after, _ = _phase07_flag_lauf(audio.copy(), sr, parameters["flag"], parameters["candidate_flag"])
    return before, after


def _render_witness(
    audio: np.ndarray, sr: int, models: dict[str, Path], parameters: dict[str, Any]
) -> tuple[np.ndarray, np.ndarray]:
    from scripts.verify_witness_kopf_gate import _lade_produktions_semantik

    _, function, status = _lade_produktions_semantik(parameters["class"], models["candidate"], models["witness"])
    if function is None:
        raise ValueError(f"Witness-Render nicht produktionsparitätisch: {status}")
    before, _ = _phase07_flag_lauf(audio.copy(), sr, parameters["flag"], parameters["baseline_flag"])
    after, metrics = _phase07_flag_lauf(audio.copy(), sr, parameters["flag"], parameters["candidate_flag"])
    if not any(key.startswith("witness_kopf") and key.endswith("_used") and value for key, value in metrics.items()):
        # Phase 07 ruft die Köpfe nur auf erkanntem Clipping auf (frühe Rückkehr ohne Clips).
        raise ValueError("Witness-Kopf in Phase 07 nicht angewandt; kein neues Hörpaar")
    return before, after


def _belegte_titel(manifest: dict[str, Any], channel: str, counterprobe: bool) -> set[str]:
    """Titel des Gegenstück-Blocks — die Gegenprobe braucht fremdes Material (D-K3-161)."""
    gegenstueck = channel if counterprobe else channel + "_gegenprobe"
    return {str(p.get("stamm")) for p in (manifest["sets"].get(gegenstueck) or {}).get("proben", [])}


def erzeuge_gebundene_proben(
    channel: str,
    sources: list[Path],
    output: Path,
    *,
    candidate: Path | None = None,
    baseline: Path | None = None,
    counterprobe: bool = False,
    seed: int = 42,
) -> Path:
    """Vollständige Quelldateien, neue Interpreter, keine Wiederetikettierung alter WAVs."""
    from filelock import FileLock

    from scripts.beleg_identity import hearing_render_identity, write_hearing_render

    if not sources:
        raise ValueError("Ein Hörblock benötigt Quelldateien")
    spec = hearing_render_spec(channel, candidate, baseline, seed=seed)
    identity = hearing_render_identity(spec)
    manifest_path = output / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sets": {}}
    block = channel + ("_gegenprobe" if counterprobe else "")
    if block in manifest["sets"]:
        raise FileExistsError(f"Hörblock {block} existiert bereits; neues Ausgabe-Verzeichnis verwenden")
    doppelt = sorted(_belegte_titel(manifest, channel, counterprobe) & {s.stem for s in sources})
    if doppelt:
        raise ValueError(f"Haupt- und Gegenprobe brauchen verschiedenes Material; bereits belegt: {doppelt}")
    pairs = []
    for number, source in enumerate(sources, start=1):
        pair = write_hearing_render(spec, source, output / block / f"paar_{number:03d}")
        receipt = json.loads(Path(pair["render_beleg"]).read_text(encoding="utf-8"))
        if receipt["target"] != identity:
            raise ValueError("Modell-/Codeidentität zwischen Hörpaaren verändert; kein gemeinsamer Hörblock")
        pairs.append({"stamm": source.stem, **pair})
    entry = {
        "entscheidung": f"{channel}: gebundener Komponentenvergleich, keine Gesamtketten-/Panelfreigabe",
        "proben": pairs,
    }
    with FileLock(str(output / ".manifest.lock"), timeout=30):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"sets": {}}
        if block in manifest["sets"]:
            raise FileExistsError(f"Hörblock {block} wurde zwischenzeitlich veröffentlicht")
        if _belegte_titel(manifest, channel, counterprobe) & {p["stamm"] for p in pairs}:
            raise ValueError("Gegenstück-Block wurde zwischenzeitlich mit demselben Material veröffentlicht")
        manifest["sets"][block] = entry
        with tempfile.TemporaryDirectory(prefix=".hearing-manifest-", dir=output) as temporary:
            pending = Path(temporary) / "manifest.json"
            with pending.open("w", encoding="utf-8") as stream:
                json.dump(manifest, stream, indent=2, ensure_ascii=False, allow_nan=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(pending, manifest_path)
    return manifest_path


def _audio_dateien(verzeichnis: Path) -> list[Path]:
    return sorted(
        [p for p in Path(verzeichnis).rglob("*") if p.suffix.lower() in (".wav", ".flac") and p.is_file()],
        key=lambda p: str(p),
    )


def _merge_set(bestehende: list[dict], neu: list[dict]) -> list[dict]:
    """Bestehende Proben behalten, neue nur anhängen, wenn ihr Stamm fehlt.

    Set-Erweiterungen sind rein additiv — bereits beurteilte Trial-IDs
    (Stamm-Slug + Position) bleiben dadurch stabil.
    """
    bekannte = {p.get("stamm") for p in bestehende}
    return bestehende + [p for p in neu if p.get("stamm") not in bekannte]


def _lade_48k(pfad: Path) -> np.ndarray:
    import soundfile as sf

    data, sr = sf.read(str(pfad), always_2d=False)
    if data.ndim == 2:
        data = data.mean(axis=1)
    x = np.asarray(data, dtype=np.float64)
    if sr != SR:
        import math

        from scipy.signal import resample_poly

        gcd = math.gcd(sr, SR)
        x = resample_poly(x, SR // gcd, sr // gcd)
    return x.astype(np.float32)


def _ausschnitt(audio: np.ndarray, sekunden: float) -> np.ndarray:
    want = int(round(sekunden * SR))
    n = audio.shape[-1]
    if n <= want:
        return audio
    start = (n - want) // 2
    return audio[..., start : start + want]


def _mel_torch(audio: np.ndarray) -> np.ndarray:
    """Mel [1, 128, T] — train/serve-konsistent zur vocos-48k-Config."""
    import torch
    import torchaudio

    w = torch.from_numpy(np.asarray(audio, dtype=np.float32)).unsqueeze(0)
    mel = torchaudio.transforms.MelSpectrogram(sample_rate=SR, n_fft=N_FFT, hop_length=HOP, n_mels=N_MELS, power=1.0)(w)
    return mel.numpy().astype(np.float32)


def vocode(onnx: Path, mel: np.ndarray) -> np.ndarray:
    import onnxruntime as ort

    sess = ort.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
    out = sess.run(None, {sess.get_inputs()[0].name: mel})[0]
    audio = np.asarray(out).flatten()
    return audio[: int(round(10.0 * SR))].astype(np.float32) if len(audio) > SR else audio.astype(np.float32)


def erzeuge_c4_proben(
    verzeichnis: Path,
    ausgang: Path,
    anzahl: int = 3,
    sekunden: float = 10.0,
    seed: int = 42,
    bestehende_staemme: set[str] | None = None,
) -> list[dict]:
    import soundfile as sf

    if not BASE_ONNX.is_file() or not FT_ONNX.is_file():
        raise FileNotFoundError("vocos-ONNX fehlt — erst scripts/export_vocos_48khz_onnx.py ausführen")
    ziel = ausgang / "c4_vocos"
    ziel.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    dateien = _audio_dateien(verzeichnis)
    if bestehende_staemme:
        dateien = [p for p in dateien if p.stem not in bestehende_staemme]
    if not dateien:
        zusatz = " (alle Stämme bereits im Set)" if bestehende_staemme else ""
        raise FileNotFoundError(f"Keine Audiodateien in {verzeichnis}{zusatz}")
    gewaehlt = [dateien[i] for i in rng.choice(len(dateien), size=min(anzahl, len(dateien)), replace=False)]
    proben: list[dict] = []
    for stueck in gewaehlt:
        stamm = stueck.stem
        audio = _ausschnitt(_lade_48k(stueck), sekunden)
        mel = _mel_torch(audio)
        a = vocode(BASE_ONNX, mel)  # Base (Sprach-Korpus)
        b = vocode(FT_ONNX, mel)  # Musik-Finetune
        pa = ziel / f"{stamm[:60]}__A_base.wav"
        pb = ziel / f"{stamm[:60]}__B_finetune.wav"
        sf.write(str(pa), a, SR)
        sf.write(str(pb), b, SR)
        proben.append({"stamm": stamm, "a": str(pa), "b": str(pb)})
    return proben


def erzeuge_m5_proben(
    verzeichnis: Path,
    ausgang: Path,
    anzahl: int = 3,
    sekunden: float = 10.0,
    seed: int = 42,
    bestehende_staemme: set[str] | None = None,
) -> list[dict]:
    import soundfile as sf

    if not FT_ONNX.is_file():
        raise FileNotFoundError("Finetune-ONNX fehlt")
    ziel = ausgang / "m5_rekonstruktion"
    ziel.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    dateien = _audio_dateien(verzeichnis)
    if bestehende_staemme:
        dateien = [p for p in dateien if p.stem not in bestehende_staemme]
    if not dateien:
        zusatz = " (alle Stämme bereits im Set)" if bestehende_staemme else ""
        raise FileNotFoundError(f"Keine Audiodateien in {verzeichnis}{zusatz}")
    gewaehlt = [dateien[i] for i in rng.choice(len(dateien), size=min(anzahl, len(dateien)), replace=False)]
    proben: list[dict] = []
    for stueck in gewaehlt:
        stamm = stueck.stem
        audio = _ausschnitt(_lade_48k(stueck), sekunden)
        n = len(audio)
        lo, hi = n // 2 - SR, n // 2 + SR  # 2-s-Lücke in der Mitte
        destruiert = audio.copy()
        destruiert[lo:hi] = 0.0
        # A: lineare Interpolation der Lücke
        linear = destruiert.copy()
        linear[lo:hi] = np.interp(np.arange(lo, hi), [lo - 1, hi], [destruiert[lo - 1], destruiert[min(hi, n - 1)]])
        # B: vocos-Finetune-Resynthese des destruierten Fensters
        synthese = vocode(FT_ONNX, _mel_torch(destruiert))
        synthese = synthese[:n]
        lo_pegel = float(np.sqrt(np.mean(np.square(synthese[lo:hi])) + 1e-20))
        rest_pegel = float(np.sqrt(np.mean(np.square(np.concatenate([synthese[:lo], synthese[hi:]]))) + 1e-20))
        if 20.0 * np.log10(lo_pegel / rest_pegel) < -15.0:
            # Ein Vocoder erzeugt aus einem leeren Mel-Fenster keine Musik: das Paar würde keine Lücken-Synthese prüfen.
            raise RuntimeError(
                f"M5: Lücke in der Synthese nicht gefüllt ({stamm}) — ein Vocoder ist kein Inpainter; "
                "echten Inpainter (CQTDiff+/GACELA) als Kandidat verwenden"
            )
        pa = ziel / f"{stamm[:60]}__A_linear.wav"
        pb = ziel / f"{stamm[:60]}__B_vocos_ft.wav"
        sf.write(str(pa), linear, SR)
        sf.write(str(pb), synthese, SR)
        proben.append({"stamm": stamm, "a": str(pa), "b": str(pb)})
    return proben


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="10-s-Hörproben für B3/C4 erzeugen (CPU, ohne GPU-Wartezeit)")
    ap.add_argument("--verzeichnis", default=str(Path.home() / "Musik"), help="Musik-Ordner (Default ~/Musik)")
    ap.add_argument("--ausgang", default=str(ROOT / "study_stimuli" / "hoerproben"))
    ap.add_argument("--anzahl", type=int, default=None)
    ap.add_argument("--sekunden", type=float, default=10.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--nur", default="c4_vocos,m5_rekonstruktion", help="Komma-getrennt: c4_vocos, m5_rekonstruktion")
    ap.add_argument("--gebunden", help="Kanal: cantus, m9, bigvgan_d3, declip oder registrierte Witness-Klasse")
    ap.add_argument("--modell", type=Path, help="Konkreter Kandidatencheckpoint für gebundene Render")
    ap.add_argument("--basis", type=Path, help="Basischeckpoint des BigVGAN-Vergleichs")
    ap.add_argument(
        "--gegenprobe", action="store_true", help="Eigenen Gegenprobenblock aus fremden Quelldateien erzeugen"
    )
    ap.add_argument("--dateien", type=Path, nargs="+", help="Explizite vollständige Quelldateien")
    args = ap.parse_args(argv)

    ausgang = Path(args.ausgang)
    if args.gebunden:
        from scripts.hoersitzung import n_fuer_signifikanz

        count = args.anzahl if args.anzahl is not None else n_fuer_signifikanz()
        sources = args.dateien or _audio_dateien(Path(args.verzeichnis))
        manifest_path = ausgang / "manifest.json"
        if manifest_path.is_file():
            belegt = _belegte_titel(
                json.loads(manifest_path.read_text(encoding="utf-8")), args.gebunden, args.gegenprobe
            )
            sources = [s for s in sources if s.stem not in belegt]
        if count < n_fuer_signifikanz() or len(sources) < count:
            ap.error("Gebundener Hörblock benötigt mindestens sechs verschiedene, noch nicht belegte Quelldateien")
        rng = np.random.default_rng(args.seed)
        selected = [sources[i] for i in rng.permutation(len(sources))[:count]]
        bound_manifest = erzeuge_gebundene_proben(
            args.gebunden,
            selected,
            ausgang,
            candidate=args.modell,
            baseline=args.basis,
            counterprobe=args.gegenprobe,
            seed=args.seed,
        )
        print(f"Gebundener Hörblock: {bound_manifest}")
        return 0
    args.anzahl = args.anzahl if args.anzahl is not None else 3
    # Bestehendes Manifest mergen — ein Set-Neulauf darf die anderen nicht löschen.
    manifest_path = ausgang / "manifest.json"
    manifest: dict = {"schema": "aurik.hoerproben/1", "sekunden": args.sekunden, "seed": args.seed, "sets": {}}
    if manifest_path.is_file():
        alt = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["sets"] = dict(alt.get("sets", {}))
    for set_name in [s.strip() for s in args.nur.split(",") if s.strip()]:
        if set_name == "c4_vocos":
            entscheidung = "C4 Studio-Finisher-Teilentscheidung: vocos-Base (Sprach-Korpus) vs. Musik-Finetune (D-K2-3)"
            generator = erzeuge_c4_proben
        elif set_name == "m5_rekonstruktion":
            entscheidung = "M5 Lücken-Synthese: lineare Interpolation vs. vocos-Finetune-Resynthese"
            generator = erzeuge_m5_proben
        else:
            print(f"Unbekanntes Set: {set_name}")
            return 2
        alt_set = manifest["sets"].get(set_name)
        bestehende: list[dict] = list(alt_set["proben"]) if alt_set else []
        staemme = {str(p.get("stamm")) for p in bestehende}
        offen = max(0, args.anzahl - len(bestehende))
        if offen > 0:
            try:
                neu = generator(
                    Path(args.verzeichnis), ausgang, offen, args.sekunden, args.seed, bestehende_staemme=staemme
                )
            except FileNotFoundError as fe:
                print(f"{set_name}: {fe}")
                return 1
            proben = _merge_set(bestehende, neu)
            manifest["sets"][set_name] = {"entscheidung": entscheidung, "proben": proben}
            print(f"{set_name}: {len(proben)} Proben-Paare ({len(proben) - len(bestehende)} neu)")
        else:
            manifest["sets"][set_name] = {"entscheidung": entscheidung, "proben": bestehende}
            print(f"{set_name}: bereits {len(bestehende)} Proben-Paare (Ziel {args.anzahl}) — nichts zu tun")

    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Manifest: {manifest_path}")
    print("Anhören: python3 -B scripts/hoer_entscheidung.py --hoeren c4_vocos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
