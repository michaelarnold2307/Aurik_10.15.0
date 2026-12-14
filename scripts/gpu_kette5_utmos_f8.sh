#!/usr/bin/env bash
# GPU-Trainingskette 5 — UTMOSv2-Musik-MOS-Finetune (F8, D-K4-4, höchster Oracle-Hebel).
# Dauerhaftes Repo-Artefakt: jederzeit neu startbar (bash scripts/gpu_kette5_utmos_f8.sh).
#  Job-Locks + Manifeste verhindern Doppelläufe (train_job_runner.py).
#  Sequenziell: NUR nach leerem pgrep -f train_job_runner (Pflicht-Check, siehe unten).
#  Finetune-Datensatz: data/utmos_musik_finetune/ (MusicEval+ODAQ+SongEval+AES,
#   deterministisch, Seed 42) — gebaut mit erstelle_utmos_musik_finetune_set.py.
#  KEIN Flag-Flip (§5): use_utmos_music bleibt AUS; der Job schreibt nur Artefakte/Manifeste.
#  Host-Schutz: nice 15, Thread-Caps; GPU-Venv $PY (System-python ist CPU-only).
#
# Start: nohup bash scripts/gpu_kette5_utmos_f8.sh > /tmp/k5.log 2>&1 &
set -u
cd "$(dirname "$0")/.." || exit 1
PY=/home/michael/.local/share/aurik/venv_rocm72/bin/python
export PYTHONPATH=.

R() {
  "$PY" -B scripts/train_job_runner.py "$@"
  echo "JOB_EXIT=$?"
}

# Pflicht-Check: kein anderes Training aktiv (5 SOTA_HANDOVER.md).
if pgrep -f train_job_runner > /dev/null 2>&1; then
  echo "ABBRUCH: anderes Training aktiv (train_job_runner läuft) — Kette 5 wartet."
  exit 2
fi

# ── R1: UTMOSv2-Musik-MOS-Finetune (F8, D-K4-4) ─────────────────────────────
# Offizieller Feintuning-Modus (models/utmosv2/docs/training.md):
#   train.py --config spec_only --data_config <dc> --weight <basis>.pth
# Basis = deploytes fold0_s42_best_model.pth; Daten = Musik-Ratings (4 Quellen).
R --name sota_utmos_f8 \
  --ckpt-dir models/utmosv2 \
  --phase sota_utmos_f8 \
  --cmd "env PYTHONPATH=. $PY -B models/utmosv2/train.py --config spec_only --data_config data/utmos_musik_finetune/data_config.json --weight models/utmosv2/fold0_s42_best_model.pth --fold 0 --seed 42" \
  --resume-cmd "env PYTHONPATH=. $PY -B models/utmosv2/train.py --config spec_only --data_config data/utmos_musik_finetune/data_config.json --weight models/utmosv2/fold0_s42_best_model.pth --fold 0 --seed 42" \
  --timeout-s 18000

echo "KETTE5-ENDE"
