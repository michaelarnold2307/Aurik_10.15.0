# W2 — Dynamik-Rückbau & Master-Finish/Lautheit: SOTA-2026-Vorbereitung der beiden OFFEN-Disziplinen

> Stand: 2026-12-12 · Commit-Basis: `4660d5134687bfce0f4f6ac5aa40e1d8d87fac5d` (Worktree, unverändert — kein Commit)
> Auftrag: `.kun`-Dispatch „dsp_dispatch_ae9f8d0f6b011375155d7cb9“ (w2-Dynamik-Master-Kanal)
> Betroffene Disziplin-Zeilen in `.github/WETTBEWERBS_PARITAET.md`: Z. 74 „Dynamik-Rückbau (Überkompression)“, Z. 77 „Master-Finish/Lautheit“ — beide OFFEN.
> Harte Regeln eingehalten: keine `use_*`-Flag-Flips, kein Training, keine GPU, keine Messkampagnen, KEINE Änderung an `.github/SOTA_DEFICIT_REGISTER.md` / `.github/WETTBEWERBS_PARITAET.md`, kein git commit.

## 1. Bestandsprüfung — was wirklich fehlt (Belege)

### 1.1 Dynamik-Rückbau (Überkompression)

| Prüfpunkt | Befund | Beleg |
|---|---|---|
| Witness-Kopf DSP | existiert, gate-bestanden, verdrahtet, Flag AUS | `backend/core/dsp/witness_kopf_dynamic_compression.py`; Flag `use_witness_kopf_dynamic_compression_excess` (Default AUS, gepinnt in `tests/unit/test_witness_kopf_wiring.py:28`) |
| Produktions-Semantik im Gate | registriert | `scripts/verify_witness_kopf_gate.py:64–67` (`PRODUKTIONS_SEMANTIK["dynamic_compression_excess"]`) |
| Modell-Artefakt | vorhanden + Fingerabdruck | `.github/ML_ARTIFACT_FINGERPRINTS.md:783` (`witness_dynamic_compression_excess_best.pt`, 7.3 MB); ML-Domain-Registry Z. 125 |
| §4-Aktivierung | **BLOCKIERT: Probe steht aus, Render 0 Paare** | `.github/SOTA_DEFICIT_REGISTER.md` D-K3-115 (Z. 385): Voll-Song-Quellen fehlen (`~/Musik/schadens_proben_k398/` nur 10-s-Ausschnitte, Manifest-Offsets ≥ 2,7 M Samples); Beleg `docs/reports/current/2026-12-05_hoerproben_witness_kopf.json` (paare=0) |
| Hör-Lage | doppelt abgelehnt (12-05/12-08), wartet auf Re-Training | D-K3-154 (Z. 406) |
| SOTA-Literatur-Karte | fehlte | — (hier ergänzt, §2) |

**Fehlt für Dynamik:** (a) Voll-Song-Quellen bzw. neu berechnete Manifest-Offsets (D-K3-115-Schritt, kein Code-Loch); (b) Kanalsatz-A/B + §4-Sign-off; (c) SOTA-Literatur-Karte (jetzt §2). **Kein neues Code-Gerüst nötig** — der Kanal ist vollständig verdrahtet.

### 1.2 Master-Finish/Lautheit

| Prüfpunkt | Befund | Beleg |
|---|---|---|
| LUFS-Messung im Export | existiert (input/output_integrated_lufs, input_lra, approx. True Peak) | `backend/core/audio_exporter.py:266` (−14-LUFS-Ziel, BS.1770-4-Meter), `:798–814` (Metriken) |
| Loudness-Gate/Beleg-Schema | **fehlt** | grep `loudness_gate\|lautheit_gate\|aurik\.loudness` → 0 Treffer |
| Witness-Klassen-Registrierung `lautheit` | **fehlte** | `backend/core/dsp/witness_detektor.py` `WITNESS_CHECKPOINT_PFADE` hatte 7 Klassen, keine `lautheit`; grep `witness_lautheit\|use_witness_kopf_lautheit` → 0 Treffer |
| Loudness-Gate-Evidenz-Testgerüst | **fehlte** | kein Test unter `tests/unit/` |
| Gate-Skript mit `--vorpruefung` | **fehlte** | kein `--vorpruefung`-Muster im Repo; Hausstil von `scripts/verify_witness_kopf_gate.py` übernommen |
| Schadens-Rezept `lautheit` | existiert (Paar-Erzeugung möglich) | `scripts/erstelle_schadens_proben.py:28,94,354`; Kanal in `scripts/bewerte_schadens_proben.py:64`, `scripts/compliance/drt_contract_gate.py:203` |
| Paar-Manifest | maschinenlokal, im Worktree nicht vorhanden | `data/klassen_paare/manifest.jsonl` existiert im Worktree nicht (gitignored; auf der Maschine nach D-K3-115 vorhanden) — deshalb **keine** Registrierung auf Manifest-Ebene (kein Zugriff, kein Training) |

