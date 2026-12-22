#!/usr/bin/env python3
"""DRT-Korrelations-Gate für den UTMOS-F8-Musik-MOS-Finetune (D-K4-4, Spec 26).

Misst, wie gut der Musik-MOS-Finetune
(`models/fusion_stage3_wo_somos/fold0_s42_best_model.pth`, F8, trainiert
2026-12-19, Kette 5) die **4.246 echten menschlichen Musik-Ratings**
(`data/utmos_musik_finetune/`: MusicEval 2.101, ODAQ 42, SongEval 1.964,
AES 139) vorhersagt — im direkten Vergleich mit dem Sprach-Original
(`models/utmosv2/fold0_s42_best_model.pth`).

Gate (D-K4-4-Registerzeile: „Korrelation mit MUSHRA ≥ +0,15 vs.
Sprach-Original“):

    gate_bestanden = r_finetune ≥ KORR_MIN UND r_finetune − r_sprach ≥ DELTA_MIN
    mit KORR_MIN = 0,15 und DELTA_MIN = 0,15.

KEIN Flag-Flip: `use_utmos_music` bleibt AUS — das Gate ist eine Messung;
die §4-Hör-Instanz entscheidet (Hörordnung: Metriken sind Zeugen, nie gegen
Ebene 1). Deterministisch (§G5 (copilot-instructions.md)): inference_mode,
num_tta=1, Test-Loader ohne Shuffle, feste Checkpoint-Pfade; GPU nur über den
paritätsverifizierten Torch-ROCm-Kern (§III.9 (copilot-instructions.md)),
sonst `--device cpu`.

Beleg: `docs/reports/current/<datum>_utmos_f8_drt_gate.json`
(Schema `aurik.utmos_f8_drt_gate/1`). Exit 0 = Gate bestanden,
1 = Messung beendet, Gate nicht bestanden, 2 = Datei-/Ladefehler.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
MODELL_DIR = ROOT / "models" / "utmosv2"
REPORT_DIR = ROOT / "docs" / "reports" / "current"

SCHEMA = "aurik.utmos_f8_drt_gate/1"
KORR_MIN = 0.15
DELTA_MIN = 0.15
# Sprach-Checkpoint trägt den 10-Dataset-Kopf (fc 6686 = Fallback-Karte),
# der F8-Finetune den 4-Quellen-Kopf (fc 6668 = 6656 + 3×4) — Befund
# 2026-12-22 (strict-Load-Mismatch, fc = 6656 + 3×num). Für die Sprach-Wertung
# wird d konstant auf "sarulab" (Index 1) gesetzt: konstantes d ⇒ konstanter
# fc-Offset ⇒ Pearson r unverändert (upstream-Inferenz-Konvention).
SPRACH_DATASET_FIX = "sarulab"
GEWICHT_F8_DEFAULT = "models/fusion_stage3_wo_somos/fold0_s42_best_model.pth"
GEWICHT_SPRACH_DEFAULT = "models/utmosv2/fold0_s42_best_model.pth"
DATEN_DEFAULT = "data/utmos_musik_finetune"


def _pearson_r(x: np.ndarray, y: np.ndarray) -> float | None:
    """Pearson-Korrelation zweier float-Arrays (None bei n < 2 / NaN / Längen-Mismatch)."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    if x.size < 2 or y.size != x.size:
        return None
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        return None
    xm = x - x.mean()
    ym = y - y.mean()
    denom = float(np.sqrt((xm @ xm) * (ym @ ym)))
    if denom == 0.0:
        return 0.0
    return float((xm @ ym) / denom)


def _gate_entscheid(r_finetune: float | None, r_sprach: float | None) -> bool:
    """D-K4-4: Korrelation ≥ +0,15 UND ≥ +0,15 Vorsprung vor dem Sprach-Original."""
    if r_finetune is None or r_sprach is None:
        return False
    return r_finetune >= KORR_MIN and (r_finetune - r_sprach) >= DELTA_MIN


