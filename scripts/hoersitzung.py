#!/usr/bin/env python3
"""hoersitzung — EINE unterbrechungsfreie, verblindete Hörsitzung über alle Entscheidungsblöcke.

Zweck (Menschenzeit): Alle wartenden Hör-Entscheidungen (Declip, 12 Witness-Kanäle, Stereo,
C4, M5, Dereverb) laufen in einer Sitzung mit EINEM Befehl; zwischen den Paketen liegt keine
Handarbeit mehr. Der Mensch hört und drückt je Probe EINE Taste.

    python3 -B scripts/hoersitzung.py --hoerer NAME        # bauen (falls nötig) → hören → auswerten

Was das Werkzeug dem Menschen abnimmt (und warum es nicht „nur ein Player“ ist):

* **Machbarkeits-Vorprüfung:** Der exakte Vorzeichentest erreicht bei n Paaren höchstens
  p = 2/2^n; erst n ≥ 6 kann signifikant werden. Blöcke mit zu wenigen Paaren (heute Declip 3,
  Stereo 3, Jitter 1, Transport 1) werden VOR dem Hören zurückgestellt — Hörzeit dort wäre
  garantiert verschwendet. ``--auch-nicht-entscheidbare`` hört sie trotzdem (nur beschreibend).
* **Verblindung:** Die Sitzung zeigt nur „Probe i/N · Runde r/R“ — nie Block, Bedingung oder
  Dateinamen. Die Zuordnung liegt getrennt in ``versiegelt/schluessel.json``.
* **Ausgewogenheit:** Erste/zweite Position je Block exakt halb/halb (seed-deterministisch).
* **Pegel:** p25-Body-Pegelabgleich (Hörordnung §7); nur Abschwächung, nie Verstärkung.
* **Kontroll-Trials:** identische Paare (erwartet „=“) und 3,5-kHz-Tiefpass-Anker (erwartet:
  das Original). Die Anker-Trefferquote entscheidet über die Gültigkeit des Hörers.
* **Richtungs-explizite Belege:** ``aurik.ab_stats/2`` (``hoer_verdikt_<block>.json``) trägt
  ``siege_kandidat``/``siege_bestand`` als beschreibende Statistik; die Auflösung A/B →
  Kandidat/Bestand erfolgt hier, nicht von Hand (§G9 (copilot-instructions.md)). Flag-buchbar ist
  allein ``hoerbeleg_<kanal>.json`` (``aurik.hoerbeleg/1``) mit beigelegter Gegenprobe aus
  render-gebundenen Paaren (``erstelle_hoerproben.py --gebunden``); ``flag_freigabe.py`` rendert
  jedes Paar exakt neu. Das bleibt ein Komponentenbeleg — keine Gesamtketten- oder Panelfreigabe.
* **Kein erfundener Beleg:** Simulierte Läufe tragen ``simuliert=True`` und sind für
  ``flag_freigabe.py`` nie buchbar; das Werkzeug flippt nie ein Flag und schreibt den
  Maintainer-Sign-off nie selbst (``AUSSTEHEND`` im Entwurf).

Determinismus (§G5 (copilot-instructions.md)): Seed 42, keine Zeit in Entscheidungslogik;
Zeitstempel stehen nur in den Antwortprotokollen. Fail-closed (§V6 (copilot-instructions.md)):
unlesbare/inkompatible Paare werden mit Grund ausgewiesen, nie still übergangen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import re
import subprocess
import sys
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy import signal

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
# CLI-Bootstrap (§G5 (copilot-instructions.md), Projekt-Konvention wie in
# erstelle_hoerproben.py/hoer_entscheidung.py): `python -B scripts/hoersitzung.py`
# setzt sys.path[0]=scripts/ — ohne diesen Eintrag schlagen spätere
# `from scripts.<modul> import ...`-Importe fehl (ModuleNotFoundError, Befund
# 2026-12-14 nach 10.15.3: pruefe_stimuli_gesundheit nicht importierbar).
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROBEN = ROOT / "study_stimuli" / "hoerproben"
LAUF_BASIS = ROOT / "output_audio" / "hoersitzung"
# Balanciertes Preference-Paar-Manifest (scripts/erstelle_balancierte_pref_paare.py,
# D-K4-11) — liegt außerhalb der Hoerproben-Struktur, deshalb eigener Pfad.
PREF_MANIFEST = ROOT / "docs" / "reports" / "current" / "2026-12-05_pref_paare_balanciert.jsonl"

SCHEMA_PLAN = "aurik.hoersitzung_plan/1"
SCHEMA_ANTWORT = "aurik.hoersitzung_antwort/1"
SCHEMA_STATS = "aurik.ab_stats/2"
SCHEMA_HOERBELEG = "aurik.hoerbeleg/1"  # perzeptive Schranke der Annahme (scripts/perzeptive_schranke.py, D-K3-155)
SUFFIX_GEGENPROBE = "_gegenprobe"

SEED = 42
GAP_S = 0.8  # Stille zwischen den beiden Proben eines Versuchs
ANTWORTZEIT_S = 6.0  # Planungsannahme je Versuch (nur Zeitschätzung, keine Entscheidung)
PEGEL_TOL_DB = 0.5  # p25-Pegelunterschied, ab dem abgeschwächt wird (Vorbelegung, Hörpanel offen)
ANKER_CUTOFF_HZ = 3500.0  # ITU-R BS.1534: 3,5-kHz-Tiefpass-Anker
ANKER_MIN_RICHTIG = 0.75  # Gültigkeit: Anteil richtig erkannter Anker (Vorbelegung, Hörpanel offen)
MIN_HOER_DAUER_S = 2.0  # Je Hälfte: kürzere Schnipsel (z. B. 0,1-s-Defektregionen) tragen kein Wohlklang-Urteil (Vorbelegung, Hörpanel offen)
LUECKE_MIN_REL_DB = (
    15.0  # M5: gefüllte Lücke darf höchstens so viel leiser sein wie der Rest (Vorbelegung, Hörpanel offen)
)
ANKER_MIN_DAUER_S = 5.0  # Anker nur auf ausreichend langen Proben (1-s-Clicks tragen keinen Tiefpass)
KONTROLL_ANTEIL = 0.05
KONTROLL_MIN = 3
ALPHA = 0.05
NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

# Reihenfolge der Blöcke in der Sitzung (empfohlen im Hör-Batch-Brief).
BLOCK_REIHENFOLGE = (
    "declip",
    "declip_gegenprobe",
    "vinylnet",
    "witness_",
    "stereo",
    "c4_vocos",
    "m5_rekonstruktion",
    "dereverb",
    "cantus",
    "cantus_gegenprobe",
    "m9",
    "m9_gegenprobe",
    "bigvgan_d3",
    "bigvgan_d3_gegenprobe",
    "amtstraeger_",
)


# ── Datenmodell ──────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Paar:
    """Ein A/B-Paar, bereits aufgelöst auf Bestand (Referenz) und Kandidat (Challenger)."""

    block: str
    paar_id: str
    titel: str
    bestand: Path
    kandidat: Path
    render_beleg: Path | None = None


@dataclass
class Block:
    """Eine Hör-Entscheidung (ein Flag oder ein Befund) mit ihren Paaren."""

    id: str
    name: str
    flag: str | None
    paare: list[Paar]
    nachbau: str = ""


# ── Statistik ────────────────────────────────────────────────────────────────


def vorzeichentest_p(siege: int, n: int) -> float:
    """Zweiseitiger exakter Vorzeichentest gegen H0 = 1/2 (identisch zu hoer_entscheidung)."""
    if n <= 0:
        return 1.0
    siege = max(0, min(siege, n))
    tail = sum(math.comb(n, k) for k in range(0, min(siege, n - siege) + 1))
    return min(1.0, 2.0 * tail / float(2**n))


def p_minimal(n: int) -> float:
    """Kleinstmögliches p bei n entscheidenden Paaren (alle für denselben Kandidaten)."""
    return 1.0 if n <= 0 else min(1.0, 2.0 / float(2**n))


def n_fuer_signifikanz(alpha: float = ALPHA) -> int:
    """Kleinste Paarzahl, bei der Signifikanz überhaupt möglich ist (ohne Gleichstände)."""
    n = 1
    while p_minimal(n) >= alpha:
        n += 1
    return n


# ── Pakete laden ─────────────────────────────────────────────────────────────


def _pfad(wert: str, proben: Path) -> Path:
    p = Path(wert)
    if p.is_absolute():
        return p
    return ROOT / p if (ROOT / p).exists() else proben / p


def _gebundener_block_id(set_name: str, proben_eintraege: list[dict[str, Any]], proben: Path) -> tuple[str, str | None]:
    """Block-ID und Flag eines render-gebundenen Sets aus seinem gemeinsamen Renderziel.

    Quelle der Wahrheit ist das Renderziel (``scripts/erstelle_hoerproben.py::hearing_render_spec``),
    nicht der Set-Name: Kanal, Witness-Klasse und Produktionsflag stehen dort gebunden. Das Flag
    gehört nur zum Hauptblock; die Gegenprobe (fremdes Material, D-K3-161) ist Beilage.
    """
    ziele = []
    for eintrag in proben_eintraege:
        receipt = json.loads(_pfad(eintrag["render_beleg"], proben).read_text(encoding="utf-8"))
        ziele.append(receipt.get("target") if isinstance(receipt, dict) else None)
    ziel = ziele[0]
    if not isinstance(ziel, dict) or any(z != ziel for z in ziele):
        raise ValueError(f"Gebundenes Hörset {set_name}: Renderziele der Paare fehlen oder weichen voneinander ab")
    kanal = ziel.get("channel")
    parameter = ziel.get("parameters")
    if not isinstance(kanal, str) or not kanal or not isinstance(parameter, dict):
        raise ValueError(f"Gebundenes Hörset {set_name}: Renderziel ohne Kanal oder Parameter")
    if set_name not in (kanal, kanal + SUFFIX_GEGENPROBE):
        raise ValueError(f"Gebundenes Hörset {set_name}: Set-Name passt nicht zum Renderkanal {kanal!r}")
    basis = f"witness_{kanal}" if "class" in parameter else kanal
    if set_name.endswith(SUFFIX_GEGENPROBE) and set_name != kanal:
        return basis + SUFFIX_GEGENPROBE, None
    flag = parameter.get("flag")
    return basis, flag if isinstance(flag, str) and flag else None


def _lade_manifest_sets(proben: Path) -> list[Block]:
    manifest = proben / "manifest.json"
    if not manifest.is_file():
        return []
    daten = json.loads(manifest.read_text(encoding="utf-8"))
    bloecke = []
    for set_name, s in (daten.get("sets") or {}).items():
        eintraege = list(s.get("proben") or [])
        gebunden = [bool(p.get("render_beleg")) for p in eintraege]
        block_id, flag = set_name, None
        if any(gebunden):
            if not all(gebunden):
                raise ValueError(f"Hörset {set_name} mischt render-gebundene und ungebundene Paare")
            block_id, flag = _gebundener_block_id(set_name, eintraege, proben)
        paare = [
            Paar(
                block_id,
                f"{set_name}__{i}",
                str(p.get("stamm", i)),
                _pfad(p["a"], proben),
                _pfad(p["b"], proben),
                _pfad(p["render_beleg"], proben) if p.get("render_beleg") else None,
            )
            for i, p in enumerate(eintraege, start=1)
        ]
        nachbau = (
            "weitere Quellen in ein neues Ausgabe-Verzeichnis rendern: .venv_aurik/bin/python -B "
            f"scripts/erstelle_hoerproben.py --gebunden {set_name.removesuffix(SUFFIX_GEGENPROBE)} "
            f"{'--gegenprobe ' if block_id.endswith(SUFFIX_GEGENPROBE) else ''}--ausgang <neu> --anzahl 6"
            if any(gebunden)
            else ""
        )
        bloecke.append(Block(block_id, str(s.get("entscheidung", set_name)), flag, paare, nachbau))
    return bloecke


def _ist_render_gebunden(block: Block) -> bool:
    return bool(block.paare) and all(p.render_beleg is not None for p in block.paare)


def _lade_declip(proben: Path) -> Block | None:
    ordner = proben / "declip_produktionspfad"
    schluessel = ordner / "schluessel.json"
    if not schluessel.is_file():
        return None
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    paare = []
    for stamm, zuordnung in sorted(key.items()):
        a, b = ordner / f"{stamm}_A.wav", ordner / f"{stamm}_B.wav"
        a_ist_kandidat = str(zuordnung).strip() == "A=flag_an"
        if str(zuordnung).strip() not in ("A=flag_an", "A=flag_aus"):
            raise ValueError(f"Declip-Schlüssel '{stamm}': unbekannte Zuordnung {zuordnung!r}")
        paare.append(
            Paar(
                "declip",
                f"declip__{stamm}",
                stamm,
                bestand=b if a_ist_kandidat else a,
                kandidat=a if a_ist_kandidat else b,
            )
        )
    return Block(
        "declip",
        "Musik-Declip-Kopf: Flag-AN (Kandidat) vs. Flag-AUS (Bestand)",
        "use_aspade_declipper",
        paare,
        "weitere Titel mit Clipping-Schaden erzeugen (scripts/erstelle_schadens_proben.py), dann "
        "AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B scripts/erstelle_aspade_hoerpaare.py --produktionspfad",
    )


def _lade_vinylnet(proben: Path) -> Block | None:
    """VinylNet-Retrain-Paare (``erstelle_vinylnet_hoerpaare.py``): A/B über den
    UV3-Produktionspfad mit ``use_vinylnet_retrain`` AUS (Basis) vs. AN (Retrain);
    Zuordnung A=retrain/A=basis, andere Werte werfen (fail-closed)."""
    ordner = proben / "vinylnet_retrain"
    schluessel = ordner / "schluessel.json"
    if not schluessel.is_file():
        return None
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    paare = []
    for stamm, zuordnung in sorted(key.items()):
        zuordnung = str(zuordnung).strip()
        if zuordnung not in ("A=retrain", "A=basis"):
            raise ValueError(f"VinylNet-Schlüssel '{stamm}': unbekannte Zuordnung {zuordnung!r}")
        a, b = ordner / f"{stamm}_A.wav", ordner / f"{stamm}_B.wav"
        a_ist_retrain = zuordnung == "A=retrain"
        paare.append(
            Paar(
                "vinylnet",
                f"vinylnet__{stamm}",
                stamm,
                bestand=b if a_ist_retrain else a,
                kandidat=a if a_ist_retrain else b,
            )
        )
    return Block(
        "vinylnet",
        "VinylNet-Retrain: Retrain (Kandidat) vs. Basis (Bestand)",
        "use_vinylnet_retrain",
        paare,
        "Vinyl-Schadensproben erzeugen (scripts/erstelle_schadens_proben.py --rezepte vinyl,clicks), dann "
        "AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B scripts/erstelle_vinylnet_hoerpaare.py --paare 6",
    )


def _lade_datei_schluessel(proben: Path, ordner_name: str, block_id: str, name: str, nachbau: str) -> Block | None:
    ordner = proben / ordner_name
    schluessel = ordner / "schluessel.json"
    if not schluessel.is_file():
        return None
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    paare = []
    for a in sorted(ordner.glob("*_A.wav")):
        stamm = a.name[: -len("_A.wav")]
        b = ordner / f"{stamm}_B.wav"
        ka, kb = key.get(a.name), key.get(b.name)
        if {ka, kb} != {"restauriert", "schaden"}:
            raise ValueError(f"{ordner_name} '{stamm}': Schlüssel nicht eindeutig ({ka!r}/{kb!r})")
        paare.append(
            Paar(
                block_id,
                f"{block_id}__{stamm}",
                stamm,
                bestand=a if ka == "schaden" else b,
                kandidat=a if ka == "restauriert" else b,
            )
        )
    return Block(block_id, name, None, paare, nachbau)


def _lade_cantus(proben: Path, ordner_name: str, block_id: str, name: str, nachbau: str) -> Block | None:
    """Cantus-v3-Paare (``erstelle_cantus_hoerpaare.py``): A = wiener_basis (Bestand), B = cantus_v3 (Kandidat).

    Layout ``<ordner>/<stamm>/{manifest.jsonl, probe01_a.wav, probe01_b.wav}``; eine abweichende
    Rollen-Zuordnung ist fail-closed (ValueError) — ein vertauschtes Paar würde die Richtung kippen.
    """
    wurzel = proben / ordner_name
    if not wurzel.is_dir():
        return None
    paare = []
    for ordner in sorted(p for p in wurzel.iterdir() if p.is_dir()):
        manifest = ordner / "manifest.jsonl"
        if not manifest.is_file():
            continue
        for i, zeile in enumerate(z for z in manifest.read_text(encoding="utf-8").splitlines() if z.strip()):
            d = json.loads(zeile)
            if d.get("a_rolle") != "wiener_basis" or d.get("b_rolle") != "cantus_v3":
                raise ValueError(
                    f"{ordner_name} '{ordner.name}': Rollen nicht konform "
                    f"(a={d.get('a_rolle')!r}, b={d.get('b_rolle')!r}; erwartet wiener_basis/cantus_v3)"
                )
            stamm = str(d.get("stamm", ordner.name))
            paare.append(
                Paar(
                    block_id,
                    f"{block_id}__{ordner.name}__{i + 1:02d}",
                    stamm,
                    bestand=ordner / f"probe{i + 1:02d}_a.wav",
                    kandidat=ordner / f"probe{i + 1:02d}_b.wav",
                )
            )
    return Block(block_id, name, None, paare, nachbau) if paare else None


def _lade_amtstraeger(proben: Path, kanal: str) -> Block | None:
    """Amtsträger-Paare (``erstelle_hoerpaare_amtstraeger.py``): A=amtstraeger_aktiv → A ist Kandidat,
    A=pass_through → A ist Bestand; jede andere Zuordnung wirft (fail-closed)."""
    ordner = proben / f"amtstraeger_{kanal}"
    schluessel = ordner / "schluessel.json"
    if not schluessel.is_file():
        return None
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    paare = []
    for stamm, zuordnung in sorted(key.items()):
        zuordnung = str(zuordnung).strip()
        if zuordnung not in ("A=amtstraeger_aktiv", "A=pass_through"):
            raise ValueError(f"Amtsträger-Schlüssel '{stamm}': unbekannte Zuordnung {zuordnung!r}")
        a, b = ordner / f"{stamm}_A.wav", ordner / f"{stamm}_B.wav"
        a_ist_kandidat = zuordnung == "A=amtstraeger_aktiv"
        paare.append(
            Paar(
                f"amtstraeger_{kanal}",
                f"amtstraeger_{kanal}__{stamm}",
                stamm,
                bestand=b if a_ist_kandidat else a,
                kandidat=a if a_ist_kandidat else b,
            )
        )
    return Block(
        f"amtstraeger_{kanal}",
        f"Amtsträger {kanal}: aktiv (Kandidat) vs. Pass-Through (Bestand)",
        None,
        paare,
        f".venv_aurik/bin/python -B scripts/erstelle_hoerpaare_amtstraeger.py --kanal {kanal}",
    )


def _lade_pref_balanciert() -> Block | None:
    """Balancierte Preference-Paare (``erstelle_balancierte_pref_paare.py``, D-K4-11).

    ``schaden_vs_restauriert`` löst Bestand/Kandidat über ``a_rolle``/``b_rolle``
    auf (Bestand = Schaden-Rolle, Kandidat = restauriert — auch bei vertauschter
    a-Seite); ``rezept_kontrast`` nutzt die Manifest-Reihenfolge (bestand=a,
    kandidat=b). Rollen fehlen oder sind degeneriert ⇒ fail-closed (ValueError):
    ein vertauschtes Paar würde die Hör-Richtung kippen. Liest ``PREF_MANIFEST``
    (liegt außerhalb der Hoerproben-Struktur, deshalb ohne ``proben``-Parameter).
    """
    manifest = PREF_MANIFEST
    if not manifest.is_file():
        return None
    paare: list[Paar] = []
    for zeile in manifest.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        a, b = _pfad(str(d["a"]), manifest.parent), _pfad(str(d["b"]), manifest.parent)
        if d.get("klasse") == "schaden_vs_restauriert":
            rolle_a, rolle_b = d.get("a_rolle"), d.get("b_rolle")
            if {rolle_a, rolle_b} != {"schaden", "restauriert"}:
                raise ValueError(
                    f"pref_balanciert '{d.get('id')}': Rollen nicht konform "
                    f"(a={rolle_a!r}, b={rolle_b!r}; erwartet schaden/restauriert)"
                )
            bestand = a if rolle_a == "schaden" else b
            kandidat = b if rolle_a == "schaden" else a
        else:
            bestand, kandidat = a, b
        paare.append(Paar("pref_balanciert", str(d.get("id", "")), str(d.get("titel", "")), bestand, kandidat))
    return (
        Block(
            "pref_balanciert",
            "Balancierte Preference-Paare: Schaden (Bestand) vs. restauriert (Kandidat) bzw. Rezept-Kontrast",
            None,
            paare,
            "Paar-Manifest neu erzeugen: .venv_aurik/bin/python -B scripts/erstelle_balancierte_pref_paare.py",
        )
        if paare
        else None
    )


def _lade_dither_powr(proben: Path) -> Block | None:
    """Dither-A/B-Paare (``erstelle_dither_hoerpaare.py``, D-K3-134):
    Schlüssel ``A=bestand_powr`` ⇒ A = Bestandspfad (B = N4-Kern, Kandidat);
    jede andere Zuordnung wirft (fail-closed)."""
    ordner = proben / "dither_powr"
    schluessel = ordner / "schluessel.json"
    if not schluessel.is_file():
        return None
    key = json.loads(schluessel.read_text(encoding="utf-8"))
    paare = []
    for stamm, zuordnung in sorted(key.items()):
        zuordnung = str(zuordnung).strip()
        if zuordnung != "A=bestand_powr":
            raise ValueError(f"Dither-Schlüssel '{stamm}': unbekannte Zuordnung {zuordnung!r}")
        paare.append(
            Paar(
                "dither_powr",
                f"dither_powr__{stamm}",
                stamm,
                bestand=ordner / f"{stamm}_A.wav",
                kandidat=ordner / f"{stamm}_B.wav",
            )
        )
    return (
        Block(
            "dither_powr",
            "Dither-Kern (D-K3-134): N4-Kern (Kandidat) vs. Bestands-POWR (Bestand)",
            None,
            paare,
            "weitere Paare: AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B scripts/erstelle_dither_hoerpaare.py --paare 6",
        )
        if paare
        else None
    )


def _lade_witness(proben: Path) -> list[Block]:
    wurzel = proben / "witness_kopf"
    bloecke = []
    for ordner in sorted(p for p in wurzel.glob("*") if p.is_dir()) if wurzel.is_dir() else []:
        manifest = ordner / "manifest.jsonl"
        if not manifest.is_file():
            continue
        paare = []
        for zeile in manifest.read_text(encoding="utf-8").splitlines():
            if not zeile.strip():
                continue
            d = json.loads(zeile)
            # Erzeuger-Vertrag (erstelle_witness_kopf_hoerproben.py): A = Schaden, B = Witness-Kopf-Ergebnis.
            paare.append(
                Paar(
                    f"witness_{ordner.name}",
                    f"witness_{ordner.name}__{d['probe']}",
                    str(d.get("titel", d["probe"])),
                    bestand=_pfad(d["a"], proben),
                    kandidat=_pfad(d["b"], proben),
                )
            )
        bloecke.append(
            Block(
                f"witness_{ordner.name}",
                f"Witness-Kopf {ordner.name}: repariert (Kandidat) vs. Schaden (Bestand)",
                f"use_witness_kopf_{ordner.name}",
                paare,
                "weitere wirksame Regionen erzeugen: .venv_aurik/bin/python -B "
                f"scripts/erstelle_witness_kopf_hoerproben.py --klassen {ordner.name} --paare 6",
            )
        )
    return bloecke


def lade_bloecke(proben: Path = PROBEN) -> list[Block]:
    """Alle vorhandenen Pakete, aufgelöst auf Bestand/Kandidat, in Sitzungsreihenfolge."""
    bloecke: list[Block] = []
    declip = _lade_declip(proben)
    if declip:
        bloecke.append(declip)
    vinylnet = _lade_vinylnet(proben)
    if vinylnet:
        bloecke.append(vinylnet)
    bloecke.extend(_lade_witness(proben))
    stereo = _lade_datei_schluessel(
        proben,
        "stereo_sinnbeweis",
        "stereo",
        "Stereo-Balance-Richtungs-Fix: restauriert (Kandidat) vs. Schaden (Bestand)",
        "weitere Stereo-Schadensproben: scripts/erstelle_sinnbeweis_hoerpaare.py --rezepte stereo_imbalance --paare 6",
    )
    if stereo:
        bloecke.append(stereo)
    manifest_sets = _lade_manifest_sets(proben)
    bloecke.extend(
        b for b in manifest_sets if b.id in ("c4_vocos", "m5_rekonstruktion") and not _ist_render_gebunden(b)
    )
    dereverb = _lade_datei_schluessel(
        proben,
        "dereverb_sinnbeweis",
        "dereverb",
        "Dereverb-Sinn-Beweis: restauriert (Kandidat) vs. Schaden (Bestand)",
        "",
    )
    if dereverb:
        bloecke.append(dereverb)
    for ordner_name, block_id, name in (
        ("cantus", "cantus", "Cantus-v3: Cantus (Kandidat) vs. Wiener-Basis (Bestand)"),
        ("cantus_gegenprobe", "cantus_gegenprobe", "Cantus-v3 Gegenprobe (fremdes Material, D-K3-161)"),
    ):
        cantus = _lade_cantus(proben, ordner_name, block_id, name, "scripts/erstelle_cantus_hoerpaare.py --paare 6")
        if cantus:
            bloecke.append(cantus)
    for ordner in sorted(proben.glob("amtstraeger_*")) if proben.is_dir() else []:
        amt = _lade_amtstraeger(proben, ordner.name[len("amtstraeger_") :])
        if amt:
            bloecke.append(amt)
    dither = _lade_dither_powr(proben)
    if dither:
        bloecke.append(dither)
    # Render-gebundene Sets (erstelle_hoerproben.py --gebunden) ersetzen gleichnamige Alt-Pakete:
    # nur sie binden Modell, Code, Parameter und Flag an die gehörten WAVs (Befund 2026-12-14).
    gebundene = [b for b in manifest_sets if _ist_render_gebunden(b)]
    gebundene_ids = {b.id for b in gebundene}
    if len(gebundene_ids) != len(gebundene):
        raise ValueError("Mehrere render-gebundene Hörsets ergeben dieselbe Block-ID")
    for alt in [b for b in bloecke if b.id in gebundene_ids]:
        logger.warning(
            "hoersitzung: Alt-Paket %s verworfen — ein render-gebundener Block gleicher ID liegt vor "
            "(ungebundene WAVs sind kein Modellbeleg)",
            alt.id,
        )
    bloecke = [b for b in bloecke if b.id not in gebundene_ids] + gebundene
    rang = {b: i for i, b in enumerate(BLOCK_REIHENFOLGE)}

    def _schluessel(block: Block) -> tuple[int, str]:
        for prefix, i in rang.items():
            if block.id == prefix or (prefix.endswith("_") and block.id.startswith(prefix)):
                return i, block.id
        return len(rang), block.id

    return sorted(bloecke, key=_schluessel)


# ── Audio ────────────────────────────────────────────────────────────────────


def _lade_audio(pfad: Path) -> tuple[np.ndarray, int]:
    daten, sr = sf.read(str(pfad), dtype="float32", always_2d=True)
    return np.nan_to_num(daten, nan=0.0, posinf=0.0, neginf=0.0), int(sr)


def _p25(x: np.ndarray) -> float:
    return float(np.percentile(np.abs(x), 25))


def pegel_gains(bestand: np.ndarray, kandidat: np.ndarray, tol_db: float = PEGEL_TOL_DB) -> tuple[float, float, str]:
    """p25-Body-Pegelabgleich: (gain_bestand_dB, gain_kandidat_dB, Status) — nur Abschwächung."""
    pb, pk = _p25(bestand), _p25(kandidat)
    if pb < 1e-6 or pk < 1e-6:
        return 0.0, 0.0, "pegel_nicht_bestimmbar"
    delta = 20.0 * math.log10(pk / pb)
    if abs(delta) <= tol_db:
        return 0.0, 0.0, "ausgeglichen"
    return (0.0, -delta, "kandidat_abgeschwaecht") if delta > 0 else (delta, 0.0, "bestand_abgeschwaecht")


def anker_tiefpass(x: np.ndarray, sr: int, cutoff_hz: float = ANKER_CUTOFF_HZ) -> np.ndarray:
    """3,5-kHz-Tiefpass-Anker (8. Ordnung); gleiche Form wie die Eingabe."""
    if cutoff_hz >= sr / 2.0:
        raise ValueError(f"Abtastrate {sr} Hz zu niedrig für einen {cutoff_hz:.0f}-Hz-Anker")
    sos = signal.butter(8, cutoff_hz / (sr / 2.0), btype="low", output="sos")
    filtered: np.ndarray = np.asarray(signal.sosfilt(sos, x, axis=0), dtype=np.float32)
    return filtered


def _db_zu_faktor(db: float) -> float:
    return float(10.0 ** (db / 20.0))


def _sha256(pfad: Path, cache: dict[Path, str]) -> str:
    if pfad not in cache:
        h = hashlib.sha256()
        with pfad.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        cache[pfad] = h.hexdigest()
    return cache[pfad]


def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def _schreibe_wav(pfad: Path, erst: np.ndarray, zweit: np.ndarray, sr: int) -> float:
    from backend.core.dsp.powr_dither import apply_powr_dither

    luecke = np.zeros((int(round(GAP_S * sr)), erst.shape[1]), dtype=np.float32)
    # §V5 (copilot-instructions.md): gleiche Seeds je Arm erhalten identische Kontrollen bitgenau.
    voll = np.concatenate(
        [
            apply_powr_dither(np.clip(erst, -1.0, 1.0), sr, bit_depth=24, seed=SEED),
            luecke,
            apply_powr_dither(np.clip(zweit, -1.0, 1.0), sr, bit_depth=24, seed=SEED),
        ],
        axis=0,
    )
    sf.write(str(pfad), voll, sr, subtype="PCM_24")
    return float(voll.shape[0]) / sr


# ── Plan bauen ───────────────────────────────────────────────────────────────


def _pruefe_paar(paar: Paar) -> tuple[tuple[np.ndarray, np.ndarray, int] | None, str]:
    """Lädt beide Dateien; liefert (Audio, '') oder (None, Grund)."""
    for p in (paar.bestand, paar.kandidat):
        if not p.is_file():
            return None, f"Datei fehlt: {_rel(p)}"
    try:
        b, sr_b = _lade_audio(paar.bestand)
        k, sr_k = _lade_audio(paar.kandidat)
    except Exception as exc:  # §V6 (copilot-instructions.md): Grund ausweisen
        return None, f"nicht lesbar ({type(exc).__name__}: {exc})"
    if sr_b != sr_k or b.shape[1] != k.shape[1]:
        return (
            None,
            f"Format verschieden (Bestand {sr_b} Hz/{b.shape[1]} Kanäle, Kandidat {sr_k} Hz/{k.shape[1]} Kanäle)",
        )
    if b.shape[0] == 0 or k.shape[0] == 0:
        return None, "leere Datei"
    if np.array_equal(b, k):
        return None, "Bestand und Kandidat sind identisch (A=B) — kein hörbarer Unterschied zu prüfen"
    from scripts.pruefe_stimuli_gesundheit import (
        PEGEL_LOCH_GRENZE_DB,
        hat_pegel_loch,
        hat_schmalband_artefakt,
        ist_witness_block,
        ist_zerstoert,
        pegel_loch_db,
        rechteck_signatur,
        schmalband_artefakt,
    )

    # D-K3-180 (SOTA_DEFICIT_REGISTER.md): Rechteck-/Dauer-Clip-Stimuli messen den Ladedefekt, nicht den Kanal.
    for seite, audio in (("Bestand", b), ("Kandidat", k)):
        sig = rechteck_signatur(audio)
        if sig is not None and ist_zerstoert(sig):
            return None, (
                f"{seite} zerstört (Rechteck-/Dauer-Clip-Signatur: frac={sig['frac']:.2f}, "
                f"Plateau={sig['plateau']:.2f}, Crest={sig['crest']:.2f}) — Stimulus neu erzeugen"
            )
    # Hörsitzung b50c8cd3280c (2026-12-16, „Rechtecksignal“): ein Witness-Kandidat mit lokalem
    # Musik-Aussetzer ist einer, den der Produktions-Guard verwirft — kein Flag-Vergleich (Hörordnung §8d.1).
    if ist_witness_block(paar.block) and b.shape == k.shape:
        loch = pegel_loch_db(b, k, sr_b)
        if hat_pegel_loch(loch):
            return None, (
                f"Kandidat mit Pegel-Loch {loch:+.1f} dB (Grenze {PEGEL_LOCH_GRENZE_DB:+.1f} dB je 0,25-s-Fenster) "
                "— der Produktions-Guard verwirft diese Reparatur; Stimulus neu erzeugen"
            )
        artef = schmalband_artefakt(b, k, sr_b)
        if hat_schmalband_artefakt(artef):
            return None, (
                f"Kandidat mit Schmalband-Artefakt im Reparatur-Delta (f_anteil={artef['f_anteil']:.2f}, "
                f"Dominanz={artef['s_med']:.2f}, f={artef['f_hz']:.0f} Hz, Bestand-Anteil={artef['bestand_anteil']:.2f}) "
                "— stationärer Ton ohne Bestand-Gegenstück; Stimulus neu erzeugen"
            )
    if paar.block == "m5_rekonstruktion":
        luecke = _luecke_ungefuellt_db(k, sr_b)
        if luecke is not None and luecke < -LUECKE_MIN_REL_DB:
            return None, (
                f"Lücke im Kandidaten nicht gefüllt (Lückenpegel {luecke:+.1f} dB gegenüber dem Rest, "
                f"Mindestwert {-LUECKE_MIN_REL_DB:+.0f} dB) — das Paket prüft keine Lücken-Synthese"
            )
    return (b, k, sr_b), ""


def _luecke_ungefuellt_db(k: np.ndarray, sr: int) -> float | None:
    """Pegel der M5-Lücke (2 s um die Mitte, Konvention von erstelle_hoerproben.py) relativ zum Rest, in dB."""
    n = k.shape[0]
    lo, hi = n // 2 - sr, n // 2 + sr
    if lo < 0 or hi > n or n < 4 * sr:
        return None
    innen = float(np.sqrt(np.mean(np.square(k[lo:hi])) + 1e-20))
    aussen = float(np.sqrt(np.mean(np.square(np.concatenate([k[:lo], k[hi:]]))) + 1e-20))
    return 20.0 * math.log10(innen / aussen)


def _balanciert(n: int, rng: np.random.Generator) -> list[bool]:
    """Exakt ausgewogene Wahrheitswerte (bei ungerader Zahl entscheidet der Seed)."""
    wahr = n // 2 + (int(rng.integers(0, 2)) if n % 2 else 0)
    werte = [True] * wahr + [False] * (n - wahr)
    return [werte[i] for i in rng.permutation(n)]


def _runden(dauern: list[float], runde_min: float) -> list[int]:
    grenze = runde_min * 60.0
    runde, summe, ergebnis = 1, 0.0, []
    for d in dauern:
        aufwand = d + ANTWORTZEIT_S
        if summe + aufwand > grenze and summe > 0:
            runde, summe = runde + 1, 0.0
        summe += aufwand
        ergebnis.append(runde)
    return ergebnis


def _pcm_sha256(audio: np.ndarray, sr: int) -> str:
    """Dateinamen und Container-Metadaten machen kein neues musikalisches Paar."""
    from scripts.beleg_identity import pcm_sha256

    return pcm_sha256(audio, sr)


def _plan_sha256(schluessel: dict[str, Any]) -> str:
    inhalt = {k: v for k, v in schluessel.items() if k not in {"plan_sha256", "sitzung_id"}}
    return hashlib.sha256(json.dumps(inhalt, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _lade_geprueften_plan(ausgang: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    plan = json.loads((ausgang / "plan.json").read_text(encoding="utf-8"))
    key = json.loads((ausgang / "versiegelt" / "schluessel.json").read_text(encoding="utf-8"))
    if not isinstance(plan, dict) or not isinstance(key, dict):
        raise ValueError("Plan und Schlüssel müssen Objekte sein")
    digest = _plan_sha256(key)
    if digest != key.get("plan_sha256") or digest != plan.get("plan_sha256"):
        raise ValueError("Plan oder Schlüssel verändert (plan_sha256) — Sitzung nicht auswertbar")
    if (
        plan.get("schema") != SCHEMA_PLAN
        or key.get("schema") != SCHEMA_PLAN + "/schluessel"
        or plan.get("sitzung_id") != digest[:12]
        or key.get("sitzung_id") != digest[:12]
        or type(plan.get("simuliert")) is not bool
        or plan.get("simuliert") != key.get("simuliert")
    ):
        raise ValueError("Sitzungskennung, Schema oder Simulationsstatus widersprüchlich")
    versuche = plan.get("versuche")
    geheim = key.get("versuche")
    if not isinstance(versuche, list) or not isinstance(geheim, dict):
        raise ValueError("Versuchsliste fehlt")
    ids = [v.get("id") for v in versuche if isinstance(v, dict)]
    if len(ids) != len(versuche) or len(set(ids)) != len(ids) or set(ids) != set(geheim):
        raise ValueError("Versuchs-IDs fehlen oder sind doppelt")
    sha_cache: dict[Path, str] = {}
    paare: dict[str, set[tuple[str, ...]]] = defaultdict(set)
    paar_ids: dict[str, set[str]] = defaultdict(set)
    for v in versuche:
        e = geheim[v["id"]]
        datei = f"cache/{v['id']}.wav"
        erwartet = e.get("sha256_audio")
        if (
            not isinstance(erwartet, str)
            or v.get("datei") != datei
            or v.get("sha256_audio") != erwartet
            or e.get("datei") != datei
            or _sha256(ausgang / datei, sha_cache) != erwartet
        ):
            raise ValueError(f"Audio-Bindung fehlt oder Audio verändert: {v['id']}")
        quellen = ("bestand", "kandidat") if e["art"] == "paar" else ("quelle",)
        for quelle in quellen:
            pfad = Path(e[quelle])
            if not pfad.is_absolute():
                pfad = ROOT / pfad
            if _sha256(pfad, sha_cache) != e.get(f"sha256_{quelle}"):
                raise ValueError(f"Quell-Audio verändert: {v['id']} / {quelle}")
        if e["art"] == "paar":
            if "render_evidence" in e:
                from scripts.beleg_identity import check_hearing_render

                check_hearing_render(e["render_evidence"], _pfad(e["bestand"], ROOT), _pfad(e["kandidat"], ROOT))
            pcm_b, pcm_k = e.get("pcm_sha256_bestand"), e.get("pcm_sha256_kandidat")
            if not isinstance(pcm_b, str) or not isinstance(pcm_k, str) or len(pcm_b) != 64 or len(pcm_k) != 64:
                raise ValueError("PCM-Bindung fehlt — Altplan ist kein nachprüfbarer Hörbeleg")
            signatur = tuple(sorted((pcm_b, pcm_k)))
            block = e["block"]
            if signatur in paare[block] or e["paar_id"] in paar_ids[block]:
                raise ValueError(f"Audio-Paar doppelt: {block} / {e['paar_id']}")
            paare[block].add(signatur)
            paar_ids[block].add(e["paar_id"])
    if plan.get("kalibrierung") != "cache/kalibrierung.wav" or (
        _sha256(ausgang / "cache/kalibrierung.wav", sha_cache) != key.get("sha256_kalibrierung")
    ):
        raise ValueError("Kalibrierungs-Audio verändert oder nicht gebunden")
    return plan, key


def baue_plan(
    proben: Path,
    ausgang: Path,
    *,
    seed: int = SEED,
    runde_min: float = 20.0,
    mit_nicht_entscheidbaren: bool = False,
    simuliert: bool = False,
    bloecke: list[Block] | None = None,
) -> dict[str, Any]:
    """Prüft alle Pakete, stellt Unentscheidbares zurück und rendert die verblindete Sitzung."""
    rng = np.random.default_rng(seed)
    quellen = bloecke if bloecke is not None else lade_bloecke(proben)
    n_min = n_fuer_signifikanz()
    ausgeschlossen: list[dict[str, str]] = []
    zurueckgestellt: list[dict[str, Any]] = []
    aktiv: list[tuple[Block, list[tuple[Paar, np.ndarray, np.ndarray, int]]]] = []
    machbarkeit: dict[str, dict[str, Any]] = {}
    render_belege: dict[tuple[str, str], dict[str, Any]] = {}
    for block in quellen:
        gueltig = []
        gesehen: set[tuple[str, ...]] = set()
        paar_ids: set[str] = set()
        for paar in block.paare:
            ergebnis, grund = _pruefe_paar(paar)
            if ergebnis is None:
                ausgeschlossen.append({"block": block.id, "paar": paar.paar_id, "grund": grund})
                continue
            if paar.render_beleg is not None:
                from scripts.beleg_identity import check_hearing_render

                try:
                    receipt = json.loads(paar.render_beleg.read_text(encoding="utf-8"))
                    check_hearing_render(receipt, paar.bestand, paar.kandidat)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    logger.warning(
                        "hoersitzung: Paar %s/%s ohne gültige Renderbindung: %s", block.id, paar.paar_id, exc
                    )
                    ausgeschlossen.append(
                        {"block": block.id, "paar": paar.paar_id, "grund": f"Renderbindung ungültig: {exc}"}
                    )
                    continue
                render_belege[(block.id, paar.paar_id)] = receipt
            b, k, sr = ergebnis
            signatur = tuple(sorted((_pcm_sha256(b, sr), _pcm_sha256(k, sr))))
            if signatur in gesehen or paar.paar_id in paar_ids:
                ausgeschlossen.append(
                    {"block": block.id, "paar": paar.paar_id, "grund": "Audio-Paar oder Paar-ID doppelt"}
                )
                continue
            gesehen.add(signatur)
            paar_ids.add(paar.paar_id)
            gueltig.append((paar, *ergebnis))
        n = len(gueltig)
        median_s = float(np.median([min(len(b), len(k)) / sr for _p, b, k, sr in gueltig])) if gueltig else 0.0
        if gueltig and median_s < MIN_HOER_DAUER_S:
            machbarkeit[block.id] = {"n_paare": n, "hoerbar": False, "median_halbdauer_s": round(median_s, 2)}
            zurueckgestellt.append(
                {
                    "block": block.id,
                    "name": block.name,
                    "n_paare": n,
                    "p_minimal": round(p_minimal(n), 6),
                    "grund": f"Proben zu kurz für ein Hörurteil (Median {median_s:.2f} s < {MIN_HOER_DAUER_S:.0f} s je Hälfte, ohne musikalischen Kontext)",
                    "nachbau": block.nachbau
                    or "Paare mit musikalischem Kontext (Defekt eingebettet in ≥ 4 s Musik) neu erzeugen",
                }
            )
            logger.warning("hoersitzung: Block %s zurückgestellt — Proben zu kurz (Median %.2f s)", block.id, median_s)
            continue
        entscheidbar = p_minimal(n) < ALPHA
        machbarkeit[block.id] = {
            "n_paare": n,
            "p_minimal": round(p_minimal(n), 6),
            "entscheidbar": entscheidbar,
            "n_fuer_signifikanz": n_min,
            "fehlende_paare": max(0, n_min - n),
            "nachbau": block.nachbau,
        }
        if not entscheidbar and not mit_nicht_entscheidbaren:
            zurueckgestellt.append(
                {
                    "block": block.id,
                    "name": block.name,
                    "n_paare": n,
                    "p_minimal": round(p_minimal(n), 6),
                    "nachbau": block.nachbau,
                }
            )
            continue
        if gueltig:
            aktiv.append((block, gueltig))
    if not aktiv:
        raise ValueError(
            "Keine hörbaren Blöcke: alle Pakete fehlen, sind zu klein (n < "
            f"{n_min}) oder unlesbar — siehe zurückgestellt/ausgeschlossen."
        )

    cache = ausgang / "cache"
    cache.mkdir(parents=True, exist_ok=True)
    (ausgang / "versiegelt").mkdir(parents=True, exist_ok=True)
    (ausgang / "antworten").mkdir(parents=True, exist_ok=True)
    (ausgang / "ergebnis").mkdir(parents=True, exist_ok=True)

    echte: list[dict[str, Any]] = []
    for block, gueltig in aktiv:
        reihenfolge = [gueltig[i] for i in rng.permutation(len(gueltig))]
        seiten = _balanciert(len(reihenfolge), rng)
        for (paar, b, k, sr), kandidat_zuerst in zip(reihenfolge, seiten):
            g_b, g_k, pegel = pegel_gains(b, k)
            render_evidence: dict[str, Any] = {}
            if (block.id, paar.paar_id) in render_belege:
                render_evidence["render_evidence"] = render_belege[(block.id, paar.paar_id)]
            echte.append(
                {
                    "art": "paar",
                    "block": block.id,
                    "paar_id": paar.paar_id,
                    "titel": paar.titel,
                    "erstes": "kandidat" if kandidat_zuerst else "bestand",
                    "bestand": paar.bestand,
                    "kandidat": paar.kandidat,
                    "pcm_sha256_bestand": _pcm_sha256(b, sr),
                    "pcm_sha256_kandidat": _pcm_sha256(k, sr),
                    "gain_bestand_db": round(g_b, 3),
                    "gain_kandidat_db": round(g_k, 3),
                    "pegel": pegel,
                    **render_evidence,
                    "_b": b if g_b == 0.0 else b * _db_zu_faktor(g_b),
                    "_k": k if g_k == 0.0 else k * _db_zu_faktor(g_k),
                    "_sr": sr,
                }
            )

    kontrollen = _baue_kontrollen(echte, rng)
    versuche = _mische_kontrollen(echte, kontrollen)
    dauern = []
    sha_cache: dict[Path, str] = {}
    schluessel_eintraege: dict[str, dict[str, Any]] = {}
    oeffentlich: list[dict[str, Any]] = []
    for nr, v in enumerate(versuche, start=1):
        vid = f"t{nr:03d}"
        if v["art"] == "paar":
            erst, zweit = (v["_k"], v["_b"]) if v["erstes"] == "kandidat" else (v["_b"], v["_k"])
        else:
            erst, zweit = v["_erst"], v["_zweit"]
        dauer = _schreibe_wav(cache / f"{vid}.wav", erst, zweit, v["_sr"])
        dauern.append(dauer)
        eintrag = {k: val for k, val in v.items() if not k.startswith("_") and k not in ("bestand", "kandidat")}
        if v["art"] == "paar":
            eintrag["bestand"] = _rel(v["bestand"])
            eintrag["kandidat"] = _rel(v["kandidat"])
            eintrag["sha256_bestand"] = _sha256(v["bestand"], sha_cache)
            eintrag["sha256_kandidat"] = _sha256(v["kandidat"], sha_cache)
        else:
            eintrag["quelle"] = _rel(v["quelle"])
            eintrag["sha256_quelle"] = _sha256(v["quelle"], sha_cache)
        eintrag["datei"] = f"cache/{vid}.wav"
        eintrag["sha256_audio"] = _sha256(cache / f"{vid}.wav", sha_cache)
        schluessel_eintraege[vid] = eintrag
        oeffentlich.append(
            {
                "nr": nr,
                "id": vid,
                "datei": eintrag["datei"],
                "sha256_audio": eintrag["sha256_audio"],
                "dauer_s": round(dauer, 2),
            }
        )
    for eintrag_o, runde in zip(oeffentlich, _runden(dauern, runde_min)):
        eintrag_o["runde"] = runde
        schluessel_eintraege[eintrag_o["id"]]["runde"] = runde

    from backend.core.dsp.powr_dither import apply_powr_dither

    kal = next((v for v in versuche if len(_erste_probe(v)) / v["_sr"] >= ANKER_MIN_DAUER_S), versuche[0])
    sf.write(
        str(cache / "kalibrierung.wav"),
        apply_powr_dither(
            np.clip(_erste_probe(kal)[: int(8 * kal["_sr"])], -1.0, 1.0), kal["_sr"], bit_depth=24, seed=SEED
        ),
        kal["_sr"],
        subtype="PCM_24",
    )

    schluessel = {
        "schema": SCHEMA_PLAN + "/schluessel",
        "seed": seed,
        "simuliert": simuliert,
        "sha256_kalibrierung": _sha256(cache / "kalibrierung.wav", sha_cache),
        "versuche": schluessel_eintraege,
        "bloecke": {b.id: {"name": b.name, "flag": b.flag, "n_paare": len(g)} for b, g in aktiv},
        "machbarkeit": machbarkeit,
        "zurueckgestellt": zurueckgestellt,
        "ausgeschlossen": ausgeschlossen,
    }
    plan_sha = _plan_sha256(schluessel)
    sitzung_id = plan_sha[:12]
    schluessel["plan_sha256"] = plan_sha
    schluessel["sitzung_id"] = sitzung_id
    anzahl_runden = max(r["runde"] for r in oeffentlich)
    minuten = round(sum(dauern) / 60.0 + len(dauern) * ANTWORTZEIT_S / 60.0, 1)
    plan = {
        "schema": SCHEMA_PLAN,
        "sitzung_id": sitzung_id,
        "plan_sha256": plan_sha,
        "seed": seed,
        "simuliert": simuliert,
        "versuche": oeffentlich,
        "n_versuche": len(oeffentlich),
        "n_runden": anzahl_runden,
        "geschaetzte_minuten": minuten,
        "kalibrierung": "cache/kalibrierung.wav",
    }
    (ausgang / "versiegelt" / "schluessel.json").write_text(
        json.dumps(schluessel, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (ausgang / "plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    (ausgang / "LIESMICH.txt").write_text(
        "Hörsitzung starten:\n  python3 -B scripts/hoersitzung.py hoeren --sitzung <dieser Ordner> --hoerer NAME\n"
        "Taste je Probe: 1 = erste besser, 2 = zweite besser, = = kein Unterschied (w wiederholen, z zurück, p Pause, q beenden).\n"
        "Ordner 'versiegelt' erst NACH der Sitzung öffnen.\n",
        encoding="utf-8",
    )
    return {
        "ausgang": str(ausgang),
        "sitzung_id": sitzung_id,
        "n_versuche": len(oeffentlich),
        "n_runden": anzahl_runden,
        "geschaetzte_minuten": minuten,
        "bloecke": {b.id: len(g) for b, g in aktiv},
        "zurueckgestellt": zurueckgestellt,
        "ausgeschlossen": ausgeschlossen,
        "machbarkeit": machbarkeit,
        "n_kontrollen": len(kontrollen),
    }


def _erste_probe(v: dict[str, Any]) -> np.ndarray:
    """Hörprobe zum Einstellen der Lautstärke (die ohnehin in der Sitzung vorkommt)."""
    if v["art"] == "paar":
        probe: np.ndarray[Any, Any] = np.asarray(v["_k"] if v["erstes"] == "kandidat" else v["_b"], dtype=np.float64)
        return probe
    probe = np.asarray(v["_erst"], dtype=np.float64)
    return probe


def _baue_kontrollen(echte: list[dict[str, Any]], rng: np.random.Generator) -> list[dict[str, Any]]:
    """Anker- und Identisch-Kontrollen aus langen Bestands-Proben (seed-deterministisch)."""
    lange = [v for v in echte if len(v["_b"]) / v["_sr"] >= ANKER_MIN_DAUER_S]
    if not lange:
        # Nur Kurzproben (z. B. 1-s-Witness-Clips): der Anker bleibt hörbar, ist aber weniger trennscharf.
        logger.warning("hoersitzung: keine Probe ≥ %.0f s — Anker-Kontrollen auf Kurzproben", ANKER_MIN_DAUER_S)
        lange = list(echte)
    if not lange:
        return []
    n = max(KONTROLL_MIN, math.ceil(KONTROLL_ANTEIL * len(echte)))
    kontrollen: list[dict[str, Any]] = []
    for art in ("anker", "identisch"):
        wahl = rng.choice(len(lange), size=n, replace=n > len(lange))
        seiten = _balanciert(n, rng)
        for idx, original_zuerst in zip(wahl, seiten):
            v = lange[int(idx)]
            x, sr = v["_b"], v["_sr"]
            if art == "anker":
                anker = anker_tiefpass(x, sr)
                erst, zweit = (x, anker) if original_zuerst else (anker, x)
                erstes = "original" if original_zuerst else "anker"
            else:
                erst, zweit, erstes = x, x, "identisch"
            kontrollen.append(
                {
                    "art": art,
                    "block": None,
                    "paar_id": v["paar_id"],
                    "erstes": erstes,
                    "quelle": v["bestand"],
                    "_erst": erst,
                    "_zweit": zweit,
                    "_sr": sr,
                }
            )
    return kontrollen


def _mische_kontrollen(echte: list[dict[str, Any]], kontrollen: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kontrollen gleichmäßig über die Sitzung verteilen (deterministisch, nie als Erstes)."""
    gesamt = len(echte) + len(kontrollen)
    if not kontrollen:
        return list(echte)
    stellen = sorted({max(1, int(round((j + 1) * gesamt / (len(kontrollen) + 1)))) for j in range(len(kontrollen))})
    while len(stellen) < len(kontrollen):  # Kollisionen auffüllen
        stellen.append(next(i for i in range(1, gesamt) if i not in stellen))
        stellen.sort()
    ergebnis: list[dict[str, Any]] = []
    e_iter, k_iter = iter(echte), iter(kontrollen)
    for pos in range(gesamt):
        ergebnis.append(next(k_iter) if pos in stellen else next(e_iter))
    return ergebnis


