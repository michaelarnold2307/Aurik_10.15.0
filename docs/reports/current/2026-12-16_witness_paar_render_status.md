# Witness-Paar-Render-Status — 2026-12-16

## Status: NICHT ausgeführt — Execution-Blocker (keine Shell im Laufzeit-Kontext)

**Kernbefund:** Diese Runde lieferte dem Worker **kein Ausführungs-Werkzeug**
(kein `bash`/`run`/`execute`/Terminal). Die gesamte Aufgabe (D-K3-151/D-K3-183/
D-K3-114…148 Witness-Paare, D-K4-1 Declip-Paket) erfordert das **Ausführen von
Python-Render-Skripten** (resample_poly, powr_dither, Aspade/PCHIP-Declipper,
Gesundheits-Gate). Lesen/Editieren allein kann keine WAVs rendern und keinen
Gesundheits-Check laufen lassen. Die Zusage im Auftrag („volle Edit-/Shell-Werkzeuge“)
trifft auf das tatsächliche Toolset dieser Runde **nicht** zu — derselbe Blocker wie
beim ersten Anlauf.

**Was verifiziert wurde (ohne Ausführung):** Die Generator-Reparaturen aus der
Aufgabenbeschreibung sind **im Code bestätigt**:

- `scripts/erstelle_witness_kopf_hoerproben.py::_lade_mono` lädt über `soundfile`
  `dtype="float32"` (kein int16→float32-Rechtecksignal mehr), resampled mit
  `resample_poly` auf 48 kHz, D-K3-180-Ladebug behoben.
- `_schreibe_wav` nutzt `backend.core.dsp.powr_dither.quantize_to_int` (§V5) —
  kein nacktes `astype(np.int16)`.
- `scripts/pruefe_stimuli_gesundheit.py` erkennt die Rechteck-/Plateau-Signatur
  und ist fail-closed.

**Diese Reparaturen sind NICHT durch einen frischen Render-Lauf bestätigt** —
eine Gesundheits-Gate-Bestätigung („grün“) über allen neuen Paaren kann ohne
Ausführung nicht erbracht werden und wird hier **nicht behauptet**.

---

## Je-Kanal-Tabelle (SOLL-Ziel — noch zu rendern)

| # | Kanal (flag `use_witness_kopf_*`) | Ziel-Paare | Wirksam | Gesundheit | Pfad |
| --- | --- | ---: | ---: | --- | --- |
| 1 | groove_echo | 6 | — | — | `study_stimuli/hoerproben/witness_kopf/groove_echo/` |
| 2 | tape_head_level_dip | 6 | — | — | `…/tape_head_level_dip/` |
| 3 | clicks | 6 | — | — | `…/clicks/` |
| 4 | compression_artifacts | 6 | — | — | `…/compression_artifacts/` |
| 5 | tape_head_clog | 6 | — | — | `…/tape_head_clog/` |
| 6 | phase_rotation | 6 | — | — | `…/phase_rotation/` |
| 7 | sibilance | 6 | — | — | `…/sibilance/` |
| 8 | transport_bump | 6 | — | — | `…/transport_bump/` |
| 9 | hum | 6 | — | — | `…/hum/` |
| 10 | wow | 6 | — | — | `…/wow/` |
| 11 | sticky_shed_residue | 6 | — | — | `…/sticky_shed_residue/` |
| 12 | dynamic_compression_excess | 6 | — | — | `…/dynamic_compression_excess/` |
| 13 | dropouts | 6 | — | — | `…/dropouts/` |
| 14 | dropout_oxide | 6 | — | — | `…/dropout_oxide/` |
| 15 | dropout_head_contact | 6 | — | — | `…/dropout_head_contact/` |
| 16 | tape_splice_artifact | 6 | — | — | `…/tape_splice_artifact/` |
| 17 | jitter_artifacts | 6 | — | — | `…/jitter_artifacts/` |

> Hinweis: `KANAELE` im Generator umfasst **17** Klassen (inkl. `jitter_artifacts`).
> Die Aufgabenliste nennt **16** Witness-Kanäle (D-K3-114…148) plus den retrain-belegten
> Satz (wow/hum/jitter_artifacts/tape_head_level_dip/transport_bump/dropouts, E-Ratio ≥ 0,5).
> Der Generator behandelt alle 17 identisch — es gibt keinen Grund, `jitter_artifacts`
> auszulassen; es zählt als 18. Kanal des KANAELE-Sets.

## D-K4-1 Declip-Paket

