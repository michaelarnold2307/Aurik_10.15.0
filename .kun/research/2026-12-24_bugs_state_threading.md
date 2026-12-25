# READ-ONLY Tiefenanalyse: State-Verwaltung, Threading & Song-Isolation

**Datum:** 2026-12-24 · **Repo:** Aurik_Standalone (Worktree `tws_m3xx0vk0zsd2`, Branch `kun/bugs-state-threading-k0zsd2`, Start `78b67fc51679`)
**Methode:** Reine statische Quellenanalyse (grep/read); **keine Laufzeit-/GPU-Tests**. Alle Schweregrade = _potenzielle_ Auswirkungen auf Basis statischer Evidenz.
**Scope:** `backend/core/` (nicht-vendor), `backend/api/` (bridge), `Aurik10/`, `denker/`, `batch_processor.py` (Root), `scripts/` nur bei Backend-Instanziierung. **Ausgeschlossen:** `plugins/_vendor_*`, `models/`, `.venv_aurik`, `.git` — es wird nichts aus vendor/ zitiert.
**Keine Duplikate** zu `docs/reports/current/2026-12-24_tiefenanalyse_bugs.md` (dort: D-K4-1-Race u. a. — hier neue Klassen).

## Management Summary

Der serielle Einzel-Song-Hauptpfad ist bemerkenswert sauber: §V8-Resets sind im Denker verdrahtet, Caches sind gebunden und meist gelockt, der §VI-Startup-Vertrag wird eingehalten. **Die Schwachstellen konzentrieren sich auf Parallelität**: Drei kritische Befunde zeigen, dass der Denker-Singleton (dessen `restauriere()` pro Song _globalen_ Zustand zurücksetzt) unter zwei produktionsnahen Flows **parallel** betreten werden kann — Batch-Dienstprogramm (Default 4 Worker-Threads) und GUI-Batch + KMV-Stufe-2-Thread. Dazu kommen ein Cancel-Kommando, das den Pipeline-Worker-Prozess tötet, ein lock-freier Ringpuffer ohne Memory-Ordering/Backpressure, ein kollisionsanfälliger Content-Cache-Key und mehrere kleinere Races/Leaks.

## Befunde

### KRITISCH

**B1 — Paralleler `denker.denke()` über ThreadPool bricht §V8/§G1 und §G5**

- **Ort:** `batch_processor.py:434` (`with ThreadPoolExecutor(max_workers=self.workers)`) mit `workers: int = 4` Default (`batch_processor.py:176`); Job-Funktion ruft `denker.denke(...)` auf (`batch_processor.py:278-280`).
- **Exzerpt:** `process_batch` → `executor.submit(self.process_file, f, config)` für alle Dateien; `process_file` → `denker = _get_aurik_denker(); denker_result = denker.denke(...)`.
- **Warum Bug:** Bis zu 4 Songs laufen im selben Prozess gleichzeitig über den _einen_ Denker-Singleton. `restauriere()` führt bei jedem Lauf die globalen §V8-Resets aus (`denker/aurik_denker.py:422-441` `_song_resets_v8`: CrossPhaseCoordinator, FallbackAuditor, quality_feedback_loop, dynamics_budget, phase_effectiveness_cache, stereo_drift_state u. v. m.). Lauf A resettet damit den Zustand mitten im Lauf B → Song-Isolationsbruch, Nicht-Determinismus (§G5: gleicher Input ⇒ bit-identischer Output), Race auf ungelocktem Module-State wie `_PYIN_CACHE` (`phase_12_wow_flutter_fix.py:15`, Zugriffe ohne Lock `:747`, `:789-791` inkl. `len(...) >= MAX; pop(next(iter(...)))` — check-then-act-Race). Der Singleton-Accessor garantiert laut Docstring nur _einen_ Orchestrator pro Prozess, **nicht** serielle Nutzung (`bridge_core.py:124-126`, Spec 08 §2.2).
- **Schwere:** KRITISCH (Reichweite: Standalone-Utility/`python batch_processor.py` und Skripte; Default-Config, kein Opt-in).
- **Normativ:** §V8/§G1 (copilot-instructions.md), §G5 (copilot-instructions.md), Spec 08 §2.2 No-Competing-Instances.

**B2 — GUI: Batch-Thread und ML-Veredelungs-Thread betreten den Denker parallel**

