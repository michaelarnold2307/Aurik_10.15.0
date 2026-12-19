# GPU-Leiter Resume — Wahrer Stand der Cantus/F8/Declip/Sweep-Kette

**Datum:** 2026-12-19
**Auftrag:** Rekonstruktion des wahren Stands der „Cantus-Leiter"
(fine_tune → domain_adapt → UTMOS-F8), danach Declip-6-Paar-Render und finaler
Ganz-Sweep. REIN LESEND — kein Prozess gestartet, keine Datei außer diesem
Bericht geändert.

---

## 0. Kernaussage (Kurzantwort)

**Es läuft nichts.** Die Kette ist seit **mindestens 2026-12-16 ~18:00 (CET)**
tot. Alle vier verbleibenden Glieder sind blockiert oder nie gestartet:

1. **Cantus `fine_tune`** — als NÄCHSTER Job gebucht, aber **nie gelaufen**
   (Manifest `versuche: []`, Lock stale, `run_id` 2026-12-16T17:51).
2. **Cantus `domain_adapt`** — **FEHLGESCHLAGEN** (2× CUDA-OOM am 2026-12-16,
   Manifest `ergebnis: fehlgeschlagen`).
3. **UTMOS-F8** — als Manifest + Lock angelegt (2026-12-15), **nie trainiert**
   (`versuche: []`); Kette 5 wartet auf den in den Skript-Kommentaren
   dokumentierten offenen fc-Mismatch-Blocker (6686 vs. 6668) und auf freie
   Leiter.
4. **Declip-6-Paar-Render** — **NICHT erfolgt**; der Declip-Hörblock ist bereits
   gehört, aber **NICHT buchbar** (4:2 Kandidat, p=0,6875, signifikant=false,
   Gegenprobe fehlt).
5. **Finaler Ganz-Sweep** — **ausgesetzt** (Watchdog-Fail-fast; 2026-12-06-Sweep
   ist der letzte abgeschlossene Beleg).

Der Nutzer lag mit seiner Vorstellung einer „laufenden Kette" falsch — auf der
Platte existieren nur **stale Locks/Manifeste** aus den letzten zwei Sessions,
keine lebenden Prozesse und kein ablaufender Trainingsfortschritt.

---

## 1. Zustands-Tabelle (Kette → letzter Stand → Beleg)

| # | Kette / Phase | Letzter Stand | Beleg (Datei / Zeile / Inhalt) |
|---|---|---|---|
| 1 | **Cantus pretrain** | ✅ **erfolgreich** (50/50 Epochen, val 4,6136, 2026-12-13) | `docs/reports/current/train_job_c2_cantus_pretrain.json` → `"ergebnis":"erfolgreich"`; `models/cantus/train_report_pretrain.json` → `"epochen_trainiert":50, "final_val_loss":4.6136…` |
| 2 | **Cantus fine_tune** | ⚠️ **gebucht, nie gelaufen** (`versuche: []`, `run_id` 2026-12-16T17:51Z) | `docs/reports/current/train_job_c2_cantus_finetune.json` → `"versuche":[]`, `run_id "fine_tune-20261216T175125Z-a6a49a"`; `models/cantus/.train_job.lock` → `pid 69183` |
| 3 | **Cantus domain_adapt** | ❌ **fehlgeschlagen** (2× CUDA-OOM, 5,6 s / 6,4 s, 2026-12-16) | `docs/reports/current/train_job_c2_cantus_domain.json` → `"ergebnis":"fehlgeschlagen"`, 2 Versuche Exit 1, `torch.OutOfMemoryError` |
| 4 | **UTMOS-F8 Finetune** | ⚠️ **Manifest+Lock angelegt, nie trainiert** (`versuche: []`, `run_id` 2026-12-15T18:04) | `docs/reports/current/train_job_sota_utmos_f8.json` → `"versuche":[]`; `models/utmosv2/.train_job.lock` → `pid 36280` |
| 5 | **SOTA-M9 TF-GridNet** | ⚠️ **wiederhergestellt (gold epoch 29, val 0,02965)** — nicht Teil der Cantus-Leiter, aber im Kette-1-Header | `docs/reports/current/train_job_m9_tf_gridnet.json` → `hinweis` (WIederherstellung 2026-12-16) |
| 6 | **Declip-Hörung (D-K4-1)** | ⚠️ **gehört, NICHT buchbar** (4:2, p=0,6875, Gegenprobe fehlt) | `output_audio/hoersitzung/sitzung_declip_fokus/ergebnis/ergebnis.json` → `"signifikant":false, "buchbar":false, "buchungs_luecken":["Gegenprobe fehlt …"]` |
| 7 | **Declip-6-Paar-Render** | ❌ **nicht ausgeführt** (nur 3 Paare IST, 6 Paare SOLL) | `docs/reports/current/2026-12-16_witness_paar_render_status.md` → „Declip-Paket: weiterhin 3 Paare"; `study_stimuli/hoerproben/declip_produktionspfad/` → 3×A/3×B + manifest |
| 8 | **Finaler Ganz-Sweep** | ⏸️ **ausgesetzt** (letzter Beleg 2026-12-15) | `docs/reports/current/2026-12-15_wohlklang_ordnungs_sweep.jsonl` (letzte Datei im Glob); SOTA_HANDOVER §2 „der 2026-12-06-Sweep bleibt ausgesetzt" |

