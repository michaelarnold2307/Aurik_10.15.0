# W1 — Kanalaufbau Pitch/Speed & Phasen/Kammfilter (SOTA-2026-Vorbereitung)

Datum: 2026-12-12 · Worktree-Branch: `kun/pitch-phase-kanaele-wwg31l` · Arbeitssprache Deutsch.
Scope lt. Auftrag: Kanalaufbau der beiden OFFEN-Disziplinen **Pitch/Speed-Korrektur** (WETTBEWERBS_PARITAET.md Z. 73) und **Phasen-/Kammfilter-Artefakte** (Z. 75) — Literatur, modellfreie Kanal-Gerüste, Report. **Kein** Training, **kein** GPU-Lauf, **kein** Flag-Flip, **keine** Messkampagne, **keine** Änderung an `.github/SOTA_DEFICIT_REGISTER.md`/`.github/WETTBEWERBS_PARITAET.md`, **kein** git commit, **keine** FILE_REGISTRY-Einträge (Zeilen unten für den Manager).

---

## 1. SOTA-2026-Quellenliste (verifiziert am 2026-12-12)

**Verifikationsweg:** arXiv-API (`export.arxiv.org/api/query`, Atom-Feeds mit Titel/Abstract/Datum/Kategorie je Quelle abgerufen) + DOI-Gegenprüfung über Crossref (`api.crossref.org/works/<doi>`). Jede Quelle unten wurde einzeln im Feed gesehen; die DOIs wurden einzeln in Crossref aufgelöst (Titel/Jahr/Seiten bestätigt). Keine Quelle ist aus dem Gedächtnis zitiert.

### 1.1 Pitch/Speed-Korrektur (Wow/Drift-Schätzung · Phasenvocoder · sinusoidale Modellierung)