# ── Hören ────────────────────────────────────────────────────────────────────


def finde_player() -> str | None:
    import shutil

    for kandidat in ("ffplay", "pw-play", "aplay", "paplay"):
        if shutil.which(kandidat):
            return kandidat
    return None


def spiele(pfad: Path, player: str | None = None) -> bool:
    """Spielt eine Datei vollständig ab (blockierend); stdin bleibt für Tasten frei."""
    player = player or finde_player()
    if not player:
        return False
    # Ein absoluter Pfad kann nicht als Player-Option oder URL interpretiert werden.
    datei = os.path.abspath(pfad)
    befehle = {
        "ffplay": ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", datei],
        "pw-play": ["pw-play", datei],
        "aplay": ["aplay", "-q", datei],
        "paplay": ["paplay", datei],
    }
    if player not in befehle:
        logger.warning("Unbekannter Player: %s", player)
        return False
    befehl = befehle[player]
    try:
        subprocess.run(befehl, check=True, capture_output=True, stdin=subprocess.DEVNULL, shell=False)
        return True
    except Exception as exc:
        logger.warning("Abspielen fehlgeschlagen (%s): %s", player, exc)
        return False


def lese_taste() -> str:
    """Eine Taste ohne Enter (TTY) bzw. das erste Zeichen der Zeile (Pipe)."""
    if sys.stdin.isatty():
        import termios
        import tty

        fd = sys.stdin.fileno()
        alt = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            zeichen = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, alt)
        return zeichen
    zeile = sys.stdin.readline()
    return zeile.strip()[:1] if zeile else "q"


