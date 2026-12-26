# Geräte-Audit: Trainings- und Generierungs-Skripte (2026-12-26)

Auftrag: READ-ONLY-Audit der Geräte-Wahl in scripts/train_*.py, scripts/erstelle_*.py
(nur ML-Inferenz), scripts/gpu_kette*.sh, Job-Runner-Dateien, scripts/export_*onnx*.py
(nur Geräte-Fragen). Prinzip: Geräte-Regel 2026-12-23 (D-K3-187): GPU je Vorgang, wo
Performance-Gewinn; CPU MUSS bleiben, wo CPU schneller/gleichwertig ist (kleine Daten,
kleine Netze, kurze Läufe). AURIK_FORCE_CPU=1 = globaler CPU-Stopp.

Methode: Grep/Read über scripts/; alle Belege Datei:Zeile und im Tool-Output sichtbar
verifiziert. Keine Datei verändert. Klassifikationen:
  GPU-first ✓        = GPU genutzt wo gerechtfertigt (auto-detect oder Kette übergibt cuda)
  CPU-korrekt ✓      = CPU bleibt; Daten/Netz/Lauf klein — Regel-konform
  Lücke              = GPU-fähig & groß genug, aber Default/Mechanismus führt CPU
  Verstoß-Verdacht   = GPU erzwungen trotz kleinem Netz (Messung offen)
  Robustheits-Lücke  = cuda hart verdrahtet ohne Verfügbarkeits-Fallback (inhaltlich GPU-korrekt)

## 1. Inventar-Tabelle (Abnahmekriterium 1)

