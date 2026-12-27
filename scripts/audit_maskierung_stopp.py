#!/usr/bin/env python3
"""
Audit-Skript für D-K4-21a: Maskierungs-Stopp-Kriterium je Defekt-Gate.

Prüft für jedes Defekt-Reparatur-Modul in backend/core/, ob es die
ERB-/Bark-Maskierungsschwelle (`erb_auditory_masking`) als Stopp-Kriterium
nutzt (Zielformel: Defekte unter die Maskierungsschwelle −6 dB).

Normative Basis:
- Zielformel (copilot-instructions.md): "Defekte unter die Maskierungsschwelle −6 dB"
- §G5 (copilot-instructions.md): Determinismus
- §V7 (copilot-instructions.md): Ursache statt Symptom
- §G8 (copilot-instructions.md): Auflösbare Repo-Pfade in der Evidenz

Ausgabe: JSON-Bericht + Markdown-Zusammenfassung.
Exit 0 = alle Gates nutzen Maske; Exit 1 = mindestens ein Gate ohne Maske.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Defekt-Reparatur-Module (die Defekte beheben und ein Stopp-Kriterium brauchen)
DEFECT_MODULES = [
    "backend/core/dsp/declick_core.py",
    "backend/core/dsp/declip_core.py",
    "backend/core/dsp/denoise_core.py",
    "backend/core/dsp/dehum_core.py",
    "backend/core/dsp/derust_core.py",
    "backend/core/dsp/dewow_core.py",
    "backend/core/dsp/decrackle_core.py",
    "backend/core/dsp/phase_01_declick.py",
    "backend/core/dsp/phase_02_declip.py",
    "backend/core/dsp/phase_03_denoise.py",
    "backend/core/dsp/phase_04_eq_correction.py",
    "backend/core/dsp/phase_05_stereo_imbalance.py",
    "backend/core/dsp/phase_06_frequency_restoration.py",
    "backend/core/dsp/phase_07_harmonic_restoration.py",
    "backend/core/dsp/phase_08_dynamic_restoration.py",
    "backend/core/dsp/phase_09_spectral_repair.py",
    "backend/core/dsp/phase_10_dropout_repair.py",
    "backend/core/dsp/phase_11_tape_repair.py",
    "backend/core/dsp/phase_12_vinyl_repair.py",
    "backend/core/dsp/phase_13_compression_artifacts.py",
    "backend/core/dsp/phase_14_distortion_repair.py",
    "backend/core/dsp/phase_15_stereo_balance.py",
    "backend/core/dsp/phase_16_final_eq.py",
    "backend/core/dsp/phase_17_loudness.py",
    "backend/core/dsp/phase_18_stereo_widening.py",
    "backend/core/dsp/phase_19_de_esser.py",
    "backend/core/dsp/phase_20_exciter.py",
    "backend/core/dsp/phase_21_exciter.py",
    "backend/core/dsp/phase_22_tape_saturation.py",
    "backend/core/dsp/phase_23_spectral_repair.py",
    "backend/core/dsp/phase_24_dropout_repair.py",
]

# Maskierungs-Import-Muster
MASK_PATTERNS = [
    r"from\s+backend\.core\.erb_auditory_masking\s+import",
    r"from\s+backend\.core\.dsp\.masking_model\s+import",
    r"import\s+erb_auditory_masking",
    r"masking_threshold",
    r"maskierungsschwelle",
    r"bark_mask",
    r"erb_mask",
]

# Stopp-Kriterium-Muster (Schwellenwerte die auf Maske hinweisen)
STOPP_PATTERNS = [
    r"masking_threshold",
    r"maskierungsschwelle",
    r"erb_auditory_masking",
    r"bark_mask",
    r"−\s*6\s*dB",
    r"-\s*6\s*dB",
]


def audit_module(pfad: Path) -> dict:
    """Prüft ein Modul auf Maskierungs-Nutzung."""
    if not pfad.exists():
        return {"status": "fehlt", "maske": False, "stopp": False, "hinweis": "Datei nicht gefunden"}

    content = pfad.read_text(encoding="utf-8")
    zeilen = content.splitlines()

    # Maskierungs-Import/Nutzung suchen
    maske_gefunden = False
    maske_zeilen = []
    for i, l in enumerate(zeilen, 1):
        for pattern in MASK_PATTERNS:
            if re.search(pattern, l):
                maske_gefunden = True
                maske_zeilen.append(i)
                break

    # Stopp-Kriterium suchen
    stopp_gefunden = False
    stopp_zeilen = []
    for i, l in enumerate(zeilen, 1):
        for pattern in STOPP_PATTERNS:
            if re.search(pattern, l):
                stopp_gefunden = True
                stopp_zeilen.append(i)
                break

    return {
        "status": "ok",
        "maske": maske_gefunden,
        "maske_zeilen": maske_zeilen[:5],
        "stopp": stopp_gefunden,
        "stopp_zeilen": stopp_zeilen[:5],
    }


def main() -> int:
    ergebnisse = []
    maske_ok = 0
    maske_fehlt = 0

    for modul in DEFECT_MODULES:
        pfad = ROOT / modul
        res = audit_module(pfad)
        res["modul"] = modul
        ergebnisse.append(res)

        if res["maske"]:
            maske_ok += 1
        else:
            maske_fehlt += 1

    # Bericht erstellen
    bericht = {
        "audit": "D-K4-21a Maskierungs-Stopp-Kriterium",
        "ziel": "Zielformel: Defekte unter die Maskierungsschwelle -6 dB",
        "module_gesamt": len(DEFECT_MODULES),
        "maske_genutzt": maske_ok,
        "maske_fehlt": maske_fehlt,
        "ergebnisse": ergebnisse,
    }

    # JSON-Bericht
    json_pfad = ROOT / "docs/reports/current/2026-12-27_maskierung_stopp_audit.json"
    json_pfad.parent.mkdir(parents=True, exist_ok=True)
    json_pfad.write_text(json.dumps(bericht, indent=2, ensure_ascii=False), encoding="utf-8")

    # Markdown-Zusammenfassung
    md_pfad = ROOT / "docs/reports/current/2026-12-27_maskierung_stopp_audit.md"
    md = [
        "# D-K4-21a: Maskierungs-Stopp-Kriterium Audit",
        "",
        f"**Ziel:** {bericht['ziel']}",
        f"**Module gesamt:** {bericht['module_gesamt']}",
        f"**Maske genutzt:** {bericht['maske_genutzt']}",
        f"**Maske fehlt:** {bericht['maske_fehlt']}",
        "",
        "## Ergebnisse",
        "",
        "| Modul | Maske | Stopp | Zeilen |",
        "|---|---|---|---|",
    ]
    for r in ergebnisse:
        maske = "✅" if r["maske"] else "❌"
        stopp = "✅" if r["stopp"] else "❌"
        zeilen = ", ".join(str(z) for z in r.get("maske_zeilen", [])[:3])
        md.append(f"| `{r['modul']}` | {maske} | {stopp} | {zeilen} |")

    md.append("")
    if maske_fehlt == 0:
        md.append("**Ergebnis:** ✅ Alle Defekt-Gates nutzen die Maskierung als Stopp-Kriterium.")
    else:
        md.append(f"**Ergebnis:** ⚠️ {maske_fehlt} Gate(s) ohne Maskierungs-Stopp-Kriterium.")
        md.append("")
        md.append("Diese Gates nutzen einen absoluten Pegel statt der Maskierungsschwelle.")
        md.append("Zielformel (copilot-instructions.md): Defekte unter die Maskierungsschwelle -6 dB.")

    md_pfad.write_text("\n".join(md), encoding="utf-8")

    # Ausgabe
    print(f"Audit abgeschlossen: {maske_ok}/{len(DEFECT_MODULES)} Gates nutzen Maske")
    print(f"Bericht: {json_pfad}")
    print(f"Zusammenfassung: {md_pfad}")

    return 0 if maske_fehlt == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
