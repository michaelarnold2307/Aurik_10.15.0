# Tiefenanalyse DSP-/Pipeline-Kern — Numerik, Buffer/Index, Pipeline-Invarianten

**Datum:** 2026-12-24 · **Basis-Commit:** 78b67fc51679 · **Methode:** reine Statik (grep/read), keine GPU-Ausführung, keine Dateiänderung.
**Hinweis zur Struktur:** Der Task nennt `backend/core/pipeline/` und `backend/core/plugins/`; tatsächlich liegen die uv3-Phasen in `backend/core/phases/` und die Plugins in `plugins/` (Repo-Root). Beide realen Pfade wurden geprüft.

## Review Summary

**Verdict:** REQUEST CHANGES
**Overview:** Der Kern ist weitgehend hartnäckig gegen Numerik- und Layoutfehler, aber die normative Verbots-Enforcement-Kette (§0a) hat zwei reale Löcher — eine heuristische Exciter-Freigabe im Restoration-Modus und ein Set-Drift zwischen finalem Guard (3 Phasen) und kanonischem Test-Set (6 Phasen). Dazu kommen ein Achsen-Fix, der in einer Schwesterfunktion derselben Datei nicht nachgezogen wurde, ein int16-Wrap im Song-Fingerprint und drei verbliebene nackte Int16-Konvertierungen, die der §V5-Verifikation widersprechen.

### Kritisch

**B1 — §0a-Exciter-Freigabe durchbricht das normativ absolute Restoration-Verbot.**

- **Ort:** `backend/core/unified_restorer_v3.py:41416–41433`
- **Code:**

  ```python
  # keine Ausnahmen. Der tiefste Satz in Restoration ist absolut.
  _restoration_forbidden_final = set(self._RESTORATION_FORBIDDEN)
  # §v10.0.5 Exciter-Freigabe: bei oberton-armem Material (brillanz < 0.60) ...
  if _brillanz_val < 0.60 and _waerme_val >= 0.70:
      _restoration_forbidden_final.discard("phase_21_exciter")
  ```

- **Warum Bug:** §0a (copilot-instructions.md:561–567) erklärt `phase_21_exciter` im Restoration-Modus „normativ VERBOTEN“ — ohne Ausnahmeklausel; AGENTS.md wiederholt das Verbot wörtlich. Der Guard behauptet im selben Atemzug „keine Ausnahmen … absolut“ und gibt die Phase dann per Material-Heuristik frei. Die Änderungsliste `.github/specs/selbstkalibrierung_v10_15.md:203` dokumentiert die Freigabe, aber die normative Spitze wurde nicht geändert → unaufgelöster Normenkonflikt (Spec > Code > Kommentar). Für oberton-armes Material (z. B. alte Vinyl-/Tape-Transfers, also exakt typische Restoration-Inputs) läuft der Exciter damit real im Restoration-Modus.
- **Fix:** Entweder §0a (copilot-instructions.md) um die dokumentierte Ausnahme ergänzen (inkl. Evidenzblock) oder die Freigabe entfernen. Log-Level mindestens `warning`, nicht `info`.

### Wichtige Befunde (MITTEL)

**B2 — §0a-Set-Drift: Finaler Guard schützt nur 3 von 6 kanonisch verbotenen Phasen.**

