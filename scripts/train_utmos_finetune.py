#!/usr/bin/env python3
"""UTMOS-F8-Finetune-Wrapper (Kette 5, Befunde 2026-12-15).

Upstream `models/utmosv2/train.py` baut im train-phase-Bauweg eine fc-Variante
(6668), die NICHT zum deployten Checkpoint (6686) passt. Dimens-Probe
(2026-12-15): Der Checkpoint-fc ist mit KEINER get_dataset_num-Pin-Kombination
forward-konsistent (die Sub-Forwards erhalten den äußeren d-Vektor). Deshalb
baut dieser Wrapper das Modell wie das Plugin (configure_defaults + V2 +
weight=None) und lädt den Checkpoint manuell OHNE fc — das fc lernt die
4-Quellen-Zuordnung des Musik-Finetunes frisch, alle Backbones/
Attention-Gewichte kommen aus dem Checkpoint. Danach übergibt er an
`utmosv2.runner.run_train` (train.py-main()-Fluss: Daten, Loader, Loss,
Optimierer, Scheduler). Batch 2 statt 8 (24-GB-VRAM-Deckel, CUDA-OOM-Befund).

KEIN Flag-Flip: use_utmos_music bleibt AUS; Artefakte/Manifeste nur.
"""

from __future__ import annotations

import argparse
import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELL_DIR = ROOT / "models" / "utmosv2"
for pfad in (str(ROOT), str(MODELL_DIR)):
    if pfad not in sys.path:
        sys.path.insert(0, pfad)


