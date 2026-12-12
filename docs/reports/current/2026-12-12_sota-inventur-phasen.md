# SOTA-Inventur der 72 Pipeline-Phasen (UV3, `backend/core/phases/phase_*.py`)

Quelle: Worker-Bericht Phasen-Inventur (vollständig als Nachricht; hier persistiert vom Manager am 2026-12-12).

**Belege:** Glob `backend/core/phases/phase_*.py` = **72** (69 nummerierte 01–68 + `07_harmonic`, plus `ambience_polish`, `glue_stage`, `interface`). Prioritäten: `backend/core/performance_guard.py` — `PHASE_PRIORITIES` Z. 155–181, `PHASE_PRIORITY_ALIASES` Z. 801–804, Default 10 (M6, D-K3-76 Z. 238). §0a: `.github/copilot-instructions.md` Z. 560–566. Buchung: `.github/SOTA_DEFICIT_REGISTER.md` (Träger D-K4-14 Z. 419; P4-Gate D-K4-12 Z. 418) + `.github/WETTBEWERBS_PARITAET.md` (0 Phasen-Nennungen, grep-belegt).

**Legende:** Prio `*` = Default 10 (CRITICAL, nicht profiliert). Buchung: **R** = eigene Register-Zeile, **T** = D-K4-14-Träger, **W** = Wirkungsnachweis Modus A (`2026-12-03_wohlklang_modul_audit.jsonl`, `phase_deltas`). Explizite Prioritäten: click_removal/hum_removal/frequency_restoration/transient_preservation/vocal_enhancement=10; wow_flutter_fix→wow_flutter=9; crackle_removal→decracklé=9; denoise=8; stereo_enhancement=6; transient_shaper=6.

## 1. Tabelle — 72 Phasen

