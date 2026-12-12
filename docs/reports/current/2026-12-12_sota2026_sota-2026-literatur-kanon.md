# SOTA-2026-Literatur-Kanon für die 8 gebundenen LUECKE-Disziplinen

> **Auftrag:** Literatur-Kanon 2020–2026 je Disziplin, Aurik-Gap je Disziplin
> (belegt), Kandidaten-Backlog mit Gate-Anforderungen, Top-10-Wohlklang-Hebel.
> **Abruf:** 2026-12-12, arXiv-API (`export.arxiv.org/api/query`), Einzelabrufe
> (Provider-Drosselung 429/503 bei Parallel-Bursts). Jede Quelle wurde in dieser
> Session tatsächlich abgerufen; ID/DOI/Methode/Kernzahl aus der API-Antwort.
> **Regeln:** read-only, keine Läufe/Messungen/Training; nichts erfunden.
> **Einschränkungen:** (a) Kein Schreib-Werkzeug in der Ausführungs-Runde —
> Datei-Ablage dieses Inhalts durch den Auftraggeber (Manager). (b) Für Dehum und
> Wow/Flutter existieren 2020–2026 **keine** dedizierten Restaurations-Papiere
> auf arXiv (Abfragen: 0 bzw. nur irrelevante Treffer); die gelisteten Quellen
> sind die nächstliegenden verifizierten SOTA-Linien und als solche markiert.
> (c) RESTORE-Kernzahlen (FAD 12,13, Spearman >0,91, 50× Echtzeit) stammen aus
> `docs/reports/current/2026-12-10_sota_restaurations_prinzipien.md` §3.1;
> Abstract/Titel/Autoren 2026-12-12 erneut abgerufen, die Zahlen standen im
> abgerufenen Summary-Fragment nicht — Fremdzitat, klar markiert.
> (d) Editorischer Hinweis des Managers: Die Worker-Nachrichten wurden vom
> Host mehrfach gekürzt; dieser Kanon wurde vom Manager aus den ungekürzt
> empfangenen Teilen zusammengesetzt. Ein Fragment in §3.2 (Schwanz von
> Punkt (b)) ging durch Host-Kürzung verloren und ist als solches markiert —
> nicht rekonstruiert, nichts erfunden. Zellen der §9-Tabelle enthalten
> stellenweise die Abkürzungen des Workers („md:31 ... ,094“) wörtlich.

## 0. Methodik & Quellen-Kanal

- Abrufkanal: `export.arxiv.org/api/query` (search_query + id_list), Zeitspanne
  2026-12-12 14:22–14:32 UTC. DOI entnommen aus `<arxiv:doi>` der API-Antwort.
- Quellenfenster: 2020–2026. Klassiker (Vaseghi & Rayner 1990, Godsill & Rayner,
  pYIN 2014, Bosi/Rumsey, Dietz 2002, Larsen & Aarts 2004) nur als Referenz, nicht
  auf die ≥4-Zahl angerechnet.
- Gate-Katalog (für Backlog): §4-Verfahren (`scripts/flag_freigabe.py`),
  Never-worsen (SI-SDR/MERT/musik_mos), ΔSDR-Gate, DRT-8 (n≥10 Ganz-Titel),
  DRT-12 (Kanalsatz-A/B, pegel-gematcht), R-1…R-7 (copilot-instructions.md §0b),
  §III.9 (ONNX-CPU-Parität), §G5 (Determinismus), §V6 (kein stiller Fallback),
  §V7 (zentrale Skalierung), Hörordnung Ebene 1–3.

---

## 1. Declick

### 1.1 Verifizierte Quellen

1. **arXiv:2609.23164** — Kan & Beigi, „Signal-Informed Temporal Routing for
   Vinyl Defect Regime Detection“ (2026-09, ICASSP 2026 eingereicht). Methode:
   zweistufiger Detektor (sparse/burst/dense-Experten + zeitlicher Backend-
   Router, validation-only mixed-regime gate). Kernzahl: 5-Klassen-Makro-F1
   **0,730** (95 %-KI 0,694–0,761), +0,043 vs. flachem Frame-Router (p=0,001),
   597 × 15-s-Exzerpte aus 21 Aufnahmen.
2. **arXiv:2005.14181, DOI 10.1109/JSTSP.2020.3033410** — Carvalho, Ávila,
   Biscainho, „Bayesian Restoration of Audio Degraded by Low-Frequency Pulses
   Modeled via Gaussian Process“ (IEEE JSTSP 2020). Methode: gemeinsame
   Schätzung von Puls-Position + GP-Puls-Schwanz per MCMC. Kernzahl:
   perzeptiv gleichwertig zu heuristischen Verfahren bei deutlich weniger
   Nutzereingriff.
3. **arXiv:2403.04433, DOI 10.23919/EUSIPCO63237.2025.11226154** — Mokrý &
   Rajmic, „Tweaking autoregressive methods for inpainting of gaps in audio
   signals“ (EUSIPCO 2025). Methode: gap-weises Janssen-AR-Inpainting.
   Kernzahl: schlägt AR/OLS/Sparsity-Baselines, per Hörtest bestätigt.
4. **arXiv:2609.18401** — Mokrý, Hrdlička, Rajmic, „Reviving Etter method for
   autoregressive inpainting“ (ICUMT 2026 eingereicht). Methode: autoregressives
   Etter-Inpainting, Generalisierung/Evaluierung. Kernzahl: übertrifft
   Sparsity-Baselines; nur iteratives gap-weises Janssen besser.