| # | Quelle (arXiv-ID/DOI) | Jahr | Methode | Kernzahl | Relevanz für Aurik |
|---|---|---|---|---|---|
| P1 | arXiv:2508.01488 · DOI:10.5334/tismir.251 — „PESTO: Real-Time Pitch Estimation with Self-supervised Transposition-equivariant Objective“ (TISMIR 8(1), 334–352) | 2025 | Selbstüberwachte F0-Schätzung; Variable-Q-Transform-Frames, Toeplitz-FC-Schicht für Translations-Äquivarianz, klassenbasierte Transpositions-Äquivarianz | **130k Parameter, <10 ms Latenz**; schlägt selbstüberwachte Baselines (CREPE-Klasse) und konkurriert mit überwachten Methoden; bessere Kreuz-Datensatz-Generalisierung (MIR-1K, MDB-stem-synth, PTDB) | F0-Trajektorie = Eingangsgröße für Drift-/Wow-Schätzung (phase_31/DRT). Zeigt, dass Drift-Schätzung mit leichtgewichtigem, unüberwacht trainiertem Schätzer SOTA-fähig ist — direkter Kandidat als Witness-Feature für pitch_drift. |
| P2 | arXiv:2507.11233 — „Improving Neural Pitch Estimation with SWIPE Kernels“ (ISMIR 2025) | 2025 | Handgefertigte SWIPE-Kernel (sägezahn-inspirierte pitch-spezifische Features) als Audio-Frontend für neuronale F0-Schätzer | Netzgröße um **eine Größenordnung reduzierbar ohne Leistungsverlust**; SWIPE allein **übertrifft SOTA-selbstüberwachte neuronale Pitch-Schätzer** | Gegenmittel zur Modell-Hypertrophie: task-spezifische DSP-Frontends (SWIPE) schlagen generische Features — deckt sich mit Auriks Witness-Muster (kleiner Detektor + Merkmale). |
| P3 | arXiv:2609.39852 — „Pitch Smoothing Using Relative Interval Networks“ (eingereicht ICASSP 2027) | 2026 | Trajektorien-Glättung: multi-hop Pitch-Intervalle aus Variable-Q-Kreuzkorrelation; Glättung als **L1-Optimierung = Min-Cost-Circulation, gelöst per LP** | Matcht/übertrifft Viterbi bei vergleichbarem Aufwand; **robust unter akustischer Degradation**; vermeidet Oktav-Fehler über korrupte Frames | Drift-/Wow-Schätzung braucht stetige F0-Trajektorien trotz Defekts (der Defekt IST die Degradation) — genau das RIN-Problem. |
| P4 | arXiv:2401.01255 — „On the Parameter Estimation of Sinusoidal Models for Speech and Audio Signals“ (eess.AS) | 2024 | Vergleich SM (FFT) vs. EDSM (Subspace, exponentiell gedämpft) vs. **eaQHM** (adaptiv, AM-FM, Least Squares) auf synthetischen + realen Signalen (Gesang, Gitarre) | eaQHM gewinnt bei mittleren/großen Fenstern, EDSM bei kleinen; klare Fenster-/Robustheits-Trade-offs quantifiziert | Sinusoidal-Modell-Baseline für Auriks AM-FM-Zerlegung (phase_31-Familie): welche Schätzer-Klasse bei welcher Fensterlänge die beste Resynthese liefert. |
| P5 | arXiv:2409.06513 · DOI:10.3389/frsip.2024.1494864 — „Sines, Transient, Noise Neural Modeling of Piano Notes“ (Frontiers in Signal Processing 4, Art. 1494864) | 2024/25 | Differenzierbares sinusoidales Modell mit physik-basierten Formeln + lernbarem Rauschfilter + CNN-Transienten; trichordale Kopplung per CNN | Modelliert Partialverteilung des Ziels; perzeptiv akkurat für Einzeltöne/Trichorde, Limitation im Attack | Beweis-Muster für differenzierbare Sinusoidal-Modellierung (trainierbare Parameter statt Blackbox) — Architektur-Referenz für einen späteren pitch_drift-Kopf. |
| P6 | arXiv:2602.16421 — „SELEBI: Percussion-aware Time Stretching via Selective Magnitude Spectrogram Compression by Nonstationary Gabor Transform“ | 2026 | Signal-adaptiver Phasenvocoder: nichtstationäre Gabor-Transformation mit adaptiven Fensterlängen; **Perfekte-Rekonstruktion-Eigenschaft** statt heuristischem HP-Splitting | Mildert „percussion smearing“ signifikant bei erhaltener Stabilität/PR | Phasenvocoder-SOTA gegen das klassische Schmier-Artefakt — direkt relevant für Auriks Speed-Korrektur (phase_31): PR-Garantie statt Heuristik = §G5-freundlich. |
| P7 | arXiv:2609.18999 — „Variable-Rate Harmonic-Percussive Time-Scale Modification with Real-Time Playback in Python“ (HMC-MIR, Open Source `TSMRealTime`) | 2026 | HP-TSM für variable Rate (Begleitungs-Synchronisation); Phasenvocoder-FFT/Instantaneous-Frequency per Lookup-Tabellen ersetzbar | **24 Hörer, 1114 Paar-Urteile**: Approximationen ab hinreichend kleiner Hop-Größe **perzeptiv nicht unterscheidbar**, Laufzeit ≈ halbiert | Belegtes Vorgehen, wie man Phasenvocoder-Aufwand ohne hörbaren Verlust senkt; Live-/Begleit-Anwendung deckt Auriks Speed-Korrektur-Bedarf (Echtzeit-Schranke 4-s-Fast-Ziel). |
| P8 | arXiv:2607.18189 · DOI:10.1109/ICASSP49660.2025.10890080 — „Dense-Sparse Dynamic Time Warping for Customizing Piano Concerto Accompaniments“ (ICASSP 2025, S. 1–5) | 2025 | **Dense-Sparse DTW**: Alignment über ausgewählte Frames mit prominenten Timing-Cues; Orchester-Teil per TSM an das Solistenspiel angepasst (kein Notentext nötig) | Auf 4 Konzert-Sätzen besser/gleichwertig ggü. Source-Separation-/Spektralsubtraktions-Ansätzen | Tempo-/Geschwindigkeits-Abgleich gegen Referenz — genau der Speed-Korrektur-Formalismus (schaden vs. clean, spektral mismatch-tolerant). Zitiert zusätzlich „Driftin‘ down the scale: DTW in the presence of pitch drift“ (ISMIR, Waloschek) als Drift-Referenz. |

### 1.2 Phasen-/Kammfilter-Artefakte (Allpass/Dephasing · Reverse-Comb · neuronal)