def _lade_antworten(pfad: Path, *, strikt: bool = False) -> dict[str, dict[str, Any]]:
    """Letzter gültiger Eintrag je Versuch; ein Widerruf entfernt den Versuch."""
    antworten: dict[str, dict[str, Any]] = {}
    if not pfad.is_file():
        return antworten
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        try:
            d = json.loads(zeile)
        except json.JSONDecodeError as exc:
            if strikt:
                raise ValueError(f"Antwortprotokoll {pfad.name}: defekte Zeile") from exc
            logger.warning("Antwortprotokoll %s: defekte Zeile ignoriert", pfad.name)
            continue
        if not isinstance(d, dict):
            raise ValueError(f"Antwortprotokoll {pfad.name}: Eintrag ist kein Objekt")
        vid = d.get("id")
        if not isinstance(vid, str) or not vid:
            if strikt:
                raise ValueError(f"Antwortprotokoll {pfad.name}: Versuchs-ID fehlt")
            logger.warning("Antwortprotokoll %s: Eintrag ohne Versuchs-ID ignoriert", pfad.name)
            continue
        if d.get("widerrufen"):
            antworten.pop(vid, None)
        elif d.get("antwort") in ("1", "2", "="):
            antworten[vid] = d
        elif strikt:
            raise ValueError(f"Antwortprotokoll {pfad.name}: ungültige Antwort")
    return antworten