**Fehlt für Lautheit:** Witness-Klassen-Registrierung (✅ jetzt ergänzt), Loudness-Gate-Evidenz-Gerüst (✅ jetzt ergänzt), Mess-Belege (bewusst NICHT erzeugt — Messkampagnen verboten), defekt-spezifischer Kanal (Training, bewusst NICHT — verboten).

## 2. SOTA-Quellen — verifiziert über Crossref-/Semantic-Scholar-API (live abgerufen 2026-12-12)

Verifikationsweg: `api.crossref.org/works` (Titel/Autoren/Jahr/DOI) + `api.semanticscholar.org/graph/v1/paper/DOI:…` (Abstract). arXiv-API war rate-limited (HTTP 429) — keine arXiv-Angabe ungeprüft übernommen. Kernzahlen nur aus abgerufenen Abstracts; wo kein Abstract zugänglich war, ist das ausgewiesen („n. v.“).

### 2.1 Dynamik-Rückbau / Überkompressions-Inversion

| # | Quelle (ID/DOI) | Methode | Kernzahl (aus Abstract) | Aurik-Relevanz |
|---|---|---|---|---|
| D1 | Sun, Fourer, Maaref: „Hybrid Model-Driven Inversion of Audio Dynamic Range Compression and Expansion“, IEEE TASLP 2026; DOI `10.1109/taslpro.2026.3759768`; arXiv `2411.04337` (2024, CC-BY, Code: PyPI `drcinv`) | Analytische Inversion für Expansion + hybride Parameter-Schätzung (Profil-Klassifikation über vordefinierte Library + Regression) für DRC-Inversion | „outperform the evaluated neural baselines“ (Musik + Sprache) | **Kanonische SOTA-Blaupause** für Dynamik-Rückbau; Open-Source-Referenz für Auriks späteren Rückbau-Kopf |
| D2 | Sokolova, Aksanli, Harris, Garudadri: „A Curvilinear Transfer Function for Wide Dynamic Range Compression with Expansion“, JAES 2024-06-25; DOI `10.17743/jaes.2022.0155` | Kontinuierliche kurvilineare Transferfunktion mit nur 2 Parametern (Gain + Ratio), integrierte Expansion | SNR bis **+1,0 dB**, Sound-Quality (HASQI) bis **+6,7 %**, Verständlichkeit (HASPI) vergleichbar | Einfaches, hörfreundliches Expansions-Design — Vorbild für Auriks Expander-Übertragungskennlinie |
| D3 | Moore, Zhang, Li, Zheng: „Evaluation of a deep-learning method for implementing wide dynamic range compression and noise reduction simultaneously“, JASA 2025-04-01; DOI `10.1121/10.0037302` | NN-WDRC: getrennte Schätzung von Sprache/Rauschen, schnelle Kompression nur für Sprache, langsame für Rauschen; CAM2-Fitting | „performed better than conventional fast-acting and slow-acting WDRC, and than SNR-aware WDRC, especially for non-stationary noises“ | Per-Signal-Kompressions-Prinzip: Aurik-Zielformel-Übersetzung (Kompression nur auf Defekt-Anteil, Musik unangetastet) |
| D4 | Rallapalli, Huang, Corey: „Effects of Independent Dynamic Range Compression of Speech and Music Signals on Sound Quality“, Am. J. Audiology 2026-06-02; DOI `10.1044/2026_aja-25-00171`; PubMed 41949420 | Hörversuch n=15; SBR −10/0/+10 dB; konventionelle DRC (50 ms) vs. unabhängige DRC (Musik 4000 ms Release) | Independent DRC besser bei **−10 dB SBR** (Gesamtqualität + Sprachklarheit); bei +10 dB SBR schlechtere Klarheit als linear | Evidenz für musikgerechte lange Release-Zeit — direkt nutzbar für Auriks Dynamik-Gate-Schwellen |
| D5 | Kirchberger, Russo: „Dynamic Range Across Music Genres and the Perception of Dynamic Compression in Hearing-Impaired Listeners“, 2024-03-20; DOI `10.32920/25413304` | Genre-DR-Referenzdaten + Perzeptionsstudie (Crossref-verifiziert, Abstract n. v.) | n. v. | Genre-DR-Statistik als Kalibrier-Referenz für „Überkompression“-Erkennung |
| D6 | Bourdin, Legrand, Roche: „Tackling Long-Range Dependencies in Dynamic Range Compression Modeling via Deep Learning“, EA/LNCS 2024; DOI `10.1007/978-3-032-07998-5_9` (DBLP `conf/ae/BourdinLR24`) | DRC-Modellierung mit Langzeit-Kontext via DL (Abstract beim Verlag elided) | n. v. | Langzeit-Abhängigkeiten (Attack/Release!) sind das Kernproblem der DRC-Inversion — Architektur-Hinweis für den späteren Kopf |