| # | Quelle (arXiv-ID/DOI) | Jahr | Methode | Kernzahl | Relevanz für Aurik |
|---|---|---|---|---|---|
| K1 | arXiv:2507.21202 — „Combolutional Neural Networks“ (WASPAA 2025) | 2025 | **Combolutional Layer**: IIR-Kammfilter mit gelernten Delays + Fused-Envelope-Detector; harmonische Feature-Extraktion im Zeitbereich | Effektiver Conv-Ersatz bei Klaviertranskription/Sprecherklassifikation/Key-Detection; **niedrige Parameterzahl, effiziente CPU-Inferenz, rein reell, interpretierbar** | Neuronaler Kammfilter-Baustein: zeigt, dass Kammfilter-Struktur (Delay-Linie) als Induktiver Bias SOTA-tauglich ist — Architektur-Option für einen kammfilter-Witness-Detektor. |
| K2 | arXiv:2611.01721 — „GDBack: A Group-Delay Backdoor Attack on Speaker Identification via Analytic All-Pass Filtering“ (2026) | 2026 | Kaskadierte **analytische Allpass-Filter 2. Ordnung**: gemeinsame Transformation erhält das Betragsspektrum, verändert nur Phase/Gruppenlaufzeit | **ASR >94 % in allen 6 Settings (Mittel 97,00 %)**, Clean-Genauigkeit bleibt; Sprachqualität/Komprehension „limited perceptual distortion“ | Grenz-Beweis für die Disziplin: rein allpass-förmige (phasen-only) Verzerrung ist maschinell detektierbar, aber **perzeptiv subtil** — Aurik braucht dafür einen Witness (Maskierungsschwellen-Bezug, Hörordnung Ebene 1–3), kein Energie-Maß. |
| K3 | arXiv:2510.09974 — „Universal Discrete-Domain Speech Enhancement (UDSE)“ (2025) | 2025 | Universelles Enhancement als diskrete Klassifikation über RVQ-Tokens eines neuronalen Codecs; lehrererzwungenes Training; deckt **u. a. Phasenverzerrung** explizit ab | Bewältigt mehrere simultane Verzerrungen (Rauschen, Hall, Bandlimit, Clipping, **phase distortion**, Kompression) und Kombinationen; übertrifft Regressions-Baselines | Neuronaler Referenzpunkt: Phasenverzerrung als eigene, trainierbare Verzerrungsklasse — stützt Auriks Plan, kammfilter als eigene Witness-Klasse (nicht als Nebenprodukt anderer Phasen) zu führen. |
| K4 | arXiv:2412.04534 · DOI:10.1109/TASLPRO.2025.3592322 — „Modeling Nonuniform Energy Decay Through the Modal Decomposition of Acoustic Radiance Transfer (MoD-ART)“ (IEEE/ACM TASLP 33, S. 3363–3376) | 2024/25 | Modale Zerlegung des akustischen Radianz-Transfers; erfasst **mehrere Abkling-Steigungen und Flatterechos** (Kammfilter-Familie) bei gekoppelten Räumen | Schlägt Ray-Tracing im Aufwand; simuliert Mehrfach-Decay + Flutter-Echos | Flatterecho = Kammfilter-Artefakt: SOTA-Modellierung der Raum-Kammfilter-Physik liefert die Merkmals-Signatur (Decay-Slopes) für Auriks kammfilter-Detektion (Reverse-Comb-Analogie: Periodizität im Zeit-/Frequenzbereich). |
| K5 | arXiv:2411.11358 — „A Bandpass Twin-T Active Filter Used in the Buchla 200 Electric Music Box Synthesizer“ (2024, MATLAB/Octave-Code publiziert) | 2024 | Schaltungsanalyse des Buchla-295-**10-Kanal-Kammfilters** (unübliche Twin-T-Umordnung) | Erstmalige Analyse dieser Twin-T-Variante; offener Code (`lantertronics/buchla-plots`) | Referenz für Kammfilter-Übertragungsfunktionen (analoger Flankenverlauf) — Merkmalsvorlage für synthetische kammfilter-Rezepte im Manifest-Aufbau. |

**Abdeckung je geforderter Themenlinie:** Pitch/Speed: Wow/Drift-Schätzung P1–P3 (+P8-DTW), Phasenvocoder P6/P7, sinusoidale Modellierung P4/P5. Phasen/Kammfilter: Allpass/Dephasing K2/K3, Comb/Reverse-Comb K1/K4/K5, neuronal K1/K3. — ≥4 je Disziplin erfüllt (8 bzw. 5).