- **Ort:** `backend/core/unified_restorer_v3.py:7310–7327` vs. `tests/normative/test_section_0a_restoration_guard.py:47–58`
- **Warum Bug:** Der finale Safety-Net (`_restoration_forbidden_final = set(self._RESTORATION_FORBIDDEN)`, uv3:41416) enthält nur 21/35/42. Das 6-Phasen-Set (inkl. 44/45/51) existiert nur noch als Legacy-Alias `_restoration_forbidden_stem_enhancement`, während der normative Test genau dieses Alias-Set als kanonisch deklariert und auf Vollständigkeit prüft. Der Guard-Kommentar verspricht, jede „von einem späten Planungspfad wieder eingeführte“ Phase zu entfernen — für 44/45/51 stimmt das nicht. Heute latent (Selektion schlägt 44/45/51 nur im Studio-Pfad vor), aber die beiden Kommentare in uv3 widersprechen sich gegenseitig („exakt die normativen sechs Phasen“ vs. „erweitertes Set war ein Spec-Verstoß“).
- **Fix:** Normativ entscheiden (Test-Set, `_RESTORATION_FORBIDDEN` und copilot-instructions.md auf eine Kanonliste bringen) und den finalen Guard auf die Kanonliste stützen.

**B3 — `_measure_true_peak_linear` resampled die Kanal-Achse; der dokumentierte Achsen-Fix wurde in der Schwesterfunktion nicht nachgezogen.**

- **Ort:** `backend/core/phases/phase_41_output_format_optimization.py:484` vs. 388–394
- **Code:** 2-D-Zweig: `audio_up = _safe_resample_poly41(audio_arr, 4, 1, axis=0)`; die Schwesterfunktion `_resample_high_quality` kommentiert ausdrücklich: „axis=0 was resampling the 2-element channel dimension, producing polyphase garbage … §ph41-axis fix“ und nutzt `axis=-1`.
- **Warum Bug:** Pipeline-intern ist Stereo channels-first (C, N). Mit `axis=0` wird die 2-Element-Kanalachse 4× hochgetastet — die True-Peak-Messung misst Kanal-Interpolation statt Zwischensample-Peaks. Der Limiter (`_limit_true_peak`, ph41:283) trifft dadurch in Studio-2026/Q-Modi falsche Gain-Entscheidungen (Restoration-Modus ruft den Limiter nicht auf, ph41:271–278 — Schaden bleibt auf Studio-Modi begrenzt).
- **Fix:** 2-D-Zweig auf `axis=-1` umstellen (identisch zum bereits dokumentierten Fix).

**B4 — Song-Fingerprint: int16-Wrap ohne Clip nach RMS-Normalisierung; Downsampling-Indizes vor dem Padding berechnet.**

- **Ort:** `backend/core/song_strategy_cache.py:207–214`
- **Code:**

  ```python
  audio_f32 = audio_f32 / rms  # RMS=1 → Peaks typisch 3–5
  ...
  indices = np.linspace(0, n - 1, 4096, dtype=int)  # n von VOR dem Padding
  fingerprint_int = (fingerprint_vec * 32767).astype(np.int16)  # kein np.clip!
  ```

- **Warum Bug:** (1) Nach RMS-Normalisierung überschreiten Samples mit Crest-Faktor > 1 den Wert 1.0 deutlich; `* 32767` überläuft int16 → Wrap → korrupter Fingerprint; das Überlaufverhalten ist plattformabhängig → §G5 (copilot-instructions.md)-Determinismus-Risiko und falsche song_id → Cache-Fehlzuordnung (§V8 (copilot-instructions.md) Song-Isolation). (2) `n` wird vor dem Zero-Padding erfasst; bei Clips < 4096 Samples wird der gepaddete Bereich nie abgetastet, die Indizes wiederholen sich → degenerierter Fingerprint.
- **Fix:** `np.clip(fingerprint_vec * 32767.0, -32768, 32767).astype(np.int16)`; `n` nach dem Padding neu berechnen (oder `len(audio_f32)` für die Indizes verwenden). Der §V5-Kommentar („Dither applied at export level“) ist hier ohnehin falsch — ein Fingerprint ist kein Export.

**B5 — A/B-Hörpaar-Export ohne Dither über dtype-String-Umweg (H01-Blindspot).**

