# Declip-Sign-off-Runbook — Musik-Declip-Kopf (§4, menschlich)

> **Zweck:** Der Mensch bekommt den EIN-Befehl-Weg von den erzeugten Hörpaaren
> bis zum Flag-Flip (oder zur Ablehnung). Nichts hier flippt ohne Sign-off —
> `flag_freigabe.py` ist fail-closed (verifiziert 2026-11-14, siehe unten).
> Stand: 2026-12-17 (gebundener Weg seit 10.15.3). Quellen: `docs/reports/current/2026-11-14_hoerpaket_declip_evidenz.md`,
> Handover-Punkte 17–19/23.

## 0. Historische Komponentenbefunde, keine Gesamtfreigabe

| Beleg | Ergebnis |
| --- | --- |
| Leak-freier Produktions-Gate-Lauf, 10 MUSDB-Titel 61–90 (nie im Training) | **4/10 besser, 0/10 schlechter** über JND — Never-worsen ✓ |
| k398-Gegenmaterial leave-one-out | **3/3 besser** (Boogie +15,6 dB SDR) |
| **k398-ΔSDR-Gate NEUMESSUNG 2026-11-17** | **BESTANDEN** (Träumer −13,722 → −12,916 dB; Boogie/Jets never-worse; pchip-nw ✓, harmonik ✓) — kein Ersatz für DRT-8 und Hörabnahme |
| Produktionspfad-Erreichbarkeit | 6/6 Skip-Schichten gefixt; Probe v11: Phase läuft, Flag-Wirkung delta 1,86 |
| Hörpaket | 3 blinde A/B-Paare, 10 s, 48 kHz, p25-Pegelmatching (rel. Delta 0,00 %), Schlüssel getrennt — nur Diagnose, auch nach erneutem Rendern mit `erstelle_aspade_hoerpaare.py` |

Kontrolle mit vier Sekunden ab 60 s des ersten Vertrags-Clippingtitels
(48 kHz, CPU, Originalpegel): 977 Clips, aber weder `aspade_class_used`
noch `musik_kopf_used`, maximale PCM-Differenz 0. Kein gültiger Flag-Vergleich
für dieses Fenster. `aspade_used` allein gehört zum unabhängigen ONNX-Zweig.
Der gebundene Render prüft Phase 07 auf der vollständigen Monoquelle,
nicht die UV3-/Denker-Gesamtkette. DRT-8, Holdout und Schutz sauberer
Kontrollregionen bleiben eigenständige Voraussetzungen.

## 1. Gebundenes Hörpaket erzeugen (seit 10.15.3 Pflicht)

Das alte 3-Paar-Paket (`declip_produktionspfad/`, `aurik.hoerpaare/1`) ist eine
Komponentenprobe ohne Renderbeleg — es ist **nicht buchbar** und strukturell
nicht signifikant (3 Paare ⇒ kleinstmögliches p = 0,25). Buchbar ist nur ein
render-gebundener Block (`aurik.hearing_render/1` je Paar: Datei-/PCM-Hash,
Quell-Hash, Renderziel mit Modell, Code und Flag `use_aspade_declipper`) plus eine
Gegenprobe auf fremdem Material (Spec 07 §8.8). Vorab zwei getrennte Ordner
`haupt/` und `gegen/` mit je genau sechs geprüften Clipping-Volltiteln
bereitstellen. Vertragsreferenzen in der Hauptprobe berücksichtigen;
Trainingsüberschneidungen und verschiedene Fassungen desselben Titels
vorab ausschließen. Die Hash-Prüfung erkennt identisches PCM, keine Cover
oder anderen Schadensfassungen desselben Songs.

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
export AURIK_FORCE_CPU=1 AURIK_MODEL_DOWNLOAD=0
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden declip \
  --ausgang study_stimuli/hoerproben/declip_gebunden --anzahl 6 --dateien haupt/*.wav
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden declip --gegenprobe \
  --ausgang study_stimuli/hoerproben/declip_gebunden --anzahl 6 --dateien gegen/*.wav
```

Der zweite Aufruf filtert bereits belegte Titel aus und bricht ab, wenn
Haupt- und Gegenprobe gemeinsames Material hätten. Ändert sich der Produktionspfad
(Phase, Modell, Code), schlägt der Neurender-Check beim Buchen fehl ⇒ Block neu
erzeugen (D-K3-159-Lehre: Hörpakete sind code-/modellgebunden, jetzt maschinell
statt per `code_rev`-Vergleich).

## 2. Blind hören + Urteil

```bash
.venv_aurik/bin/python -B scripts/hoersitzung.py --hoerer NAME \
  --sitzung output_audio/hoersitzung/declip_gebunden \
  --proben study_stimuli/hoerproben/declip_gebunden
```

Die Sitzung prüft je Paar den Renderbeleg (defekter Beleg ⇒ nur dieses Paar
ausgeschlossen) und wertet verblindet aus. `hoer_verdikt_*.json`
(`aurik.ab_stats/2`) ist beschreibende Statistik; buchbar ist allein
`output_audio/hoersitzung/declip_gebunden/ergebnis/hoerbeleg_declip.json`
(`aurik.hoerbeleg/1`). Fehlt eine Voraussetzung
(Gegenprobe, Renderbindung, Signifikanz), nennt das Verdikt die
`buchungs_luecken`, und es entsteht kein Sign-off-Entwurf (siehe `HOERSITZUNG.md`).

**Ablehnung (nicht signifikant oder nicht buchbar):** kein Flip —
`flag_freigabe.py` bricht mit `ABBRUCH: Verdikt nicht buchbar` ab (Exit 2), das
Flag bleibt AUS.

## 3. Sign-off buchen (nur bei signifikantem, buchbarem Vorteil)

```bash
# Trockenlauf: prüft Hörbeleg, Neurender und Register, ändert nichts.
.venv_aurik/bin/python -B scripts/flag_freigabe.py \
  --flag use_aspade_declipper \
  --verdikt output_audio/hoersitzung/declip_gebunden/ergebnis/hoerbeleg_declip.json \
  --signoff docs/reports/current/<datum>_declip_hoer_signoff.md
# Buchung: zusätzlich --commit und der Beleg der Gesamtketten-Abnahme.
.venv_aurik/bin/python -B scripts/flag_freigabe.py \
  --flag use_aspade_declipper \
  --verdikt output_audio/hoersitzung/declip_gebunden/ergebnis/hoerbeleg_declip.json \
  --signoff docs/reports/current/<datum>_declip_hoer_signoff.md \
  --commit --system-abnahme <beleg-der-gesamtketten-abnahme>
# Danach nur die geänderten Dateien gezielt stagen (kein `git add -A`):
git status --short
```

## 4. Rollback (falls das Ohr später kippt)

```bash
# Flag in backend/core/music_model_flags.py zurück auf False,
# Register-Zeile D-K4-1 wieder auf offen, Tests zurück, committen.
```

## 5. Fail-closed-Beweis (2026-11-14, durchgeführt)

- Nicht-signifikanter Test-Verdikt (`signifikant=False`) ⇒ `ABBRUCH: Verdikt
  nicht buchbar`, Exit 2, `backend/core/music_model_flags.py` byte-identisch.
- Fehlende Verdikt-Datei ⇒ Exit 2.
- `tests/unit/test_flag_freigabe.py`: 7/7 grün.
- Hörpaket-Vollständigkeit: 6 WAVs (48 kHz, 10 s, mono), `manifest.json`
  (`aurik.hoerpaare/1`, 3 Paare, Seed 42), `schluessel.json` vorhanden.