---

## 2. Gap-Liste Aurik vs. Literatur

**Pitch/Speed-Korrektur**

1. **Kanal fehlt vollständig (OFFEN):** Aurik hat Bestands-DSP (phase_12/phase_31), aber keinen defekt-spezifischen pitch_drift-Kanal — die Literatur liefert dafür die dreistufige SOTA-Kette: leichter F0-Schätzer (P1/P2) → drift-robuste Trajektorien-Glättung (P3) → PR-garantierter Phasenvocoder-Resynthese (P6/P7). Aurik besitzt FCPE (Echtzeit-F0, s. WF4-Kopf D-K4-7) — die **Kombination FCPE+RIN-artige Glättung ist nicht verdrahtet**.
2. **Keine manifest-Regionen:** pitch_drift hat 0 Regionen im `data/klassen_paare/manifest.jsonl` (gemessen am 2026-12-12 per grep auf der Maschinen-Instanz) — ohne Daten kein Detektor-/Kopf-Training; das Gate-Gerüst meldet das jetzt fail-closed (`manifest_regionen`).
3. **WF4-Warp-Kopf abgelehnt (D-K4-7):** never_worsen=false, 6/15, p=0,607 — die Literatur (P6: PR-Eigenschaft statt heuristischer Kompensation) benennt den Hebel: Signal-adaptive Fenster statt pauschaler Warp-Heuristik.
4. **Echtzeit-Lücke bleibt:** P7 zeigt variable-rate TSM ohne hörbaren Verlust — Auriks 4-s-Fast-Ziel profitiert, ist aber nicht Teil dieses Gerüsts.

**Phasen-/Kammfilter-Artefakte**

1. **Kanal fehlt vollständig (OFFEN):** kein kammfilter-Witness, keine k398-Regionen (Data-Gap, vgl. 2026-11-19_offene_punkte_produktreife.md: „Datenpfad fehlt“) — Priorität ist belegt: kammfilter verliert 2/2 Schaden-Siege (D-K3-167, erste Tier-1-Klasse).
2. **Phase-only-Blindheit:** Auriks Energiemetriken (Q) sind für phasen-only Verzerrung prinzipbedingt blind — K2 belegt, dass Betragserhaltung + Phasenänderung maschinell erkennbar, perzeptiv aber subtil ist ⇒ Witness-Trigger braucht Maskierungsschwellen-Bezug (D-K3-156-Audibility-Muster), KEIN Energie-Verdikt.
3. **TP-V2-Phasenschätzer akzeptiert aber inaktiv (D-K4-8):** Modus-A AKZEPTIERT (NW+SIG+B1, p=0,035), Flag AUS bis §4 — der Gerüst-Kanal kammfilter überlappt hier bewusst NICHT (keine Zweit-Implementierung, §V25); TP-V2 bleibt der Phasen-Reparatur-Pfad, der Witness-Kanal trägt die Detektion.
4. **Flatterecho-Signatur nicht genutzt:** K4 liefert modale Decay-Slopes als Merkmals-Signatur für Kammfilter-Familien — Aurik nutzt bislang nur energetische Witness-Features (3 Features/Klasse, train_witness_detektor.py).

**Beide Disziplinen gemeinsam:** kein Gate-Werkzeug mit Vorprüfungs-Fähigkeit (--vorpruefung) existierte; die Mess-Semantik (Q/NW/musik_mos, D-K3-161-Volltitel+Gegenprobe) bleibt die eine Quelle `verify_witness_kopf_gate.py` — das Gerüst delegiert dorthin (§V25).

---

## 3. Getane Änderungen (Datei + Zeile)

