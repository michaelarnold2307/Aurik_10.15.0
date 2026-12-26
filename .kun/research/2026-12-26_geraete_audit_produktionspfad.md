# Geräte-Audit Produktions-Inferenzpfad — Aurik 10 (2026-12-26)

READ-ONLY-Audit (statische Quellanalyse; keine Laufzeitmessung). Worker-Bericht vom 2026-12-26 (Worktree tws_qoesfzvs1e9f, Start 6dd94754cba7), vom Manager 1:1 persistiert und stichprobenverifiziert (crepe_plugin.py:177-186 Inversion ✓, gpu_model_registry.json 23× NameError ✓).

Prinzip (D-K3-187): GPU je Vorgang wo Performance bringt (Registry + paritätsverifizierte Torch-ROCm-Kerne, §III.9 (copilot-instructions.md)); ONNX = CPU-Fallback; CPU bleibt, wo CPU schneller/gleichwertig; AURIK_FORCE_CPU=1 = globaler CPU-Stopp.

## Zusammenfassung

- Drei Entscheidungsebenen: (1) MLDeviceManager (Plugin-/Tier-/VRAM-Logik), (2) gpu_model_registry (Verdikt pro ONNX-Datei aus Paritäts-/Speed-Scans), (3) lokale Raw-Pfade (Env + torch.cuda.is_available()), die den Manager umgehen.
- Registry-Stand: 52 cpu-, 10 rocm-Verdikte. Die 6 ORT-ROCm-Kernel-Defekte korrekt auf cpu + durch Torch-ROCm-Kerne ersetzt (bs_roformer rel≈0.98, fcpe rel≈0.19, muq_mulan rel≈0.59, melbandroformer rel≈0.31).
- **Größte systemische Lücke (L5):** ~23 schwere Modelle (whisper-Encoder FP16 ≈1.2 GB, wav2vec2 339 MB, UTMOS 360 MB, RMVPE 345 MB, PANNs, SGMSE+, Vocos 156 MB, MERT-330M, 4× UVR-MDX, …) tragen das cpu-Verdikt wegen „CPU-Load fehlgeschlagen: NameError" — einem Scan-Harness-Fehler, nicht Messdaten. Ohne Paritäts-/Speed-Nachweis bleiben sie dauerhaft CPU.
- Verstöße/Inkonsistenzen: AURIK_PITCH_GPU bei CREPE **invertiert** (Flag ⇒ CPU, Default ⇒ GPU); MuQ-310M überschreibt Manager-CPU-Entscheidung (raw cuda-Override); HTDemucs opt-in CUDA-EP hartkodiert gegen cpu-Verdikt; force_cpu_fallback() erreicht die 5 Torch-ROCm-Kerne nicht; coordinated_repair nutzt Plugin-Namen „mp_senet" (Typo → Manager sieht nie GPU).

## Scorecard (Auszug; vollständige Belege im Worker-Report)

| Modell/Phase | Gerät | Mechanismus | Klassifikation |
|---|---|---|---|
| BanquetVinyl, BSRoFormer (Torch-Kern), SGMSE+, FlashSR, BW-Reconstructor, CQTDiff+, BigVGAN, DiffWave, Gacela, Whisper-Encoder/Decoder | GPU | get_onnx_providers (rocm-Verdikt) / Torch-Kern-Guard | GPU-first ✓ |
| DeepFilterNet, VinylNet, CrackleTextureRemoval, Apollo, DemucsV4, LaionCLAP, BEATs, BasicPitch/HiFi-GAN | CPU | Verdict „CPU schneller/gleich" bzw. Parität (BEATs: GPU 11 ms vs. CPU 64 ms, aber rel=2.05 ⇒ CPU) | CPU-korrekt ✓ |
| Miipher, NVSR, RMVPE, MPSENet, UTMOSv2, wav2vec2, MERT-ONNX, PANNs-ONNX, SGMSE-ONNX, 4× UVR, Whisper-Turbo-ONNX | CPU | cpu-Verdikt via NameError-Scanfehler | Lücke (L5) |
| CREPE | GPU (Default!) | Flag-Zweig ⇒ CPU (Inversion) | Lücke L1 |
| MuQ-310M | GPU raw-Override | muq_plugin.py:249-262 ignoriert Manager | Verstoß L2 |
| HTDemucs opt-in | CUDA hartkodiert | AURIK_DEMUX_GPU=1 umgeht cpu-Verdikt (rel≈1.0) | Verstoß L3 |
| UTMOSv2 | CPU komplett | utmos_plugin.py:299-305 (Device-Mixing, dokumentiert) | bewusste Lücke L7 |
| harmonic-inpainting .pt, cantus/symphonia | GPU raw (.to("cuda")) | kein Manager/Tier/VRAM | Hinweis L9 |