def _anhaengen(pfad: Path, eintrag: dict[str, Any]) -> None:
    """Append mit fsync: ein Absturz verliert höchstens den laufenden Versuch."""
    with pfad.open("a", encoding="utf-8") as f:
        f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def _jetzt() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def hoeren(
    ausgang: Path,
    hoerer: str,
    *,
    spiele_fn: Callable[[Path], bool] | None = None,
    taste_fn: Callable[[], str] | None = None,
    ausgabe: Callable[[str], None] = print,
    uhr: Callable[[], float] | None = None,
) -> dict[str, Any]:
    """Unterbrechungsfreie Sitzung: spielen → eine Taste → nächste Probe. Wiederaufnahmefähig."""
    import time as _time

    if not NAME_RE.match(hoerer):
        raise ValueError("Hörer-Kennung: 1–40 Zeichen aus A–Z, a–z, 0–9, _ und -")
    plan, _ = _lade_geprueften_plan(ausgang)
    versuche = plan["versuche"]
    spiele_fn = spiele_fn or (lambda p: spiele(p))
    taste_fn = taste_fn or lese_taste
    uhr = uhr or _time.monotonic
    protokoll = ausgang / "antworten" / f"{hoerer}.jsonl"
    antworten = _lade_antworten(protokoll)
    offen = [i for i, v in enumerate(versuche) if v["id"] not in antworten]
    if not offen:
        ausgabe("Alle Proben sind bereits beantwortet.")
        return {"beantwortet": len(antworten), "gesamt": len(versuche), "abgeschlossen": True, "status": "fertig"}

    if not antworten:
        ausgabe(
            "\nHörsitzung — bitte jetzt Kopfhörer aufsetzen und die LAUTSTÄRKE EINMAL einstellen (danach nicht mehr ändern).\n"
            "Tasten je Probe:  1 = erste besser   2 = zweite besser   = = kein Unterschied\n"
            "                  w = wiederholen    z = zurück         p = Pause    q = speichern und beenden\n"
            f"{len(versuche)} Proben in {plan['n_runden']} Runde(n), etwa {plan['geschaetzte_minuten']:.0f} Minuten.\n"
            "Kalibrierungston folgt — danach beliebige Taste."
        )
        if not spiele_fn(ausgang / plan["kalibrierung"]):
            return {"beantwortet": 0, "gesamt": len(versuche), "abgeschlossen": False, "status": "player_fehler"}
        taste_fn()

    pos = offen[0]
    verlauf: list[str] = [v["id"] for v in versuche[:pos] if v["id"] in antworten]
    letzte_runde = versuche[pos - 1]["runde"] if pos > 0 else None
    while pos < len(versuche):
        v = versuche[pos]
        if v["id"] in antworten:
            pos += 1
            continue
        if letzte_runde is not None and v["runde"] != letzte_runde:
            ausgabe(
                f"\n── Runde {letzte_runde} von {plan['n_runden']} geschafft. Kurze Pause tut den Ohren gut. Weiter: beliebige Taste (q = beenden)"
            )
            if taste_fn() == "q":
                return {
                    "beantwortet": len(antworten),
                    "gesamt": len(versuche),
                    "abgeschlossen": False,
                    "status": "abgebrochen",
                }
        letzte_runde = v["runde"]
        wiederholungen = 0
        aktion: str | None = None
        while aktion is None:
            ausgabe(f"Probe {v['nr']}/{len(versuche)} · Runde {v['runde']}/{plan['n_runden']}  ▶")
            if _sha256(ausgang / v["datei"], {}) != v["sha256_audio"]:
                raise ValueError(f"Audio während der Sitzung verändert: {v['id']}")
            if not spiele_fn(ausgang / v["datei"]):
                ausgabe("Abspielen fehlgeschlagen — Sitzung gespeichert, bitte Audioausgabe prüfen und neu starten.")
                return {
                    "beantwortet": len(antworten),
                    "gesamt": len(versuche),
                    "abgeschlossen": False,
                    "status": "player_fehler",
                }
            start = uhr()
            while True:
                taste = taste_fn().lower()
                if taste == "0":
                    taste = "="
                if taste in ("1", "2", "="):
                    aktion = taste
                    break
                if taste in ("w", " "):
                    wiederholungen += 1
                    break
                if taste == "p":
                    ausgabe("Pause — beliebige Taste zum Fortsetzen.")
                    taste_fn()
                    break
                if taste == "z":
                    if verlauf:
                        zurueck = verlauf.pop()
                        _anhaengen(protokoll, {"id": zurueck, "widerrufen": True, "zeit": _jetzt()})
                        antworten.pop(zurueck, None)
                        pos = next(i for i, x in enumerate(versuche) if x["id"] == zurueck)
                        aktion = "zurueck"
                    else:
                        ausgabe("Nichts zum Zurücknehmen.")
                    break
                if taste == "q":
                    ausgabe("Gespeichert. Später mit demselben Befehl fortsetzen.")
                    return {
                        "beantwortet": len(antworten),
                        "gesamt": len(versuche),
                        "abgeschlossen": False,
                        "status": "abgebrochen",
                    }
            if aktion == "zurueck":
                break
        if aktion == "zurueck":
            letzte_runde = versuche[pos]["runde"]  # kein erneuter Runden-Hinweis nach „zurück“
            continue
        eintrag = {
            "schema": SCHEMA_ANTWORT,
            "hoerer": hoerer,
            "sitzung_id": plan["sitzung_id"],
            "plan_sha256": plan["plan_sha256"],
            "audio_sha256": v["sha256_audio"],
            "id": v["id"],
            "antwort": aktion,
            "wiederholungen": wiederholungen,
            "antwortzeit_s": round(uhr() - start, 2),
            "zeit": _jetzt(),
        }
        _anhaengen(protokoll, eintrag)
        antworten[v["id"]] = eintrag
        verlauf.append(v["id"])
        pos += 1
    ausgabe("\nAlle Proben beantwortet — vielen Dank.")
    return {"beantwortet": len(antworten), "gesamt": len(versuche), "abgeschlossen": True, "status": "fertig"}


