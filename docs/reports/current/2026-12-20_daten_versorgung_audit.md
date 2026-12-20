# Daten-Versorgungs-Audit — alle Trainingspfade — 2026-12-20

**Frage:** Ist Aurik durchgehend in allen Pfaden mit optimalen Trainingsdaten
versorgt? **Kurze Antwort:** Ja für die aktiven Produktions- und
Echt-Trainingspfade; zwei Versorgungslücken wurden in dieser Runde geschlossen
bzw. eingereiht (UTMOS-Substrat voll in Beschaffung, Witness-Klassenpaare
regenerierbar aus bereits beschafften Quellen).

## 1. Modell-Domänen (kanonisch: `scripts/model_inventory.py --domains`)

Alle 62 Modelle tragen eine gebuchte Trainings-Domäne (Musik / audio-allgemein
/ Sprache). Zwei ehrliche Rand-Noten:
- `models/artifact_detector.pt`: „intern — kein Trainingskorpus belegt" —
  Evidenz-Lücke, kein Daten-Engpass (intern trainiert).
- `models/resemble_enhance`: sprach-trainiert, „für Gesang NICHT empfohlen" —
  dokumentierte Domain-Grenze, bewusst so verdrahtet.

Alle `D-K2-*`-Datenlücken-Zeilen: **geschlossen oder bewusst-akzeptiert** —
keine offene K2-Zeile.

## 2. Trainingsdaten je aktivem Pfad (Ist 2026-12-20)

| Pfad | Daten | Status |
|---|---|---|
| Cantus/Symphonia (D-K4-16) | `data/cantus_pairs` 317 GB + `data/cantus_real` (echte degradierte Vocal-Paare) | ✅ optimal — R4/R5 heute erfolgreich trainiert |
| UTMOS-F8 (D-K4-4) | `data/mushra_*` (aes/aime/musiceval/odaq/singmos_pro/songeval, 4.246 menschliche Ratings) | ✅ optimal — F8 heute erfolgreich trainiert |
| UTMOS-Substrat (D-K4-15(a)) | HF `overfitprolabse/subjective_audio_quality` (MIT, 612k Paare, 224 GB) | ⏳ **VOLL-DOWNLOAD läuft** (74 Dateien, Log `/tmp/hf_substrat_full.log`; 4 Shards waren schon da) |
| Witness-Köpfe (D-K3-183) | `data/klassen_paare` (+10 Varianten-Dirs) — Schaden-Rezepte + Clean aus der Musikbibliothek des Users | ⚠️ **Bestand veraltet** (Ausrichtungs-Fix im Generator, Neu-Erzeugung offen) — Regeneration für das Post-Sweep-Fenster eingereiht (RAM-Sicherheit während des laufenden Sweeps); Quellen sind vollständig beschafft |
| RT60-Regressor (D-K4-10) | `data/rir_korpus_real` 13 GB (OpenAIR/MIT + BUT ReverbDB, 311+ echte RIRs) | ✅ optimal — R² 0,927/0,865 gebucht |
| A-SPADE/Declip (D-K4-1) | MUSDB18-HQ `data/musdb18hq` 30 GB + k398-Vertragsquellen + Declip-6+6-Paket | ✅ beschafft; Challenger-Trigger-Frage ist Material-Phänomen (D-K4-1/D-K3-187) |
| Treue-Tests (D-K3-183-Messung) | `data/musdb_mixtures` + `data/musdb_schaden` | ✅ vorhanden |
| Noise/Rauschsubstrat | `data/musan` 2×12 GB | ✅ vorhanden |
| Sweep-Korpus (Gate) | `~/Musik/sweep_korpus_2026` 13 Volltitel (Regeneration 2026-12-20) | ✅ vollständig (13/13 + Manifest) |

## 3. Die zwei beschafften Lücken dieser Runde

1. **UTMOS-Substrat:** Voll-Download aller 72 Shards (≈224 GB) gestartet
   (detached, resume-fähig, MIT). Nutzung: künftige F8-/MOS-Kopf-Verstärkung;
   menschliche Labels bleiben Pflicht (D-K4-11/§4).
2. **Witness-Klassenpaare:** die Quellen (Schaden-Rezepte + Clean-Bibliothek)
   sind beschafft; die **Regeneration** ist eine Rechenaufgabe mit dem
   reparierten Generator und läuft nach SWEEP_ENDE (RAM: Sweep belegt aktuell
   74 %).

## 4. „Unbekannte Import-Songs müssen optimal klingen" — ehrliche Einordnung

Das ist eine **Produktionspfad**-Garantie, keine Daten-Beschaffung. Der dafür
zuständige Mechanismus ist die Never-worsen-Kette + Wohlklang-System-Gate —
und genau dort hat der laufende Volltitel-Sweep einen echten Rollback-Fall
gefunden (D-K3-187: Vinyl/Shellac-Titel wird unverändert zurückgegeben).
Konsequenz: Unbekanntes Material wird heute **nie verschlechtert** (Boden
hält), aber nicht in jedem Fall **verbessert**. Der Fix-Pfad (GPU-Reproduktion
→ Stadien-Tracing → Fix → Resweep) ist in D-K3-187 gebucht und ist der
einzige ehrliche Weg zu „optimal für das menschliche Gehör" auf unbekanntem
Material — Daten allein können das nicht leisten.