### 2.2 Master-Finish / Lautheit (BS.1770, Loudness-Gate, True-Peak)

| # | Quelle (ID/DOI) | Methode | Kernzahl (aus Abstract) | Aurik-Relevanz |
|---|---|---|---|---|
| L1 | Salai: „Loudness Normalization in Streaming Distribution: LUFS, True Peak, and the Collapse of the Loudness War“, Scientia TSS 2026-04-27; DOI `10.59324/stss.2026.3(4).11` (CC-BY) | Norm-Analyse ITU-R **BS.1770-5** + AES71; Content-Analyse Billboard Global 200 (2024–2025) | Normalisierungs-Targets nominell **−14 LUFS**; Überschreiten bringt **keinen** perzeptuellen Gewinn, erhöht nichtlineare Verzerrung/Transienten-Degradation; 5,1 Bio Streams (2025) | **Zentrale Loudness-Gate-Evidenz**: Zielband um −14 LUFS, keine Über-Lautheit |
| L2 | HUA, LIU, LU, Wang: „Loudness Trends in Southeast Asian Popular Music in the Streaming Era…“, CoST 2026-08; DOI `10.23919/costcps00105.2026.00082` | Längsschnitt-Lautheitsmessung von Chart-Pop (Crossref-verifiziert, Abstract n. v.) | n. v. | Trend-Daten als Gate-Kalibrierung (Genre-Zielwerte) |
| L3 | Sugahara, Yonemura, Sakamoto: „Development of a Real-Time Measurement System for Zwicker and Moore-Glasberg Loudness Levels…“, 2025; DOI `10.2139/ssrn.5202101` | Echtzeit-System für psychoakustische Lautheit (Zwicker / Moore-Glasberg) | n. v. | Psychoakustische Lautheit als Ergänzung zu LUFS für die Hörordnung (Ebene 2) |
| L4 | Jensen, Teigland, Sohn Andersen: „Music Mastering and Loudness Practices Post LUFS“, in: Innovation in Music (Routledge) 2024-11-22; DOI `10.4324/9781003396710-12` | Qualitative Mastering-Praxis-Studie nach LUFS-Einführung | n. v. | Anforderungs-Katalog an ein Master-Finish aus Praktiker-Sicht |
| L5 | Zwicker-Lautheit-Messsystem (Umgebungs-Referenz) — Erfanian et al. 2025, DOI `10.22541/au.174399493.37280817/v1` (Soundscapes) | — (nur als Abgrenzung gelistet) | n. v. | Nicht fürs Gate verwendet; nur Feld-Abgrenzung |

**Normative Anker (nicht 2024–2026, aber die verbindliche Messgrundlage; sekundär verifiziert über Wikipedia/EBU/ITU + Salai-Abstract):**

