#!/usr/bin/env python3
"""UTMOS-F8-Finetune-Wrapper (Kette 5, Befund 2026-12-15).

Upstream `models/utmosv2/train.py` baut im train-phase-Bauweg eine fc-Variante
(6668), die NICHT zum deployten Checkpoint (6686) passt — der
Produktions-Plugin-Bauweg (configure_defaults + weight=None + manuelles
state_dict-Laden) baut 6686 und lädt den Checkpoint strikt. Dieser Wrapper
repliziert den Plugin-Bauweg und übergibt dann an `utmosv2.runner.run_train`.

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
    ap.add_argument("--data-config", default="data/utmos_musik_finetune/data_config.json")
    ap.add_argument("--weight", default="models/utmosv2/fold0_s42_best_model.pth")
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--device", default="cuda")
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
    # Matrix-Befunde 2026-12-15:
    # 1. Die Daten-Konfig trägt dataset.name = 'ssl_multispec_ext' — get_model
    #    wählt damit V1 (fc 6668); Produktion nutzt V2 → explizit erzwingen.
    # 2. Der Checkpoint wurde mit 22 Dataset-Slots trainiert (fc 6686); unsere
    #    4-Quellen-Finetune-Config ergäbe 4 Slots → fc-Mismatch. Die
    #    Dataset-Zahl wird für den Modell-Bau auf 22 gepinnt (Ids 0–3 bleiben
    #    gültig in der 22-Slot-Einbettung).
    cfg.model.name = "ssl_multispec_ext_v2"
    if getattr(getattr(cfg, "split", None), "seed", None) is None:
        import types as _types  # pylint: disable=import-outside-toplevel

        cfg.split = _types.SimpleNamespace(seed=args.seed)
    import utmosv2.dataset._utils as _du  # pylint: disable=import-outside-toplevel
    import utmosv2.model.ssl_multispec as _sm  # pylint: disable=import-outside-toplevel

    _pin22 = lambda _cfg: 22
    _sm.get_dataset_num = _pin22
    _du.get_dataset_num = _pin22

    from utmosv2.runner import run_train  # pylint: disable=import-outside-toplevel

    run_train(cfg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