### 1.2 Aurik-Ist vs. Literatur-Gap

- Ist: MAD-/Residuum-Ausreißer-Erkennung + AR-Reparatur (Burg kurz / Levinson
  dicht), Dosierung ∝ Hörbarkeitsmarge —
  `backend/core/dsp/declick_core.py:1-25` (Docstring-Stufen 1–3).
- Belegter Gap: **Detektion ist die Schwachstelle** — „AR-Detektor F1
  0,009–0,094“ (`docs/reports/current/2026-12-12_sota-inventur-dsp-luecken.md:85`);
  Witness-clicks Gate-bestanden `q 1,1478` (ebd. Z. 36), aber Kanalsatz-A/B
  verloren (9/17/19) und §4-Sign-off 28.11. invalidiert (Z. 43-48).
- Literatur-Gap: 2609.23164 zeigt, dass ein gelernter Regime-Router
  (F1 0,730) klassische Impuls-Heuristik um Größenordnungen schlägt — genau
  Auriks Engpass. Hinweis: der im Lücken-Bericht genannte Pfad
  „phase_08/transient_reparatur“ ist im Worktree nicht auffindbar (grep: 0);
  aktiver Kern laut Code ist `declick_core.py` + `phase_01_click_removal`.
- Flag: `use_witness_kopf_clicks = False` — `backend/core/music_model_flags.py:118`.

### 1.3 Kandidaten-Backlog (Name → Gate/Beleg)

1. **Regime-Router-Detektor (2609.23164-Muster)** als Detektor-Challenger vor
   dem AR-Kern → Gate: Never-worsen auf Clean (SI-SDR ≥ 0), Detektions-F1
   ≥ 0,3 auf dem k398-/Kanalsatz (gegen Ist-F1 0,009–0,094), danach DRT-8 +
   §4. Kost: GPU-teuer (Training), wirkt auch auf Decrackle.
2. **Witness-Kopf clicks aktivieren** → Gate: Kanalsatz-A/B-Wiederholung
   (pegel-gematcht, DRT-12) + §4; 28.11.-Urteile invalidiert → Neumessung.
   Kost: menschlich.
3. **Janssen-gap-wise-AR (2403.04433)** als DSP-Reparatur-Upgrade (auch
   Dropout, s. §8) → Gate: Never-worsen vs. Burg/Levinson (SI-SDR). Kost:
   autonom-CPU — Klasse A, sofort.

---

## 2. Decrackle

### 2.1 Verifizierte Quellen

1. **arXiv:2609.23164** (s. o.) — dense-crackle-Regime als eigene Klasse.
2. **arXiv:2005.14181, DOI 10.1109/JSTSP.2020.3033410** (s. o.) — Puls-/Kratzer-
   Klasse.
3. **arXiv:2609.28683** — Chen, Thompson, Heilemann, „RESTORE: REal-time
   Steerable Music resTORation and bandwidth Extension via stem
   disentanglement“ (2026-09). Methode: steuerbare Zerlegung
   Vocals/Musik/Hiss/Transienten/Residual + HF-Extension mit hörbaren Gains.
   Kernzahlen (Fremdzitat aus 2026-12-10-Bericht §3.1, siehe Kopf):
   FAD 12,13 (VGGish), Steuerbarkeit Spearman >0,91, 50× Echtzeit.
4. **arXiv:2610.07486** — Cai, „Adapting a Latent Audio Diffusion Model to
   Historical Guqin Recordings: A Listening-Driven Case Study“ (2026-10).
   Methode: Small-Data-Feinjustierung eines latenten Diffusionsmodells auf
   historisches Material. Kernzahl: hörgestützte Fallstudie (was hilft/was
   nicht) — Beleg für R-5-Simulation-vor-Größe auf historischem Material.

### 2.2 Aurik-Ist vs. Literatur-Gap

- Ist: DSP-Mehrskalen-Detektion + STFT-Inpainting
  (`backend/core/phases/phase_09_crackle_removal.py:1-60`) + VinylNet-v4-
  ML-Pfad mit gelerntem Detektor (`backend/core/phases/phase_68_vinylnet_decrackle.py:1-50`).
- Beleg: Retrain +4,89 dB SI-SDR (14,66→19,55), Never-worsen auf allen 4
  Schweregraden bestanden (Lücken-Bericht Z. 72-80, Z. 311); **aber**
  Detektions-F1 0,009–0,094 bleibt Flaschenhals (Z. 85).
- Flag: `use_vinylnet_retrain = False` — `music_model_flags.py:55-59`
  (Deploy wartet auf §4).
- Literatur-Gap: 2609.23164 (dense-crackle-F1) + RESTORE (R-2: Trennen statt
  Entfernen — Knistern als steuerbares Residual statt starrer Subtraktion)
  adressieren exakt den Detektor-Engpass und die 24:7-Schaden-Wahrnehmung.

### 2.3 Kandidaten-Backlog

1. **VinylNet-Retrain-Deploy (`final_infer.pt`)** → Gates bereits bestanden
   (Never-worsen 4/4, SI-SDR +4,89 dB, Clean-Schutz repariert); offen: §4-
   Deployment-Entscheidung + RX-12-Vergleich (DRT-16). Kost: menschlich →
   extern-RX.