| Norm | Kernzahlen (verifiziert) |
|---|---|
| ITU-R BS.1770-4 (2015-10) / BS.1770-5 (2023-11) | K-weighting; 400-ms-Blöcke (Momentary), 3 s (Short-term), Integriert; Absolut-Gate **−70 LUFS**, Relativ-Gate **−10 LU** (EBU-Mode, Tech 3341) |
| EBU R 128 v5 (2023-11) | Broadcast-Ziel **−23 LUFS** (±0,5 LU; live ±1 LU); True Peak **≤ −1 dBTP**; LRA definiert (Tech 3342), kein LRA-Limit |
| Plattform-Konvention (Salai 2026 / Wikipedia-Tabelle) | Streaming-Targets **−14 LUFS** (Tidal/Amazon/YouTube/Spotify), −16 LUFS (Apple Music) — Aurik nutzt −14 LUFS (bereits in `audio_exporter.py:266`) |

## 3. Gap-Liste (Was bleibt offen, geordnet nach Roadmap-Kostenklassen)

**Dynamik-Rückbau**

1. (D/menschlich) §4-Aktivierung `dynamic_compression_excess` — Probe steht aus, Render 0 Paare (D-K3-115): Voll-Song-Quellen beschaffen ODER Offsets neu berechnen.
2. (D/menschlich) D-K3-154-Leitsätze: vor jedem neuen Re-Gate §4-Kurzabnahme; kein neues Training ohne Hör-Beleg.
3. (B/CPU, nach Sweep-Green) Kanalsatz-A/B (Regel 6) + DRT-8-Ganz-Titel für den Rückbau-Kanal.
4. (C/GPU, ganz am Ende) ggf. Rückbau-Kopf nach D1-Architektur (drcinv als Open-Source-Referenz) — nur nach D3/D4-gestützter Gate-Definition.

**Master-Finish/Lautheit**
5. (B/CPU-billig) **Mess-Belege erzeugen** (pyloudnorm BS.1770-4: input/output LUFS, True Peak, LRA auf den Vertrags-Referenztiteln) → `aurik.loudness_gate_evidenz/1`-JSON → Gate grün. Erst DANN darf die Disziplin-Zeile Evidenz tragen.
6. (B/CPU) defekt-spezifischer Kanal `lautheit`: Paar-Erzeugung (`erstelle_schadens_proben.py` Rezept `lautheit`) → Manifest (maschinenlokal) → Training (`train_witness_detektor.py --klassen lautheit`, Trainings-Freigabe = eigener belegter Schritt; Pin-Test `test_trainer_defaults_ohne_lautheit…` bewusst anzupassen) → DRT-5/8-Gate.
7. (D/menschlich) True-Peak-Handling-Verifikation am Export (Messung „approximate true peak“ vs. BS.1770-4-TP-Meter — 4×-Oversampling-Differenz dokumentieren).
8. (D/menschlich) §4-Sign-off nur nach Regel 6 (Kanalsatz-A/B) — Lautheits-Konfundierung der 28.11.-Urteile bleibt maßgeblich (pegel-gematchte Proben).

## 4. Änderungen (Datei + Zeile)

| Datei | Änderung |
|---|---|
| `backend/core/dsp/witness_detektor.py:45–48` | Witness-Klassen-Registrierung `"lautheit": "models/witness_lautheit/witness.pt"` + Kommentar (Checkpoint ausstehend → fail-closed 0.0 mit §V6-Warnung) |
| `scripts/verify_lautheit_gate_evidenz.py` (NEU, 239 Zeilen) | Loudness-Gate-Evidenz-Gerüst: Schema `aurik.loudness_gate_evidenz/1`; Schwellen Z. 42–49 (TP ≤ −1 dBTP, ±1 LU, LRA-Boden, −14 LUFS Streaming-Ziel, −70/−10-Gates); `pruefe_beleg` Z. 95 (rein, deterministisch); `--vorpruefung` Z. 172 (statischer Selbsttest, Quelltext-Pins Z. 183–190); `main` Z. 208 (Exit 0 bestanden / 1 fail-closed / 2 Nutzungsfehler) |
| `tests/unit/test_loudness_gate_evidenz.py` (NEU, 175 Zeilen) | 14 modell-freie Vertragstests (§5) |
| `.github/FILE_REGISTRY.md:794–795` | 2 Registry-Zeilen (Wortlaut §7) |