| Datei | Zeile | Änderung |
|---|---|---|
| `backend/core/dsp/witness_detektor.py` | 44–51 (Einträge 50, 51) | `WITNESS_CHECKPOINT_PFADE` + `"pitch_drift": "models/witness_pitch_drift/witness.pt"`, `"kammfilter": "models/witness_kammfilter/witness.pt"` (fail-closed: `witness_kanal_verfuegbar` bleibt False bis Training) |
| `backend/core/dsp/witness_kanal_geruest_pitch_drift.py` | NEU (66 Z.) | Fail-closed-Kanal-Gerüst Pitch/Speed nach Muster wow: `_KOPF_CKPT`/`_WITNESS_CKPT`/`_TARGET_SR`/`_DEFAULT_THRESHOLD`/`_MAX_TRIGGER_ANTEIL` (DRT-11-Tokens `anteil_trigger`/`Kontext-Sperre` im Vertragskommentar); Funktion `witness_kopf_pitch_drift(audio, sample_rate, threshold)` ⇒ None (Pass-Through) mit §V6-Warnung solange Kopf/Witness fehlen; kein Flag-Import, kein CUDA, deterministisch; Deployment-Stufe (Trigger-Maske, 200-ms-Fades, Never-worsen, DRT-11) laut Docstring 1:1 aus `witness_kopf_wow.py` nach Gate-Bestehung |
| `backend/core/dsp/witness_kanal_geruest_kammfilter.py` | NEU (70 Z.) | Analog für kammfilter (inkl. Hinweis auf fehlende k398-Regionen) |
| `scripts/verify_witness_kopf_gate.py` | 84–90 (Einträge 89, 90) | `PRODUKTIONS_SEMANTIK` + `"pitch_drift": ("witness_kopf_pitch_drift", "witness_kopf_pitch_drift")`, `"kammfilter": ("witness_kopf_kammfilter", "witness_kopf_kammfilter")` — das bestehende Haus-Gate verifiziert die DSP-Gerüste exakt (`_lade_produktions_semantik` → `verifiziert`) |
| `scripts/verify_pitch_speed_gate.py` | NEU (223 Z.) | Gate-Gerüst der Disziplin Pitch/Speed: `--vorpruefung` (Muster `wohlklang_ordnungs_sweep.py`) prüft fail-closed: Klassen-Registrierung, Produktions-Semantik ladbar+aufrufbar, DSP fail-closed (None ohne Kopf), Kopf-/Witness-Checkpoint, Manifest-Regionen (n≥1), Manifest-Titel (≥2, Holdout-Leak-Schutz), Schema-Pflichtfelder, WAV-Dateien (Deckel `MAX_REGIONEN_CHECK=200`), Determinismus (SEED 42). Beleg `aurik.pitch_speed_gate/1` nach `docs/reports/current/<datum>_pitch_speed_gate_vorpruefung.json`. **Vollmodus:** Vorprüfung fail-closed ⇒ Exit 2 mit ABBRUCH-Zeilen VOR jeder Messung; sonst Delegation an das kanonische `verify_witness_kopf_gate.main(["--klasse", KLASSE, "--checkpoint", …])` (eine Mess-Quelle, §V25). `KLASSE="pitch_drift"`, kein music_model_flags-Import, kein CUDA |
| `scripts/verify_kammfilter_gate.py` | NEU (228 Z.) | Analog für kammfilter; Schema `aurik.kammfilter_gate/1`; Beleg `…_kammfilter_gate_vorpruefung.json` |
| `tests/unit/test_bewerte_witness_q.py` | 65–68 | Bestehender Exakt-Mengen-Pin der Klassenliste um `pitch_drift`, `kammfilter` erweitert (Pin folgt der Registry, fail-closed beidseitig) |
| `tests/unit/test_witness_kanaele_pitch_kammfilter.py` | NEU (295 Z.) | 15 modellfreie Vertragstests: Registry-Pins, Witness-Kanal fail-closed (verfügbar=False, P=0.0 ohne Checkpoint), Produktions-Semantik verifiziert, DSP-Gerüste fail-closed (Checkpoint fehlt / sr=0 ⇒ None), DRT-11-Quelltext-Tokens, Gate-Konstanten-Pins (Schema/SEED/MIN_TITEL/KLASSE), Vorprüfung bereit (Mini-Manifest, 2 Titel×2 Regionen, Zählung exakt), Vorprüfung fail-closed bei leerem Manifest, Schema-Check clean=None, CLI-Beleg+Exit 1, Vollmodus-ABBRUCH Exit 2 ohne Messung, Delegation nur bei vollständigen Voraussetzungen (argv + rc), Gate-Quelltext-Vertrag (kein Flag/Flip/CUDA, --vorpruefung vorhanden) |

**Nicht geändert (bewusst):** `music_model_flags.py` (keine neuen Flags — Aktivierung bleibt §4 nach Gate-Bestehung, Muster wow), `phase_07_declipper.py` (keine Verdrahtung ohne Flag), `.github/*` (verboten), `data/` (keine Regionen-Erzeugung ohne Messkampagnen), `train_witness_detektor.py`-Defaultliste (Training bleibt dem GPU-Fenster vorbehalten).