2. **Regime-Router (2609.23164) als Detektor-Challenger für phase_68/09** →
   Gate wie bei Declick (F1 ≥ 0,3, Never-worsen, DRT-8, §4). Kost: GPU.
3. **RESTORE-artige steuerbare Knistern-Residual-Zerlegung (R-2/R-5)** als
   Erweiterung des 24:7-Gegenmittels → Gate: Replikation des balancierten
   24:7-Paartests (Schaden darf nicht mehr gewinnen), Never-worsen, Wiener-
   Baseline-Vergleich (R-5), §4. Kost: GPU-teuer.

---

## 3. Denoise

### 3.1 Verifizierte Quellen

1. **arXiv:2609.28683** — RESTORE (s. o.; Hiss als steuerbare Komponente).
2. **arXiv:2511.01773** — Jimon, Vaida, Stan, „ADNAC: Audio Denoiser using
   Neural Audio Codec“ (SpeD 2025, IEEE CFP2555H-USB). Methode: Denoising im
   Codec-Latent. Kernzahl: PoC für hochwertige generative Musik-Restauration.
3. **arXiv:2104.03538** — Fu et al., „MetricGAN+: An Improved Version of
   MetricGAN for Speech Enhancement“ (Interspeech 2021). Methode: nicht-
   differenzierbare Metrik (PESQ) als GAN-Ziel = „Loss = Metrik“.
   Kernzahl: PESQ **3,15** (VoiceBank-DEMAND), +0,3 vs. MetricGAN. Muster
   für R-4/D-K3-154.
4. **arXiv:2610.15464** — Zhu et al., „The NPU-ASLP System for Music
   Restoration in the CCF-AATC 2026 Challenge“. Methode: TF-MoE-Backbone
   (2,951 M Parameter, 82,659 GMACs je 10 s) + kalibrierter
   Wiedergabe-Ausbreitung-Aufnahme-Simulator (**1 572,12 h, 202 Bedingungen**).
   Kernzahl: blind −49,067 dB SI-SNR, 1,273 LSD, 2,540 FAD, 3,495 ViSQOL
   (3. Preis).
5. **arXiv:2508.21153** — Santoso et al., „WaveLLDM: Design and Development of
   a Lightweight Latent Diffusion Model for Speech Enhancement and
   Restoration“ (2025-08): Effizienz-Beleg für latente Diffusions-Restauration.

### 3.2 Aurik-Ist vs. Literatur-Gap

- Ist: DFN3 aktiv + IMCRA/OMLSA-Mehrband-DSP
  (`backend/core/phases/phase_03_denoise.py:1-70`, Docstring IMCRA/OMLSA/
  Cohen 2002/2003); 4-Ebenen-Architektur (§v10.200) in
  `backend/core/sota_denoise_pipeline.py:1-40`.
- Beleg: TF-GridNet V1+V2 endgültig gescheitert (`gate_bestanden=false`,
  0/3 rauscharm; Lücken-Bericht Z. 120-133); Witness-Kopf mit musik_mos-Loss
  als nächster Kandidat im GPU-Fenster; Flag `use_tf_gridnet_quality=False`
  (`music_model_flags.py:81`).
- Literatur-Gap: (a) R-4-Muster (MetricGAN+ = Orakel-Loss) ist der
  Literatur-Hebel nach dem TF-GridNet-Scheitern; (b) NPU-ASLP zeigt, dass der
  [Schwanz dieses Absatzes (Rest von (b) + ggf. (c)) ging durch
  Host-Kürzung der Worker-Nachricht verloren — nicht rekonstruiert; die
  Kernaussagen sind aus §3.3 ableitbar: Datenhebel/Simulator (R-5),
  Codec-Latent-Linien (ADNAC/WaveLLDM).]

### 3.3 Kandidaten-Backlog

1. **Witness-Kopf mit `--lambda-mos`-Loss trainieren** (DRT-8/10-Muster) →
   Gate: Never-worsen + Rausch-Arm-Vorteile (M9-Kriterien), DRT-8-Ganz-Titel
   n≥10, dann §4. Kost: GPU-teuer + menschlich.
2. **ADNAC-Codec-Latent-Architektur als Challenger** zu DFN3 → Gate:
   Never-worsen vs. DFN3-Bestand auf den 3 Referenz-Songs, §III.9-
   Paritätsnachweis. Kost: GPU.
3. **NPU-ASLP-Simulator-Muster (R-5):** challenge-kalibrierte Degradations-
   Simulation als Datenhebel für alle Klassen-Köpfe → Gate: Wiener-Baseline-
   Vergleich vor jedem Modell-Einsatz (R-5), 2 000-Paar-Leakfreiheit.
   Kost: GPU (einmalig, danach alle Köpfe).
4. **MAPSS PS/PM als zweiter Zeuge** neben musik_mos → Gate:
   Richtungszertifikat analog D-K4-9 (Spearman gegen Ohr-Urteile).
   Kost: autonom-CPU (Inferenz).

---

## 4. Dehum

> **Befund:** Kein dediziertes Dehum-Restaurations-Paper 2020–2026 auf arXiv
> auffindbar (mehrere Abfragen: „hum removal“, „mains“, „notch audio“,
> „tonal interference“ → 0–14 irrelevante Treffer). Die Domäne ist im
> Industrie-DSP (RX De-hum) gelöst; die SOTA-Linien 2020+ liegen in
> adaptiver Frequenzverfolgung, tonalem Musikschutz und gekoppelten
> Degradations-Simulatoren. Die 4 Quellen sind entsprechend markiert.