| Skript | Geräte-Wahl | Datei:Zeile | Klassifikation |
|---|---|---|---|
| train_aspade_declipper.py | --device Default "cpu"; Fallback cuda→cpu | 392; 217-219 | Lücke (Kette übergibt cuda: k1:39, k3:33) |
| train_banquet_vinyl_finetune.py | auto cuda/cpu; CPU nur Smoke | 696; 697-698 | GPU-first ✓ |
| train_bigvgan_f3.py | auto cuda/cpu | 256 | GPU-first ✓ (4424 s/Ep. GPU, k2:8) |
| train_bw_compact.py | torch.device("cpu") hart | 216 | CPU-korrekt ✓ |
| train_bw_reconstructor.py | auto cuda/cpu | 235 | GPU-first ✓ |
| train_bw_v2.py | torch.device("cpu") hart; batch 6, base_ch 24 | 216 | CPU-korrekt ✓ |
| train_bw_v3.py | torch.device("cpu") hart; batch 6, base_ch 24 | 242 | CPU-korrekt ✓ |
| train_bw_v4.py | torch.device("cpu") hart; batch 6, base_ch 24 | 193 | CPU-korrekt ✓ |
| train_bw_v5.py | --device Default "cpu"; Fallback vorhanden | 646; 440-443 | Lücke (nicht in Ketten verdrahtet) |
| train_cantus.py | auto + --cpu-Override | 938 | GPU-first ✓ (22,77-GiB-OOM-Historie, k1:73-74) |
| train_clap_material_classifier.py | auto | 182 | GPU-first ✓ |
| train_ddsp_predictor_c4.py | kein Device-Code (implizit CPU); MLP 512→256→128; 25 Ep. | 261-266; 324 | CPU-korrekt ✓ |
| train_df_demucs_c.py | auto | 220 | GPU-first ✓ |
| train_df_expanded.py | torch.device("cuda") HART; FMA-small 8000 + MUSDB18 | 157; 1, 160 | GPU-first ✓ + Robustheits-Lücke |
| train_df_musik.py | auto | 209 | GPU-first ✓ |
| train_diffwave_vocal_inpaint.py | auto | 384 | GPU-first ✓ |
| train_era_crnn.py | auto | 174 | GPU-first ✓ |
| train_flashsr_f4.py | auto | 188 | GPU-first ✓ (4843 s/Ep. GPU, k2:8) |
| train_gacela_vocal_inpaint.py | auto | 205 | GPU-first ✓ |
| train_gender_head.py | kein Device-Code; kleines MLP (128) auf MERT-2048 | 189-193; 50 | CPU-korrekt ✓ (Kette4:137 ohne Device-Arg) |
| train_harmonic_inpainting.py | torch.device("cuda") HART; MIIPHER-DiT 201M | 190; 3, 220-222 | GPU-first ✓ + Robustheits-Lücke |
| train_job_runner.py | delegiert; env/nice-Parsing; Flugschein-Gate; os.nice(10) | 96-97; 287, 309; 332 | Neutral ✓ |
| train_klassen_kopf.py | auto | 246 | GPU-first ✓ |
| train_mask_inpainting.py | torch.device("cuda") HART; DiT 2-Kanal | 117; 136 | GPU-first ✓ + Robustheits-Lücke |
| train_material_crnn.py | auto | 190 | GPU-first ✓ |
| train_medium_classifier.py | sklearn RF/LogReg; "Minutenbereich" | 156-157, 181-182; 10 | CPU-korrekt ✓ |
| train_mert_denoiser.py | torch.device("cuda") HART; MERT 117M frozen; ONNX-ROCm-EP | 258; 298; 59-63 | GPU-first ✓ + Robustheits-Lücke + §III.9-Frage |
| train_miipher_dit.py | auto mit Warnung | 295-302 | GPU-first ✓ |
| train_mp_senet_musik.py | auto | 187 | GPU-first ✓ |
| train_preference_orakel.py | os.environ.setdefault("AURIK_FORCE_CPU","1") | 56; 26 | CPU-korrekt ✓ (vorbildlich) |
| train_rt60_regressor.py | Ridge closed-form numpy; "CPU, < 3 Min" | 193, 202, 219; 24 | CPU-korrekt ✓ (Kette1:122 ohne Device) |
| train_sgmse_musik.py | auto; RNG-State-Sicherung | 293; 448 | GPU-first ✓ |
| train_symphonia.py | auto + --cpu-Override | 213 | GPU-first ✓ |
| train_tf_gridnet_denoiser.py | --device Default "cpu"; 24-GiB-Modell | 426; k1:44-46 | Lücke (Kette übergibt cuda: k1:55, k3:42) |
| train_tp_v2_phase.py | --device Default "cpu"; Fallback vorhanden | 365; 246-248 | Lücke (Kette übergibt cuda: k4:77) |
| train_utmos_finetune.py | --device Default "cuda"; KEIN Fallback | 41; 115, 145 | GPU-first ✓ (Robustheits-Lücke minor) |
| train_vocos_48khz_finetune.py | --device Default "cuda"; Fallback | 74; 316 | GPU-first ✓ (vorbildlich) |
| train_voiceencoder_finetune.py | --device required; VoiceEncoder(args.device); CPU-Fallback bei Ladefehler | 231; 267; 271-274 | Verstoß-Verdacht (kleines LSTM-Netz; Kette4:90 übergibt cuda) |
| train_wf4_warp_head.py | --device Default "cpu", choices auto/cpu/cuda | 419; 266 | Lücke (Default könnte "auto" sein; Kette4:66 cuda) |
| train_whisper_denoiser.py | auto | 429 | GPU-first ✓ |
| train_whisper_v2.py | auto | 449 | GPU-first ✓ |
| train_witness_detektor.py | CPU-only hart verdrahtet, kein CUDA-Aufruf | 16 | CPU-korrekt ✓ |
| train_witness_kopf.py | --device Default "cpu"; KEIN cuda-Fallback; .to(device) durchgängig | 1231; 773, 777, 814 | Lücke (GPU nur via Kette13:167-168; Watchdog bewusst cpu:155-156) |

## 2. Lückenliste (Abnahmekriterium 2)

L1 (Hoch) Default "cpu" trotz GPU-Klar-Gewinn: train_aspade_declipper.py:392,
train_tf_gridnet_denoiser.py:426, train_tp_v2_phase.py:365, train_wf4_warp_head.py:419,
train_bw_v5.py:646, train_witness_kopf.py:1231. Folge: manueller Aufruf ohne --device
läuft CPU (A-SPADE 30 Ep. MUSDB18-HQ: ~3,8 h GPU lt. k1:30 vs. Tage CPU). Die Ketten
sind korrekt verdrahtet; die Defaults sind die Lücke.

L2 (Hoch) cuda hart verdrahtet ohne Verfügbarkeits-Fallback:
train_df_expanded.py:157, train_harmonic_inpainting.py:190, train_mask_inpainting.py:117,
train_mert_denoiser.py:258. Folge: Absturz auf CPU-only-Hosts; AURIK_FORCE_CPU wirkungslos.
Das §V6-Muster existiert bereits (aspade:217-219, tp_v2:246-248, bw_v5:440-443).

L3 (Hoch) train_mert_denoiser.py:59-63 nutzt ROCMExecutionProvider für MERT-ONNX.
AGENTS.md (§III.9): "ONNX bleibt reiner CPU-Fallback"; die 6 bekannten ORT-ROCm-Defekte
wurden durch Torch-ROCm-Kerne ersetzt. Paritäts-Nachweis für MERT-ONNX-ROCm fehlt im
Skript → normative Prüfung erforderlich.