**Bewusst NICHT geändert:** `.github/WETTBEWERBS_PARITAET.md`, `.github/SOTA_DEFICIT_REGISTER.md` (verboten) — Vorschlagszeilen nur hier im Report (§8). Keine Flag-Datei, kein Modell, kein Manifest (maschinenlokal, nicht im Worktree).

## 5. Testgerüst (fail-closed, unit-testbar, keine Läufe)

`tests/unit/test_loudness_gate_evidenz.py` — 14 Tests:

1. fail-closed ohne Beleg (Funktion + Exit 1)
2. bestanden mit konformem Beleg (Exit 0)
3. falsches Schema ⇒ NEIN
4. fehlendes Pflichtfeld ⇒ NEIN
5. inkonsistente Deltas ⇒ NEIN
6. Zielband verfehlt ⇒ NEIN
7. True Peak > −1 dBTP ⇒ NEIN
8. LRA-Verlust ⇒ NEIN (Dynamik-Boden)
9. `--vorpruefung`: Infrastruktur ok, `gate_bestanden=false`, keine Messung, Disziplin OFFEN, Exit 1
10. `--vorpruefung --beleg` mit konformem Beleg ⇒ Exit 0
11. Quelltext-Pin: kein Audio-I/O, kein torch/numpy, kein Flag-Import, kein CUDA
12. Schwellen-Pin (EBU R 128 / BS.1770-4 / Salai 2026)
13. Witness-Klasse `lautheit` registriert + fail-closed 0.0 ohne Checkpoint
14. Trainer-Defaults ohne `lautheit` (kein automatisches Training)

## 6. Testergebnisse & Verifikation — EHRLICHER STATUS

- **Ausgeführt:** nichts (kein Shell-/Exec-Tool in dieser Agent-Umgebung verfügbar; nur Lese-/Edit-/Git-Inspektions-Werkzeuge). Es wurden **keine** Testergebnisse behauptet.
- **Statisch gegengeprüft (manuell):** Fixture-Delta-Konsistenz von Hand gerechnet (alle 8 NEIN-Fälle treffen genau einen Gate-Arm); Quelltext-Pins via grep auf die neuen Dateien verifiziert (keine verbotenen Importe enthalten); Import-/Struktur-Muster 1:1 den grünen Haus-Tests `test_witness_kopf_wiring.py` / `test_witness_trainer_variante_c.py` nachgebildet; `witness_schaden_kanal`/`witness_kanal_verfuegbar` lesen `_ROOT` zur Laufzeit (monkeypatch-fähig, Signatur gelesen).
- **Vom Manager auszuführen (Pflicht vor Merge):**

  ```
  /media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/python -m pytest tests/unit/test_loudness_gate_evidenz.py -q
  /media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/ruff check scripts/verify_lautheit_gate_evidenz.py tests/unit/test_loudness_gate_evidenz.py backend/core/dsp/witness_detektor.py
  ```

  Erwartet: 14 passed; ruff clean. Zusätzlich Smoke (ohne Messung): `python3 -B scripts/verify_lautheit_gate_evidenz.py --vorpruefung` ⇒ Exit 1, `"gate_bestanden": false`, `"infrastruktur_ok": true`.

## 7. FILE_REGISTRY-Zeilen (eingetragen in `.github/FILE_REGISTRY.md:794–795`)