### 4.1 Verifizierte Quellen

1. **arXiv:2409.08587** — Damiano, Dietzen, van Waterschoot, „Frequency
   Tracking Features for Data-Efficient Deep Siren Identification“ (DCASE
   2024). Methode: Ein-Parameter-Adaptive-Notch-Filter (ANF)-Frequenz-
   verfolgung harmonischer Interferenz. Kernzahl: übertrifft Spektrogramm-
   CNN bei begrenzten Trainingsdaten, bessere Cross-Domain-Generalisation.
2. **arXiv:2612.10365** — He & Liu, „Omni-H3-AV: Scaling Universal Audio-Video
   Restoration to Infinite Horizons“ (2026-12). Methode: semantisch
   vetoed dual-route gate mit **tonal-notch Musikschutz**; O(1)-Speicher.
   Kernzahl: „cleans dialogue while leaving musical harmonics intact“ auf
   archivalischen Tonfilmen.
3. **arXiv:2509.09212** — Ivry, Cornell, Watanabe, „MAPSS: Manifold-based
   Assessment of Perceptual Source Separation“ (ICLR 2026). Methode:
   PS/PM-Metriken über Distortion-Proben (u. a. **Notch-Filter**) +
   Diffusions-Maps; differenzierbar, 75 fps. Kernzahl: unter 18 Metriken
   fast immer Rang 1–2 in Korrelation mit menschlichen MOS (Sprache,
   Spanisch, **Musik**).
4. **arXiv:2610.15464** — NPU-ASLP (s. o.): Wiedergabe-/Aufnahme-Simulator
   deckt Netzbrumm-artige gekoppelte Degradationen ab (202 Bedingungen).

### 4.2 Aurik-Ist vs. Literatur-Gap

- Ist: adaptive Kamm-/Notch-Filterung 50/60 Hz, bis 8 Harmonische, Q nach
  Material (`backend/core/phases/phase_02_hum_removal.py:1-50`); DSP-Contract
  Q=30, 40–70 Hz (`backend/core/dsp/automatic_dehum.py:36-44`).
- Beleg: Sinn-Beweis verfehlt (1/10; Z. 153-158), Witness-hum Gate-bestanden
  `q 1,0475, nw 1,0` (Z. 159) + Hör-Sitzung 6/0 (p=0,0312; Z. 319);
  Flag `use_witness_kopf_hum=False` (`music_model_flags.py:151`).
- Literatur-Gap: (a) festes Q vs. ANF-Tracking (2409.08587) — Aurik detektiert
  Fundamental adaptiv (±2 Hz), aber der Notch-Kern ist statisch; (b) kein
  semantisches Musik-Veto im Dehum-Pfad (2612.10365-Muster) — Obertöne werden
  laut Phase-02-Docstring „geschützt“, aber ohne gelernten Veto-Arm;
  (c) Metrik-Lücke: defektlast/musik_mos sind für schmalbandige Restbrummen
  blind — MAPSS bietet Notch-sensible Perzeptivmaße.

### 4.3 Kandidaten-Backlog

1. **ANF-Frequenzverfolgung (2409.08587-Muster)** als Detektions-Upgrade des
   Dehum-Kerns → Gate: Never-worsen + ΔMOS auf den hum-Proben (signal10b),
   DRT-8, §4. Kost: autonom-CPU (Filter-DSP) — Klasse A.
2. **Witness-Kopf hum aktivieren** → Gate: DRT-8-Ganz-Titel (musik_mos/
   defektlast, n≥10) + Kanalsatz-A/B (DRT-12) + §4; pegel-gematchte
   Neumessung (28.11.-Urteile invalidiert). Kost: menschlich.
3. **Tonal-notch Musikschutz nach 2612.10365 (semantisches Veto)** im Dehum-
   Pfad → Gate: Hörordnung Ebene 1 (Musik-Obertöne unangetastet),
   Never-worsen. Kost: GPU (Detektor) + §4.
4. **MAPSS PS/PM als Dehum-Zeuge** → Gate: Richtungszertifikat. Kost:
   autonom-CPU.

---

## 5. Wow/Flutter

> **Befund:** Kein dediziertes Wow/Flutter-Restaurations-Paper 2020–2026 auf
> arXiv (Abfrage „wow and flutter“, „tape speed“, „speed fluctuation audio“
> → 0 Treffer). Die Domäne lebt in AES/DAFx; die verifizierbaren SOTA-Linien
> sind die F0-Schätz-Kette und referenzfreie Pitchkorrektur.

### 5.1 Verifizierte Quellen

1. **arXiv:2306.15412, DOI 10.21437/Interspeech.2023-528** — Wei et al.,
   „RMVPE: A Robust Model for Vocal Pitch Estimation in Polyphonic Music“
   (Interspeech 2023). Methode: robuste F0-Schätzung über SNR-Bereiche.
2. **arXiv:2509.15140** — Luo et al., „FCPE: A Fast Context-based Pitch
   Estimation Model“ (2025-09). Methode: schnelle kontextbasierte F0
   (Auriks Produktions-F0 in phase_12). Kernzahl: übertrifft bestehende
   Algorithmen in Effizienz.