---

## 2. Detaillierte Befunde (mit Belegen)

### 2.1 Prozesse — nichts läuft

`ps` ist laut Auftrag bereits leer (Nutzer bestätigt). Zusätzlich belegen die
**stale Locks mit alten PIDs und alten `run_id`-Zeitstempeln**, dass keine
Trainingseinheit aktiv ist:

- `models/cantus/.train_job.lock` → `run_id "fine_tune-20261216T175125Z-a6a49a"`,
  `pid 69183` (2026-12-16).
- `models/cantus/.train.lock` → `run_id "fine_tune-20261216T175134Z-596634"`,
  `pid 69214` (2026-12-16).
- `models/utmosv2/.train_job.lock` → `run_id "sota_utmos_f8-20261215T180444Z-189456"`,
  `pid 36280` (2026-12-15).

Alle Locks tragen PIDs aus vergangenen Tagen und korrespondieren mit
Manifesten, deren `versuche`-Array **leer** ist (Job wurde angelegt/gestartet
und vom Runner sofort wieder verlassen bzw. ist beim Ermitteln der
Voraussetzung stehen geblieben). Kein `train_job_runner.py`-Prozess, kein
`train_cantus.py`-Prozess, kein Sweep-Prozess ist aus diesen Artefakten ableitbar.

### 2.2 Cantus-Leiter — wahrer Fortschritt

Die drei Cantus-Phasen sind **nicht sequenziell abgeschlossen**, sondern stehen
in einem gemischten Zustand:

- **pretrain:** fertig. `train_report_pretrain.json` bestätigt 50 Epochen,
  `final_val_loss 4.6136` (run_id `pretrain-20261213T134430Z-596634`). Das
  Manifest-`hinweis` sagt: „Befehl nachgezogen 2026-12-16 auf den 13.12.-Erfolg".
- **fine_tune:** Das Manifest wurde am 2026-12-16 leer neu angelegt
  (`versuche: []`) und der Befehl auf den aktuellen Stand nachgezogen — der Job
  selbst lief **nicht** (kein `versuche`-Eintrag). Der Lock `pid 69183` ist stale.
- **domain_adapt:** lief am 2026-12-16 **zweimal** und starb beide Male binnen
  ~6 s an `torch.OutOfMemoryError` — der VRAM war zum Startzeitpunkt von einem
  konkurrierenden Prozess belegt (`0 bytes is free`, nur 517 MiB PyTorch
  allociert ⇒ fremde Belegung). `ergebnis: fehlgeschlagen`. Die Lauf-Daten
  `data/cantus_real/` liegen vollständig vor (echte `*_degraded.wav`-Paare +
  `manifest.jsonl`, 29 KB).

**Wichtige Reihenfolge-Regel (aus `scripts/gpu_kette1_welle_c.sh`):**
`domain_adapt` (R5) DARF nur **nach erfolgreichem `fine_tune` (R4)** laufen, weil
beide denselben Anker `models/cantus/checkpoint_latest.pt` als Resumepunkt
nutzen. Der `domain_adapt`-Lauf am 2026-12-16 nahm `checkpoint_latest.pt`
(hash `20a6cbbd…` laut Manifest-`checkpoint_hashes`), der aktuell den `fine_tune`-
Anker (epoch 8, kein Abschluss) trägt — **nicht** den abgeschlossenen
`domain_adapt`-Stand aus dem v2-Lauf 2026-11-19 (`train_report_domain_adapt.json`
zeigt noch `run_id domain_adapt-20261119T004255Z`, 20/20 Epochen, val 2,1853,
resume_sha256 `6a8ea798…`).