def _lade_daten(daten_dir: Path) -> pd.DataFrame:
    """Alle menschlichen Ratings als DataFrame (utt_id, file_path, mos, quelle)."""
    import pandas as pd

    cfg_pfad = daten_dir / "data_config.json"
    if not cfg_pfad.is_file():
        raise FileNotFoundError(f"data_config fehlt: {cfg_pfad}")
    cfg = json.loads(cfg_pfad.read_text(encoding="utf-8"))
    if cfg.get("schema") != "aurik.utmos_finetune_data/1":
        raise ValueError(f"Unbekanntes data_config-Schema: {cfg.get('schema')!r}")
    zeilen: list[dict] = []
    for eintrag in cfg.get("data", []):
        quelle = str(eintrag["name"])
        mos_list = Path(eintrag["mos_list"])
        seg_dir = Path(eintrag["dir"])
        for rohzeile in mos_list.read_text(encoding="utf-8").splitlines():
            rohzeile = rohzeile.strip()
            if not rohzeile:
                continue
            teile = rohzeile.split(",")
            if len(teile) != 2:
                raise ValueError(f"MOS-Zeile ohne utt_id,mos: {rohzeile!r} ({quelle})")
            utt_id = teile[0].strip()
            wav = seg_dir / f"{utt_id}.wav"
            if not wav.is_file():
                continue  # fehlende Segmente übersprungen (ehrlich, im Beleg n gezählt)
            zeilen.append(
                {
                    "utt_id": utt_id,
                    "sys_id": utt_id,
                    "dataset": quelle,
                    "file_path": str(wav),
                    "mos": float(teile[1]),
                    "quelle": quelle,
                }
            )
    if not zeilen:
        raise FileNotFoundError(f"Keine bewertbaren Segmente gefunden: {daten_dir}")
    return pd.DataFrame(zeilen)


def _score(
    gewicht: Path,
    daten: pd.DataFrame,
    device_str: str,
    data_config_pfad: Path,
    sprach_modus: bool = False,
) -> np.ndarray:
    """MOS-Prädiktionen eines UTMOSv2-Checkpoints über alle Segmente (V2-/Plugin-Bauweg)."""
    import importlib
    import sys

    import torch

    if str(MODELL_DIR) not in sys.path:
        sys.path.insert(0, str(MODELL_DIR))

    from utmosv2._settings import configure_defaults
    from utmosv2.runner import run_inference
    from utmosv2.utils import get_dataloader, get_dataset, get_model

    cfg = importlib.import_module("utmosv2.config.fusion_stage3_wo_somos")
    configure_defaults(cfg)
    # Bauweg exakt wie scripts/train_utmos_finetune.py (Plugin-Bauweg, 2026-12-15 verifiziert)
    cfg.model.name = "ssl_multispec_ext_v2"
    cfg.phase = "inference"
    cfg.weight = None  # manuelle Ladung mit module.-Präfix-Normalisierung
    cfg.now_fold = 0
    cfg.fold = 0
    cfg.batch_size = 4
    cfg.num_workers = 4
    cfg.inference.num_tta = 1
    cfg.print_config = False
    cfg.reproduce = False
    cfg.wandb = False
    cfg.config_name = "fusion_stage3_wo_somos"
    cfg.input_dir = False
    cfg.save_path = MODELL_DIR.parent / "fusion_stage3_wo_somos"
    cfg.device = device_str
    cfg.split.seed = 42  # type: ignore[attr-defined]
    if sprach_modus:
        # 10-Dataset-Fallback-Kopf (fc 6686); d konstant auf "sarulab" (siehe oben)
        cfg.data_config = None
        daten = daten.assign(dataset=SPRACH_DATASET_FIX)
    else:
        cfg.data_config = str(data_config_pfad)  # upstream-CLI-Äquivalent; get_dataset liest es

    device = torch.device(device_str)
    model = get_model(cfg, device)
    try:
        state = torch.load(gewicht, map_location="cpu", weights_only=True)  # nosec B614 — lokaler Checkpoint
    except (TypeError, pickle.UnpicklingError, RuntimeError):
        state = torch.load(gewicht, map_location="cpu", weights_only=False)  # nosec B614 — lokaler Checkpoint, Fallback
    if isinstance(state, dict) and "state_dict" in state:
        state = state["state_dict"]
    elif isinstance(state, dict) and "model" in state:
        state = state["model"]
    state = {k[len("module.") :] if k.startswith("module.") else k: v for k, v in state.items()}
    fehlend, unerwartet = model.load_state_dict(state, strict=True)
    if fehlend or unerwartet:
        raise RuntimeError(f"Checkpoint {gewicht}: {len(fehlend)} fehlende, {len(unerwartet)} unerwartete Gewichte")
    model.eval()

    test_ds = get_dataset(cfg, daten, "test")
    test_dl = get_dataloader(cfg, test_ds, "test")
    preds, _ = run_inference(cfg, model, test_dl, 0, daten, device)
    return np.asarray(preds, dtype=np.float64)