L4 (Mittel) ML-treibende erstelle-Skripte ohne eigenen CPU-Vertrag:
erstelle_vinylnet_hoerpaare.py (Docstring:11 behauptet CPU-only, Code setzt
AURIK_FORCE_CPU NICHT), erstelle_aspade_hoerpaare.py (kein Vertrag; hoersitzung.py:269
empfiehlt Env extern), erstelle_gender_labels.py (GenderDetector:113-115, PANNs:136),
erstelle_genre_labels.py (get_genre_classifier:56-58; Watchdog erzwingt extern:264-266).
Vorbilder: erstelle_schadens_proben.py:605, erstelle_hoerpaare_amtstraeger.py:34,
erstelle_vocal_harshness_expansion.py:91, erstelle_crackle_expansion.py:86.

L5 (Mittel) train_utmos_finetune.py:115/145 — Default cuda ohne Fallback
(Muster: vocos:316).

L6 (Mittel) train_witness_kopf.py:1231 — Default cpu ohne Auto-Detect; GPU-Nutzung
hängt vollständig am Aufrufer (Kette13 cuda vs. Watchdog cpu).

L7 (Offen) train_voiceencoder_finetune.py: kleines, sprach-vortrainiertes
Resemblyzer-LSTM-Netz; Kette4:90 läuft cuda; GPU-Gewinn unbelegt → Messung nötig
(CPU vs. GPU, 30 Ep. MUSDB18-HQ-Vocals). Bei CPU-Gleichwertigkeit: Verstoß nach
Geräte-Regel.

L8 (Info) export_flashsr_onnx.py:76: FASR lädt transient auf cuda:0, dann .to("cpu") —
kurzer VRAM-Kontakt, wenn Export parallel zur GPU-Kette läuft. Alle übrigen
export_*onnx*.py sind sauber CPU-gebunden (map_location="cpu" u. a. aero:167,
cantus:55, symphonia:55, tf_gridnet:35; set_num_threads: fcpe:156, laion_clap:53,
utmosv2:44, wav2vec2:45).

Hinweis: erstelle_utmos_musik_finetune_set.py treibt KEINE ML-Inferenz
(reine Datenkuration, pandas/parquet) → kein Geräte-Befund.

## 3. GPU-Ketten (Aufgabenteil c)

Alle Ketten nutzen GPU-Venv .venv_rocm72 (k1:7, k3:14, k4:19, k5:21).

Kette 1 (gpu_kette1_welle_c.sh): GPU: A-SPADE --device cuda (39), TF-GridNet
--device cuda (55), Cantus pretrain/fine_tune/domain_adapt auto→cuda (80/90/112),
Symphonia auto→cuda (137). CPU (korrekt): RT60-Regressor (122).
Kette 2 (gpu_kette2_matrix_d3.sh): GPU: DiffWave (43), FlashSR (51), BigVGAN (63);
Taktung belegt mit 4424 s/4843 s je Epoche (8).
Kette 3 (gpu_kette3_k4_rest.sh): GPU: A-SPADE (33), TF-GridNet (42) — identische
Locks wie Kette 1.
Kette 4 (gpu_kette4_modellkoepfe.sh): CPU-Synthese prepare_wf4/prepare_tp2 (49/57);
GPU: wf4_warp_head (66), tp_v2_phase (77), voiceencoder (90 — siehe L7),
vocos_48khz (121); CPU: gender_head (137, implizit CPU, korrekt); singmos calibrate
(103, ohne Device-Flag, außerhalb Kern-Scope).
Kette 5 (gpu_kette5_utmos_f8.sh): GPU: UTMOS-Preflight (49) + Finetune (63).

Job-Runner/Überwachung:

- train_job_runner.py: geräte-neutral; Lock/Manifest/Flugschein-Gate (287, 309),
  os.nice(10) (332) — korrekt.
- witness_retrain_kette_13.py: Witness-Köpfe auf GPU — --device cuda (167-168),
  ROCm-Venv (48), 30 Epochen (10, 156). GPU-first ✓ (Minuten statt 3,5 h CPU).
- ketten_watchdog.py: CPU-Kette — AURIK_FORCE_CPU=1 + .venv_aurik + nice -n 19
  (83, 111, 138, 149-150, 168-170, 185-187, 202-204, 222-224, 243-245, 264-266);
  Witness-Kopf-Runden bewusst --device cpu (155-156, 229-230, 250-251). CPU-korrekt ✓
  im Kontext (läuft parallel zur GPU-Kette, Host-Schutz).

