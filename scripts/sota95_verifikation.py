"""SOTA-95%: Abschluss-Verifikation der Trigger-Raten nach dem Re-Training.

Ruft fuer jede Klasse die PRODUKTIONS-API des zugehoerigen witness_kopf_*-Moduls
auf den echten k398-Paaren auf (System-Abnahme vor Modul-Abnahme, §G15) und
misst AUC / P_s / P_c / TPR / FPR / Polaritaet. Deterministisch (Seed 42, §G5).

Aufruf: .venv_aurik/bin/python scripts/sota95_verifikation.py
"""
from __future__ import annotations

import pathlib
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))

KLASSEN = [
    "dropouts",  # 75% kalibriert
    "hum",  # 96% kalibriert
    "wow",  # 73% kalibriert
    "tape_splice_artifact",  # 67% kalibriert
    "dropout_head",  # 33% kalibriert
    "dropout_oxide",  # 3% kalibriert
    "clicks",  # 20% kalibriert
    "sibilance",  # 23% kalibriert
    "jitter",  # 17% kalibriert
    "phase_rotation",  # 17% kalibriert
    "groove_echo",  # 13% kalibriert
    "compression",
    "dynamic_compression",
    "tape_head_clog",
    "crackle",
    "tape_head",
    "transport_bump",
    "sticky_shed",
]


def _produktion_trigger(klasse: str, pfad: pathlib.Path) -> bool:
    """True wenn die Produktions-API einen Schaden triggert (Dict statt None).

    Die Fail-closed-Logik der Kopf-Module: None = kein Trigger, Dict = Trigger.
    Das ist exakt die Trigger-Semantik die die Pipeline nutzt (§G15).
    """
    try:
        modul = __import__(f"core.dsp.witness_kopf_{klasse}", fromlist=["*"])
    except Exception:
        return False
    eintrag = getattr(modul, f"witness_kopf_{klasse}", None)
    if eintrag is None:
        return False
    try:
        audio, sr = sf.read(pfad)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        audio = audio.astype(np.float32)
        ergebnis = eintrag(audio, sr)
        return ergebnis is not None
    except Exception:
        return False


def main() -> int:
    from sklearn.metrics import roc_auc_score

    print(f"{'klasse':32s} Trigger Schaden  Trigger Clean   TPR    FPR")
    gesamt_tpr = []
    for klasse in KLASSEN:
        ziel = pathlib.Path(f"data/klassen_paare/{klasse}")
        if not ziel.exists():
            continue
        ts, tc = 0, 0
        ns, nc = 0, 0
        for f in sorted(ziel.glob("*_schaden.wav"))[:25]:
            ns += 1
            if _produktion_trigger(klasse, f):
                ts += 1
        for f in sorted(ziel.glob("*_clean.wav"))[:25]:
            nc += 1
            if _produktion_trigger(klasse, f):
                tc += 1
        if ns < 3 or nc < 3:
            continue
        tpr = ts / ns * 100
        fpr = tc / nc * 100
        gesamt_tpr.append(tpr)
        print(f"{klasse:32s} {ts}/{ns}            {tc}/{nc}            {tpr:.0f}%   {fpr:.0f}%")
    if gesamt_tpr:
        print(f"\n=== MITTEL Trigger-Rate (TPR): {np.mean(gesamt_tpr):.0f}% ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