def main() -> int:
    ap = argparse.ArgumentParser(description="UTMOS-F8-DRT-Korrelations-Gate (D-K4-4)")
    ap.add_argument("--gewicht-finetune", default=GEWICHT_F8_DEFAULT)
    ap.add_argument("--gewicht-sprach", default=GEWICHT_SPRACH_DEFAULT)
    ap.add_argument("--daten", default=DATEN_DEFAULT)
    ap.add_argument(
        "--ausgang",
        default=None,
        help="Beleg-JSON (Default: docs/reports/current/<datum>_utmos_f8_drt_gate.json)",
    )
    ap.add_argument(
        "--device",
        default="cuda",
        help="cuda|cpu — Produktionsaussage über den paritätsverifizierten Torch-ROCm-Kern",
    )
    args = ap.parse_args()

    for quelle, pfad in (
        ("finetune", Path(args.gewicht_finetune)),
        ("sprach", Path(args.gewicht_sprach)),
    ):
        if not pfad.is_file():
            print(f"FEHLER: Checkpoint fehlt ({quelle}): {pfad}", file=sys.stderr)
            return 2

    try:
        daten = _lade_daten(Path(args.daten))
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"FEHLER Daten: {exc}", file=sys.stderr)
        return 2

    try:
        data_config_pfad = Path(args.daten) / "data_config.json"
        preds_f8 = _score(Path(args.gewicht_finetune), daten, args.device, data_config_pfad)
        preds_sprach = _score(
            Path(args.gewicht_sprach),
            daten,
            args.device,
            data_config_pfad,
            sprach_modus=True,
        )
    except Exception as exc:  # §V6 (copilot-instructions.md): kein stiller Fehlschlag
        print(f"FEHLER Inferenz: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    menschen = daten["mos"].to_numpy(dtype=np.float64)
    quellen = sorted(daten["quelle"].unique().tolist())
    je_quelle: dict[str, dict] = {}
    for quelle in quellen:
        maske = (daten["quelle"] == quelle).to_numpy()
        je_quelle[quelle] = {
            "n": int(maske.sum()),
            "r_finetune": _pearson_r(preds_f8[maske], menschen[maske]),
            "r_sprach": _pearson_r(preds_sprach[maske], menschen[maske]),
        }
    r_f8 = _pearson_r(preds_f8, menschen)
    r_sprach = _pearson_r(preds_sprach, menschen)
    delta = (r_f8 - r_sprach) if (r_f8 is not None and r_sprach is not None) else None
    bestanden = _gate_entscheid(r_f8, r_sprach)

    beleg = {
        "schema": SCHEMA,
        "datum": date.today().isoformat(),
        "gate_bestanden": bestanden,
        "kriterien": {
            "korr_min": KORR_MIN,
            "delta_min": DELTA_MIN,
            "korr_erreicht": r_f8,
            "delta_erreicht": delta,
        },
        "n_segmente": int(len(daten)),
        "gewicht_finetune": str(Path(args.gewicht_finetune).resolve()),
        "gewicht_sprach": str(Path(args.gewicht_sprach).resolve()),
        "device": args.device,
        "je_quelle": je_quelle,
    }
    ausgang = Path(args.ausgang) if args.ausgang else REPORT_DIR / f"{date.today().isoformat()}_utmos_f8_drt_gate.json"
    ausgang.write_text(json.dumps(beleg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(beleg, ensure_ascii=False, indent=2))
    return 0 if bestanden else 1


if __name__ == "__main__":
    raise SystemExit(main())
