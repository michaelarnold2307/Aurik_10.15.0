#!/usr/bin/env python3
"""Balancierte Preference-Paare erzeugen — D-K4-11/Welle 1c (Manifest-Bau).

Hintergrund: Der 149-Paar-MUSHRA-Satz war fast entartet (88 % A; B =
Witness-Kopf-Versionen mit hörbaren Lücken — der Hörer wählte
Durchgängigkeit statt Klangqualität, D-K3-113). Für das Preference-Orakel
braucht es Paare, bei denen BEIDE Seiten durchgängig sind und sich nur in
der Qualität unterscheiden.

Dieses Skript baut das Paar-Manifest (keine Audio-Verarbeitung, keine
Flags): die Dateien liegen bereits in `data/schadens_proben/`.

Klasse 1 `schaden_vs_restauriert`: (Schaden, Standard-Pipeline-Restaurierung)
  — 45 Paare; beide Seiten durchgängig (Witness-Flags Default AUS).
Klasse 2 `rezept_kontrast`: (Schaden-Rezept A, Schaden-Rezept B) desselben
  Titels — Qualitäts-Kontraste ohne Pipeline (z. B. mp3_128 vs. vinyl).

Ausgabe: `docs/reports/current/2026-12-05_pref_paare_balanciert.jsonl`
(schema `aurik.pref_paare_balanciert/1`), deterministisch,
§G5 (copilot-instructions.md), report-only.

Paar-Schema (D-K4-11 Anti-Entartung): je Zeile `id`, `klasse`, `titel`,
`a`, `b` sowie die Rollen-Metadaten `a_rolle`/`b_rolle` — bei
`schaden_vs_restauriert` „schaden"/„restauriert" (die a/b-Position rotiert
deterministisch über die Paare, kein RNG), bei `rezept_kontrast` die
Rezeptnamen. Loader lösen Bestand/Kandidat über die Rollen auf, nicht über
die Position. Anti-Entartungs-Guard: restauriert-Anteil unter a muss
innerhalb 35–65 % liegen, sonst Exit 1 (fail-closed).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHADEN_DIR = REPO_ROOT / "data" / "schadens_proben"
OUT = REPO_ROOT / "docs" / "reports" / "current" / "2026-12-05_pref_paare_balanciert.jsonl"

KONTRAST_PAARE: tuple[tuple[str, str], ...] = (
    ("mp3_128", "vinyl"),
    ("mp3_128", "kassette"),
    ("vinyl", "kassette"),
    ("clipping", "kompression"),
    ("kompression", "lautheit"),
    ("verzerrung", "clipping"),
)


def _titel(name: str) -> str:
    return name.rsplit(" (", 1)[0]


def main(argv: list[str] | None = None) -> int:
    # argv ist bewusst ungenutzt (Aufruf-Vertrag `main([])`, Vertragstests).
    restauriert = sorted(SCHADEN_DIR.glob("*_restauriert.wav"))
    if not restauriert:
        print("FEHLER: keine *_restauriert.wav in", SCHADEN_DIR)
        return 2

    paare: list[dict] = []
    seq = 0
    sv_seq = 0

    # Klasse 1: Schaden vs. Restaurierung (beide durchgängig).
    # D-K4-11 (2026-12-09, Anti-Entartung): die a/b-Position rotiert
    # deterministisch über die schaden_vs_restauriert-Paare (abwechselnd,
    # kein RNG, §G5 (copilot-instructions.md)) — die Rollen stehen als
    # a_rolle/b_rolle im Paar, damit Loader die Seiten unabhängig von der
    # Position auflösen können.
    for rp in restauriert:
        bp = SCHADEN_DIR / rp.name.replace("_restauriert.wav", ".wav")
        if not bp.exists():
            continue
        seq += 1
        sv_seq += 1
        if sv_seq % 2:
            a, b, a_rolle, b_rolle = bp, rp, "schaden", "restauriert"
        else:
            a, b, a_rolle, b_rolle = rp, bp, "restauriert", "schaden"
        paare.append(
            {
                "id": f"bal-{seq:03d}",
                "klasse": "schaden_vs_restauriert",
                "titel": _titel(rp.name.replace("_restauriert.wav", "")),
                "a": str(a),
                "b": str(b),
                "a_rolle": a_rolle,
                "b_rolle": b_rolle,
            }
        )

    # Klasse 2: Rezept-Kontraste (gleicher Titel, zwei Schadens-Rezepte) —
    # a_rolle/b_rolle tragen die Rezeptnamen.
    by_titel: dict[str, dict[str, Path]] = {}
    for p in sorted(SCHADEN_DIR.glob("*.wav")):
        if "_restauriert" in p.name:
            continue
        t = _titel(p.name)
        rezept = p.name.rsplit(" (", 1)[1].removesuffix(".wav").removesuffix(")")
        by_titel.setdefault(t, {})[rezept] = p

    for rezept_a, rezept_b in KONTRAST_PAARE:
        for t, rezepte in sorted(by_titel.items()):
            if rezept_a in rezepte and rezept_b in rezepte:
                seq += 1
                paare.append(
                    {
                        "id": f"bal-{seq:03d}",
                        "klasse": "rezept_kontrast",
                        "titel": t,
                        "a": str(rezepte[rezept_a]),
                        "b": str(rezepte[rezept_b]),
                        "a_rolle": rezept_a,
                        "b_rolle": rezept_b,
                    }
                )

    # Anti-Entartungs-Guard (D-K4-11, fail-closed Exit 1): die restauriert-
    # Rolle muss über die a-Seite balanciert rotieren — ein Anteil außerhalb
    # 35–65 % ist ein richtungsfester Paarsatz (Erstbeleg 2026-12-05: 88 % A).
    sv = [p for p in paare if p["klasse"] == "schaden_vs_restauriert"]
    if sv:
        anteil = sum(1 for p in sv if p["a_rolle"] == "restauriert") / len(sv)
        if not (0.35 <= anteil <= 0.65):
            print(f"FEHLER: Paarsatz entartet — restauriert unter a: {anteil:.1%}, erlaubt 35–65 %")
            return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        for p in paare:
            fh.write(json.dumps(p, ensure_ascii=False) + "\n")

    print(f"Manifest: {OUT} ({len(paare)} Paare)")
    print(f"  schaden_vs_restauriert: {sum(1 for p in paare if p['klasse'] == 'schaden_vs_restauriert')}")
    print(f"  rezept_kontrast:        {sum(1 for p in paare if p['klasse'] == 'rezept_kontrast')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
