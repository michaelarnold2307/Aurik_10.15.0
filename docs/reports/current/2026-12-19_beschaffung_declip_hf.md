# Beschaffung D-K4-15(a)-Substrat + Declip-6+6-Quellen — 2026-12-19

Proaktiver Beschaffungs-Auftrag (User-Freigabe 2026-12-19). Zwei Punkte,
beide mit Quellen-/SHA-Beleg.

## 1. Declip-6+6-Quellen (D-K4-1, Runbook DECLIP_SIGNOFF_RUNBOOK §1)

**Bedarf laut Runbook:** je genau sechs Clipping-Volltitel in `haupt/` und
`gegen/`, render-gebunden, kein gemeinsames Material, kein Trainings-Overlap.

**Beschafft (lokale Bibliothek des Users, mono 48 kHz, Gesundheits-Check
Exit 0):**

| Ordner | Titel | Dauer | SHA-256 (16) |
|---|---|---|---|
| haupt | Boogie Woogie Mama (1977) [Vertrag] | 186,8 s | e920b11f… |
| haupt | Träumer (Dreamer) 1981 [Vertrag] | 222,3 s | 9ab8610c… |
| haupt | Me I'm So Beautiful (1983) [Vertrag] | 187,3 s | b05e8953… |
| haupt | Du bist der Größte (1979) [neu] | 161,0 s | 5680cc74… |
| haupt | Mama's Boy (1980) [neu] | 205,0 s | 236199d9… |
| haupt | Land der Phantasie (1982) [neu] | 186,5 s | 4cc33035… |
| gegen | Tommy Emmanuel — Young Travelers | 184,3 s | 57359087… |
| gegen | Tommy Emmanuel — A drowning Heart | 227,7 s | eeb958cc… |
| gegen | Tommy Emmanuel — Scarlett's World | 181,6 s | bffb13d5… |
| gegen | Tommy Emmanuel — Gdansk | 214,2 s | 18ac3529… |
| gegen | Tommy Emmanuel — Maxine | 250,1 s | 58a364da… |
| gegen | Tommy Emmanuel — Little Georgia | 184,0 s | 00c329eb… |

Vollständiges Manifest: `~/Musik/declip_paket/paket_manifest_20261219.json`.
Gegenprobe = Instrumental-Gitarre eines anderen Künstlers ⇒ materialunabhängig.
Clipping-Signatur: Rezept-Decke 0,9, Plateau 0,07 ≤ 0,13 (bewusster Clip-Defekt,
Crest ≥ 2,0 ⇒ Checker-gesund, keine Zerstörungs-Signatur).

**Erzeugung:** `erstelle_schadens_proben.py --rezepte clipping --nur-schaden
--sekunden 0 --songs N --seed 42` (Volltitel-Modus) auf die sauberen Quellen
aus `~/Musik/Elke Best Songs/` bzw. `~/Musik/Tommy Emmanuel - Living in the Light/`.

**Ausstehend (nach GPU-Leiter, harte Regel — kein GPU-Training parallel zur
Hörpaar-Erzeugung):**

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
export AURIK_FORCE_CPU=1 AURIK_MODEL_DOWNLOAD=0
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden declip \
  --ausgang study_stimuli/hoerproben/declip_gebunden --anzahl 6 \
  --dateien "$HOME/Musik/declip_paket/haupt/"*.wav
.venv_aurik/bin/python -B scripts/erstelle_hoerproben.py --gebunden declip --gegenprobe \
  --ausgang study_stimuli/hoerproben/declip_gebunden --anzahl 6 \
  --dateien "$HOME/Musik/declip_paket/gegen/"*.wav
```

## 2. D-K4-15(a)-Substrat (HuggingFace, MIT)

**Dataset:** `overfitprolabse/subjective_audio_quality` — 612.020 Paare
(1-s-Original + codec-degradiert, visqol-artiges Pseudo-MOS 0–1, speech+music+
sound), **MIT-Lizenz, nicht gated**, 72 Webdataset-Shards (≈3,1 GB je Shard,
gesamt ≈224 GB; SHA-1 gehasht, Storage 224.218.776.324 B).

**Beschafft 2026-12-19:** Shards `shard-000000.tar` … `shard-000003.tar`
(≈12,4 GB, ≈34.000 Paare) nach `data/utmos_substrat/` (gitignored); Log
`/tmp/hf_substrat_download.log`. **Voll-Download** (alle 72 Shards, ≈224 GB):
bewusst als Teil-Beschaffung belassen (413 GB freier Plattenplatz) — Befehl:

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
nohup huggingface-cli download overfitprolabse/subjective_audio_quality \
  --repo-type dataset --local-dir data/utmos_substrat \
  > /tmp/hf_substrat_full.log 2>&1 &
```

**Nutzung:** Trainingssubstrat für den Musik-MOS-Kopf (D-K4-4/F8-Finetune);
die Scores sind Pseudo-MOS — DRT-Korrelation und §4 bleiben an menschlichen
Labels (D-K4-11) hängen, wie in D-K4-15(a) gebucht.

## 3. Ehrliche Grenzen

- Lizenz-Entscheidungen verbleiben beim User (§9-Liste); hier waren keine
  nötig (MIT-Dataset, eigene Musikbibliothek, keine Veröffentlichung).
- Der gebundene Hörpaar-Render und die F8-Nutzung des Substrats sind
  GPU-/Reihenfolge-serialisiert (laufende Leiter).