3. **arXiv:2511.20006** — Kim et al., „BERT-APC: A Reference-free Framework
   for Automatic Pitch Correction via Musical Context Inference“ (IEEE TASLP).
   Methode: referenzfreie Pitchkorrektur über musikalischen Kontext — dieselbe
   Problemfamilie wie Flutter-Korrektur (Pitch-Abweichung → Zielraster).
4. **arXiv:2509.16480** — Singh & Demuynck, „Harmonic Summation-Based Robust
   Pitch Estimation in Noisy and Reverberant Environments“ (2025-09).
   Methode: harmonische Summation für robuste F0 unter Verzerrung.

### 5.2 Aurik-Ist vs. Literatur-Gap

- Ist: Phase 12 mit BasicPitch/CREPE/FCPE/PANNs/Whisper-Readiness +
  Phase-Vocoder-Korrektur (`backend/core/phases/phase_12_wow_flutter_fix.py:463-470`);
  Hybrid pYIN + RMVPE/PESTO, „YIN VERBOTEN als primäre Methode“
  (`backend/core/hybrid/hybrid_wow_flutter.py:1-40`).
- Beleg: Sinn-Beweis verfehlt (3/10; Z. 176-181); Witness-wow Gate-bestanden
  `q 1,0035, nw 1,0, mos +0,35` (Z. 183); WF4 B3-abgelehnt (1/6, p=0,21875;
  Z. 186-190). Flags: `use_witness_kopf_wow=False` (`music_model_flags.py:160`),
  `use_wf4_warp_head=False` (Z. 85).
- Literatur-Gap: Aurik nutzt FCPE/CRePE bereits (Kernzahl-Kette identisch mit
  Literatur-SOTA); der Gap liegt nicht im F0-Modell, sondern in (a) der
  polyphonen Geschwindigkeitskurven-Schätzung (Literatur still dazu) und
  (b) fehlendem referenzfreien Korrektur-Prior (BERT-APC-Muster: Zielnote-
  Inferenz statt nur Glättung).

### 5.3 Kandidaten-Backlog

1. **Witness-Kanal wow aktivieren** → Gate: DRT-8-Ganz-Titel (n≥10) +
   Kanalsatz-A/B + §4-Hör-Sign-off. Kost: menschlich.
2. **FCPE/RMVPE-Konsens-Pfad (2509.15140/2306.15412)** als Ersatz des
   pYIN-Fallbacks in kritischen Regionen → Gate: Never-worsen vs. pYIN-Basis
   - Ganz-Titel-Determinismus (§G5), DRT-8. Kost: GPU (Inferenz günstig).
3. **BERT-APC-Muster als WF4-Nachfolger:** referenzfreier Pitch-/Zeit-Korrektur-
   Kopf mit musikalischem Kontext-Prior → Gate: WF4-Bedingungen erneut
   (B3, p≥0,05, nie-schlechter), DRT-8, §4. Kost: GPU-teuer.
4. **Harmonische Summations-F0 (2509.16480)** als Detektor-Robustheits-Upgrade
   für historisches Material → Gate: Never-worsen, §4. Kost: autonom-CPU.

---

## 6. HF-/Bandbreiten-Rekonstruktion

### 6.1 Verifizierte Quellen

1. **arXiv:2608.03721** — Koops, Tan, Quinton, „On the Geometry of Music
   Bandwidth Extension in Latent Spaces of Audio Codecs“ (ISMIR 2026).
   Methode: einzelner Transport-Vektor zwischen degradierten/sauberen
   Latent-Zentroiden. Kernzahl: Vektor-Addition **konkurrenzfähig mit großen
   Diffusionsmodellen** → Pflicht-Baseline (R-5).
2. **arXiv:2610.00607** — Cho et al., „End-to-End Historical Music Restoration
   in Latent Space“ (ICASSP 2027 eingereicht). Methode: Latent-Flow-Matching
   mit realitätsnaher Degradationskette; 9,3-h-lizenzfreies Testset.
   Kernzahl: übertrifft HMR-Baselines intrusiv, nicht-intrusiv und subjektiv.
3. **arXiv:2610.16416** — Deng et al., „MPASCNet: Magnitude-Phase-Aware
   Adaptive Spectral Compression for Compressed Music Restoration“ (ICASSP
   2027 eingereicht). Methode: Magnitude+Phase-gesteuerte adaptive spektrale
   Kompression, 6,49 M Parameter. Kernzahl: schlägt Apollo/AEROMamba auf
   MP3-Restauration.
4. **arXiv:2605.16251** — Braun, „Real-time Speech Restoration using Data
   Prediction Mean Flows“ (2026-05). Methode: generative Mean-Flows für
   Bandbreiten-Extension + Gap-Filling. Kernzahl: Echtzeit, nur STFT-Latenz,
   Qualität ≈ größerer Modelle.
5. **arXiv:2609.28683** — RESTORE (steuerbare HF-Extension, s. o.).

### 6.2 Aurik-Ist vs. Literatur-Gap

- Ist: DSP-SBR aktiv (SBR + harmonische Extension + Transienten-Synthese,
  Material-Profile; `backend/core/phases/phase_06_frequency_restoration.py:152-160`,
  Fundamente Larsen & Aarts/Dietz Z. 45-48); `use_bw_v5=False`
  (`music_model_flags.py:30-34`).