**Verhaltens-Folge (dokumentiert):** `scripts/bewerte_witness_q.py` leitet seine Default-Klassenliste aus `WITNESS_CHECKPOINT_PFADE` ab — ohne `--klassen` bricht der Default-Lauf jetzt fail-closed mit „Witness-Checkpoint fehlt für kammfilter/pitch_drift“ ab, bis beide Detektoren trainiert sind. Gewollt (kein stiller Skip), beim Manager zur Kenntnis.

---

## 4. Testergebnisse

**Ehrlicher Stand:** Diese Runtime stellt kein Shell-/Exec-Werkzeug bereit — `pytest` und `ruff` konnten **nicht ausgeführt** werden (kein erfundenes Grün). Durchgeführt wurden statische Konsistenzprüfungen: (a) alle neuen Importketten gegen existierende Symbole geprüft (`WITNESS_CHECKPOINT_PFADE`, `PRODUKTIONS_SEMANTIK`, `_lade_produktions_semantik`-Signatur `(klasse, checkpoint, witness_checkpoint) → (modul_name, modul_fn, status)`, `REPORT_DIR`/`MAX_REGIONEN_CHECK`/`_ROOT` definiert, keine Symbol-Kollision via grep/glob), (b) Kompatibilität mit den bestehenden Pins geprüft (DRT-11-Tokens `_MAX_TRIGGER_ANTEIL`/`anteil_trigger`/`Kontext-Sperre` in beiden neuen DSP-Modulen vorhanden ⇒ `test_drt11_kontext_sperre_in_allen_modulen` bleibt grün; Exakt-Mengen-Pin in `test_bewerte_witness_q.py` mitgezogen; keine neuen Flags ⇒ `test_flag_default_aus` unberührt), (c) ruff-Konfiguration geprüft (E402/Ignore-Liste deckt Funktions-Importe; keine F401-Importe, da alle Importe verwendet werden; E501 global ignoriert).

**Vom Manager auszuführen (venv-Python):**

```bash
cd <worktree>
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -m pytest tests/unit/test_witness_kanaele_pitch_kammfilter.py -q
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -m pytest tests/unit/test_bewerte_witness_q.py tests/unit/test_witness_kopf_gate.py tests/unit/test_witness_kopf_wiring.py tests/unit/test_witness_detektor.py -q
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python -m ruff check backend/core/dsp/witness_detektor.py backend/core/dsp/witness_kanal_geruest_pitch_drift.py backend/core/dsp/witness_kanal_geruest_kammfilter.py scripts/verify_witness_kopf_gate.py scripts/verify_pitch_speed_gate.py scripts/verify_kammfilter_gate.py tests/unit/test_bewerte_witness_q.py tests/unit/test_witness_kanaele_pitch_kammfilter.py
# Gerüst-Demo (kurz, CPU, deterministisch, keine Messung):
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python scripts/verify_pitch_speed_gate.py --vorpruefung
/media/michael/Software\ 4TB/Aurik_Standalone/.venv_aurik/bin/python scripts/verify_kammfilter_gate.py --vorpruefung
```

Erwartet: Vorprüfungen melden `manifest_regionen`/`manifest_titel`/Checkpoints „fehlt“ (Exit 1) — das ist der dokumentierte Ist-Zustand (noch kein Training).

**`repo_search.py --before-create`** konnte ebenfalls nicht ausgeführt werden (kein Exec); stattdessen manuelle Kollisionsprüfung: kein existierender Name `verify_pitch_speed_gate`/`verify_kammfilter_gate`/`witness_kopf_pitch_drift`/`witness_kopf_kammfilter`/`test_witness_kanaele_pitch_kammfilter`/`w1-pitch-phase-kanal.md` (grep/glob über das Repo). Vor dem Buchen bitte nachziehen:

```bash
python scripts/repo_search.py --before-create backend/core/dsp/witness_kanal_geruest_pitch_drift.py
python scripts/repo_search.py --before-create backend/core/dsp/witness_kanal_geruest_kammfilter.py
python scripts/repo_search.py --before-create scripts/verify_pitch_speed_gate.py
python scripts/repo_search.py --before-create scripts/verify_kammfilter_gate.py
python scripts/repo_search.py --before-create tests/unit/test_witness_kanaele_pitch_kammfilter.py
python scripts/repo_search.py --before-create .kun/research/w1-pitch-phase-kanal.md
```