# ── Auswerten ────────────────────────────────────────────────────────────────


def _gewinner(eintrag: dict[str, Any], antwort: str) -> str | None:
    """'kandidat' | 'bestand' | None (Gleichstand) für einen Paar-Versuch."""
    if antwort == "=":
        return None
    erstes_ist_kandidat = eintrag["erstes"] == "kandidat"
    gewaehlt_erstes = antwort == "1"
    return "kandidat" if gewaehlt_erstes == erstes_ist_kandidat else "bestand"


def _hoerer_validitaet(
    schluessel: dict[str, Any], antworten: dict[str, dict[str, Any]], min_anker: float
) -> dict[str, Any]:
    anker = [(vid, e) for vid, e in schluessel["versuche"].items() if e["art"] == "anker"]
    ident = [(vid, e) for vid, e in schluessel["versuche"].items() if e["art"] == "identisch"]
    richtig = sum(1 for vid, e in anker if vid in antworten and _anker_richtig(e, antworten[vid]["antwort"]))
    beantwortet_anker = sum(1 for vid, _ in anker if vid in antworten)
    gleich = sum(1 for vid, _ in ident if vid in antworten and antworten[vid]["antwort"] == "=")
    beantwortet_ident = sum(1 for vid, _ in ident if vid in antworten)
    quote = (richtig / beantwortet_anker) if beantwortet_anker else None
    fehlend = sorted(set(schluessel["versuche"]) - set(antworten))
    return {
        "anker_richtig": richtig,
        "anker_beantwortet": beantwortet_anker,
        "anker_quote": round(quote, 3) if quote is not None else None,
        "identisch_gleich": gleich,
        "identisch_beantwortet": beantwortet_ident,
        "vollstaendig": not fehlend,
        "fehlende_versuche": fehlend,
        "gueltig": bool(not fehlend and quote is not None and quote >= min_anker),
        "grund": (
            f"unvollständige Sitzung: {len(fehlend)} Antworten fehlen"
            if fehlend
            else "keine Anker beantwortet"
            if quote is None
            else ("" if quote >= min_anker else f"Anker-Trefferquote {quote:.2f} < {min_anker:.2f}")
        ),
    }