```
| scripts/verify_lautheit_gate_evidenz.py | ACTIVE | scripts | ja | — | Loudness-Gate-Evidenz-Gerüst Master-Finish/Lautheit (Disziplin OFFEN, 2026-12-12, modell-frei): prüft `aurik.loudness_gate_evidenz/1`-Belege gegen SOTA-Schwellen (EBU R 128 v5: −1 dBTP, ±1 LU Zielband, LRA-Never-worsen-Boden; Streaming-Ziel −14 LUFS); misst nichts selbst; `--vorpruefung` als statischer Gerüst-Selbsttest (kein Audio-I/O, kein torch/numpy, kein Flag-Import); fail-closed Exit 1 ohne bestandenen Beleg; Quellen im Report `.kun/research/w2-dynamik-master-kanal.md`. |
| tests/unit/test_loudness_gate_evidenz.py | ACTIVE | testing/unit | ja | — | Loudness-Gate-Evidenz-Vertragstests (2026-12-12, 14 Stück, modell-frei, keine Messung): fail-closed ohne/ungültigen Beleg, alle drei Schwellen-Arme (Zielband/True Peak/LRA-Boden), Delta-Konsistenz, `--vorpruefung`-Gerüst-Pins (kein Audio-I/O, kein Flag-Import, kein CUDA), Schwellen-Pin, Witness-Klassen-Registrierung „lautheit“ fail-closed ohne Checkpoint (0.0), Trainer-Defaults ohne „lautheit“ (kein automatisches Training). |
```

Hinweis Write-Gate: `scripts/repo_search.py --before-create` konnte mangels Shell nicht ausgeführt werden; die manuelle Entsprechung wurde durchgeführt (grep auf `verify_lautheit`, `loudness_gate`, `aurik.loudness`, `witness_lautheit`, `use_witness_kopf_lautheit` → 0 Kollisionen; kanonische Muster `verify_witness_kopf_gate.py`/`test_witness_kopf_gate.py` übernommen statt dupliziert). Vor dem Commit bitte zusätzlich `python scripts/repo_search.py --before-create scripts/verify_lautheit_gate_evidenz.py` ausführen.

## 8. EXAKTE Vorschlagszeilen für den Manager (nicht eingetragen!)

### 8.1 `.github/WETTBEWERBS_PARITAET.md` — Ersatz der Zeilen 74 und 77 (Status bleibt OFFEN)

Zeile 74 (Dynamik-Rückbau):

```
| Dynamik-Rückbau (Überkompression) | RX | OFFEN | **Sinn-Beweis 2026-11-18: kompression 0/3 besser, ΔMOS −0,023 (neutral)**; Witness-Kanal `dynamic_compression_excess` maschinell gate-bestanden + verdrahtet (Flag AUS, §4-Flip); **§4-Aktivierung blockiert: Probe steht aus, Render 0 Paare (Voll-Song-Quellen fehlen, D-K3-115)**; SOTA-Basis 2024–2026 kartiert: DRC/Expansion-Inversion TASLP 2026/arXiv 2411.04337, JAES 2024 `10.17743/jaes.2022.0155`, JASA 2025 `10.1121/10.0037302`, AJA 2026 `10.1044/2026_aja-25-00171` (`.kun/research/w2-dynamik-master-kanal.md` §2.1) | (1) Voll-Song-Quellen für `dynamic_compression_excess` wiederbeschaffen ODER Manifest-Offsets auf vorhandene Ausschnitte neu berechnen (D-K3-115); (2) Kanalsatz-A/B (Regel 6) + §4-Hör-Sign-off; (3) danach Paar-/Titel-Erweiterung über den DRT-Zyklus — SOTA-Kopf-Kandidaten (drcinv, D1) erst nach §4-Kurzabnahme gemäß D-K3-154-Leitsätzen |
```

Zeile 77 (Master-Finish/Lautheit):

```
| Master-Finish/Lautheit | RX Loudness Control | OFFEN | Glue-Stage aktiv, Hör-Invarianten geschützt; **Sinn-Beweis 2026-11-18: lautheit 0/3 besser, ΔMOS −0,024 (neutral); n=10 (signal10c): 2/10 besser, ΔDefektlast-Mittel +0,025, ΔMOS-Mittel −0,016 — Kriterium (a) verfehlt**; Loudness-Gate-Evidenz-Gerüst seit 2026-12-12 (`scripts/verify_lautheit_gate_evidenz.py`, Schema `aurik.loudness_gate_evidenz/1`, Schwellen EBU R 128 v5/BS.1770-4: ±1 LU um −14 LUFS, True Peak ≤ −1 dBTP, LRA-Never-worsen-Boden) — **fail-closed: ohne Mess-Beleg NICHT bestanden**; Witness-Klasse `lautheit` registriert (Checkpoint ausstehend); `audio_exporter.py:798–814` misst bereits input/output_integrated_lufs + input_lra; SOTA-Evidenz Salai 2026 (`10.59324/stss.2026.3(4).11`): Über-Lautheit bringt keinen perzeptuellen Gewinn (`.kun/research/w2-dynamik-master-kanal.md` §2.2) | (1) BS.1770-4-Mess-Belege auf den Vertrags-Referenztiteln erzeugen (pyloudnorm, CPU-billig, B-Welle nach Sweep-Green) + Gate grün; (2) defekt-spezifischer Kanal `lautheit`: Paar-Erzeugung (`erstelle_schadens_proben.py` Rezept `lautheit`) → Training → DRT-5/8-Gate; (3) Kanalsatz-A/B (Regel 6) + §4-Hör-Sign-off mit pegel-gematchten Proben (28.11.-Befund zur Lautheits-Konfundierung beachten) |
```