### 2.3 UTMOS-F8 (Kette 5) — nie trainiert, fc-Mismatch-Blocker offen

- `train_job_sota_utmos_f8.json` → `versuche: []`, `retries: 2`,
  `run_id "sota_utmos_f8-20261215T180444Z-189456"`. Das Manifest wurde am
  2026-12-15 angelegt, aber **kein einziger Trainingsversuch** protokolliert.
- `scripts/gpu_kette5_utmos_f8.sh` dokumentiert im Kopfkommentar den **offenen
  Blocker (2026-12-14): fc-Mismatch 6686 (Checkpoint) vs. 6668 (train.py-Modell)**
  — der Fix ist der Wrapper `scripts/train_utmos_finetune.py` (Plugin-Bauweg).
- Der Wrapper existiert (`scripts/train_utmos_finetune.py`, 194 Zeilen, baut
  Modell via `configure_defaults` + lädt Checkpoint `strict=False` nach fc-Entnahme,
  Batch 2 statt 8). Die **Preflight**-Stufe (`--preflight`) ist in Kette 5
  verdrahtet und bricht bei Versagen mit Exit 3 ab.
- Die Trainingsdaten `data/utmos_musik_finetune/` sind **vollständig vorhanden**
  (`data_config.json` + 4 MOS-CSVs: musiceval/odaq/songeval/aes). Der Basis-
  Checkpoint `models/utmosv2/fold0_s42_best_model.pth` (818 MB) liegt vor.

**Offen:** keine Trainings-Evidence; der Job wurde nie erfolgreich gestartet.
Ob der fc-Mismatch-Fix im Wrapper den Preflight tatsächlich bestehen lässt, ist
**nicht verifiziert** — es gibt keinen Preflight-Beleg-Report.

### 2.4 Declip (D-K4-1) — gehört, aber gegenprobe-blockiert