- **Ort:** `backend/core/evaluation_system.py:427–428`
- **Code:** `pcm = np.clip(mono, -1.0, 1.0)` → `pcm = (pcm * 32767).astype("<i2")`
- **Warum Bug:** Exakt die Bug-Klasse der vier per 78b67fc5 gefixten Stimulus-Skripte (§V5 (copilot-instructions.md): bit_depth < 32 ⇒ Dither), hier in `backend/core` verblieben — die A/B-WAVs für Hörvergleiche tragen ungedithertes Quantisierungsrauschen. Zusätzlich matcht `.astype("<i2")` nicht das H01-Regex `astype\(np\.int16\)` (`.agents/skills/bug-prevention/scan_anti_patterns.py:615`) → der Gate erkennt den Umweg nicht.
- **Fix:** `powr_dither`/TPDF vor der Quantisierung (Export-Kern nutzen); H01-Regex auf `astype\((\"|')<i2`/`int16`-Dtype-Strings erweitern.

**B6 — Whisper-PCM16 ohne Clip (int16-Wrap-Risiko).**

- **Ort:** `backend/lyrics_guided/lyrics_aligner.py:322–323`
- **Code:** `pcm16 = (audio * 32767.0).astype(np.int16)` — Kommentar behauptet „Normalize to float32 [-1, 1]“, der Code normalisiert nicht.
- **Warum Bug:** Bei Peaks > 1.0 (übersteuertes Material — der Regelfall in der Restaurierung) wrap-around → Whisper transkribiert verzerrten PCM. Kein `np.clip`. (Datei liegt außerhalb des Kern-Scopes, ist aber Teil der repo-weiten §V5-Verifikation.)
- **Fix:** `np.clip(audio, -1.0, 1.0)` vor der Skalierung.

**B7 — `AdaptiveGainRider`: Modul-Grenze ohne Layout-Normalisierung + stiller No-op.**

- **Ort:** `backend/core/dsp/adaptive_gain_rider.py:103–116`
- **Code:** `n_samples = restored.shape[-1] if restored.ndim == 2 else len(restored)` … `restored.mean(axis=0)`; bei channels-last-Eingabe wäre `shape[-1] = 2` → `return restored` **ohne jeden Logger**.
- **Warum Bug:** Die Stereo-Layout-Invariante (AGENTS.md) verlangt Normalisierung an jeder Modul-Grenze; das Modul nimmt channels-first stillschweigend an. Falsches Layout ⇒ stiller Funktionsverlust (Gain-Riding entfällt komplett) — Silent-Failure-Verstoß gegen §V6 (copilot-instructions.md). Der einzige Aufrufer (uv3:20195) übergibt heute channels-first, daher kein aktueller Schaden, aber latente Falle.
- **Fix:** `normalize_channels_first`/`to_channels_last` am Eingang + `logger.warning` im Kurzsignal-Pfad.

### Vorschläge (NIEDRIG)

**B8 — `defect_scanner.py:6245`:** `np.clip(audio * 32767.0, …).astype(np.int16)` für die LSB-Analyse ist funktional korrekt (die Analyse misst genau die Quantisierungsgranularität — Dither würde sie zerstören), aber der Kommentar „§V5 … Dither applied at export level“ ist falsch und maskiert den H01-Check: H01 unterdrückt alle Treffer einer Datei, sobald irgendwo im File „dither“ vorkommt (file-weites Suppressions-Regex, scan_anti_patterns.py:616). Kommentar auf „bewusste Analyse-Quantisierung ohne Dither (Messzweck)“ korrigieren.

**B9 — `provenance_audit.py:377–381`:** `_audio_hash`: `n_samples = min(len(audio), sr*4)` — für channels-first-Stereo ist `len(audio) = 2`, `chunk = audio[:2]` = ganze Datei; für Mono nur die ersten 4 s; für channels-last die ersten 4 s beider Kanäle. Identischer Inhalt liefert layout-abhängig unterschiedliche Hashes → Provenance-Identität inkonsistent. Fix: Layout zuerst normalisieren, dann einheitliches Fenster. (Dither wäre hier schädlich — Hash braucht Determinismus; auch dieser Kommentar ist falsch begründet.)