def main() -> int:
    ap = argparse.ArgumentParser(description="UTMOS-F8-Finetune (Plugin-Bauweg)")
    ap.add_argument("--config", default="fusion_stage3_wo_somos")
    ap.add_argument(
        "--data-config", "--data_config", dest="data_config", default="data/utmos_musik_finetune/data_config.json"
    )
    ap.add_argument("--weight", default="models/utmosv2/fold0_s42_best_model.pth")
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--device", default="cuda")
    ap.add_argument(
        "--preflight",
        action="store_true",
        help="Nur Vorabprüfung: Modell bauen, Checkpoint laden, ein Forward-Pass — "
        "ohne Training. Fängt Signatur-/Geometrie-Fehler in Minuten statt Stunden "
        "(Lehre der 4 UTMOS-Fehlanläufe 2026-12-15).",
    )
    args = ap.parse_args()

    cfg = importlib.import_module(f"utmosv2.config.{args.config}")
    from utmosv2._settings import configure_defaults  # pylint: disable=import-outside-toplevel

    configure_defaults(cfg)
    # Plugin-Bauweg (plugins/utmos_plugin.py, verifiziert 2026-12-15: fc 6686):
    cfg.now_fold = args.fold
    cfg.weight = args.weight  # get_model lädt den Checkpoint strikt (6686 == 6686)
    cfg.phase = "train"
    cfg.print_config = False
    cfg.data_config = args.data_config
    cfg.device = args.device
    # configure_args-Äquivalente (upstream train.py setzt sie via CLI-Parser):
    cfg.reproduce = False
    cfg.wandb = False
    cfg.num_workers = 4
    cfg.config_name = args.config
    cfg.input_dir = False  # leer ⇒ falsy (mirror: args.input_dir and Path(...))
    cfg.save_path = Path("models") / args.config
    # VRAM-Deckel (RX 7900 XTX, 24 GB): Batch 8 der 4×512×512-Specs sprengt den
    # Speicher (CUDA-OOM, Befund 2026-12-15) — Batch 2 hält Modell+Optimierer+Aktivierungen.
    cfg.batch_size = 2
    # Matrix-Befunde 2026-12-15 (Dimens-Probe):
    # 1. Die Daten-Konfig trägt dataset.name = 'ssl_multispec_ext' — get_model
    #    wählt damit V1 (fc 6668); Produktion nutzt V2 → explizit erzwingen.
    # 2. Checkpoint-fc 6686 ist mit KEINER get_dataset_num-Pin-Kombination
    #    forward-konsistent (Sub-Forwards erhalten den äußeren d-Vektor; Probe:
    #    jede Kombination endet als Größen-Mismatch). Deshalb: fc wird für den
    #    4-Quellen-Finetune FRISCH initialisiert (die Quellen-Zuordnung lernt der
    #    Finetune ohnehin neu), alle Backbones/Attention-Gewichte laden aus dem
    #    Checkpoint (strict=False nach fc-Entnahme).
    cfg.model.name = "ssl_multispec_ext_v2"
    # configure_args-Äquivalent: seed auf dem vorhandenen split-Namespace setzen
    # (nicht ersetzen — split trägt .type/.strategy für split_data).
    cfg.split.seed = args.seed  # type: ignore[attr-defined]
    # §P1-Fix (2026-12-28): Val-Set vergroessern fuer aussagekraeftige Korrelationen
    # (NaN bei zu kleinem Val-Set, §V6 (copilot-instructions.md))
    cfg.num_folds = 2  # §P1-Fix (2026-12-28): Weniger Folds fuer kleine Klassen
    # (least populated class has only 2 members, sklearn Warnung §V6 (copilot-instructions.md))
    cfg.fold = args.fold
    cfg.weight = None  # keine interne Ladung — wir laden manuell (Plugin-Muster)
    cfg.phase = "inference"  # verhindert Pretraining-Sub-Checkpoint-Ladung im Modell-Bau

    import numpy as np  # pylint: disable=import-outside-toplevel
    import torch  # pylint: disable=import-outside-toplevel
    from utmosv2.runner import run_train  # pylint: disable=import-outside-toplevel
    from utmosv2.utils import (  # pylint: disable=import-outside-toplevel
        get_dataloader,
        get_dataset,
        get_loss,
        get_metrics,
        get_model,
        get_optimizer,
        get_scheduler,
        get_train_data,
        save_oof_preds,
        split_data,
    )

    if args.preflight:
        import torch  # pylint: disable=import-outside-toplevel
        from utmosv2.utils import (  # pylint: disable=import-outside-toplevel
            get_dataloader,
            get_dataset,
            get_model,
            get_train_data,
            split_data,
        )

        device = torch.device(args.device)
        model = get_model(cfg, device)
        model.eval()
        state = torch.load(args.weight, map_location="cpu", weights_only=True)  # nosec B614 — lokaler Checkpoint
        if isinstance(state, dict) and "state_dict" in state:
            state = state["state_dict"]
        elif isinstance(state, dict) and "model" in state:
            state = state["model"]
        for _fc_key in ("fc.weight", "fc.bias"):
            state.pop(_fc_key, None)
        _missing, _unexpected = model.load_state_dict(state, strict=False)
        if any(_k.startswith("ssl.") or _k.startswith("spec_long.") for _k in _missing):
            raise RuntimeError(f"Backbone-Gewichte fehlen im Checkpoint: {_missing[:6]}")
        data = get_train_data(cfg)
        for _fold, (train_idx, _val_idx) in enumerate(split_data(cfg, data)):
            if _fold != cfg.fold:
                continue
            train_dataset = get_dataset(cfg, data.iloc[train_idx], "train")
            _loader = get_dataloader(cfg, train_dataset, "train")
            _t = next(iter(_loader))  # Runner-Form: flache Liste, letztes Element = Label
            _x = [b.to(device) for b in _t[:-1]]
            with torch.inference_mode():
                _out = model(*_x)
            _ = float(_out.sum())
            break
        print("PREFLIGHT-OK: Modell-Bau + Checkpoint-Ladung + ein echter Dataset-Forward-Pass")
        return 0
    # train.py-main()-Fluss, aber mit dem Plugin-Bauweg-Modell (cfg.model.name
    # erzwungen V2) und manueller Checkpoint-Ladung ohne fc — run_train erwartet
    # die gebauten Objekte.
    device = torch.device(args.device)
    model = get_model(cfg, device)
    state = torch.load(args.weight, map_location="cpu", weights_only=True)  # nosec B614 — lokaler Checkpoint
    if isinstance(state, dict) and "state_dict" in state:
        state = state["state_dict"]
    elif isinstance(state, dict) and "model" in state:
        state = state["model"]
    for _fc_key in ("fc.weight", "fc.bias"):
        state.pop(_fc_key, None)  # fc lernt die 4-Quellen-Zuordnung neu (Befund 2026-12-15)
    _missing, _unexpected = model.load_state_dict(state, strict=False)
    if any(_k.startswith("ssl.") or _k.startswith("spec_long.") for _k in _missing):
        raise RuntimeError(f"Backbone-Gewichte fehlen im Checkpoint: {_missing[:6]}")
    cfg.phase = "train"  # ab hier wie upstream train.py
    data = get_train_data(cfg)
    oof_preds = np.zeros(data.shape[0])
    for fold, (train_idx, val_idx) in enumerate(split_data(cfg, data)):
        if 0 <= cfg.fold < cfg.num_folds and fold != cfg.fold:
            continue
        cfg.now_fold = fold
        train_data = data.iloc[train_idx]
        val_data = data.iloc[val_idx]
        train_dataset = get_dataset(cfg, train_data, "train")
        val_dataset = get_dataset(cfg, val_data, "valid")
        train_dataloader = get_dataloader(cfg, train_dataset, "train")
        val_dataloader = get_dataloader(cfg, val_dataset, "valid")
        criterions = get_loss(cfg)
        metrics = get_metrics()
        optimizer = get_optimizer(cfg, model)
        scheduler = get_scheduler(cfg, optimizer, len(train_dataloader) * cfg.run.num_epochs)
        run_train(
            cfg,
            model,
            train_dataloader,
            val_dataloader,
            val_data,
            oof_preds,
            fold,
            criterions,
            metrics,
            optimizer,
            scheduler,
            device,
        )
    save_oof_preds(cfg, data, oof_preds, cfg.fold)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