| Phase | Zweck (≤10 Wörter) | Prio | §0a | Buchung |
|---|---|---|---|---|
| phase_01_click_removal | Klick-Entfernung, ML-Hybrid DeepFilterNet | 10 | – | R D-K3-46/56/57/62/108/156 · W |
| phase_02_hum_removal | Netzbrummen-Entfernung | 10 | – | R D-K3-29, D-K3-110(neutral) · W |
| phase_03_denoise | Breitband-Entrauschen (SG-MSE/Miipher/TF-GridNet) | 8 | – | R D-K0-1, D-K3-25/26/71/111/125/136 |
| phase_04_eq_correction | EQ-Korrektur je Material | 10* | – | T · R D-K3-111, D-K3-58 · W |
| phase_05_rumble_filter | Rumpel-/Tieffrequenz-Filter (FIR-Modus) | 10* | – | R D-K3-29, D-K3-110(neutral) · W |
| phase_06_frequency_restoration | Frequenz-/SBR-Restaurierung (deterministischer Kern) | 10 | – | R D-K2-4, D-K3-92/110/111/126/156 · W |
| phase_07_declipper | Declipping (A-SPADE + Musik-Declip-Kopf) | 10* | – | R D-K3-97, D-K4-1, D-K3-110/156 · W |
| phase_07_harmonic_restoration | Harmonische-Restaurierung (BigVGAN-Kanon) | 10* | – | R D-K0-1, D-K3-156 · W |
| phase_08_transient_preservation | Transienten-Erhalt | 10 | – | T · R D-K3-156 · W |
| phase_09_crackle_removal | Knistern-Entfernung (BANQUET auf Vinyl) | 9 | – | R D-K3-76/111/135/156 · W |
| phase_10_compression | Dynamik-Kompression | 10* | – | **nur T** |
| phase_11_limiting | Begrenzung/Limiting | 10* | – | R D-K3-110(neutral) · W |
| phase_12_wow_flutter_fix | Wow/Flutter-Korrektur (pYIN/WF4-ML) | 9 | – | R D-K3-24/39/57/62/67/69/76 · W |
| phase_13_stereo_enhancement | Stereo-Verbreiterung | 6 | – | R D-K3-110(neutral), D-K3-170 · W |
| phase_14_phase_correction | Phasen-/Kammfilter-Korrektur | 10* | – | R D-K3-110(neutral) · W |
| phase_15_stereo_balance | Stereo-Balance-Korrektur | 10* | – | T · R D-K3-170 |
| phase_16_final_eq | Schluss-EQ | 10* | – | T · W |
| phase_17_mastering_polish | Mastering-Politur | 10* | – | T · R D-K3-69 · W |
| phase_18_noise_gate | Noise-Gate (Silero-VAD-gesteuert) | 10* | – | T · R D-K3-111/125 |
| phase_19_de_esser | De-Esser (Sibilanten) | 10* | – | R D-K3-52/98/156 · W |
| phase_20_reverb_reduction | Hall-Reduktion (RT60-Regressor/ML-Hybrid) | 10* | – | T · R D-K3-125 |
| phase_21_exciter | Exciter/Harmonik-Anreicherung | 10* | **JA** | T (D-K4-14: VERBOTEN) |
| phase_22_tape_saturation | Band-Sättigungs-Charakter | 10* | – | R D-K3-110(neutral) · W |
| phase_23_spectral_repair | Spektral-Reparatur (FlashSR-ML) | 10* | – | R D-K0-1, D-K3-51/110/156 · W |
| phase_24_dropout_repair | Dropout-Reparatur (FlashSR/Gacela) | 10* | – | T · R D-K3-51/57/62 · W |
| phase_25_azimuth_correction | Azimut-Korrektur | 10* | – | R D-K3-110(neutral) · W |
| phase_26_dynamic_range_expansion | Dynamik-Expansion | 10* | – | T · W |
| phase_27_click_pop_removal | Klick-/Pop-Entfernung | 10* | – | T · R D-K3-156 |
| phase_28_surface_noise_profiling | Oberflächenrausch-Profil | 10* | – | T · R D-K3-125 |
| phase_29_tape_hiss_reduction | Bandrauschen-Reduktion | 10* | – | T · R D-K3-125 |
| phase_30_dc_offset_removal | DC-Offset-Entfernung | 10* | – | T · R D-K3-51 · W |
| phase_31_speed_pitch_correction | Geschwindigkeits-/Pitch-Korrektur | 10* | – | R D-K3-110(wirksam) · W |
| phase_32_mono_to_stereo | Mono→Stereo-Synthese | 10* | – | R D-K3-126 |
| phase_33_stereo_width_limiter | Stereo-Breiten-Begrenzer | 10* | – | T · R D-K3-170 |
| phase_34_mid_side_processing | Mid/Side-Verarbeitung | 10* | – | T · R D-K3-170 |
| phase_35_multiband_compression | Multiband-Kompression | 10* | **JA** | T (D-K4-14: VERBOTEN) |
| phase_36_transient_shaper | Transienten-Shaper | 6 | – | T · R D-K3-156 · W |
| phase_37_bass_enhancement | Bass-Anhebung | 10* | – | T · R D-K3-51 · W |
| phase_38_presence_boost | Präsenz-Anhebung | 10* | – | R D-K3-110(neutral) · W |
| phase_39_air_band_enhancement | Air-Band-Anhebung | 10* | – | T · W |
| phase_40_loudness_normalization | Lautheits-Normalisierung | 10* | – | R D-K3-110(neutral) · W |
| phase_41_output_format_optimization | Ausgabeformat-Optimierung | 10* | – | R D-K3-110(neutral) · W |
| phase_42_vocal_enhancement | Gesangs-Anhebung | 10 | **JA** | R D-K3-127/136 (nicht als VERBOTEN markiert) |
| phase_43_ml_deesser | ML-De-Esser (adaptiv) | 10* | – | R D-K3-50/71/156 |
| phase_44_guitar_enhancement | Gitarren-Anhebung | 10* | – | **nur T** |
| phase_45_brass_enhancement | Blechbläser-Anhebung | 10* | – | **nur T** |
| phase_46_spatial_enhancement | Räumlichkeits-Anhebung | 10* | – | **nur T** |
| phase_47_truepeak_limiter | True-Peak-Limiter | 10* | – | T · W |
| phase_48_stereo_width_enhancer | Stereo-Breiten-Enhancer | 10* | – | R D-K3-110(neutral) · W |
| phase_49_advanced_dereverb | Erweitertes De-Reverb (SG-MSE/WPE) | 10* | – | T · R D-K3-66(Prosa) · W |
| phase_50_spectral_repair | Spektral-Reparatur (Cantus) | 10* | – | R D-K0-1, D-K3-59/156 · W |
| phase_51_drums_enhancement | Schlagzeug-Anhebung | 10* | – | **nur T** |
| phase_52_piano_restoration | Klavier-Restaurierung | 10* | – | **nur T** |
| phase_53_semantic_audio | Semantische Audio-Phase | 10* | – | R D-K3-110(neutral), D-K3-125 · W |
| phase_54_transparent_dynamics | Transparente Dynamik | 10* | – | T · W |
| phase_55_diffusion_inpainting | Diffusions-Inpainting | 10* | – | T · R D-K3-126/156/173 |
| phase_56_spectral_band_gap_repair | Spektralband-Lücken-Reparatur | 10* | – | T · R D-K3-156 · W |
| phase_57_print_through_reduction | Übersprech-Reduktion | 10* | – | R D-K3-110(neutral) · W |
| phase_58_lyrics_guided_enhancement | Textgeführte Gesangs-Anhebung | 10* | – | **nur T** (Helfer-Modul in D-K3-26, Phase selbst nicht genannt) |
| phase_59_modulation_noise_reduction | Modulationsrausch-Reduktion | 10* | – | T · R D-K3-125/156 · W |
| phase_60_inner_groove_distortion_repair | Innenrillen-Verzerrungs-Reparatur | 10* | – | T · W |
| phase_61_groove_echo_cancellation | Rillen-Echo-Unterdrückung | 10* | – | R D-K3-110(neutral) · W |
| phase_62_crosstalk_cancellation | Übersprech-Unterdrückung | 10* | – | **nur T** |
| phase_63_intermodulation_reduction | Intermodulations-Reduktion | 10* | – | T · R D-K3-141/150 · W |
| phase_64_tape_splice_repair | Band-Klebestellen-Reparatur | 10* | – | T · R D-K3-156 |
| phase_65_vocal_naturalness_restoration | Stimm-Natürlichkeits-Restaurierung | 10* | – | R D-K3-110(neutral) · W |
| phase_66_stem_targeted_nr | Stem-gezielte Rauschunterdrückung | 10* | – | **nur T** (D-K3-95 nennt „stem-NR“ nur als Log-Zitat) |
| phase_67_crackle_texture_removal | Knistern-Textur-Entfernung | 10* | – | R D-K3-33 · W |
| phase_68_vinylnet_decrackle | VinylNet-Entknistern | 10* | – | **nur T** |
| phase_ambience_polish | Ambience-Politur | 10* | – | R D-K3-33 · W |
| phase_glue_stage | Glue-Stage (vorletzte Phase, §III) | 10* | – | T · W |
| phase_interface | PhaseInterface — abstrakte Basisklasse (§7.1) | n/a | – | **nur T** |