## Lückenliste (priorisiert)

- **L5 (Hoch):** Scan-Harness-NameError in gpu_model_registry.json reparieren; ~23–24 Modelle neu scannen (Speed + Parität) und Verdicts aktualisieren — größter Hebel.
- **L4 (Hoch):** force_cpu_fallback() (ml_device_manager.py:1489, Aufruf :1556) stoppt die 5 Torch-ROCm-Kerne nicht (Guards prüfen nur Env+torch: bsr317_torch_rocm.py:107, banquet:167, fcpe:121, muq_mulan:92, whisper:88) → gemeinsame Runtime-Freigabe (Manager-State + Env).
- **L1 (Hoch):** crepe_plugin.py:177-192 — Flag-Zweig auf Registry-Pfad umstellen oder „CREPE" in_HEAVY_ML_PLUGINS aufnehmen; Log/Kommentar korrigieren.
- **L2 (Hoch):** muq_plugin.py:249-262 — Override auf Manager-State umstellen.
- **L3 (Mittel):** htdemucs_plugin.py:46-50/434-449 — AURIK_DEMUX_GPU mit Verdict-Check + Warnlog (Muster AURIK_MULAN_GPU) oder entfernen.
- **L6 (Mittel):** coordinated_repair.py:1585-1589 — kanonischer Name „MPSENet".
- **L8/L11 (Low):** toter WhisperTurbo-Zweig (lyrics_transcriber_plugin.py:211-219); PANNs-Scorer-Build an force_cpu_requested() koppeln (unified_restorer_v3.py:1751).
- **L9 (Mittel):** Raw-Torch-Pfade (coordinated_repair.py:1239-1242, lyrics_guided_enhancement.py:936-938, cantus_plugin.py:227-230, symphonia_plugin.py:235-238) mit try_allocate_vram/Tier-Check nachrüsten.
- **L12 (Info):** Registry-Passthrough bei unbekannten Modellen (gpu_model_registry.py:265-267) — aktuell ohne Fund, aber die einzige Stelle, an der GPU ohne Paritätsnachweis möglich wäre.

## Positiv (belegt)

Parität vor Speed wird durchgesetzt (BEATs-Musterbeispiel gpu_model_registry.json:77-85); die 6 defekten ORT-ROCm-Kerne sind vollständig durch deterministische Torch-Kerne ersetzt und verdrahtet; kleine Modelle bleiben CPU (VinylNet, CrackleTextureRemoval, DeepFilterNet); AURIK_FORCE_CPU wirkt auf allen drei Ebenen (Manager :633-636, Registry :94-99/256-263, Kern-Guards); GPU-Detection im Hauptthread vor ModernMainWindow (Aurik10/main.py:574-589) mit 240-s-Warmup-Watchdog und Runtime-Demotion; VRAM-Budgetierung + Tier-System (ml_device_manager.py:1327, :1287, :338-350).

## Offene Produktentscheidungen

1. Modelle mit Scan-Load-Fehler: dauerhaft CPU (Status quo) oder periodischer Rescan mit automatischem Fallback+Warnung?
2. UTMOSv2-CPU-Verbleib (L7): dokumentierte Ausnahme akzeptieren oder als Schuld im Register führen?
3. Opt-in-Flags (AURIK_MULAN_GPU/AURIK_DEMUX_GPU/AURIK_PITCH_GPU) vereinheitlichen: ein Muster „Opt-in = GPU nur mit Verdict"?
4. Manager-Zustand als einzige Laufzeit-Wahrheit (Env nur Konstruktor-Input), um L2/L4 strukturell zu schließen?