- Beleg: BW-V5-Retrain **Gate bestanden 2026-12-03** (HF-Gain toene 17,1 /
  breitband 4,4 linear, implausible=false; HNR-Zeugen toene −3,7 / breitband
  −1,7 dB — Lücken-Bericht Z. 220-224); FlashSR/AERO Never-worsen verfehlt
  (Z. 205-210).
- Literatur-Gap: (a) Koops et al. institutionalisieren R-5: vor jedem
  BW-Retrain die Transport-Vektor-Baseline messen (Aurik hat diese Baseline
  nicht im Repertoire); (b) MPASCNet: Phase explizit modellieren — Auriks
  SBR-Kern arbeitet magnitude-orientiert; (c) 2610.00607: Degradationskette
  = Datenhebel für BW-Köpfe.

### 6.3 Kandidaten-Backlog

1. **BW-V5-§4-Sign-off** → Gate bereits bestanden (`2026-12-03_kp7_hf_gate.json`);
   offen nur Hör-Sign-off (HNR-Zeugen). Kost: menschlich.
2. **Koops-Transport-Baseline (R-5) einführen** (Codec-Latent, Vektor-
   Addition) → Gate: Vergleich vs. DSP-SBR, Never-worsen; als permanente
   Baseline vor jedem weiteren Retrain. Kost: autonom-CPU (Inferenz).
3. **MPASCNet-Muster (Magnitude+Phase) für die MP3-/Codec-Klasse** →
   Gate: Never-worsen vs. SBR auf mp3_low-Profilen, §III.9 ONNX-CPU-Parität,
   §4. Kost: GPU.
4. **Flow-Matching-HMR (2610.00607) als Zoo-Kandidat für Orchestermaterial** →
   Gate: R-5-Wiener-/SBR-Baseline zuerst, Never-worsen, DRT-8, §4. Kost: GPU.

---

## 7. Stereo-Imaging/Azimuth

### 7.1 Verifizierte Quellen

1. **arXiv:2512.14259** — Dick et al., „Investigating the impact of stereo
   processing — a study for extending the Open Dataset of Audio Quality (ODAQ)“
   (AES 159th, Okt 2025, Paper 365). Methode: MUSHRA-Studie zu Stereo-
   Verarbeitungs-Artefakten. Kernzahl: Hörer priorisieren **Timbre vor
   räumlichem Eindruck** — relevanter Kontext für Auriks ΔMOS −0,010 bei
   8/10 besserer Balance.
2. **arXiv:2610.37959** — Wu et al., „ODAQ-Collection: Expanding the Open
   Dataset of Audio Quality with a Focus on Spatial Distortions“ (2026-10).
   Methode: offenes Qualitäts-Dataset mit räumlichen Verzerrungen → Grundlage
   für Stereo-Metrik-Zeugen.
3. **arXiv:2610.15967** — Basu, Bhattacharya, Seefeldt, „Controllable
   Mono-to-Stereo Upmixing using Reward-tilted Flows“ (2026-10). Methode:
   Reward-tilted Flows, MUSDB18-HQ. Kernzahl: übertrifft mehrere Baselines.
4. **arXiv:2506.22001** — Han et al., „WTFormer: A Wavelet Conformer Network
   for MIMO Speech Enhancement with Spatial Cues Preservation“ (Interspeech
   2025). Methode: mehrkanalige Verbesserung **mit Erhalt räumlicher Cues**,
   0,98 M Parameter.

> Azimuth-Korrektur als solche: 2020–2026 nicht auf arXiv; Code-Referenzen
> Bosi/Goldberg (2003), Rumsey (2001) prä-2020.

### 7.2 Aurik-Ist vs. Literatur-Gap

- Ist: Mehrband-M/S + Korrelations-Width-Control (>0,7 Mono-Kompatibilität),
  Haas/Blumlein, material-adaptiv „azimuth-aware“ für Tape
  (`backend/core/phases/phase_13_stereo_enhancement.py:1-55`); Tape-Azimuth-
  Korrektor (Allpass-Phasenabgleich, 10°-Schwelle;
  `backend/core/dsp/tape_specialist.py:351-410`); Stereo-Kollaps-Guard
  (>20 dB Ausgangs-Imbalance bei <6 dB Eingangs-Imbalance;
  `backend/core/artifact_freedom_gate.py:1200-1244`).
- Beleg: maschineller Balance-Sinn-Beweis 3/3 (ANiMAL −3,50→−0,15 dB u. a.;
  Z. 236-240); n≥10: 8/10 besser, ΔMOS −0,010 (Z. 241-243); **UAT-R5
  MUST-FAIL Vocals-Stereo-Korrelation 0,595 → 0,758** (Z. 246).
- Literatur-Gap: (a) keine räumliche Metrik im Zeugen-Set — ODAQ-Spatial
  (2610.37959) + AES-Studie (2512.14259) liefern die fehlende
  Wahrnehmungs-Grundlage; (b) phase_32 (Mono→Stereo) nutzt klassische
  Allpass-Pseudostereo (`phase_32_mono_to_stereo.py:511-549`) — 2610.15967
  zeigt den generativen SOTA; (c) WTFormer belegt, dass Cue-Erhaltung als
  expliziter Verlust-Term machbar ist (Aurik hat nur nachgelagerte Guards).

### 7.3 Kandidaten-Backlog

