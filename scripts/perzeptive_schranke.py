#!/usr/bin/env python3
"""perzeptive_schranke — EINE Implementierung der perzeptiven Annahme-Schranke.

Zielformel-Verdrahtungs-Vertrag (2026-12-08, D-K3-154, Hörordnung §7):
Defekt-Energie-Metriken (q_median, never_worsen_anteil, SDR, HNR,
musik_mos, defektlast …) sind **Zeugen, nie Entscheider**. Ein Kanal bzw.
ein Kandidat ist nur annahmefähig, wenn ein gültiger Blind-Paar-Hörbefund
vorliegt — Restauriert ≥ Schaden, Richtung Kandidat, entscheidungsreif
(n ≥ 6) und signifikant.

Beleg-Schema ``aurik.hoerbeleg/1``:

    {"kanal": str, "n": int, "kandidat": int, "bestand": int,
     "signifikant": bool, "richtung": "kandidat"|"bestand"|"unentschieden",
     "gegenprobe": {"n": int, "kandidat": int, "bestand": int,
                     "signifikant": bool, "richtung": str} | null}

Die Gegenprobe ist **Pflicht** (Zielformel-Verdrahtungs-Vertrag 2026-12-08,
Punkt 5, D-K3-161): Materialunabhängigkeit (fremder Song) ist
Annahme-Kriterium — ein Beleg ohne Gegenprobe kann nicht bestehen.

Ein Beleg muss außerdem seine Sitzungs-Rohdaten binden: Plan, versiegelte
Zuordnung, Quell- und Wiedergabe-Audios sowie Antwortprotokolle. Die Statistik
wird daraus neu berechnet. Alte, allein deklarative Belege bleiben unbewiesen.
Das belegt diese Hörpaare, nicht automatisch Modellgewichte oder ein Hörpanel.

EIN Ort (Layout-EINE-Quelle, §G9 (copilot-instructions.md)): alle
Annahme-Gates (Declip, BigVGAN-D3, Cantus, M9) rufen ``pruefe_hoerbeleg``.
Auch der Witness-Kopf importiert diese Funktion, keine Kopie der Prüflogik.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from scripts.beleg_identity import HearingRenderSpec

logger = logging.getLogger(__name__)

HOERBELEG_SCHEMA = "aurik.hoerbeleg/1"
MIN_PAARE = 6  # kleinste Paarzahl, bei der der Vorzeichentest signifikant werden kann (hoersitzung.n_fuer_signifikanz)

# Teacher-Lesefenster (plugins/musik_mos_plugin.py::estimate_mos): 32768 Samples
# = 0,68 s @ 48 kHz — Basis des titelweiten Fenster-Medians (mos_volltitel_median).
MOS_FENSTER = 2048 * 16

MIN_VOLLTITEL = 3  # Mess-Material-Konsistenz (Hörordnung §6): drei Vertrags-Referenz-Titel
VOLLTITEL_SR = 48000


def mos_volltitel_median(welle: np.ndarray, sr: int = 48000) -> float | None:
    """Volltitel-Aggregat des musik_mos-Teachers: Median über 0,68-s-Fenster.

    Der zertifizierte Teacher (Spearman 0,95) liest je Aufruf nur die ersten
    ``MOS_FENSTER`` Samples (`plugins/musik_mos_plugin.py::estimate_mos`) — ein
    Einzelaufruf auf einem Volltitel misst nur den Titelanfang. Fenster-Median
    (Hop 0,34 s) macht die DRT-8-Arm-Messung (Zielformel-Verdrahtungs-Vertrag
    2026-12-08, Punkt 4) titelweit, deterministisch (§G5 (copilot-instructions.md)),
    ohne den Teacher zu verändern (Befund 2026-12-09, Review D-K3-161-REST).
    ``None`` bei Ladefehler/leeren Ergebnissen (§V6 (copilot-instructions.md)).
    """
    w = np.asarray(welle, dtype=np.float32)
    if w.ndim == 2:
        w = w.mean(axis=0)
    try:
        from plugins.musik_mos_plugin import get_musik_mos

        teacher = get_musik_mos()
    except Exception as exc:  # §V6 (copilot-instructions.md): dokumentierter Ersatzpfad
        logger.warning(
            "§V6 (copilot-instructions.md): musik_mos-Teacher nicht ladbar (%s) — Volltitel-Arm läuft ohne mos (None)",
            exc,
        )
        return None
    if len(w) <= MOS_FENSTER:
        try:
            return float(teacher.estimate_mos(w, sr).mos)
        except Exception as exc:
            logger.warning("§V6 (copilot-instructions.md): Teacher-Inferenz fehlgeschlagen (%s)", exc)
            return None
    werte: list[float] = []
    hop = MOS_FENSTER // 2
    for s in range(0, len(w) - MOS_FENSTER + 1, hop):
        try:
            werte.append(float(teacher.estimate_mos(w[s : s + MOS_FENSTER], sr).mos))
        except Exception as exc:
            logger.warning("§V6 (copilot-instructions.md): Teacher-Fenster übersprungen (%s)", exc)
    return float(np.median(werte)) if werte else None


def materialunabhaengigkeit_luecke(haupt_paare: Iterable[dict], gegen_paare: Iterable[dict]) -> str | None:
    """Grund, warum Haupt- und Gegenprobe nicht materialunabhängig sind, sonst ``None`` (D-K3-161)."""
    haupt, gegen = list(haupt_paare), list(gegen_paare)
    titel = {p.get("titel") for p in haupt}
    gp_titel = {p.get("titel") for p in gegen}
    if not titel or not gp_titel or not all(isinstance(t, str) and t.strip() for t in titel | gp_titel):
        return "Materialnachweis fehlt: Titelkennungen sind leer"
    if titel & gp_titel:
        return "Gegenprobe nicht materialunabhängig: gleiche Titel"
    pcm = {p.get(k) for p in haupt for k in ("pcm_sha256_bestand", "pcm_sha256_kandidat")}
    gp_pcm = {p.get(k) for p in gegen for k in ("pcm_sha256_bestand", "pcm_sha256_kandidat")}
    if None in pcm | gp_pcm:
        return "Materialnachweis fehlt: PCM-Kennung eines Paares fehlt"
    if pcm & gp_pcm:
        return "Gegenprobe nicht materialunabhängig: identisches Audio"
    return None


def renderbindung_luecke(
    haupt_paare: Iterable[dict], gegen_paare: Iterable[dict], kanal: str, *, flag: str | None = None
) -> str | None:
    """Grund, warum die Paare nicht vollständig render-gebunden sind, sonst ``None``.

    Prüft nur die Belegstruktur (jedes Paar trägt ein Renderziel desselben Kanals, beide Arme
    dasselbe Ziel, unabhängige Renderquellen). Den exakten Neurender prüft ``pruefe_hoerbeleg``
    mit ``render_spec``; diese Funktion ersetzt ihn nicht.
    """
    ziele: list[dict] = []
    source_sets: list[set[str]] = []
    for arm in (haupt_paare, gegen_paare):
        source_ids: set[str] = set()
        for pair in arm:
            evidence = pair.get("render_evidence")
            if not isinstance(evidence, dict):
                return "Modell-/Renderbindung fehlt; Alt-WAVs sind keine Modellfreigabe"
            target = evidence.get("target")
            if not isinstance(target, dict) or target.get("channel") != kanal:
                return "Renderziel gehört nicht zum angefragten Kanal"
            if flag is not None and (target.get("parameters") or {}).get("flag") != flag:
                return f"Renderziel trägt nicht das Flag {flag}"
            if ziele and target != ziele[0]:
                return "Haupt- und Gegenprobe stammen aus verschiedenen Renderzielen"
            ziele.append(target)
            source = evidence.get("source")
            source_id = source.get("pcm_sha256") if isinstance(source, dict) else None
            if not isinstance(source_id, str):
                return "Renderquelle ohne PCM-Kennung"
            if source_id in source_ids:
                return "Mehrere Render derselben Quelle sind keine unabhängigen Hörpaare"
            source_ids.add(source_id)
        source_sets.append(source_ids)
    if source_sets[0] & source_sets[1]:
        return "Gegenprobe nicht materialunabhängig: dieselbe Renderquelle"
    return None


def pruefe_hoerbeleg(
    beleg: Path | None,
    kanal: str,
    min_n: int = MIN_PAARE,
    *,
    render_spec: HearingRenderSpec | None = None,
) -> tuple[bool, str]:
    """Perzeptive Schranke der Annahme (Zielformel-Verdrahtungs-Vertrag 2026-12-08).

    Liefert ``(bestanden, status)``: ein gültiger ``aurik.hoerbeleg/1``-Beleg
    für ``kanal`` mit n ≥ ``min_n``, Signifikanz und Richtung „kandidat“ —
    sonst ein falsches Tupel mit sprechendem Grund (fail-closed,
    §V6 (copilot-instructions.md)).
    """
    if type(min_n) is not int or min_n < MIN_PAARE:
        raise ValueError(f"min_n darf den Mindestumfang {MIN_PAARE} nicht unterschreiten")
    if beleg is None:
        return False, "fehlt — Annahme erfordert Blind-Paar-Hörbefund (§4)"
    if not beleg.is_file():
        return False, f"nicht lesbar: {beleg}"
    try:
        daten = json.loads(beleg.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return False, f"Beleg ungueltig: {exc}"
    if not isinstance(daten, dict):
        return False, "Beleg kein Objekt (aurik.hoerbeleg/1)"
    if daten.get("kanal") != kanal:
        return False, f"Kanal {daten.get('kanal')!r} != {kanal!r}"
    n = daten.get("n")
    if type(n) is not int or n < min_n:
        return False, f"nicht entscheidungsreif (n={n!r}, < {min_n})"
    if daten.get("signifikant") is not True:
        return False, "nicht signifikant"
    if daten.get("richtung") != "kandidat":
        return False, f"Richtung {daten.get('richtung')!r} != 'kandidat'"
    gegenprobe = daten.get("gegenprobe")
    if not isinstance(gegenprobe, dict):
        return (
            False,
            "Gegenprobe fehlt — Materialunabhängigkeit ist Annahme-Kriterium (Zielformel-Vertrag 2026-12-08, D-K3-161)",
        )
    gp_n = gegenprobe.get("n")
    if type(gp_n) is not int or gp_n < min_n:
        return False, f"Gegenprobe nicht entscheidungsreif (n={gp_n!r}, < {min_n})"
    if gegenprobe.get("signifikant") is not True:
        return False, "Gegenprobe nicht signifikant"
    if gegenprobe.get("richtung") != "kandidat":
        return False, f"Gegenprobe Richtung {gegenprobe.get('richtung')!r} != 'kandidat'"
    from scripts.hoersitzung import ALPHA, berechne_auswertung, hoerbeleg_fuer_block, vorzeichentest_p

    for name, arm in (("Hauptprobe", daten), ("Gegenprobe", gegenprobe)):
        k, b = arm.get("kandidat"), arm.get("bestand")
        if type(k) is not int or type(b) is not int or min(k, b) < 0 or k + b != arm["n"]:
            return False, f"{name}: widersprüchliche Stimmenzahlen"
        if k <= b or vorzeichentest_p(k, arm["n"]) >= ALPHA:
            return False, f"{name}: Signifikanz/Richtung nicht durch Stimmen belegt"
        if arm.get("simuliert") is not False or arm.get("gueltig") is not True or arm.get("vollstaendig") is not True:
            return False, f"{name}: simuliert, ungültig, unvollständig oder ohne Gültigkeitsbeleg"
    if daten.get("schema") != HOERBELEG_SCHEMA or daten.get("quelle_sitzung") != "..":
        return False, "Schema oder Bindung an Sitzungs-Rohdaten fehlt"
    try:
        _, _, _, verdikte = berechne_auswertung((beleg.parent / "..").resolve())
        block = daten.get("block")
        if not isinstance(block, str) or block not in verdikte:
            return False, "Hörblock fehlt in den Sitzungs-Rohdaten"
        erwartet = hoerbeleg_fuer_block(block, verdikte)
        for key, value in erwartet.items():
            if daten.get(key) != value:
                return False, f"Beleg widerspricht neu berechneter Rohdaten-Auswertung: {key}"
        if erwartet["kanal"] != kanal:
            return False, "Sitzungsblock gehört nicht zum angefragten Kanal"
        haupt_paare = list(daten["paar_belege"].values())
        gegen_paare = list(gegenprobe["paar_belege"].values())
        luecke = materialunabhaengigkeit_luecke(haupt_paare, gegen_paare)
        if luecke:
            return False, luecke
        if render_spec is not None:
            from scripts.beleg_identity import check_hearing_render
            from scripts.hoersitzung import ROOT, _pfad

            if render_spec.channel != kanal:
                return False, "Renderziel gehört nicht zum angefragten Kanal"
            luecke = renderbindung_luecke(haupt_paare, gegen_paare, kanal)
            if luecke:
                return False, luecke
            for pair in (*haupt_paare, *gegen_paare):
                check_hearing_render(
                    pair["render_evidence"],
                    _pfad(pair["bestand_path"], ROOT),
                    _pfad(pair["kandidat_path"], ROOT),
                    render_spec,
                )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logger.warning("Hörbeleg-Rohdaten nicht nachprüfbar: %s", exc)
        return False, f"Hörbeleg-Rohdaten nicht nachprüfbar: {exc}"
    scope = (
        "Modell-/Code-/Parameterbindung und exakter Neurender bestanden; keine Gesamtketten- oder Panelfreigabe"
        if render_spec is not None
        else "keine Modell- oder Panelfreigabe"
    )
    return True, (
        f"bestanden für gebundene Hörpaare: n={n}, kandidat/bestand={daten['kandidat']}/{daten['bestand']} "
        f"(inkl. Gegenprobe; {scope})"
    )


def pruefe_volltitel(
    paare: Path | None,
    verarbeite: Callable[[np.ndarray, int], np.ndarray | None],
    sr: int = VOLLTITEL_SR,
    min_titel: int = MIN_VOLLTITEL,
) -> tuple[bool, str]:
    """Volltitel-gepaarte Messung (DRT-8, Zielformel-Verdrahtungs-Vertrag Punkt 4, D-K3-161).

    ``paare`` ist eine JSONL-Datei mit Zeilen ``{"titel", "schaden", "clean"}``
    (Pfade zu GANZEN Titeln, keine Feuer-Regionen-Stichprobe). ``verarbeite`` ist
    der echte Produktionsschritt des Kandidaten (mono float32 → mono float32).
    Bestanden ⇔ ≥ ``min_titel`` Titel UND medianer musik_mos-Gewinn
    (Ausgang(schaden) − schaden, Fenster-Median ``mos_volltitel_median``) ≥ JND
    UND Clean-Never-worsen auf JEDEM Titel (Ausgang(clean) − clean ≥ −JND).
    Fail-closed ohne Paare, bei Ladefehler oder fehlendem Teacher
    (§V6 (copilot-instructions.md)); ein Befund ist Zeuge, kein Flag-Flip.
    """
    if paare is None:
        return False, "fehlt — Annahme erfordert Volltitel-gepaarte Messung (--volltitel-paare, DRT-8)"
    if not paare.is_file():
        return False, f"Volltitel-Paare nicht lesbar: {paare}"
    from backend.core.dsp.wohlklang_zeuge import JND_TOLERANZ

    try:
        import librosa

        zeilen = [json.loads(z) for z in paare.read_text(encoding="utf-8").splitlines() if z.strip()]
        if len(zeilen) < min_titel:
            return False, f"nicht entscheidungsreif ({len(zeilen)} Titel, < {min_titel})"
        gewinne: list[float] = []
        clean_deltas: list[float] = []
        for zeile in zeilen:
            schaden = np.nan_to_num(librosa.load(zeile["schaden"], sr=sr, mono=True)[0]).astype(np.float32)
            clean = np.nan_to_num(librosa.load(zeile["clean"], sr=sr, mono=True)[0]).astype(np.float32)
            out_s = verarbeite(schaden, sr)
            out_c = verarbeite(clean, sr)
            if out_s is None or out_c is None:
                return False, f"Kandidat nicht angewandt auf {zeile.get('titel')!r}"
            mos = [mos_volltitel_median(w, sr) for w in (schaden, np.nan_to_num(out_s), clean, np.nan_to_num(out_c))]
            if any(m is None for m in mos):
                return False, f"musik_mos-Teacher ohne Wert auf {zeile.get('titel')!r}"
            gewinne.append(float(mos[1]) - float(mos[0]))  # type: ignore[arg-type]
            clean_deltas.append(float(mos[3]) - float(mos[2]))  # type: ignore[arg-type]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        logger.warning("§V6 (copilot-instructions.md): Volltitel-Messung nicht möglich (%s)", exc)
        return False, f"Volltitel-Messung nicht möglich: {exc}"
    median_gewinn = float(np.median(gewinne))
    min_clean = float(min(clean_deltas))
    if median_gewinn < JND_TOLERANZ:
        return False, f"medianer Gewinn {median_gewinn:+.4f} < JND {JND_TOLERANZ}"
    if min_clean < -JND_TOLERANZ:
        return False, f"Clean-Never-worsen verletzt (min {min_clean:+.4f} < -{JND_TOLERANZ})"
    return True, f"bestanden: {len(gewinne)} Titel, medianer Gewinn {median_gewinn:+.4f}, min Clean {min_clean:+.4f}"
