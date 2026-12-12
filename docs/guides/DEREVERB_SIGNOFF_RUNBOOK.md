# DEREVERB_SIGNOFF_RUNBOOK — Defekt-spezifisches §4-Verfahren (Disziplin: Dereverb/Nachhall)

> **Zweck:** Defekt-spezifisches Sign-off-Runbook für die GESICHERT-Disziplin Dereverb
> (Paritäts-Regel 2, `.github/WETTBEWERBS_PARITAET.md` Z. 72). Das generische Verfahren ist
> `docs/guides/GO_NO_GO_DECISION_PROTOCOL.md` (beratend); dieses Runbook ergänzt es um die
> Dereverb-spezifischen Hörpaare, Kriterien und Evidenz-Bezüge.
> Stand: 2026-12-12.

## 1. Ausgangslage (belegt)

- WPE-DSP aktiv; SGMSE+-Musik abgelehnt (K0-B NO-GO).
- **Sinn-Beweis-Rezept `raum` (Kriterium a):** 6/10 besser, ΔDefektlast-Mittel −0,346,
  ΔMOS-Mittel +0,639, 0 Überrestaurationen.
- Belege: `docs/reports/current/2026-11-18_sinn_beweis_15_rezepte.md` +
  `data/schadens_proben_raum10/bewertung.json` (maschinell gegen Einzeltitel geprüft).
- Offener Schritt laut Paritäts-Zeile: „Hör-/RX-Vergleichshörtest als Bestätigung; danach
  Kandidat-Bewertung".

## 2. Dereverb-spezifische Hörpaare

| Paar-Klasse | A-Seite | B-Seite | Frage an die Hör-Instanz |
|---|---|---|---|
| `raum` (Kern) | Original mit Nachhall | Aurik-WPE-Ausgabe | „Welche Fassung klingt näher am Wohlklang (Klarheit/Präsenz, ohne Hall-Verlust-Artifakte)?" |
| `raum_erhalt` (Never-worsen-Kontrolle) | Aurik-Ausgabe | Aurik-Ausgabe mit künstlich zugemischtem Hall | „Wird eine erkennbare Verschlechterung erzeugt (Pumpen/Metallik)?" — muss gegen Aurik entscheiden |
| `raum_rx` (extern, optional) | Aurik-Ausgabe | RX-De-reverb-Referenzausgabe | „Welche ist für das menschliche Gehör besser?" — nur mit beschaffter RX-Referenz (Lizenzpflicht) |

Anforderungen (aus GO_NO_GO-Protokoll + D-K3-151-Lehre):
- **Pegel-gematcht** (beide Seiten Ziel-RMS 0,15, Peak-Deckel 0,95 — Generator-Formel
  `scripts/erstelle_witness_kopf_hoerproben.py`).
- **Blind, gepaart, ABX/2AFC-Protokoll**, Richtungs-Blockung mit **material-fremder
  Gegenprobe** (Muster: §4-Sitzung 1a2d58637244: 21 Gegenprobe-Paare, Richtung
  materialunabhängig).
- Mindestumfang: n≥10 Titel je Paar-Klasse; jeder Titel als eigenes Paar.

## 3. GO/NO-GO-Kriterien

- **GO (Bestätigung GESICHERT):** `raum`-Richtung ≥ 6/10 für Aurik UND
  `raum_erhalt`-Never-worsen 10/10 (0 Überrestaurationen) UND 0 kritische Artifakt-Meldungen
  im Protokoll.
- **NO-GO (Rückstufung auf LUECKE):** Richtung < 6/10 ODER irgendeine Überrestauration
  ODER hörbare Metallik-/Pump-Artefakte in der Mehrheit der Titel.
- **INCONCLUSIVE:** Hör-Instanz kann nicht entscheiden (Pegel-Drift, Ermüdung) → Sitzung
  wiederholen, nie als GO werten.

## 4. Ablauf einer §4-Sitzung

1. **Vorbereitung:** Paare nach §2 erzeugen (deterministischer Generator, gleiche
   Pegel-Formel), Titel-Liste einfrieren, Belegpfad unter `docs/reports/current/` notieren.
2. **Kalibrierung:** 4 Anker-Paare mit bekannter Richtung (Muster Sitzung 2026-12-08);
   Hör-Instanz muss 4/4 treffen, sonst Abbruch.
3. **Block-Runde:** blinde, randomisierte, pegel-gematchte Paare; Richtung + Sicherheit
   je Urteil festhalten (`hoer_verdikt_*.json`).
4. **Gegenprobe:** ≥ 20 % fremdes Material; Richtung muss übereinstimmen.
5. **Auswertung:** Zählung nach §3-Kriterien; Beleg in `docs/reports/current/` ablegen;
   Paritäts-Zeile + Register buchen (Statuswechsel nur durch den Manager nach Beleg).

## 5. Evidenz-Bezüge

- `docs/reports/current/2026-11-18_sinn_beweis_15_rezepte.md`
- `data/schadens_proben_raum10/bewertung.json`
- `docs/guides/GO_NO_GO_DECISION_PROTOCOL.md` (generisches Verfahren, normativ ergänzend)
- `.github/WETTBEWERBS_PARITAET.md` Z. 72 (Disziplin-Zeile Dereverb)