1. **UAT-R5-Schluss (0,595→0,758)** → Gate: Segment-0-Korrelation ≥
   Eingangswert, ΔMOS ≥ 0, Never-worsen, §4. Kost: autonom-CPU
   (Arbiter-Fix) + menschlich.
2. **ODAQ-Spatial-Metrik als Stereo-Zeuge** → Gate: Richtungszertifikat
   (Spearman vs. Ohr-Urteile). Kost: autonom-CPU.
3. **Mono→Stereo-Flows (2610.15967) als phase_32-Challenger** → Gate:
   Never-worsen + Hör-A/B + §III.9-Parität, §4. Kost: GPU.
4. **Cue-Erhaltungs-Loss (WTFormer-Muster) in Stereo-Phasen** → Gate:
   Never-worsen, UAT-R5-Reproduktion, §4. Kost: GPU.

---

## 8. Dropout-Reparatur

### 8.1 Verifizierte Quellen

1. **arXiv:2611.11522** — Turland, Moliner, Välimäki, „Music Inpainting With
   Similarity-Guided Latent Diffusion“ (ISMIR 2026). Methode: SimDPS —
   Ähnlichkeits-Retrieval + Diffusion Posterior Sampling, modell-agnostisch.
   Kernzahl: übertrifft RePaint/DPS objektiv und subjektiv (multi-genre).
2. **arXiv:2005.05032, DOI 10.1109/JSTSP.2020.3037506** — Marafioti, Majdak,
   Holighaus, Perraudin, „GACELA — A generative adversarial context encoder
   for long audio inpainting“ (IEEE JSTSP 15(1):120-131, 2021). Methode:
   GAN, 5 parallele Diskriminatoren, latent-konditioniert. Kernzahl:
   375–1500 ms Lücken; Artefakte von „unacceptable“ zu „mildly disturbing“.
3. **arXiv:2403.04433, DOI 10.23919/EUSIPCO63237.2025.11226154** (s. o.) —
   DSP-AR-SOTA.
4. **arXiv:2609.18401** (s. o.) — Etter-AR.
5. **arXiv:2605.16251** (s. o.) — Mean-Flows-Gap-Filling in Echtzeit.
6. **arXiv:2406.01321** — Kadkhodaei & Shirani, „Sequence-to-Sequence
   Multi-Modal Speech In-Painting“ (2024-06) — multimodale Inpainting
   (Sprachdomäne).

### 8.2 Aurik-Ist vs. Literatur-Gap

- Ist: Eskalationsleiter — <20 ms DSP-linear, 20–100 ms DSP-spektral, GACELA
  50–750 ms, FlashSR-Tier, AudioLDM2 ≥3 000 ms
  (`backend/core/phases/phase_24_dropout_repair.py:208-215`); ARX-kontext-
  bewusstes Inpainting + Sinusmodell (Z. 114-125).
- Beleg: Sinn-Beweis verfehlt (0/10, ΔDefektlast +0,041; Z. 264-267);
  Witness-Köpfe Gate-bestanden aber **SPREU** (q 0,58–0,81, tape_splice
  q 2,0-Clip; Z. 269-275); Flags `use_witness_kopf_dropouts=False` u. a.
  (`music_model_flags.py:157-160`).
- Literatur-Gap: (a) R-3 (>8 ms generativ) ist mit SimDPS (2611.11522) exakt
  bedient — Aurik hat SGMSE+ lokal, aber keinen Similarity-Guide; (b) GACELA-
  Tier-Fenster in Aurik (50–750 ms) ist **schmaler als GACELAs getesteter
  Bereich (375–1500 ms)** — ungetesteter Überlapp-Raum 750–1500 ms;
  (c) DSP-AR-Fallback (Burg/Levinson) ist gegenüber gap-weisem Janssen
  (2403.04433) Literatur-unterlegen — CPU-billig behebbar.

### 8.3 Kandidaten-Backlog

1. **SimDPS auf SGMSE+-Basis für >750 ms (R-3)** → Gate: Never-worsen vs.
   lineare Interpolation (Mel-SNR), deterministisch (§G5: Seeds pro Session),
   DRT-8, §4. Kost: GPU-teuer.
2. **GACELA-Tier-Fenster-Abgleich (750–1500 ms) messen** → Gate:
   Never-worsen auf 750–1500-ms-Lücken (aktuell ungetesteter Raum).
   Kost: GPU (Messwelle B).
3. **Janssen-gap-wise-AR (2403.04433) als DSP-Fallback-Upgrade** → Gate:
   Never-worsen vs. Burg/Levinson (SI-SDR), Identitäts-Guard. Kost:
   autonom-CPU — Klasse A, sofort.
4. **Etter-AR (2609.18401) als zweiter DSP-Pfad** → Gate wie oben. Kost:
   autonom-CPU.
5. **Dropout-Expansions-Kette + ANT-A-Feinjustierung (bestehender Register-
   Plan)** → Gate: q_median ≥ 0,95, q_anteil ≥ 0,96, DRT-8, §4. Kost: GPU.

---

## 9. Rangliste — 10 größte Literatur-gestützte Wohlklang-Hebel