## 4. Spezialfragen

(a) CPU-hardcodierte train_*.py und Rechtfertigung: bw_compact:216, bw_v2:216,
bw_v3:242, bw_v4:193 (klein: batch 6, base_ch 24), witness_detektor:16 (Daten klein,
GPU gehört der Trainingskette), gender_head/medium/rt60/ddsp_predictor (kleine Netze,
Minutenläufe), preference_orakel:56 (expliziter CPU-Vertrag). Alle gerechtfertigt —
KEIN CPU-hardcoded-Skript gefunden, bei dem die GPU klar gewinnen würde. ✓

(b) GPU-fähige Skripte, deren GPU ohne --device nicht genutzt wird: JA — 6 Skripte:
aspade:392, tf_gridnet:426, tp_v2:365, wf4:419, bw_v5:646, witness_kopf:1231.
Die Ketten übergeben cuda explizit; manuelle Läufe ohne --device laufen CPU (siehe L1).

## 5. Positive Beobachtungen

- Ketten-Jobs explizit korrekt verdrahtet (--device cuda: k1:39/55, k3:33/42, k4:66/77/90/121, k5:49/63).
- CPU-korrekte Ketten-Jobs: RT60 (k1:122), Gender-Head (k4:137), Daten-Synthese (k4:49/57).
- Watchdog als saubere CPU-Kette mit AURIK_FORCE_CPU + nice 19; Kette13 als sauberer GPU-Pfad.
- §V6-Fallbacks vorhanden: aspade:217-219, tp_v2:246-248, bw_v5:440-443, vocos:316, voiceencoder:271-274.
- Vorbildliche CPU-Verträge: train_preference_orakel.py:56, erstelle_schadens_proben.py:605, erstelle_hoerpaare_amtstraeger.py:34.
- Export-Skripte CPU-gebunden (ONNX = CPU-Fallback, deterministisch).
- train_job_runner neutral + Flugschein-Gate; Ketten-Pgrep-Checks verhindern Parallel-Trainings (k1:20, k2:32, k3:20, k4:28, k5:30).

## 6. Empfehlungen (priorisiert)

1. (Hoch) L1 beheben: Default "cpu" → "auto" in aspade:392, tf_gridnet:426, tp_v2:365, wf4:419, bw_v5:646; bei witness_kopf:1231 analog mit cuda-Verfügbarkeits-Check (Muster vocos:316).
2. (Hoch) L2 beheben: cuda-Hartverdrahtung (df_expanded:157, harmonic:190, mask:117, mert:258) mit is_available-Fallback nach §V6-Muster versehen.
3. (Hoch) L3 klären: MERT-ONNX-ROCm-EP (mert_denoiser:59-63) entweder Paritäts-Nachweis §III.9 führen oder CPU-EP.
4. (Mittel) L4: AURIK_FORCE_CPU=1 per os.environ.setdefault in den ML-treibenden erstelle-Skripten selbst setzen (Muster erstelle_schadens_proben.py:605); Doc/Code-Drift vinylnet:11 beseitigen.
5. (Mittel) L5: Fallback in train_utmos_finetune.py:115/145 (Muster vocos:316).
6. (Offen) L7: VoiceEncoder CPU-vs-GPU-Messung; bei Gleichwertigkeit auf CPU belassen.
7. (Info) L8: export_flashsr_onnx.py:76 GPU-Kontakt dokumentieren/vermeiden.

## 7. Offene Produktentscheidungen

- O1: Einheitliche Default-Konvention für --device ("auto" vs "cpu") — heute gemischt.
- O2: VoiceEncoder-Finetune CPU oder GPU (Messung erforderlich).
- O3: MERT-ONNX auf ROCm: Paritäts-Nachweis oder CPU-Fallback.
- O4: CPU-Vertrag zentral im Aufruf-Wrapper statt je erstelle-Skript?

## 8. Evidenz-Disziplin

Alle Datei:Zeile-Angaben wurden sichtbar im Tool-Output verifiziert. Mehrere große
Suchergebnisse wurden vom Laufzeit-Kontext ausgeblendet ("cache hygiene"); diese wurden
mit gezielten, kompakten Rückfragen erneut belegt, statt aus dem Gedächtnis zitiert.
Messwerte (z. B. 4424 s/4843 s je Epoche, k2:8; 3,8 h A-SPADE, k1:30) sind Repo-Belege,
keine eigenen Messungen.