- Der **Hörblock ist bereits gehört** (von „michael", Sitzung `e2dc8306e576`,
  6 Paare, „michael" gültig: Anker 3/3).
- Ergebnis: **4 : 2 für den Kandidaten, p=0,6875, signifikant=false** — also
  **NICHT buchbar**. `buchungs_luecken`: „Gegenprobe fehlt — Materialunabhängigkeit
  ist Annahme-Kriterium (D-K3-161)".
- `hoer_verdikt_declip.json` + `hoerbeleg_declip.json` existieren, aber
  `flag_freigabe.py` würde mit „Verdikt nicht buchbar" (Exit 2) abbrechen.
- Das gerenderte Hörpaket umfasst **nur 3 Paare** (Boogie/Träumer/Jets) — für
  die im Runbook (`docs/guides/DECLIP_SIGNOFF_RUNBOOK.md` §1) geforderte
  **gebundene 6-Paar-Hauptprobe + 6-Paar-Gegenprobe** fehlen **6 weitere
  Quell-Titel** (3 weitere Clipping-Volltitel + die komplette Gegenprobe auf
  fremdem Material).

### 2.5 Ganz-Sweep — ausgesetzt

- Letzter abgeschlossener Sweep-Beleg: `docs/reports/current/2026-12-15_wohlklang_ordnungs_sweep.jsonl`.
- SOTA_HANDOVER §2 (Historienblock) dokumentiert den **Watchdog-Fail-fast-Fix**
  (2026-12-16): der Sweep verweigert deterministisch den Resume, wenn
  Konfiguration/Eingänge geändert wurden, und der Watchdog stoppt nun bei
  Marker-Erkennung (Exit 3) statt eine 18×-Neustart-Schleife zu drehen.
  „Der finale Ganz-Sweep läuft nach der Code-Welle".

---

## 3. Soll-Sequenz (aus den Quellen abgeleitet)

Normativ maßgeblich: `docs/SOTA_HANDOVER.md` §3/§5, `scripts/gpu_kette1_welle_c.sh`,
`scripts/gpu_kette5_utmos_f8.sh`.

**Korrekte, abhängige Reihenfolge:**

```
[Voraussetzung: kein Training aktiv, keine Hörpaar-Erzeugung aktiv
 (pgrep train_job_runner == leer, pgrep erstelle_*_hoerpaare == leer)]

Cantus-Leiter (Kette 1, SEQUENZIELL):
  R3 pretrain        → bereits ERFOLGREICH (übersprungen, idempotent)
  R4 fine_tune       → NÄCHSTER nötiger Schritt (nie gelaufen)
  R5 domain_adapt    → NUR nach erfolgreichem R4; nutzt denselben Anker
                       --resume models/cantus/checkpoint_latest.pt
                       (braucht ECHTE degradierte Vocal-Paare = data/cantus_real/,
                        synthetische cantus_pairs sind ungeeignet → §V7)

UTMOS-F8 (Kette 5, NACH Leiter-Ende, sequenziell):
  Preflight (--preflight)   → fail-closed (Exit 3 bei Versagen)
  R1 sota_utmos_f8          → erst nach bestandenem Preflight

Declip (unabhängig vom GPU-Training, aber NIE PARALLEL zur Hörpaar-Erzeugung):
  Zuerst Hörpaar-/Gegenproben-RENDER (CPU-only, AURIK_FORCE_CPU=1)
  → danach §4-Hörung (menschlich) → flag_freigabe.py (nur bei signifikant+buchbar)

Finaler Ganz-Sweep:
  erst NACH der Code-Welle und NACH Abschluss der übrigen GPU-Last
  (AURIK_FORCE_CPU=0 EXPLIZIT für GPU — siehe §3.1)
```

**Abhängigkeiten im Detail:**

- `fine_tune` (R4) muss **vor** `domain_adapt` (R5) erfolgreich sein, weil beide
  denselben `checkpoint_latest.pt`-Anker überschreiben. Ohne abgeschlossenes
  R4 startet R5 die falsche Phase bzw. resumt eine leere/fehlerhafte Basis.
- `domain_adapt` (R5) ist an `data/cantus_real/` (echte `*_degraded.wav`-Paare)
  gebunden — synthetische `cantus_pairs` sind lt. Kette-1-Kommentar und §V7
  (copilot-instructions.md) die falsche Domäne.
- UTMOS-F8 (Kette 5) darf erst nach Leiter-Ende starten (Job-Lock/Sequenz);
  ihr eigener **Preflight** ist fail-closed.
- Kein GPU-Training darf parallel zur Hörpaar-Erzeugung (`erstelle_*_hoerpaare`)
  laufen (harte Regel §5, Lehre 2026-12-15).

### 3.1 AURIK_FORCE_CPU-Falle (Pflicht-Korrektur)

Aus `docs/SOTA_HANDOVER.md` §3 (Systemnachweis-Neumessung, Versuch 3):
> `scripts/wohlklang_ordnungs_sweep.py:46` setzt
> `os.environ.setdefault("AURIK_FORCE_CPU", "1")` — das Skript erzwingt CPU,
> wenn die Variable fehlt; nur `AURIK_FORCE_CPU=0` (explizit) deaktiviert das.

Für einen **echten GPU-Sweep** MUSS `AURIK_FORCE_CPU=0` explizit gesetzt werden.
Die Trainingsskripte (Kette 1/5) nutzen dagegen das GPU-Venv
`/home/michael/.local/share/aurik/venv_rocm72/bin/python` und setzen
`--device cuda` direkt — dort ist die CPU-Falle nicht relevant, aber das
GPU-Venv ist Pflicht (System-python ist CPU-only).

---

## 4. Resume-Plan (exakt, copy-paste, nohup, sequenziell)

> **Harte Regeln eingehalten** (SOTA_HANDOVER §3/§5):
>
> - Alle Langläufe mit `nohup … &` (24-h-Session-Limit umgehen; `setsid` für
>   extra Reparenting-Sicherheit).
> - Sequenziell (Job-Locks + Manifeste machen Neustarts idempotent).
> - Kein GPU-Training parallel zur Hörpaar-Erzeugung.
> - `AURIK_FORCE_CPU=0` explizit für GPU-Sweep.
> - Kein Flag-Flip ohne §4 (menschlich).

### Schritt 0 — Preflight / Zustand verifizieren (vor jedem Start)

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"

# Kein Training aktiv?
pgrep -f train_job_runner && echo "ABBruch: Training laeuft" || echo "OK: kein Training"

# Keine Hörpaar-Erzeugung aktiv?
pgrep -f 'erstelle_.*hoerpaare' && echo "ABBruch: Hoerpaare laufen" || echo "OK: keine Hoerpaare"

# GPU frei / venv prüfen
ls -la /home/michael/.local/share/aurik/venv_rocm72/bin/python || echo "FEHLER: GPU-venv fehlt"
```

### Schritt 1 — Cantus `fine_tune` (R4, Kette 1 als Ganzes; R3/R4 wird idempotent)

Die Kette 1 startet R3 (pretrain, wird als fertig übersprungen) und dann R4.
Falls `data/cantus_pairs/manifest.jsonl` vorhanden (ist es, 1,18 MB), laufen R3+R4.

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
nohup bash scripts/gpu_kette1_welle_c.sh > /tmp/k1_resume_20261219.log 2>&1 &
echo "PID=$!"
```

> **Hinweis:** Kette 1 stoppt nach R3/R4 bei R5 nur dann NICHT, wenn
> `data/cantus_real/` vorhanden ist (ist es). `fine_tune` (R4) läuft zuerst;
> `domain_adapt` (R5) startet automatisch danach — in derselben Kette, sequenziell,
> und resumt denselben Anker. Die Kette hat bereits die eingebauten
> Pflicht-Checks (kein anderes Training, keine Hörpaare → Exit 2).

**Wichtig:** Da `domain_adapt` zuletzt 2× am CUDA-OOM scheiterte (fremde
VRAM-Belegung), ist **sicherzustellen, dass die GPU frei ist**. Der OOM-Befund
(„0 bytes free, 517 MiB PyTorch alloc") deutet auf einen gleichzeitigen
Konkurrenzprozess hin — diese Fremdlast muss weg sein, bevor Kette 1 startet.

### Schritt 2 — UTMOS-F8 (Kette 5, erst nach Leiter-Ende)

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
nohup bash scripts/gpu_kette5_utmos_f8.sh > /tmp/k5_resume_20261219.log 2>&1 &
echo "PID=$!"
```

> Die Kette führt zuerst den `--preflight` aus (baut Modell via Plugin-Bauweg,
> lädt Checkpoint `strict=False`, ein Forward-Pass). **Bei Preflight-Versagen
> Exit 3 → Training startet nicht; der fc-Mismatch-Blocker ist dann zu adressieren.**
> Erst bei bestandenem Preflight startet `R1 sota_utmos_f8`.

### Schritt 3 — Declip-6-Paar-Render (CPU-only, NIE parallel zur GPU-Kette)

Zuerst Gegenproben-/Quellmaterial bereitstellen, dann rendern:

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"

# 3 weitere Clipping-Volltitel (Plan Welle A) aus k398-Clean-Quellen:
.venv_aurik/bin/python -B scripts/erstelle_schadens_proben.py \
  --verzeichnis /home/michael/Musik/k398_quellen \
  --ausgang /home/michael/Musik/schadens_proben_ganz \
  --rezepte clipping --nur-schaden --songs 3 --seed 42

# Declip-Paket auf 6 Paare (Produktionspfad Flag-AUS vs Flag-AN) + Gegenprobe:
AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B scripts/erstelle_aspade_hoerpaare.py \
  --produktionspfad --ausgang study_stimuli/hoerproben/declip_produktionspfad --seed 42
```

> Das Runbook (`DECLIP_SIGNOFF_RUNBOOK.md` §1) verlangt zusätzlich eine
> **materialunabhängige Gegenprobe** (fremde Clipping-Titel) — der fehlende
> Gegenproben-Block ist exakt die `buchungs_luecke` (D-K3-161). Erst nach
> Render + Gegenprobe + menschlicher §4-Hörung ist `flag_freigabe.py` überhaupt
> lauffähig (und nur bei signifikant+vollständig buchbar).

### Schritt 4 — Finaler Ganz-Sweep (NACH allem übrigen, GPU explizit)

```bash
cd "/media/michael/Software 4TB/Aurik_Standalone"
# GPU EXPLIZIT erzwingen (sonst setdefault → CPU, Falle §3)
nohup env AURIK_FORCE_CPU=0 nice -n 15 \
  /home/michael/.local/share/aurik/venv_rocm72/bin/python -B \
  scripts/wohlklang_ordnungs_sweep.py --paare 10 --seed 42 \
  > /tmp/sweep_gpu_final_20261219.log 2>&1 &
echo "PID=$!"
```

> **Nur** wenn die Code-Welle abgeschlossen ist und keine andere GPU-/RAM-Last
> aktiv ist. `AURIK_FORCE_CPU=0` ist die einzige Möglichkeit, den Sweep auf die
> GPU zu bringen (harte Regel aus SOTA_HANDOVER §3, Versuch 3).

---

## 5. Nicht erfüllte Voraussetzungen / offene Blocker (konkret)

| Blocker | Was fehlt | Beleg |
|---|---|---|
| **1. GPU-Konkurrenz (Verdacht)** | `domain_adapt` scheiterte 2× an `torch.OutOfMemoryError` bei „0 bytes free / 517 MiB PyTorch alloc" ⇒ ein fremder Prozess belegte die GPU zum Startzeitpunkt. Vor jedem Neustart ist die GPU freizumessen. | `train_job_c2_cantus_domain.json` → `output_tail` beider Versuche |
| **2. Stale Locks** | `models/cantus/.train_job.lock` (pid 69183), `models/cantus/.train.lock` (pid 69214), `models/utmosv2/.train_job.lock` (pid 36280) — alle mit PIDs vergangener Tage. Der `train_job_runner` muss sie beim nächsten Lauf selbst aufräumen (oder manuell freigeben, falls der Runner daran hängt). | Locks (Inhalt oben) |
| **3. UTMOS-F8 fc-Mismatch / Preflight** | Der Preflight des Wrappers ist **nicht verifiziert bestanden** — es gibt keinen Preflight-Beleg. Falls der `--preflight` (Kette 5) Exit 3 liefert, ist der Wrapper-Bauweg zu korrigieren. | `scripts/gpu_kette5_utmos_f8.sh` (Preflight-Block); kein Report vorhanden |
| **4. Declip-Gegenprobe fehlt** | Der Hörblock ist nicht buchbar, weil die materialunabhängige Gegenprobe fehlt (D-K3-161). Ohne Gegenprobe bleibt `signifikant=false` irrelevant: `flag_freigabe.py` bricht mit „Verdikt nicht buchbar" ab. | `ergebnis.json` → `buchungs_luecken:["Gegenprobe fehlt …"]` |
| **5. Declip 6→6 Quellen** | Nur 3 der 6 Hauptproben-Quellen gerendert; weitere 3 Clipping-Volltitel + komplette Gegenprobe fehlen. | `2026-12-16_witness_paar_render_status.md` → „weiterhin 3 Paare" |
| **6. Ganz-Sweep erst nach Code-Welle** | Der finale Sweep ist bewusst ausgesetzt, bis die Code-Welle abgeschlossen ist (Watchdog-Fail-fast). | SOTA_HANDOVER §2 (Historienblock 2026-12-16) |
| **7. Menschliche §4-Freigaben** | Declip (D-K4-1), Witness-Kanäle, BW-V5, material_crnn, N4-Swap bleiben §4/menschlich — kein autonomer Flip. | SOTA_HANDOVER §3 „Offen nach Runde 4"; DECLIP_SIGNOFF_RUNBOOK §3 |

---

## 6. Explizite Aussage: seit wann läuft nichts mehr?

- **Cantus-Leiter:** letzter echter Lauf war der `domain_adapt`-Fehlversuch am
  **2026-12-16 ~17:47–17:51 UTC** (zwei OOM-Abstürze binnen 6 s). Der als
  „gebucht" markierte `fine_tune`-Job (`run_id …175125Z`) hat **nie** einen
  Trainingsversuch protokolliert — d.h. seit spätestens **2026-12-16 ~18:00 CET**
  läuft keine Cantus-Phase mehr.
- **UTMOS-F8:** nie trainiert (Manifest `versuche: []`, `run_id` 2026-12-15) —
  also **nie** gelaufen.
- **Declip-Render:** nicht ausgeführt (letzte Activity ist der Hörblock, Sitzung
  `e2dc8306e576`, Ergebnis-Dateien mit mtime ~2026-12-16).
- **Ganz-Sweep:** ausgesetzt; letzter abgeschlossener Beleg **2026-12-15**
  (`2026-12-15_wohlklang_ordnungs_sweep.jsonl`).

**Fazit:** Es läuft **seit mindestens 2026-12-16 (spätnachmittags/abends)** nichts
mehr. Die Vorstellung einer „parallel laufenden Kette" ist falsch — es existieren
nur stale Locks und leere/fehlgeschlagene Manifeste aus den letzten beiden
Session-Tagen.