### 8.2 `.github/SOTA_DEFICIT_REGISTER.md` — zwei neue Zeilen (IDs vom Manager vergeben)

```
| D-K3-XXX | **Loudness-Gate-Evidenz-Gerüst Master-Finish/Lautheit** (Schema `aurik.loudness_gate_evidenz/1`, 2026-12-12): Skript + 13 modell-freie Vertragstests stehen; fail-closed — ohne BS.1770-4-Mess-Beleg ist das Gate NICHT bestanden, die Disziplin bleibt OFFEN. Schwellen SOTA-belegt (EBU R 128 v5, Salai 2026). | K3 | musik | `scripts/verify_lautheit_gate_evidenz.py`, `tests/unit/test_loudness_gate_evidenz.py`, `.kun/research/w2-dynamik-master-kanal.md` | offen | Mess-Belege auf den Vertrags-Referenztiteln erzeugen (pyloudnorm BS.1770-4, CPU-billig, nach Sweep-Green) + Gate grün; danach True-Peak-Messweg (4×-Oversampling) am Export verifizieren | `scripts/verify_lautheit_gate_evidenz.py` |
| D-K3-XXX | **Witness-Kanal `lautheit` (Master-Finish/Lautheit)** — Klassen-Registrierung steht (`witness_detektor.py:45–48`), Checkpoint + Klassen-Paare fehlen; kein automatisches Training (Pin-Test); Kanal liefert bis dahin fail-closed 0.0 (§V6 (copilot-instructions.md)-Warnung). | K3 | musik | `backend/core/dsp/witness_detektor.py`, `tests/unit/test_loudness_gate_evidenz.py` | offen | Paar-Erzeugung über Rezept `lautheit` (`erstelle_schadens_proben.py`) + Manifest-Eintrag (maschinenlokal) → Training (`train_witness_detektor.py --klassen lautheit`, eigene Trainings-Freigabe) → DRT-5/8-Gate → Kanalsatz-A/B (Regel 6) → §4 | `scripts/train_witness_detektor.py`, `scripts/verify_witness_kopf_gate.py` |
```

## 9. Compliance-Check der harten Regeln

| Regel | Status |
|---|---|
| Keine `use_*`-Flag-Flips | ✅ kein Flag geändert; Gate-Skript importiert `music_model_flags` nicht (Pin-Test) |
| Kein Training / keine GPU / keine Messkampagnen | ✅ nur reine Daten-Fixtures; kein torch/numpy/Audio-I/O im Gate-Skript (Pin-Test); torch-Import im bestehenden `witness_detektor.py` unverändert |
| Keine Änderung an SOTA_DEFICIT_REGISTER / WETTBEWERBS_PARITAET | ✅ nur gelesen; Vorschläge ausschließlich hier in §8 |
| Kein git commit | ✅ nichts committet (Worktree-Status: 4 geänderte/neue Dateien uncommitted) |
| §G5 Determinismus | ✅ keine Zufalls-/Zeitquellen in den neuen Dateien |
| §V6 Silent-Failure | ✅ jeder Fehlerpfad meldet (Warnung/`grund`-Feld), nie stilles Bestehen |
| Belegpflicht / nichts erfinden | ✅ alle Kernzahlen aus live abgerufenen Abstracts oder als „n. v.“ markiert; Testergebnisse nicht behauptet (§6) |