---

## 5. EXAKTE Änderungs-Vorschläge für die Paritäts-Zeilen (Manager bucht zentral)

### 5.1 Zeile „Pitch/Speed-Korrektur“ (WETTBEWERBS_PARITAET.md, Z. 73)

Nur die letzte Zelle („Nächster Schritt“) ersetzen durch:

`defekt-spezifischer Kanal (Witness/DRT-Zyklus): **Kanal-Gerüst 2026-12-12** — Witness-Klasse pitch_drift registriert (witness_detektor.py:50, PRODUKTIONS_SEMANTIK verify_witness_kopf_gate.py:89), fail-closed-DSP-Gerüst witness_kopf_pitch_drift.py, Gate-Gerüst scripts/verify_pitch_speed_gate.py (--vorpruefung, SOTA-2026-Quellen P1–P8 in .kun/research/w1-pitch-phase-kanal.md); nächstes: k398-Regionen für pitch_drift erzeugen → Detektor/Kopf-Training (GPU-Fenster, D-K3-154-Variante C) → Gate-Neumessung mit --volltitel-paare + Gegenprobe (D-K3-161) → §4 |`

### 5.2 Zeile „Phasen-/Kammfilter-Artefakte“ (WETTBEWERBS_PARITAET.md, Z. 75)

Letzte Zelle ersetzen durch:

`defekt-spezifischer Kanal (Witness/DRT-Zyklus): **Kanal-Gerüst 2026-12-12** — Witness-Klasse kammfilter registriert (witness_detektor.py:51, PRODUKTIONS_SEMANTIK verify_witness_kopf_gate.py:90), fail-closed-DSP-Gerüst witness_kopf_kammfilter.py, Gate-Gerüst scripts/verify_kammfilter_gate.py (--vorpruefung meldet fehlende k398-Regionen fail-closed; SOTA-2026-Quellen K1–K5 in .kun/research/w1-pitch-phase-kanal.md); nächstes: kammfilter-Regionen erzeugen (Data-Gap; Tier-1-Priorität 3, D-K3-167) → Training → Gate-Neumessung → §4; danach §4 |`

### 5.3 SOTA_DEFICIT_REGISTER-Vorschläge (nur hier im Report, NICHT selbst gebucht; Nummern fortlaufend vom Manager)

```
| D-K3-168 | **Kanal-Gerüst pitch_drift (OFFEN-Disziplin Pitch/Speed, 2026-12-12):** Witness-Klasse registriert (witness_detektor.py:50, PRODUKTIONS_SEMANTIK verify_witness_kopf_gate.py:89), fail-closed-DSP-Gerüst witness_kopf_pitch_drift.py (None = Pass-Through bis Gate-Bestehung, §V6-Warnung), Gate-Gerüst scripts/verify_pitch_speed_gate.py (--vorpruefung; Vollmodus Exit 2 ohne vollständige Voraussetzungen, sonst Delegation an das kanonische Witness-Gate, §V25). Kein Flag, kein Training, kein Flip. | K3 | — | .kun/research/w1-pitch-phase-kanal.md, tests/unit/test_witness_kanaele_pitch_kammfilter.py | offen | nächstes: k398-Regionen für pitch_drift erzeugen (erstelle_klassen_paare) → Detektor (train_witness_detektor) + Kopf (train_witness_kopf) im GPU-Fenster → Gate inkl. --volltitel-paare/Gegenprobe (D-K3-161) → §4-Träger-Zeile nach Muster D-K3-113 | scripts/verify_pitch_speed_gate.py |
| D-K3-169 | **Kanal-Gerüst kammfilter (OFFEN-Disziplin Phasen/Kammfilter, 2026-12-12):** Witness-Klasse registriert (witness_detektor.py:51, PRODUKTIONS_SEMANTIK verify_witness_kopf_gate.py:90), fail-closed-DSP-Gerüst witness_kopf_kammfilter.py, Gate-Gerüst scripts/verify_kammfilter_gate.py (--vorpruefung meldet fehlende k398-Regionen fail-closed). Data-Gap dokumentiert (0 Manifest-Regionen; D-K3-167-Priorität). Kein Flag, kein Training, kein Flip. | K3 | — | .kun/research/w1-pitch-phase-kanal.md, tests/unit/test_witness_kanaele_pitch_kammfilter.py | offen | nächstes: kammfilter-Regionen erzeugen (Data-Gap; TP-V2-Phasenschätzer D-K4-8 bleibt der Reparatur-Pfad, der Witness trägt nur die Detektion) → Training → Gate → §4-Träger-Zeile nach Muster D-K3-113 | scripts/verify_kammfilter_gate.py |
```