def _anker_richtig(eintrag: dict[str, Any], antwort: str) -> bool:
    if antwort == "=":
        return False
    original_zuerst = eintrag["erstes"] == "original"
    return bool((antwort == "1") == original_zuerst)


def _hoerbeleg_kanal(block_id: str) -> str:
    """Kanalname des Hörbelegs: ``witness_<klasse>`` → ``<klasse>``, sonst die Block-ID."""
    return block_id[len("witness_") :] if block_id.startswith("witness_") else block_id


def _hoerbeleg_ergebnis(verdikt: dict[str, Any]) -> dict[str, Any]:
    return {
        "n": verdikt["n_entscheidend"],
        "kandidat": verdikt["siege_kandidat"],
        "bestand": verdikt["siege_bestand"],
        "signifikant": verdikt["signifikant"],
        "richtung": verdikt["richtung"],
        "gleichstaende": verdikt.get("gleichstaende"),
        "p_wert_vorzeichen_test": verdikt.get("p_wert_vorzeichen_test"),
        "gueltig": verdikt["gueltig"],
        "vollstaendig": verdikt["vollstaendig"],
        "simuliert": verdikt["simuliert"],
        "paar_belege": verdikt.get("paar_belege"),
    }


def hoerbeleg_fuer_block(block_id: str, verdikte: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Reproduzierbare Belegdaten aus der Auswertung, keine Dateischreib-Nebenwirkung."""
    verdikt = verdikte[block_id]
    gueltig = bool(verdikt["gueltig"] and verdikt["vollstaendig"] and not verdikt["simuliert"])
    beleg = {
        "schema": SCHEMA_HOERBELEG,
        "kanal": _hoerbeleg_kanal(block_id),
        "block": block_id,
        **_hoerbeleg_ergebnis(verdikt),
    }
    beleg["signifikant"] = bool(beleg["signifikant"] and gueltig)
    gp = verdikte.get(block_id + SUFFIX_GEGENPROBE)
    beleg["gegenprobe"] = None
    if gp is not None:
        gp_gueltig = bool(gp["gueltig"] and gp["vollstaendig"] and not gp["simuliert"])
        beleg["gegenprobe"] = _hoerbeleg_ergebnis(gp)
        beleg["gegenprobe"]["signifikant"] = bool(gp["signifikant"] and gp_gueltig)
    beleg.update(
        {
            "hoerer": verdikt["hoerer"],
            "sitzung_id": verdikt["sitzung_id"],
            "plan_sha256": verdikt.get("plan_sha256"),
            "antworten_sha256": verdikt.get("antworten_sha256"),
            "quelle_sitzung": "..",
            "quelle": "scripts/hoersitzung.py",
            "geltungsbereich": "gepruefte_hoerpaare_keine_modell_oder_panel_freigabe",
        }
    )
    return beleg


def _schreibe_hoerbelege(verdikte: dict[str, dict[str, Any]], ergebnis_dir: Path) -> list[str]:
    """Schreibt je Block einen ``aurik.hoerbeleg/1``-Beleg (Mensch formt keinen Beleg von Hand).

    ``<block>_gegenprobe`` (fremdes Material, D-K3-161) wird dem Beleg von ``<block>`` als
    ``gegenprobe`` beigelegt, sonst ``null`` (die Schranke lehnt das fail-closed ab). Simulierte
    oder ungültige Sitzungen erzeugen Belege, die ``pruefe_hoerbeleg`` nicht akzeptieren kann:
    ``signifikant`` ist dann False.
    """
    geschrieben = []
    for block_id in verdikte:
        if block_id.endswith(SUFFIX_GEGENPROBE):
            continue
        beleg = hoerbeleg_fuer_block(block_id, verdikte)
        name = f"hoerbeleg_{beleg['kanal']}.json"
        (ergebnis_dir / name).write_text(json.dumps(beleg, indent=2, ensure_ascii=False), encoding="utf-8")
        geschrieben.append(name)
    return geschrieben


def berechne_auswertung(
    ausgang: Path, *, min_anker: float = ANKER_MIN_RICHTIG
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]]:
    """Prüft Audios/Antworten und berechnet die Statistik neu; schreibt keine Dateien."""
    plan, schluessel = _lade_geprueften_plan(ausgang)
    simuliert = bool(plan.get("simuliert"))
    protokolle = sorted((ausgang / "antworten").glob("*.jsonl"))
    hoerer: dict[str, dict[str, dict[str, Any]]] = {p.stem: _lade_antworten(p, strikt=True) for p in protokolle}
    for h, antworten in hoerer.items():
        for vid, antwort in antworten.items():
            e = schluessel["versuche"].get(vid)
            if (
                not isinstance(e, dict)
                or antwort.get("schema") != SCHEMA_ANTWORT
                or antwort.get("hoerer") != h
                or antwort.get("sitzung_id") != plan["sitzung_id"]
                or antwort.get("plan_sha256") != plan["plan_sha256"]
                or antwort.get("audio_sha256") != e["sha256_audio"]
            ):
                raise ValueError(f"Antwort nicht an Hörer, Sitzung und Audio gebunden: {h} / {vid}")
    validitaet = {h: _hoerer_validitaet(schluessel, a, min_anker) for h, a in hoerer.items()}
    gueltige = sorted(h for h, v in validitaet.items() if v["gueltig"])
    ausgeschlossen = {h: validitaet[h]["grund"] for h in sorted(hoerer) if h not in gueltige}
    antworten_sha256 = {p.name: _sha256(p, {}) for p in protokolle}
    verdikte: dict[str, dict[str, Any]] = {}
    for block_id, info in schluessel["bloecke"].items():
        paar_versuche = {
            vid: e for vid, e in schluessel["versuche"].items() if e["art"] == "paar" and e["block"] == block_id
        }
        if len(paar_versuche) != info["n_paare"]:
            raise ValueError(f"Paarzahl im Plan widersprüchlich: {block_id}")
        stimmen_je_paar: dict[str, dict[str, list[str | None]]] = {}
        paar_belege = {}
        vollstaendig = bool(gueltige)
        for vid, e in paar_versuche.items():
            stimmen_je_paar[e["paar_id"]] = {}
            for h in gueltige:
                if vid in hoerer[h]:
                    stimmen_je_paar[e["paar_id"]][h] = [_gewinner(e, hoerer[h][vid]["antwort"])]
                else:
                    vollstaendig = False
            paar_belege[e["paar_id"]] = {
                "versuch_id": vid,
                "titel": e["titel"],
                "erstes": e["erstes"],
                "sha256_audio": e["sha256_audio"],
                "sha256_bestand": e["sha256_bestand"],
                "sha256_kandidat": e["sha256_kandidat"],
                "pcm_sha256_bestand": e["pcm_sha256_bestand"],
                "pcm_sha256_kandidat": e["pcm_sha256_kandidat"],
                "antworten": {h: hoerer[h][vid]["antwort"] for h in gueltige if vid in hoerer[h]},
            }
            if "render_evidence" in e:
                paar_belege[e["paar_id"]]["render_evidence"] = e["render_evidence"]
                paar_belege[e["paar_id"]]["bestand_path"] = e["bestand"]
                paar_belege[e["paar_id"]]["kandidat_path"] = e["kandidat"]
        urteile: dict[str, str | None] = {}
        for paar_id, je_hoerer in stimmen_je_paar.items():
            votes = [v[0] for v in je_hoerer.values()]
            k, b = votes.count("kandidat"), votes.count("bestand")
            urteile[paar_id] = "kandidat" if k > b else ("bestand" if b > k else None)
        sk = sum(1 for u in urteile.values() if u == "kandidat")
        sb = sum(1 for u in urteile.values() if u == "bestand")
        gleich = len(urteile) - sk - sb
        n_ent = sk + sb
        p = vorzeichentest_p(sk, n_ent)
        signifikant = bool(n_ent > 0 and p < ALPHA)
        richtung = "kandidat" if sk > sb else ("bestand" if sb > sk else "unentschieden")
        verdikt = {
            "schema": SCHEMA_STATS,
            "block": block_id,
            "entscheidung": info["name"],
            "flag": info["flag"],
            "kandidat": "Challenger",
            "bestand": "Bestand/Referenz",
            "siege_kandidat": sk,
            "siege_bestand": sb,
            "gleichstaende": gleich,
            "n_paare": info["n_paare"],
            "n_entscheidend": n_ent,
            "p_wert_vorzeichen_test": round(p, 6),
            "signifikant": signifikant,
            "richtung": richtung,
            "gueltig": bool(gueltige),
            "vollstaendig": bool(vollstaendig and gueltige),
            "hoerer": gueltige,
            "ausgeschlossene_hoerer": ausgeschlossen,
            "simuliert": simuliert,
            "quelle": "scripts/hoersitzung.py",
            "sitzung_id": plan["sitzung_id"],
            "plan_sha256": plan["plan_sha256"],
            "paar_urteile": urteile,
            "paar_belege": paar_belege,
            "antworten_sha256": antworten_sha256,
            "statistische_einheit": "Paarmehrheit; keine unabhängigen Hörer- oder Volltitel-Zahlen",
        }
        verdikt["buchbar"] = bool(
            signifikant
            and richtung == "kandidat"
            and verdikt["gueltig"]
            and verdikt["vollstaendig"]
            and not simuliert
            and info["flag"]
        )
        verdikte[block_id] = verdikt
    for block_id, verdikt in verdikte.items():
        luecken = _buchungs_luecken(block_id, verdikte)
        verdikt["buchungs_luecken"] = luecken
        verdikt["buchbar"] = bool(verdikt["buchbar"] and not luecken)
    return plan, schluessel, validitaet, verdikte


def _buchungs_luecken(block_id: str, verdikte: dict[str, dict[str, Any]]) -> list[str]:
    """Strukturelle Gründe gegen eine Buchung — dieselben Regeln wie ``pruefe_hoerbeleg``.

    „Buchbar“ verspricht nur, dass ``flag_freigabe.py`` den Hörbeleg prüfen kann (Gegenprobe,
    Materialunabhängigkeit, Renderbindung an Kanal und Flag). Den exakten Neurender gegen den
    Produktionsvertrag führt erst ``flag_freigabe.py`` aus; eine Gesamtketten- oder Panelfreigabe
    ist auch ein bestandener Hörbeleg nicht.
    """
    from scripts.perzeptive_schranke import materialunabhaengigkeit_luecke, renderbindung_luecke

    if block_id.endswith(SUFFIX_GEGENPROBE):
        return ["Gegenprobe ist Beilage des Hauptblocks, keine eigene Freigabe"]
    verdikt = verdikte[block_id]
    if not verdikt.get("flag"):
        return ["kein Produktionsflag am Hörblock"]
    gp = verdikte.get(block_id + SUFFIX_GEGENPROBE)
    if gp is None:
        return ["Gegenprobe fehlt — Materialunabhängigkeit ist Annahme-Kriterium (D-K3-161)"]
    if not (gp["gueltig"] and gp["vollstaendig"] and not gp["simuliert"]):
        return ["Gegenprobe ungültig, unvollständig oder simuliert"]
    if not (gp["signifikant"] and gp["richtung"] == "kandidat"):
        return ["Gegenprobe nicht signifikant für den Kandidaten"]
    haupt, gegen = list(verdikt["paar_belege"].values()), list(gp["paar_belege"].values())
    luecken = [
        luecke
        for luecke in (
            materialunabhaengigkeit_luecke(haupt, gegen),
            renderbindung_luecke(haupt, gegen, _hoerbeleg_kanal(block_id), flag=verdikt["flag"]),
        )
        if luecke
    ]
    return luecken


def auswerten(ausgang: Path, *, min_anker: float = ANKER_MIN_RICHTIG) -> dict[str, Any]:
    """Wertet über denselben Messkern wie die Annahme-Gates aus und schreibt die Belege."""
    plan, schluessel, validitaet, verdikte = berechne_auswertung(ausgang, min_anker=min_anker)
    simuliert = bool(plan["simuliert"])
    gueltige = sorted(h for h, v in validitaet.items() if v["gueltig"])
    ausgeschlossen = {h: v["grund"] for h, v in validitaet.items() if not v["gueltig"]}
    ergebnis_dir = ausgang / "ergebnis"
    ergebnis_dir.mkdir(exist_ok=True)
    for block_id, verdikt in verdikte.items():
        (ergebnis_dir / f"hoer_verdikt_{block_id}.json").write_text(
            json.dumps(verdikt, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        if verdikt["buchbar"]:
            (ergebnis_dir / f"signoff_entwurf_{block_id}.md").write_text(
                _signoff_entwurf(verdikt, validitaet, ergebnis_dir), encoding="utf-8"
            )

    hoerbelege = _schreibe_hoerbelege(verdikte, ergebnis_dir)

    zusammenfassung = {
        "sitzung_id": plan["sitzung_id"],
        "simuliert": simuliert,
        "hoerbelege": hoerbelege,
        "hoerer": validitaet,
        "gueltige_hoerer": gueltige,
        "ausgeschlossene_hoerer": ausgeschlossen,
        "verdikte": {
            b: {
                k: v[k]
                for k in (
                    "richtung",
                    "siege_kandidat",
                    "siege_bestand",
                    "gleichstaende",
                    "p_wert_vorzeichen_test",
                    "signifikant",
                    "gueltig",
                    "vollstaendig",
                    "buchbar",
                    "buchungs_luecken",
                    "hoerer",
                    "simuliert",
                )
            }
            for b, v in verdikte.items()
        },
        "zurueckgestellt": schluessel["zurueckgestellt"],
        "ausgeschlossen_paare": schluessel["ausgeschlossen"],
    }
    (ergebnis_dir / "ergebnis.json").write_text(
        json.dumps(zusammenfassung, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (ergebnis_dir / "bericht.md").write_text(
        _bericht(plan, schluessel, verdikte, validitaet, ergebnis_dir), encoding="utf-8"
    )
    return zusammenfassung


def _signoff_entwurf(verdikt: dict[str, Any], validitaet: dict[str, Any], ergebnis_dir: Path) -> str:
    beleg = _rel(ergebnis_dir / f"hoerbeleg_{_hoerbeleg_kanal(verdikt['block'])}.json")
    statistik = _rel(ergebnis_dir / f"hoer_verdikt_{verdikt['block']}.json")
    anker = ", ".join(
        f"{h}: {validitaet[h]['anker_richtig']}/{validitaet[h]['anker_beantwortet']}" for h in verdikt["hoerer"]
    )
    return (
        f"# Hör-Sign-off-Entwurf — {verdikt['entscheidung']}\n\n"
        f"- Beleg: `{beleg}` (`{SCHEMA_HOERBELEG}`, Sitzung `{verdikt['sitzung_id']}`, "
        f"Gegenprobe `{verdikt['block']}{SUFFIX_GEGENPROBE}` beigelegt)\n"
        f"- Beschreibende Statistik: `{statistik}` (`{SCHEMA_STATS}`, nicht flag-buchbar)\n"
        f"- Ergebnis: Kandidat {verdikt['siege_kandidat']} : Bestand {verdikt['siege_bestand']} "
        f"(Gleichstände {verdikt['gleichstaende']}, n={verdikt['n_entscheidend']}), p={verdikt['p_wert_vorzeichen_test']}, signifikant\n"
        f"- Hörer: {', '.join(verdikt['hoerer'])}; Anker richtig: {anker}\n"
        "- Verfahren: verblindet, Position ausgewogen, p25-Pegelabgleich, Kontroll-Trials (Anker + identische Paare), "
        "jedes Paar render-gebunden (Modell, Code, Parameter, Flag)\n"
        "- Grenzen: Komponentenbeleg für diese gebundenen Hörpaare — keine Gesamtketten- und keine Panelfreigabe, "
        "kein Mehr-Hörer-Panel, keine Aussage über andere Genres.\n"
        "- Maintainer Sign-off: AUSSTEHEND — vom Hörer nach eigener inhaltlicher Prüfung mit Name und Datum zu ergänzen.\n\n"
        "Buchung (erst nach dem Sign-off; prüft Rohdaten, Gegenprobe und den exakten Neurender jedes Paares):\n\n"
        "```bash\n"
        f".venv_aurik/bin/python -B scripts/flag_freigabe.py --flag {verdikt['flag']} \\\n"
        f"  --verdikt {beleg} --signoff <diese Datei>\n"
        "```\n\n"
        "Commit des Flag-Flips nur mit Gesamtketten-Abnahme (Abnahme-Tier 1, §G15 (copilot-instructions.md)):\n"
        "`--commit --system-abnahme <Beleg>` ergänzen.\n"
    )


def _bericht(
    plan: dict[str, Any],
    schluessel: dict[str, Any],
    verdikte: dict[str, dict[str, Any]],
    validitaet: dict[str, Any],
    ergebnis_dir: Path,
) -> str:
    z = [f"# Hörsitzung {plan['sitzung_id']} — Ergebnis", ""]
    if plan.get("simuliert"):
        z += ["> **SIMULIERTER LAUF — kein Hörbeleg, nicht buchbar.**", ""]
    z += [
        "## Hörer und Gültigkeit",
        "",
        "| Hörer | Anker richtig | Identisch → „=“ | gültig |",
        "| --- | --- | --- | --- |",
    ]
    for h, v in validitaet.items():
        z.append(
            f"| {h} | {v['anker_richtig']}/{v['anker_beantwortet']} | {v['identisch_gleich']}/{v['identisch_beantwortet']} | "
            f"{'ja' if v['gueltig'] else 'NEIN — ' + v['grund']} |"
        )
    z += [
        "",
        "## Entscheidungen",
        "",
        "| Block | Kandidat : Bestand | Gleich | p | Richtung | vollständig | buchbar |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for b, v in verdikte.items():
        z.append(
            f"| {b} | {v['siege_kandidat']} : {v['siege_bestand']} | {v['gleichstaende']} | {v['p_wert_vorzeichen_test']} | "
            f"{v['richtung']} | {'ja' if v['vollstaendig'] else 'nein'} | {'**ja**' if v['buchbar'] else 'nein'} |"
        )
    z += [
        "",
        "Buchbar heißt: signifikant **für den Kandidaten**, gültiger Hörer, vollständig, nicht simuliert, "
        "Produktionsflag im Renderziel, materialunabhängige Gegenprobe ebenfalls signifikant für den Kandidaten "
        f"und jedes Paar render-gebunden. Buchbar ist nur `hoerbeleg_<kanal>.json` (`{SCHEMA_HOERBELEG}`) über "
        "`flag_freigabe.py`, das zusätzlich jedes Paar exakt neu rendert — ein Komponentenbeleg, keine "
        "Gesamtketten- oder Panelfreigabe.",
    ]
    offen = {
        b: v["buchungs_luecken"]
        for b, v in verdikte.items()
        if v["signifikant"]
        and v["richtung"] == "kandidat"
        and v.get("buchungs_luecken")
        and not b.endswith(SUFFIX_GEGENPROBE)  # Beilage des Hauptblocks, keine eigene Lücke
    }
    if offen:
        z += ["", "## Signifikant für den Kandidaten, aber nicht buchbar", ""]
        z += [f"- **{b}**: {'; '.join(luecken)}" for b, luecken in offen.items()]
    if schluessel["zurueckgestellt"]:
        z += ["", "## Zurückgestellt — statistisch nicht entscheidbar (zu wenige Paare)", ""]
        for r in schluessel["zurueckgestellt"]:
            z.append(
                f"- **{r['block']}**: n={r['n_paare']}, {r.get('grund') or ('kleinstmögliches p=' + str(r['p_minimal']) + ' (≥ 0,05)')}. {('Nächster Schritt: ' + r['nachbau']) if r['nachbau'] else ''}"
            )
    if schluessel["ausgeschlossen"]:
        z += ["", "## Ausgeschlossene Paare", ""]
        z += [f"- {a['block']} / {a['paar']}: {a['grund']}" for a in schluessel["ausgeschlossen"]]
    nicht_buchbar = [
        b for b, v in verdikte.items() if not v["buchbar"] and v["signifikant"] and v["richtung"] == "bestand"
    ]
    if nicht_buchbar:
        z += [
            "",
            "## Hinweis",
            "",
            f"Signifikant **für den Bestand**: {', '.join(nicht_buchbar)} — kein Flag-Flip; der Bestandspfad bleibt bestätigt.",
        ]
    return "\n".join(z) + "\n"


# ── Status / CLI ─────────────────────────────────────────────────────────────


def status(ausgang: Path) -> str:
    plan = json.loads((ausgang / "plan.json").read_text(encoding="utf-8"))
    zeilen = [
        f"Sitzung {plan['sitzung_id']}: {plan['n_versuche']} Proben, {plan['n_runden']} Runde(n), ≈ {plan['geschaetzte_minuten']:.0f} min"
        + ("  [SIMULIERT]" if plan.get("simuliert") else "")
    ]
    for p in sorted((ausgang / "antworten").glob("*.jsonl")):
        zeilen.append(f"  Hörer {p.stem}: {len(_lade_antworten(p))}/{plan['n_versuche']} beantwortet")
    return "\n".join(zeilen)


def _neueste_sitzung() -> Path | None:
    if not LAUF_BASIS.is_dir():
        return None
    kandidaten = sorted(
        (p for p in LAUF_BASIS.iterdir() if (p / "plan.json").is_file()), key=lambda p: p.stat().st_mtime
    )
    return kandidaten[-1] if kandidaten else None


def _drucke_plan(r: dict[str, Any]) -> None:
    print(
        f"\nSitzung {r['sitzung_id']} gebaut: {r['n_versuche']} Proben (davon {r['n_kontrollen']} Kontrollen), "
        f"{r['n_runden']} Runde(n), ≈ {r['geschaetzte_minuten']:.0f} Minuten Hörzeit."
    )
    print("Blöcke (Paare):", ", ".join(f"{b}={n}" for b, n in r["bloecke"].items()))
    if r["zurueckgestellt"]:
        print(
            f"\nZurückgestellt (nicht hörbar oder statistisch nicht entscheidbar; Signifikanz braucht ≥ {n_fuer_signifikanz()} Paare):"
        )
        for z in r["zurueckgestellt"]:
            print(
                f"  - {z['block']}: n={z['n_paare']}, {z.get('grund') or 'kleinstmögliches p=' + str(z['p_minimal'])}"
            )
    if r["ausgeschlossen"]:
        print(f"\nAusgeschlossene Paare: {len(r['ausgeschlossen'])} (Gründe im Plan/Bericht)")


def _drucke_ergebnis(erg: dict[str, Any], ausgang: Path) -> None:
    print("\n── Ergebnis ─────────────────────────────────────────")
    if erg["simuliert"]:
        print("SIMULIERTER LAUF — kein Hörbeleg.")
    for h, v in erg["hoerer"].items():
        print(
            f"  Hörer {h}: Anker {v['anker_richtig']}/{v['anker_beantwortet']} — {'gültig' if v['gueltig'] else 'UNGÜLTIG: ' + v['grund']}"
        )
    for b, v in erg["verdikte"].items():
        marke = (
            "BUCHBAR"
            if v["buchbar"]
            else ("signifikant für Bestand" if v["signifikant"] and v["richtung"] == "bestand" else "—")
        )
        print(
            f"  {b:40} Kandidat {v['siege_kandidat']} : Bestand {v['siege_bestand']} (p={v['p_wert_vorzeichen_test']}) {marke}"
        )
    print(f"\nBericht: {_rel(ausgang / 'ergebnis' / 'bericht.md')}")
    buchbar = [b for b, v in erg["verdikte"].items() if v["buchbar"]]
    if buchbar:
        print("Sign-off-Entwürfe liegen bereit (Maintainer-Sign-off AUSSTEHEND) — Buchung erst nach Ihrem Sign-off:")
        for b in buchbar:
            print(f"  {_rel(ausgang / 'ergebnis' / f'signoff_entwurf_{b}.md')}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Unterbrechungsfreie verblindete Hörsitzung")
    sub = ap.add_subparsers(dest="befehl")
    for name in ("bauen", "hoeren", "auswerten", "status", "los"):
        sp = sub.add_parser(name)
        sp.add_argument("--sitzung", type=Path, default=None, help="Sitzungsordner (Standard: neueste bzw. neu)")
        sp.add_argument("--hoerer", default=os.environ.get("USER", "hoerer"))
        sp.add_argument("--proben", type=Path, default=PROBEN)
        sp.add_argument("--seed", type=int, default=SEED)
        sp.add_argument("--runde-min", type=float, default=20.0)
        sp.add_argument("--auch-nicht-entscheidbare", action="store_true")
        sp.add_argument("--min-anker", type=float, default=ANKER_MIN_RICHTIG)
        sp.add_argument("--neu", action="store_true", help="Plan neu bauen (verwirft den alten)")
    rohargs = list(sys.argv[1:] if argv is None else argv)
    if not rohargs or rohargs[0].startswith("-"):
        rohargs = ["los", *rohargs]  # ohne Unterbefehl: bauen (falls nötig) → hören → auswerten
    args = ap.parse_args(rohargs)
    befehl = args.befehl
    ausgang = args.sitzung or _neueste_sitzung() or (LAUF_BASIS / f"sitzung_s{args.seed}")

    def _bauen() -> None:
        r = baue_plan(
            args.proben,
            ausgang,
            seed=args.seed,
            runde_min=args.runde_min,
            mit_nicht_entscheidbaren=args.auch_nicht_entscheidbare,
        )
        _drucke_plan(r)

    if befehl == "status":
        print(status(ausgang))
        return 0
    if befehl == "bauen" or (befehl in ("los", "hoeren") and (args.neu or not (ausgang / "plan.json").is_file())):
        try:
            _bauen()
        except ValueError as exc:
            print(f"\nKeine Sitzung möglich: {exc}", file=sys.stderr)
            print("Nachbau-Hinweise: docs/guides/HOERSITZUNG.md (Zurückgestellte Blöcke).", file=sys.stderr)
            return 2
        if befehl == "bauen":
            return 0
    if befehl in ("los", "hoeren"):
        ergebnis = hoeren(ausgang, args.hoerer)
        if ergebnis["status"] in ("abgebrochen", "player_fehler"):
            return 1 if ergebnis["status"] == "player_fehler" else 0
        if befehl == "hoeren":
            return 0
    erg = auswerten(ausgang, min_anker=args.min_anker)
    _drucke_ergebnis(erg, ausgang)
    return 0


if __name__ == "__main__":
    sys.exit(main())