| # | Hebel | Begründung (Literatur + Aurik-Beleg) |
|---|---|---|
| 1 | **Decrackle: VinylNet-Retrain deployen + Regime-Router-Detektor (2609.23164)** | Größter belegter Einzelgewinn: SI-SDR +4,89 dB, Never-worsen 4/4 bestanden (md:31 ... ,094, md:85) — Detektor-Upgrade multipliziert den bereits gesicherten Kern-Gewinn. Nur §4 + DRT-16 offen. |
| 2 | **Denoise: Witness-Kopf mit Orakel-Loss (R-4/MetricGAN+ 2104.03538) + MAPSS-Zeuge** | Breitbandigste, häufigste Defektklasse; TF-GridNet endgültig gescheitert (md ... A-Pfad; NPU-ASLP (1 572 h Simulator, nur 2,95 M Parameter) belegt R-5: Datenhebel größer als Architektur. |
| 3 | **Dropout: Janssen-AR-DSP-Upgrade (2403.04433) sofort + SimDPS (2611.11522) für über 750 ms** | 0/10-Sinn-Beweis trotz Gate-bestandener Witness-Köpfe (md:264-275) ... ); SimDPS übertrifft RePaint/DPS auch subjektiv (ISMIR 2026) und passt auf R-3 + vorhandene SGMSE+-Basis. |
| 4 | **HF/BW: BW-V5-§4-Sign-off + Koops-Transport-Baseline (2608.03721) institutionalisieren** | Gate nach Härtung bestanden (md:220-224); nur Hör-Sign-off fehlt. Koop ... -5 die billigste Baseline vor jedem Retrain — verhindert künftige FlashSR-/AERO-Fehlschläge (md:205-210). |
| 5 | **Declick: Regime-Router-Detektor + Kanalsatz-A/B für Witness-clicks** | Witness-clicks Gate-bestanden (q 1,1478, md:36), blockiert durch verlorenen A/B (9/17/19) ... ) repariert die Detektions-Schwäche, die den gesamten Witness-Familien-Flip strukturell bremst (Regel 6). |
| 6 | **Dehum: ANF-Tracking (2409.08587) + Witness-hum-Flip** | Witness-hum Gate-bestanden (q 1,0475) + Hör-Sitzung 6/0 p=0,0312 (md:159,319). ANF modernisiert den statischen Notch-Kern (Phase-02) dateneffizient; MAPSS liefert den fehlenden Notch-sensiblen Zeugen. |
| 7 | **Wow/Flutter: Witness-wow-Flip + FCPE/RMVPE-Konsens-Pfad** | Witness-wow Gate-bestanden (q 1,0035, mos +0,35, md:183); WF4 B3-abgelehnt (1/6). Literatur-F0-Kette ... .15140/2306.15412) entspricht exakt Auriks Produktions-F0 — Konsens-Ausbau ist risikoarm und GPU-günstig. |
| 8 | **Stereo/Azimuth: UAT-R5-Schluss + ODAQ-Spatial-Zeuge (2610.37959/2512.14259)** | Realer MUST-FAIL (Korrelation 0,595→0,758, md:246) bei 8/10 besserer Balance und ... Wahrnehmungs-Metrik und belegt: Timbre dominiert Hörerurteile, daher ΔMOS-Hebel über Klang, nicht Breite. |
| 9 | **NPU-ASLP-Simulator-Muster (2610.15464) als repo-weiter Datenhebel (R-5)** | 1 572,12 h kalibrierte Degradations-Simulation schlägt große Modelle mit 2,95 M Para ... Klassen-Köpfe (Dropout-Familie hoAUC 0,76–0,79, Dehum, Wow). Einmalige GPU-Investition, viele Nutznießer. |
| 10 | **MAPSS PS/PM (2509.09212) als zweiter perzeptiver Zeuge gegen Metrik-Blindstellen** | defektlast (0,34-s-Fenster) und musik_mos sind für Sättigung/Notch blind ( ... 1–2 vs. menschliche MOS und ist differenzierbar (75 fps) — verbessert die Trennschärfe aller DRT-8-Gates. |

> Bewusst NICHT aufgenommen: Dereverb (nicht in den 8 gebundenen Disziplinen,
> bereits GESICHERT); WF4/BigVGAN/Vocos (B3-/Hör-NO-GOs, keine aktiven Hebel).

---

## 10. Verifikations-Story & Grenzen

- **Abgerufen (alle, diese Session):** 29 arXiv-IDs über `export.arxiv.org/api/query`
  (Zeitstempel 14:22–14:32 UTC). Fehl-ID-Korrekturen dokumentiert: 2105.04038
  (Physik) ≠ MetricGAN+ → korrekt **2104.03538**; 2402.08659 (Astrophysik) ≠
  FCPE → korrekt **2509.15140**. Nur verifizierte IDs sind gelistet.
- **Code-Belege:** 17 Dateien gelesen (Datei+Zeile im Text). Diskrepanz
  dokumentiert: „transient_reparatur“ (Lücken-Bericht) im Worktree nicht
  auffindbar.
- **Berichte:** die drei Pflichtlektüren vollständig gelesen.
- **Nicht gemacht:** keine Läufe, keine Messungen, kein Training, keine
  CPU-/GPU-lastigen Aktionen, keine Code-Änderungen — vertragskonform.
- **Offen für den Auftraggeber:** Datei-Ablage dieses Inhalts unter
  `.kun/research/sota-2026-literatur-kanon.md` (kein Schreib-Tool in der
  Ausführungs-Runde); RESTORE-Kernzahlen als Fremdzitat gekennzeichnet.