- **Ort:** `Aurik10/ui/modern_window.py:1578` (BatchProcessingThread; `run()` bei `:1706` arbeitet die Queue ohne Wait ab) ∥ `Aurik10/ui/ml_refinement_thread.py:239` (`_result = _denker.denke(...)`).
- **Exzerpt:** `_maybe_start_kmv_refinement` startet den Veredelungs-Thread direkt beim `item_finished_with_result` (`modern_window.py:21600`, `:22217-22222`) — der Batch-Thread läuft parallel am nächsten Queue-Item weiter. `AurikDenker` hat **keinen** Busy-/Reentrancy-Lock (der einzige `_lock` in `aurik_denker.py:3405` schützt nur die Singleton-Erzeugung).
- **Warum Bug:** Zweiter `denke()`-Einstieg während ein Lauf aktiv ist → die globalen Resets aus B1 laufen mitten im ersten Song; adaptive Zustände (PID, Feedback-Loops, Circuit-Breaker) beider Songs vermischen sich. §2.38-Design (KMV Stufe 2) macht die Überlappung zum Normalfall bei Batch-Queues mit ≥2 Items und ausreichend RAM (`should_start` prüft nur Speicher).
- **Schwere:** KRITISCH (aktiver GUI-Flow, kein exotischer Randfall).
- **Normativ:** §V8/§G1 (copilot-instructions.md), §G5 (copilot-instructions.md), Spec v10.305/§VI-Kohärenz.

**B3 — `request_cancel()` tötet den kompletten Pipeline-Worker-Prozess**