### 5.4 FILE_REGISTRY-Vorschläge (nur hier im Report, NICHT selbst gebucht)

```
| backend/core/dsp/witness_kanal_geruest_pitch_drift.py | GERUEST | backend/core/dsp | ja | backend/core/dsp/witness_kopf_wow.py | Fail-closed-Kanal-Gerüst der OFFEN-Disziplin Pitch/Speed (2026-12-12): Kopf/Witness noch nicht trainiert, Funktion liefert None (Pass-Through) mit §V6-Warnung; DRT-11-Tokens + Audibility-Pflicht (D-K3-156) für die Deployment-Stufe nach Gate-Bestehung; Aktivierung nur über ein künftiges use_witness_kopf_pitch_drift-Flag (§4), kein Flag-Import im Modul. |
| backend/core/dsp/witness_kanal_geruest_kammfilter.py | GERUEST | backend/core/dsp | ja | backend/core/dsp/witness_kopf_wow.py | Fail-closed-Kanal-Gerüst der OFFEN-Disziplin Phasen/Kammfilter (2026-12-12): analog pitch_drift; Data-Gap k398-Regionen dokumentiert; TP-V2 (D-K4-8) bleibt Reparatur-Pfad, Witness trägt Detektion. |
| scripts/verify_pitch_speed_gate.py | GERUEST | scripts | ja | scripts/verify_witness_kopf_gate.py | Disziplin-Gate-Gerüst Pitch/Speed (2026-12-12): --vorpruefung fail-closed (Klassen-/Manifest-/Checkpoint-Checks, keine Messung), Vollmodus Exit 2 ohne vollständige Voraussetzungen, sonst Delegation an das kanonische Witness-Gate (§V25); Schema aurik.pitch_speed_gate/1. |
| scripts/verify_kammfilter_gate.py | GERUEST | scripts | ja | scripts/verify_witness_kopf_gate.py | Disziplin-Gate-Gerüst Phasen/Kammfilter (2026-12-12): analog pitch_speed; Schema aurik.kammfilter_gate/1. |
| tests/unit/test_witness_kanaele_pitch_kammfilter.py | ACTIVE | testing/unit | ja | tests/unit/test_witness_kopf_gate.py | 15 modellfreie Vertragstests der Kanal-Gerüste pitch_drift/kammfilter (2026-12-12): Registry-Pins, fail-closed-DSP, Produktions-Semantik, Vorprüfungs-/Vollmodus-Verhalten, Quelltext-Verträge. |
| .kun/research/w1-pitch-phase-kanal.md | ACTIVE | docs/research | ja | — | SOTA-2026-Quellenliste (P1–P8, K1–K5, arXiv+DOI-verifiziert), Gap-Liste, Buchungs-Vorschläge für die Paritäts-Zeilen 73/75 (2026-12-12). |
```

---

## 6. Zusammenfassung für den Manager

- **Literatur:** 8 verifizierte Quellen Pitch/Speed, 5 Phasen/Kammfilter (alle 2024–2026, arXiv-API abgerufen, 4 DOIs per Crossref bestätigt). Themenlinien Wow/Drift, Phasenvocoder, Sinusoidal, Allpass/Dephasing, Comb, neuronal abgedeckt.
- **Code:** 4 neue Dateien, 3 geänderte Dateien — reine Gerüste (kein Modell, kein Training, kein Flag-Flip, keine Messung). Vollmodus der Gerüst-Gates delegiert an die eine Mess-Quelle `verify_witness_kopf_gate.py`.
- **Offen beim Manager:** pytest/ruff/`repo_search --before-create` ausführen (§4), FILE_REGISTRY-/Register-/Paritäts-Zeilen buchen (§5), Daten-Regionen-Erzeugung + Training im GPU-Fenster einplanen.