## 2. Fokus — Buchungsstatus und Ungoverned-Path-Kandidaten

**Gesamt:** Alle 72 sind mindestens einmal gebucht (P4-Gate grün, 0/72; D-K4-12 Z. 418). `WETTBEWERBS_PARITAET.md` nennt **keine** Phase namentlich (grep `phase_` = 0 Treffer).

**a) 31 Phasen außerhalb D-K4-14 — alle eigenzeilig gebucht (31/31 belegt):**
01→D-K3-46/56/57/62/108/156 · 02→D-K3-29 · 03→D-K0-1, D-K3-25/26/71/111/125/136 · 05→D-K3-29 · 06→D-K2-4, D-K3-92/110/111/126/156 · 07→D-K3-97, D-K4-1 · 07_harmonic→D-K0-1, D-K3-156 · 09→D-K3-76/111/135/156 · 11→D-K3-110 · 12→D-K3-24/39/57/62/67/69/76 · 13→D-K3-110, D-K3-170 · 14→D-K3-110 · 19→D-K3-52/98/156 · 22→D-K3-110 · 23→D-K0-1, D-K3-51/110/156 · 25→D-K3-110 · 31→D-K3-110 · 32→D-K3-126 · 38→D-K3-110 · 40→D-K3-110 · 41→D-K3-110 · 42→D-K3-127/136 · 43→D-K3-50/71/156 · 48→D-K3-110 · 50→D-K0-1, D-K3-59/156 · 53→D-K3-110, D-K3-125 · 57→D-K3-110 · 61→D-K3-110 · 65→D-K3-110 · 67→D-K3-33 · ambience_polish→D-K3-33.