**B10 — `fahrplan.py:165`:** `plan.phase_order = sorted(phase_ids, key=_phase_goal_score, reverse=True)` ordnet Phasen nach Goal-Priorität statt kanonischer DSP-Reihenfolge — würde bei Verdrahtung die normativen Invarianten (§III (copilot-instructions.md): PIM-first, RLP-last, Glue vorletzt) brechen. Aktuell toter Code (0 Aufrufer repo-weit).

**B11 — `streaming_optimized.py:249–251`:** `StreamingGate` setzt `result[i:i+frame] = 0.0` hart ohne Attack/Release — Gate-Klicks; Hysterese-Logik selbst ist korrekt. Toter Code (0 Aufrufer).

**B12 — `phase_15_stereo_balance.py:566–573`:** `_calculate_imbalance` guardet nur `right_rms < 1e-10`; bei hart-gepanntem Material (`left_rms == 0`, `right_rms > 0`) wird `20*np.log10(0)` = −inf und propagiert in die Metadaten. Zähler-Guard ergänzen.

**B13 — `phase_06_frequency_restoration.py:683`:** `hf_boost_db = 20 * np.log10(hf_energy_after / (hf_energy_before + 1e-10)) if hf_energy_before > 0 else 0.0` — guardet nur den Nenner; `hf_energy_after == 0` ⇒ −inf in Metadaten.

**B14 — `phase_41` tote Dither-Zweige + samples-last-Annahme:** `output_bit_depth = 32` (ph41:243) macht Step 4 (`if output_bit_depth == 16:`, ph41:288) in der Live-Pipeline unerreichbar — Dithering liegt korrekt beim Exporter. Die toten `_apply_pow_r_type3_dither`/`_apply_noise_shaped_dither` iterieren aber `audio.shape[1]` (samples-last) — bei channels-first falsch, plus O(N)-Python-Loop. Latent; beim Aufräumen `audio_utils.to_channels_last` verwenden oder Zweige löschen.

**B15 — `excellence_optimizer.py:1030 vs. 1047`:** Docstring-Beispiel `ExcellenceOptimizer(sample_rate=44100)` würde das `assert sample_rate == 48000` triggern. Doku-Fix.

### Was gut gemacht ist

- **PIM-first** ist real verdrahtet (uv3:38821: PIM-Intensitäts-Map vor dem Phasen-Loop, in `restoration_context`).
- **Glue Stage als vorletzte Phase** wird in allen vier relevanten Listen/Guards durchgesetzt (uv3:2313–2314, 30907–30909, 31142–31143, 41925–41927) — inkl. Wall-Time-Safety-Net.
- **RLP** existiert und ist am Ende verdrahtet (uv3:46753 → `reflective_listening_pass.py`).
- **Stereo-Layout:** phase_03 (`_snr_seg`, expliziter Layout-Check), phase_07 (`_est_tilt_p07` nach `to_channels_last`), phase_09 (`_measure_crackle_reduction` mit `mean(axis=1)` nach `to_channels_last` — korrekt), phase_15, phase_47 normalisieren an den Modul-Grenzen.
- **Resampling:** Alle Plugins mit nativer Fremd-SR (aero, apollo, aspade, bigvgan, …) resamplen deterministisch (gcd-reduziert) oder failen laut per assert — kein stiller SR-Mismatch.
- **§0a-Mapper** (`defect_phase_mapper.py:72–77`) schlägt die verbotenen Phasen in Restoration gar nicht erst vor (Defense-in-Depth korrekt, unabhängig von B1/B2).

### Geprüft und sauber (negative Checks, Statik)