- **Ort:** `Aurik10/ipc/pipeline_process.py:718-723` vs. Worker-Schleife `:233-249`, `PipelineJob` ohne Defaults `:126-129`.
- **Exzerpt:** GUI sendet `self._child_pipe.send({"_command": "cancel"})`. Der Worker kennt nur `"shutdown"` und `"ping"` (`:233-241`); das cancel-Dict fällt durch zu `job = PipelineJob(**{k: v for k, v in job_dict.items() if not k.startswith("_")})` → leeres Dict → `TypeError` (Pflichtfelder `input_file`/`output_file`). Diese Zeile liegt **außerhalb** des inneren `try` (`:241`), der äußere `except Exception` (`:249`) sendet `"Worker-Absturz"` und beendet den Worker.
- **Warum Bug:** Die Cancel-Funktion („Abbruch des aktuellen Auftrags, nicht des Prozesses") kollabiert den gesamten Kindprozess — inkl. laufender Denker-Initialisierung, Warmup und Ring-Segment; jedes unbekannte Stray-Dict hätte denselben Effekt.
- **Schwere:** KRITISCH für die Cancel-Funktion (Funktionsbruch + Prozessverlust; kein Datenverlust).
- **Normativ:** §v10.14 PipelineStatus-Protokoll (Code-Ref), GUI/Worker-Vertrag Spec v10.305.

### MITTEL

**B4 — Batch-Resume-State wird aus 4 Threads ungelockt geschrieben (Datei-Korruption)**

- **Ort:** `batch_processor.py:398-399` (`self.completed.add(...)`; `self._save_state()`), `_save_state` `:208-210`.
- **Exzerpt:** `with open(self.state_file, "w", ...) as f: json.dump(...)` — nicht atomar, kein Lock.
- **Warum Bug:** Bis zu 4 Worker rufen `_save_state()` parallel → `.batch_state.json` wird interleaved/truncated geschrieben (korrupter JSON, Resume-Verlust); das `completed`-Set wird aus mehreren Threads mutiert. Bug-Klasse: geteilter State ohne Synchronisation + State-Datei über Song-Grenzen (§V8-Gegenstück).
- **Schwere:** MITTEL. **Normativ:** §V8 (copilot-instructions.md) i. V. m. Resume-State; Python-Threading-Konvention.

**B5 — Lock-freier SPSC-Ring ohne Memory-Ordering und ohne Backpressure**

- **Ort:** `Aurik10/ipc/shared_audio.py`: Commit-Reihenfolge `:293-301` (Daten → `sample_rate`/`phase_id` → `write_idx` → `frame_count`), `RING_SIZE=16`, kein Überlaufschutz in `poll()` (`:322-347`).
- **Exzerpt:** `self.frame_count = fc + 1  # primärer Counter` nach den Datenwrites; Consumer liest `frame_count` zuerst (`:329`).
- **Warum Bug:** (a) Cross-Prozess (`multiprocessing.shared_memory`) gibt es **keine** Release/Acquire-Semantik: Auf schwachen Speichermodellen (ARM/Apple Silicon) kann der Consumer `frame_count` sichtbar bekommen, bevor die Audio-Bytes sichtbar sind → falscher Live-Preview-Inhalt. (b) Kein Backpressure: Hinkt der Consumer >16 Frames (32 s) hinterher, werden Slots stillschweigend überschrieben — `poll()` liest dann plausibel indizierte, aber falsche Audio-Frames. Kein Overflow-Detektor.
- **Schwere:** MITTEL (hardware-/lastabhängig). **Normativ:** §VI-Startup-/GUI-Vertrag (copilot-instructions.md), Live-Vorschau-Korrektheit.

**B6 — Content-Cache-Key deckt nur Kopf+Ende+Größe → Song-übergreifende Kollision der Analyse-Caches**

- **Ort:** `backend/api/bridge_cache.py:160` (`content_cache_key`), Chunk-Lesen `:190-197`, Fallback auf Pfad bei I/O-Fehler.
- **Exzerpt:** SHA-256 über erste 4 KB + letzte 4 KB + Dateigröße (Docstring) — nicht über den Vollinhalt; `_CONTENT_KEY_CACHE_MAX = 512` (`:49`).
- **Warum Bug:** Zwei _verschiedene_ Dateien mit identischem Kopf/Ende und identischer Größe — exakt der Aurik-eigene A/B-Fall (Original vs. bearbeitete Variante desselben Songs, gleiche Intros/Outros/Länge, Änderung nur in der Mitte) — erhalten denselben Key: `get_cached_defect_result`/Era-/Medium-Ergebnis von Song A wird für Song B geliefert. Der Disk-Cache ist persistent über Song-Grenzen (Cache-Persistenz ohne ausreichende Schlüsselqualität = §V8-relevante Fehlklassifikation). Sekundär: I/O-Fehler-Fallback auf rohen Pfad (`:204-210`) liefert ebenfalls fremde Ergebnisse.
- **Schwere:** MITTEL (plausibler Workflow, keine Datenkorruption am Audio selbst). **Normativ:** §V8/§G1 (copilot-instructions.md).

**B7 — Inference-Timeout lässt hängenden Thread am geteilten Zustand weiterlaufen**

- **Ort:** `backend/core/phase_output_guard.py:92-118` (`_run_inference_with_timeout`).
- **Exzerpt:** `exc = ThreadPoolExecutor(max_workers=1)`; bei Timeout `exc.shutdown(wait=False)` — der hängende `session.run`/Torch-Aufruf läuft im Daemon-Thread weiter.
- **Warum Bug:** Wenn der hängende Aufruf später fertig wird, schreibt er in denselben geteilten Zustand (ONNX-Session/Array), den parallel der DSP-Ersatzpfad nutzt → Race/undefiniertes Verhalten; zudem ein neuer Executor pro Aufruf (Thread-Churn). Bug-Klasse: Timeout ohne Abbruchmöglichkeit + geteilter Zustand.
- **Schwere:** MITTEL. **Normativ:** §V6 (copilot-instructions.md) (Fallback-Integrität), §VI.

**B8 — `_resample_cache` im Audio-Player: `clear()` ohne Lock vs. Iteration ohne Lock**

- **Ort:** `Aurik10/ui/audio_player.py`: `invalidate_cache()` → `.clear()` ohne Lock (`:249`, `:264`); `_prepare` iteriert `for entry in self._resample_cache:` (`:451`) und mutiert `pop(0)`/`append` (`:502-505`) — kommentiert „NOT locked (slow!)"; `play()` ist laut Docstring von jedem Thread aufrufbar.
- **Warum Bug:** Konkurrierendes `play()`/`invalidate_cache()` (z. B. neuer Song geladen, während Vorbereitung läuft) → List-Mutation während Iteration (`RuntimeError`) oder korrupter Cache. Bug-Klasse: geteilter Container ohne Synchronisation.
- **Schwere:** MITTEL (potenziell; GUI-Thread-übergreifende Nutzung dokumentiert). **Normativ:** §VI (copilot-instructions.md).

**B9 — Paralleler Stereo-Executor übergibt Views; Phasen mutieren Input in-place**

- **Ort:** `backend/core/parallel_stereo_executor.py:75-76` (`_left = np.asarray(audio[0], dtype=np.float32)` — **View**, kein Copy bei float32); Fallback `_results.get("left", _left)` (`:88`); `backend/core/phases/phase_01_click_removal.py:854` (`audio[replace_start:replace_end] = np.clip(...)` — in-place in den Parameter).
- **Warum Bug:** Die zwei Worker-Threads schreiben über die Views in den Caller-Buffer (Zeilen desselben Parents). Schlägt ein Kanal fehl, bleibt der Caller-Buffer teilmutiert (kein Transaktionsverhalten); Fallback aliasiert den Input. `phase_01` steht in `_PARALLEL_SAFE_PHASES`. Bug-Klasse: Shallow-Copy/Aliasing + in-place-Mutation von Input-Arrays.
- **Schwere:** MITTEL (potenziell; statisch belegt). **Normativ:** Stereo-Layout-Invariante (AGENTS.md §3), §VI.

### NIEDRIG

**B10 — GACELA-Aufruf ohne Timeout + Tempdatei-Leak**

- **Ort:** `backend/aurik_restore.py:323-342`.
- **Exzerpt:** `subprocess.run([sys.executable, "models/gacela/cli_gacela_metric.py", ...], capture_output=True, text=True)` — ohne `timeout`; `NamedTemporaryFile(delete=False)` für `tmp_wav`/`tmp_score`, nirgends `unlink()` (grep: `unlink` = 0 Treffer).
- **Warum Bug:** Hängender GACELA-Prozess blockiert das Quality-Gate unbegrenzt; pro Aufruf bleiben 2 Tempdateien zurück. Bug-Klassen: subprocess ohne Timeout, Ressourcen-Leak.
- **Schwere:** NIEDRIG. **Normativ:** §V6 (copilot-instructions.md) (Fehlerbehandlung), Ressourcen-Budget.

**B11 — CRNN-Lazy-Init: Flag vor Modell-Zuweisung → Check-then-act-Race**

- **Ort:** `backend/core/defect_scanner.py:672-681` (`_load_defect_crnn`).
- **Exzerpt:** `_DEFECT_CRNN_LOADED = True` wird **vor** dem Laden gesetzt; Fehlerpfad lässt `_DEFECT_CRNN_LOADED=True` dauerhaft stehen.
- **Warum Bug:** Zweiter Thread sieht `_LOADED=True` und erhält `_DEFECT_CRNN_MODEL=None` → stiller Detektor-Fallback (§V6-konform, aber nicht-deterministisch); einmaliger Ladefehler deaktiviert das Modell für die gesamte Prozesslebensdauer. Bug-Klasse: globale Flags ohne Synchronisation.
- **Schwere:** NIEDRIG. **Normativ:** §V6 (copilot-instructions.md), §G5 (copilot-instructions.md).

**B12 — `_status_queue` im PipelineProcess ungebunden**

- **Ort:** `Aurik10/ipc/pipeline_process.py:640-642` (`self._status_queue.append(status)`), Drain `:651-654`.
- **Warum Bug:** Läuft `drain_status()` nicht regelmäßig (Timer gestoppt, Fenster minimiert/unsichtbar), wächst die Queue im GUI-Prozess unbegrenzt. Bug-Klasse: ungebundene Caches.
- **Schwere:** NIEDRIG. **Normativ:** Ressourcen-Budget (Spec 07 §9).

**B13 — `start()` blockiert GUI-Thread bis 30 s; `atexit`-Handler akkumulieren**

- **Ort:** `Aurik10/ipc/pipeline_process.py:560-565`.
- **Exzerpt:** `if not self._ready_event.wait(timeout=30.0): ...`; `atexit.register(self._cleanup)` bei jedem `start()` erneut, ohne Deregistrierung.
- **Warum Bug:** Kindprozess-Start (Torch/Backend-Import, Warmup) kann den aufrufenden GUI-Thread bis zu 30 s einfrieren (§VI-Verletzungspotenzial); wiederholte Start/Stop-Zyklen halten alle Handler-Referenzen (Prozess-Objekte) bis zum Interpreter-Ende.
- **Schwere:** NIEDRIG. **Normativ:** §VI (copilot-instructions.md).

**B14 — Tote `read_idx`-Variable + Phasen-Metadaten für alte Frames**

- **Ort:** `Aurik10/ipc/shared_audio.py:43` (Header-Doku „read_idx … monotonisch steigend"), `:311-318` (`reset()` schreibt beide Indizes), `poll()` nutzt `self.sample_rate`/`self.phase_id` (aktuelle Phase) für _alle_ gepufferten Frames (`:293-294`, `:322-347`).
- **Warum Bug:** Der dokumentierte Consumer-Owner von `read_idx` schreibt ihn nie (SPSC-Eigentums-Doku verletzt; `reset()` von beliebiger Seite überschreibt beide Counter); beim Live-Backlog werden Frames alter Phasen mit der neuesten `phase_id` ausgeliefert (falsche Phasenanzeige in der GUI).
- **Schwere:** NIEDRIG. **Normativ:** §VI (copilot-instructions.md) (Live-Vorschau-Vertrag).

## Geprüft und sauber (ausgeführte Checks + Zähl-Belege)

1. **Mutable Default-Argumente (list/dict):** Muster `def ...(=[]|= {})` und `def ... = ({}|[]))` über `backend/`, `Aurik10/`, `denker/`, `scripts/` → **0 Treffer** (Hinweis: nur gleichzeilige Signaturen maschinell abgedeckt; mehrzeilige Signaturen stichprobenartig geprüft, 0 Befunde).
2. **Klassen-Attribute mit mutablem Container:** Pattern `^    [a-z_]+ = ({}|[])` → alle Treffer sind **Funktionslokale** (z. B. `bridge_export.py:103`, `bridge.py:1210/1411/1482`, `aura_guard.py:155`) bzw. ein schreibgeschütztes Modul-Config-Dict (`adaptive_noise_profiling.py:49`); **0 Klassen-Attribute mit geteiltem mutablem State**.
3. **`lru_cache`:** Alle Vorkommen **gebunden** (`maxsize` 1–16; closed_loop_calibrator=4, masking_model=8, powr_dither=16, era_classifier 3×1, musical_phrase_context 2×1) → **0 unbounded**.
4. **§VI Startup-Vertrag:** `Aurik10/main.py` ruft GPU-Detektion im Hauptthread **vor** `ModernMainWindow` auf; `ml_device_manager.__init__` detektiert synchron (`:638`) → **erfüllt**.
5. **§V8-Song-Resets (serieller Hauptpfad):** `_song_resets_v8` (`aurik_denker.py:422-441`, ≥9 Module inkl. CrossPhaseCoordinator, FallbackAuditor, quality_feedback_loop, dynamics_budget, stereo_drift_state, listening_witness) wird pro `restauriere()`-Lauf ausgeführt; `denke()` delegiert dorthin → **sauber**. CHT-Reset bei UV3-Start (`unified_restorer_v3.py:10683-10685`), Phase-12-Circuit-Breaker-Reset bei UV3-Start (`unified_restorer_v3.py:8414-8416`) → verdrahtet.
6. **Module-level Caches in `backend/core`:** `defect_scanner._scan_cache` mit `_scan_cache_lock` + FIFO-Bound; `bridge_cache` LRU-gebunden (512), Disk-Writes unter Lock, Meta-Key aus `stat`; `ab_compare_manager` Session-Store gebunden (MAX_SESSIONS) + gelockt → **sauber** (außer B6-Keyqualität).
7. **GPU/ROCm:** Repräsentatives Muster `bsr317_torch_rocm.py:156-157`: `eval` + `torch.no_grad()` + Ergebnis `.cpu().numpy()` → keine Autograd-Graph-Retention über Song-Grenzen; keine module-level Tensor-Caches gefunden → **sauber**.
8. **subprocess mit Timeout:** `file_import.py:494` (timeout=120), `lyrics_aligner.py:222/239/548` (5/10/300) → gut; Ausnahmen dokumentiert in B10 und `voice_conversion.py:52/222` (Docker-Codec-Pfad ohne Timeout, optionaler Feature-Pfad).
9. **Audio-Player-Ring:** Callback selbst ist korrekt lock-frei („Daten zuerst, Buffer-Pointer zuletzt"); Ausnahme nur `_resample_cache` (B8).
10. **GUI-Basismodule:** `queue_manager.py`, `settings_manager.py` gelockt; `session_memory.py` GUI-Thread-only ohne Lock (Vorbehalt: nicht thread-sicher bei Fremdnutzung, aktuell unkritisch); `_gui_dispatch`/Safe-Invoke-Pattern (`modern_window.py:15587+`) vorhanden → sauber.
11. **Vendor-Ausschluss:** Alle zitierten Dateien liegen außerhalb `plugins/_vendor_*`/`models/` → erfüllt.

## Positive Observations

- **Serieller Einzelpfad ist §V8-konform verdrahtet:** Die Reset-Kette im Denker ist umfassend und wird pro Lauf ausgeführt — das normative Kernversprechen der Song-Isolation gilt im Hauptpfad.
- **Cache-Hygiene ist überdurchschnittlich:** Fast alle prozessweiten Caches sind gebunden (LRU/FIFO) und gelockt; unbounded `lru_cache` existiert nicht.
- **GPU-Disziplin:** `no_grad`+`cpu()`-Muster verhindert Tensor-Leaks über Song-Grenzen; ONNX-Sessions laufen über das Speicher-Budget (alloc/release, Kill-Switch).
- **Thread-Safe-Singletons:** `bridge_core.get_aurik_denker_instance` nutzt Double-Checked-Locking; QueueManager/SettingsManager/AB-Compare sind gelockt.
- **GUI-Threading-Muster (§11.4):** Callable-Dispatch über `_gui_dispatch` statt direkter Widget-Manipulation aus Arbeitsthreads; `closeEvent` behandelt laufende Worker.
- **§VI-Startup-Vertrag erfüllt:** GPU-Detektion synchron im Hauptthread vor `ModernMainWindow`.

## Empfehlungen (priorisiert)

1. **B1/B2 — Denker-Nutzung serialisieren:** Prozessweiten Reentrancy-Lock (try-acquire mit sofortigem, geloggtem Fehler) in `AurikDenker.denke()`/`restauriere()`; Batch-Dienstprogramm auf `workers=1` zwingen oder echte Prozess-Isolation pro Song (§V8-konform wäre ein Prozess pro Song, wie im GUI-PipelineProcess-Modell). KMV-Stufe-2 erst starten, wenn die Batch-Queue leer ist, oder Verarbeitung in den Kindprozess verlagern.
2. **B3 — Cancel-Kommando implementieren:** Worker-Schleife um `"_command": "cancel"` erweitern (Abbruch-Flag an den laufenden Job, kein `PipelineJob`-Parse); unbekannte `_command`-Dicts verwerfen statt als Job zu interpretieren.
3. **B6 — Vollinhalt-Key:** `content_cache_key` auf vollständigen Inhalt (oder stückweisen SHA-256 mit Größen-gestütztem Sampling) umstellen; Pfad-Fallback durch „Cache-Miss" ersetzen.
4. **B4 — Resume-State serialisieren:** `completed`/`_save_state` unter Lock + atomarer Write (Tempfile+`os.replace`).
5. **B5 — Ringpuffer härten:** `struct`-Header via `mmap.flush()`/Fence-Muster oder echte Pipe/Queue für Metadaten; Overflow-Erkennung (frame_count-Lücke > RING_SIZE → Frame als „übersprungen" markieren statt still zu lesen).
6. **B7 — Timeout-Semantik:** Hängenden Inferenzaufruf in eigenem Prozess (statt Thread) oder Session-Handle kapseln, sodass der Ersatzpfad nie denselben Session-State berührt.
7. **B8/B9 — Lock bzw. Kopie:** `_resample_cache` unter den bestehenden Lock nehmen (oder Cache streichen); `parallel_stereo_executor` echte Kopien (`np.array(..., copy=True)`) übergeben und in-place-mutierende Phasen aus `_PARALLEL_SAFE_PHASES` ausschließen bzw. auf Kopie-Semantik fixieren.
8. **B10–B14:** Timeouts für GACELA/Docker-Pfade + `unlink` in `finally`; CRNN-Flag erst nach Zuweisung setzen; `_status_queue` deckeln; `start()` asynchron machen (Ready-Event per QTimer pollen); `read_idx`-Semantik dokumentieren oder entfernen.

**Abnahme-Abgleich:** (a) 14 Befunde ≥ 8, je mit Datei:Zeile, Exzerpt, Warum-Bug, Schwere, normativer Zuordnung ✓ · (b) Abschnitt „Geprüft und sauber" mit Checks + Zähl-Belegen ✓ · (c) nichts aus vendor/ ✓ · (d) Zitierdisziplin mit Quelle (§G/§V/§VI aus copilot-instructions.md, Spec-Nummern, Dateireferenzen) ✓ · (e) Deutsch ✓ · Reine Statik, keine GPU-/Laufzeit-Tests ✓.

---

**Hinweis an den Manager:** Der Bericht wurde vom Worker inline geliefert, da in dessen Turn keine Schreib-Werkzeuge verfügbar waren; diese Datei ist die vom Manager 1:1 persistierte Fassung. Es wurden keine Quelldateien verändert (READ-ONLY eingehalten).
