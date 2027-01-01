"""Generiert die 6 Witness-Koepfe fuer die ehemaligen Luecken (D-K3-194).

Template ist `witness_kopf_hum.py` (Sicherheits-Vertrag: Fail-closed, Trigger-
Maske, Soft-Fades, Never-worsen-Guard). Jeder Kopf bekommt:
- eigenen Modul-/Funktions-Namen
- kontinuierliche vs. transiente Trigger-Semantik (DRT-11a)
- eigene Schwelle (DRT-11b: auf max-P kalibrieren, Default konservativ)

Aufruf: .venv_aurik/bin/python scripts/gen_luecken_koepfe.py
"""
from __future__ import annotations

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "backend/core/dsp/witness_kopf_hum.py"
OUT = ROOT / "backend/core/dsp"

# name -> (trigger_semantik, schwelle, kurzbeschreibung)
# kontinuierlich (DRT-11a): _MAX_TRIGGER_ANTEIL = 1.0 (Sperre inaktiv)
# transient: _MAX_TRIGGER_ANTEIL = 0.5 (breiter Trigger = Material-Kontext)
LUECKEN = {
    "print_through": ("kontinuierlich", 0.52, "Band-Durchdrucken (verzoegertes Echo)"),
    "dolby_nr_mismatch": ("kontinuierlich", 0.52, "falsche Dolby-NR-Decodierung (Fehl-Expansion)"),
    "crosstalk": ("kontinuierlich", 0.52, "Crosstalk / Uebersprechen (Mono-Ghost)"),
    "stylus_damage": ("transient", 0.50, "Stylus-Schaden (Kratzer-Impulse)"),
    "room_mode_resonance": ("kontinuierlich", 0.52, "Raummoden (Resonanz-Ueberhoehungen)"),
    "nr_breathing_artifact": ("kontinuierlich", 0.52, "NR-Breathing (moduliertes Rauschen)"),
}


def main() -> int:
    template = TEMPLATE.read_text(encoding="utf-8")
    for name, (semantik, schwelle, beschreibung) in LUECKEN.items():
        # hum -> <name> in Modul-/Funktions-/String-Bezug (woerterweiser Ersatz)
        text = re.sub(r"\bhum\b", name, template)
        # _DEFAULT_THRESHOLD anpassen
        text = re.sub(r"_DEFAULT_THRESHOLD = [0-9.]+", f"_DEFAULT_THRESHOLD = {schwelle}", text)
        # Trigger-Semantik (DRT-11a)
        if semantik == "kontinuierlich":
            text = re.sub(r"_MAX_TRIGGER_ANTEIL = [0-9.]+", "_MAX_TRIGGER_ANTEIL = 1.0", text)
        else:
            text = re.sub(r"_MAX_TRIGGER_ANTEIL = [0-9.]+", "_MAX_TRIGGER_ANTEIL = 0.5", text)
        # Kopf-Beschreibung oben erweitern
        text = text.replace(
            "Sicherheits-Vertrag",
            f"Luecken-Kopf D-K3-194: {beschreibung} ({semantik}). Sicherheits-Vertrag",
            1,
        )
        ziel = OUT / f"witness_kopf_{name}.py"
        ziel.write_text(text, encoding="utf-8")
        print(f"erstellt: {ziel.name}  ({semantik}, theta={schwelle})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
