# Hör-Sitzungs-Ablaufplan 2026-12-16 — korrigierter Paarbestand

Korrektur 2026-12-17: Die frühere Aussage, alle 17 Kanäle seien hörbereit,
war falsch. **162 gesunde WAVs sind 81 Paare, keine 17 vollständigen
Haupt- und Gegenblöcke.** Das Gesundheits-Gate prüft nur vorhandene Dateien.

## 0. Inventur der Witness-Paare

`scripts/pruefe_stimuli_gesundheit.py --dateien <kanal>/*.wav` — Exit 0 = gesund.

Aus [Hauptblock](2026-12-16_hoerproben_witness_kopf.json) und
[Gegenprobe](2026-12-16_hoerproben_gegenprobe.json), jeweils `klassen.*.paare`:

| Haupt-/Gegenpaare pro Kanal | Kanäle |
|---|---|
| 6/6 | tape_head_level_dip, hum, wow, dropouts |
| 6/0 | groove_echo, clicks, phase_rotation, transport_bump, jitter_artifacts |
| 2/0 | tape_head_clog |
| 1/0 | sibilance |
| 0/0 | compression_artifacts, sticky_shed_residue, dynamic_compression_excess, dropout_oxide, dropout_head_contact, tape_splice_artifact |

Summe 57/24. Auch die vier zahlenmäßig vollständigen Kanäle sind **nicht**
dadurch buchbar: Die alte Gegenprobe nennt nur eine Quelle, mehrere Positionen
derselben Aufnahme sind keine unabhängigen Titel. `hum` ist nicht Teil der
16 ausstehenden Witness-Aktivierungen.

**D-K4-Kompressions-Kanäle-Befund 2026-12-16:** Die 5 zuvor auffälligen Kanäle
(compression_artifacts, sticky_shed_residue, tape_head_clog, sibilance,
dynamic_compression_excess) trugen KEINE Lade-Bug-Signatur — gemessen decke
(|x| ≥ 0,999) = 0,0000 vs. 0,997 beim echten int16-Cast-Bug. Ihr niedriger
Crest + Median-Häufung ist legitimes Kompressions-Schadenmaterial. Die
Rechteck-Signatur in `pruefe_stimuli_gesundheit.py` wurde um den Decken-Arm
geschärft (int16-Cast-Pinning an ±1,0 als Pflicht-Kriterium; Dauer-Clip-Arm
unverändert). Kein Freigabeurteil. Für die acht Loch-Blöcke gilt die
[Korrektur des Sitzungsbefunds](2026-12-16_hoerbericht_witness_heil_rechteck.md).

## 1. Vor einer neuen Sitzung

1. Bei fehlenden Paaren zuerst [Trigger und Energieverluste](2026-12-16_hoerproben_verwerfungsgruende.json)
   prüfen. Kein Absenken der Schutzschwellen und kein Wiederverwenden der alten Sitzungsurteile.
2. `scripts/erstelle_hoerproben.py --gebunden <klasse>` auf stabiler Version:
   mindestens sechs unabhängige Quellen je Arm, kein Materialüberlapp,
   Kontrollpfad und Übernahme genau des getesteten Kopfes, kein Pegelloch.
   Erst nach Renderbindung, Ankerprüfung und Neurender als Freigabebeleg verwenden.
3. **D-K3-154-Neusitzung** (Metrik-Ohr-Diskrepanz) erst NACH den Neu-Urteilen
   der Witness-Kanäle (die Diskrepanz-Analyse braucht die frischen Urteile).
4. **D-K3-153:** Maintainer-Freigabe der N7–N12-Vorlage (kein Hören, formal).

## 2. Nach dem Cantus-Leiter-/F8-Lauf + Ganz-Sweep (finaler Code)

- M9-Gate-Neumessung + `aurik.hoerbeleg/1` (Kanal `m9`, n ≥ 6) → D-K4-2.
- Cantus-Gate + Hörbeleg (Kanal `cantus`) → D-K4-16 (Reihenfolge im Blocker).
- DRT-8-Kampagnen + §4-Sign-offs: **Freeze-Blend (D-K4-19)** je Rezept,
  **BMLD (D-K3-177/179)**, **Tier-1-Eingriffs-Senkung (D-K3-167)**.
- **D-K3-65 (P0-1):** Versuch implementiert, Default AUS. Gebundene ON/OFF-Paare
  mit `--gebunden goosebumps_mdem` auf Titeln über 120 s, dann Hörabnahme.

## 3. Nach Datensatz-Neuaufbau + Retrain (GPU)

- **WF4 (D-K4-7):** erst 40-fps-Datensatz + Retrain + `b3_stufenmessung.py
  --stufe M12-WF4`; §4 nur bei bestandener Neumessung.

## 4. Parallel/extern jederzeit

- Declip (D-K4-1): [Runbook für zwei unabhängige Blöcke](../../guides/DECLIP_SIGNOFF_RUNBOOK.md);
  MUSHRA-Panel (D-K4-9) mit unabhängigen Hörern.

**Faustregel:** Flip-relevante Sitzungen nur auf finalem Code nach dem Sweep;
Bestand-vs-Kandidat auf gesundem Material sofort; §V7-Fälle Probe-vor-Aktivierung.