**Ist:** `study_stimuli/hoerproben/declip_produktionspfad/` = **3 Paare** (Elke Best Boogie
Woogie Mama, Elke Best Träumer, Elke and The Jets Me I'm So Beautiful), `manifest.json`
`"paare": 3`.

**Soll:** 6 Paare („Plan Welle A“). Benötigt 3 weitere `* (clipping).wav`-Quell-Titel.

## Fehlende Voll-Song-Quellen (je Kanal — im Generator identifizierbar)

Offen bis zum Render-Lauf: welche Kanäle „0 wirksame Paare: Voll-Song-Quellen fehlen“
melden (vgl. D-K3-115/118/122/123). Ursachenlage ist bekannt und dokumentiert:

- `VOLL_SONG_BASE = ~/Musik/schadens_proben_k398` enthält seit 2026-12-13 die
  Voll-Songs der k398-Regionen; pro Kanal existieren `RECEPT_BASE =
  ~/Musik/schadens_proben_k398_rezepte` (`REZEPT_SUCHE`) als Fallback.
- Der Generator fällt bei fehlenden/überlappenden Offsets bereits deterministisch
  auf den Ausschnitt-/Trigger-Suchmodus zurück (`_defekt_quelle = "trigger_suche"`).

Konkrete Lücken je Kanal lassen sich erst **nach** dem ersten Render-Lauf aus dem
`docs/reports/current/<datum>_hoerproben_witness_kopf.json` (`gesamt["klassen"][k]["paare"]`)
und dem `manifest.jsonl` je Kanal ablesen. Hier nicht vorweggenommen (kein erfundener Beleg).

---

## Ausführbarer Lauf (sofort bei Execution-fähiger Runde)

Alle Befehle CPU-only, Determinismus Seed 42, §G5. Große Läufe `nice +10` / `setsid`-verpackt
(24-h-Session-Limit). Venv: `.venv_aurik`.

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"

# ── (5) D-K4-1: 3 neue Clipping-Quellen (Plan Welle A) aus k398-Clean-Quellen ──
.venv_aurik/bin/python -B scripts/erstelle_schadens_proben.py \
  --verzeichnis /home/michael/Musik/k398_quellen \
  --ausgang /home/michael/Musik/schadens_proben_ganz \
  --rezepte clipping --nur-schaden --songs 3 --seed 42

# ── (5) D-K4-1: Declip-Paket auf 6 Paare (Produktionspfad Flag-AUS vs. Flag-AN) ──
AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B scripts/erstelle_aspade_hoerpaare.py \
  --produktionspfad \
  --ausgang study_stimuli/hoerproben/declip_produktionspfad --seed 42

# ── (2) 16 Witness-Kanäle, gesunde Paare (je Kanal einzeln, nice) ──
for k in groove_echo tape_head_level_dip clicks compression_artifacts \
         tape_head_clog phase_rotation sibilance transport_bump hum wow \
         sticky_shed_residue dynamic_compression_excess dropouts dropout_oxide \
         dropout_head_contact tape_splice_artifact jitter_artifacts; do
  nice +10 .venv_aurik/bin/python -B scripts/erstelle_witness_kopf_hoerproben.py \
    --klassen "$k" --paare 6 --seed 42
done

# ── (3) Gesundheits-Gate über ALLEN neuen Witness-WAVs ──
find study_stimuli/hoerproben/witness_kopf -name '*.wav' -print0 \
  | xargs -0 .venv_aurik/bin/python -B scripts/pruefe_stimuli_gesundheit.py --dateien

# ── (4) §4-Sitzungen VORBEREITEN (bauen, NICHT hören) ──
.venv_aurik/bin/python -B scripts/hoersitzung.py bauen --seed 42
```

**Nicht auszuführen** (menschlich, Hörordnung §4): `hoersitzung.py hoeren`,
`hoer_entscheidung.py`, jegliche Hör-Entscheidung/Flag-Buchung.

## Offene Punkte

1. **Execution-Werkzeug fehlt** — kein Render möglich in dieser Runde; kein
   Werkzeugzugriff auf `bash`/`run`/`execute`. Dies ist der einzige grundlegende Block.
2. **Je-Kanal-Voll-Song-Lücken** — erst nach Render-Lauf benennbar (Prozess ist
   im Generator automatisiert: Fallback Ausschnitt-Modus + `REZEPT_SUCHE`).
3. **§V5 im Declip-Paar-Generator**: `erstelle_aspade_hoerpaare.py::_wav_schreiben`
   schreibt weiterhin `astype(np.int16)` ohne powr-Dither. Außerhalb des erlaubten
   Reparatur-Radius (Aufgabe 6 beschränkt auf `erstelle_witness_kopf_hoerproben.py`);
   als Folgepunkt notieren.
4. **§4-Sitzungsdateien** (`output_audio/hoersitzung/<id>/` mit `plan.json`,
   `versiegelt/schluessel.json`, `cache/*.wav`, Anker) entstehen erst durch
   `hoersitzung.py bauen`, das auf gerenderte gesunde Paare angewiesen ist.

## Beleglage (keine erfundenen Ergebnisse)

- (a) Verifizierte gesunde Paare: **0 neu gerendert** (keine Ausführung) — Pfade/Zähler
  oben als SOLL, nicht als Ist.
- (b) `pruefe_stimuli_gesundheit` grün: **nicht erbracht**.
- (c) Declip-Paket: weiterhin **3 Paare** (Ist belegt über `manifest.json`).
- (d) §4-Sitzungsdateien: **nicht erzeugt**.
- (e) Dieser Report: erstellt; je-Kanal-Tabelle und offene Punkte dokumentiert.