**b) 41 Phasen über D-K4-14-Träger-Zeile (Z. 419):** 04, 08, 10, 15, 16, 17, 18, 20, 21(VERBOTEN), 24, 26, 27, 28, 29, 30, 33, 34, 35(VERBOTEN), 36, 37, 39, 44, 45, 46, 47, 49, 51, 52, 54, 55, 56, 58, 59, 60, 62, 63, 64, 66, 68, glue_stage, interface.

**c) NUR über D-K4-14 gebucht (20):** phase_10, 16, 21, 26, 35, 39, 44, 45, 46, 47, 51, 52, 54, 58, 60, 62, 66, 68, glue_stage, interface.

**d) 7 Träger-Phasen mit Wirkungsnachweis, aber ohne eigene Zeile:** phase_16, 26, 39, 47, 54, 60, glue_stage.

**e) Ungoverned-Path-Kandidaten (11) — nur Träger-Zeile, keine eigene Register-/Paritäts-Nennung, kein Wirkungsnachweis:**
1. phase_10_compression · 2. phase_44_guitar_enhancement · 3. phase_45_brass_enhancement · 4. phase_46_spatial_enhancement · 5. phase_51_drums_enhancement · 6. phase_52_piano_restoration · 7. phase_58_lyrics_guided_enhancement · 8. phase_62_crosstalk_cancellation · 9. phase_66_stem_targeted_nr · 10. phase_68_vinylnet_decrackle · 11. phase_interface (Basisklasse, konzeptionell n/a).

**f) 27 Phasen ohne Modus-A-Delta in der 6-Titel-Stichprobe:** 03, 10, 15, 18, 20, 21, 27, 28, 29, 32, 33, 34, 35, 42, 43, 44, 45, 46, 51, 52, 55, 58, 62, 64, 66, 68, interface. (Grenze: Fehlen in 6 Titeln ≠ Wirkungslosigkeit.)

**g) Nebenbefund:** 30 Infrastruktur-Module unter `backend/core/phase_*.py` liegen außerhalb des P4-Scopes; nur 4 namentlich gebucht (phase_progress_weights→D-K3-69; phase_pruner→D-K3-16; phase_effectiveness_cache→D-K3-95; phase_interaction_denker nur als denker/-Pendant), **25 ohne jede Nennung** (u. a. phase_steering_guard, phase_output_guard, phase_parallelizer, phase_impact_predictor).

## 3. Verbots-Phasen (§0a, copilot-instructions.md Z. 560–566)

| Phase | §0a | D-K4-14-Markierung | Status |
|---|---|---|---|
| phase_21_exciter | JA | VERBOTEN ✓ | korrekt markiert, kein W |
| phase_35_multiband_compression | JA | VERBOTEN ✓ | korrekt markiert, kein W |
| phase_42_vocal_enhancement | JA | **fehlt** (nicht in D-K4-14; D-K3-127/136 ohne VERBOTEN-Vermerk) | **Kennzeichnungs-Lücke** |

## 4. Empfehlungen (kompakt)

1. (Hoch) Den 11 Ungoverned-Path-Kandidaten eigene Register-Zeilen geben oder D-K3-110-Modus-A/B-Wirkungsnachweis nachmessen.
2. (Hoch) phase_42 als VERBOTEN kennzeichnen (Symmetrie zu 21/35).
3. (Mittel) P4-Scope um `backend/core/phase_*.py` (30 Dateien) klären — 25 ungebucht.
4. (Mittel) `PHASE_PRIORITIES` revalidieren: 9 Schlüssel ohne auflösbares Phasen-Modul (dehum, digital_repair, harmonic_recovery, excellence_optimizer, psychoacoustic_enhancement, micro_dynamics_restoration, harmonic_preservation, final_polish, metadata_embedding).
5. (Info) Die 27 Phasen ohne Modus-A-Delta auf anderen Rezepten triggern, bevor „ohne Wirkungsnachweis" als Urteil gilt.

## 5. Einschränkungen

- Nur gelesen (glob/grep/read); keine Änderungen, keine Pipeline-Läufe, keine Messungen, kein Training; Watchdog unberührt.
- Worker hatte kein Write-Werkzeug → Bericht wurde als Nachricht geliefert und vom Manager persistiert.
- Zeilenangaben beziehen sich auf den Stand des Worker-Worktrees (Branch kun/phasen-inventur-*).