| # | Check (Pattern, Pfad) | Treffer | Bewertung |
|---|---|---|---|
| C1 | `astype(np.int16)` repo-weit (`*.py`) | 14 | 5 Produktion: B4, B5 (als `<i2`), B6, B8, B9 + `scripts/erstelle_dither_hoerpaare.py:98` (korrekt: POW-r-Dither **vor** Quantisierung) — Rest `tests/`-Fixtures |
| C2 | `astype(np.int32/uint8/uint16)` + `.view(np.int` in `backend/core` | 16 | Alle Index-/Pitch-Class-/Bild-Arrays, kein Audio → sauber |
| C3 | `* 32767`/`* 32768` in `backend/core` | 8 | Bis auf B4/B8/B9 alle mit `np.clip` (phase_12, audio_exporter u. a.) → sauber |
| C4 | Int16/Int32-Umwege in `plugins/` (nicht vendor) | 2 | Index-Arrays (`bs_roformer_plugin.py:412`, `rmvpe_plugin.py:360`) → sauber |
| C5 | Ungeschützte `np.log10(` in `backend/core/phases/` | ~25 geprüfte Stellen | Alle mit Epsilon/Guard außer B12/B13; phase_03:751/834, phase_05:374/436, phase_09:2040–2061, phase_12:2190, phase_41:451 sauber |
| C6 | `np.log10(` in `plugins/` (nicht vendor) | 0 problematische | sauber |
| C7 | `mean(axis=0)`/`[:, 0]`/`[:, 1]` in `backend/core/dsp/` | 40+ geprüfte Stellen | Bis auf B7 alle layout-bewusst (`audibility_budget.py:418`, `autonomous_quality_arbiter.py:108–112` prüfen shape) oder intern normalisiert (bass/brass/binaural) → sauber |
| C8 | `build_fahrplan`/`Fahrplan(`-Aufrufer | 0 | toter Code (B10) |
| C9 | `StreamingGate(`-Aufrufer | 0 | toter Code (B11) |
| C10 | `griffinlim(` in `backend/core` | 0 | V05-Pflicht eingehalten |
| C11 | `time.time()` in `backend/core/dsp` + `phases` | 0 | §G5-Determinismus sauber |

**Explizit sauber (Zähl-Beleg):** np.int32-Wrap auf Audio (0 Treffer, C2); nacktes Int16 in `plugins/` außerhalb vendor (0, C4); SR-Mismatch ohne Resample (0, alle Fremd-SR-Plugins resamplen oder asserten); doppelte Phasen-Anwendung / vertauschte Reihenfolge (0 — die `_move_before`-Ordnungsregeln uv3:31128–31143 erzwingen die kanonische Reihenfolge); Hard-Clamp statt Soft-Knee im Limiter-Pfad (0 — phase_47 nutzt Lookahead-Gain-Reduction, `apply_musical_gain_envelope` mit 6-dB-Knee/200 ms).

### Verification Story

Nur statische Inspektion (grep/read); keine Tests oder Builds ausgeführt. Normative Quellen wurden direkt gelesen: §0a (copilot-instructions.md:561–567), §III (copilot-instructions.md:323–327), §V5 (copilot-instructions.md:327), AGENTS.md (Stereo-Invariante, §0a-Schnellreferenz), Test `tests/normative/test_section_0a_restoration_guard.py:47–58`, Gate `scan_anti_patterns.py:595–644`, Spec `selbstkalibrierung_v10_15.md:203`. Kein Befund stammt aus `plugins/_vendor_*`. Der bestehende Report (`docs/reports/current/2026-12-24_tiefenanalyse_bugs.md`) wurde als Ausschlussliste verwendet; seine Befunde sind hier nicht dupliziert.

**Offene Unsicherheit:** Ob die Exciter-Freigabe (B1) durch den neueren Spec v10.15 als „später + spezifischer“ legalisiert ist, kann nur ein normativer Entscheid auflösen — der Code selbst widerspricht sich und die normative Spitze (§0a) ist unverändert; bis dahin gilt der Befund.
