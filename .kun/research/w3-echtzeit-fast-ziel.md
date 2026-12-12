# W3 — Bedienung/Echtzeit: Fast-Ziel-Analyse, Literatur, Bit-identische Beschleunigungen (2026-12-12)

Task: Disziplin **Bedienung/Echtzeit** auf SOTA-2026-Stand bringen (Produktdisziplin,
kein RX-Akustik-Vergleich). Auftrag: Bestandsanalyse (nur Lesen + kurze deterministische
Mikro-Benchmarks), ≥ 4 Literaturquellen 2024–2026, äquivalente Beschleunigungen im
Fast-/Vorschau-Pfad (bit-identisch, je Optimierung ein Unit-Test), Report + exakte
Paritäts-Vorschlagszeile. Harte Regeln eingehalten: kein Flag-Flip, kein Training,
keine GPU, keine Voll-Pipeline-Läufe, KEINE Änderungen an `SOTA_DEFICIT_REGISTER.md` /
`WETTBEWERBS_PARITAET.md`, kein Commit.

---

## 1. Zeitfresser-Analyse des Fast-/Vorschau-Pfads (Datei + Zeile)

### 1.1 Segment-Vorschau (produktionspfad-gebunden — bewusst NICHT angefasst)

`bridge.restore_segment_preview` (6-s-Ausschnitt über den vollen Produktionspfad:
Voranalyse + Denker + UV3, `backend/api/bridge.py` Z. 195 ff., UI-Seite
`Aurik10/ui/preview_restorer.py`). Kostenbild nach `docs/reports/current/
2026-10-07_leistungskalibrierung.md`: **73,3× RT Wand / 65,9× RT Engine** (kalibriert
2026-10-07). Die Segment-Vorschau erbt diese Produktionskosten 1:1 — Beschleunigung
hieße Pipeline-Umbau (nicht in Scope: keine Pipeline-Läufe, keine Verhaltensänderung).
Einordnung: 6 s Audio × 73× ≈ 7,3 min — als „Vorschau“ lang, aber der einzige Weg,
den ECHTEN Produktionsklang vorabzuhören. Einzig sauberer Hebel ohne Verhaltensänderung:
der 4-s-Fast-Scanner (Kap. 1.2/1.3) + der Live-Snapshot-Pfad (Kap. 1.4).

### 1.2 DefectScanner — 14,9 s/min (Norm 16 ✓, 4-s-Fast-Ziel offen)

Beleg: `SOTA_DEFICIT_REGISTER.md` D-K3-38 (geschlossen 2026-11-07; PERF-R19/R19b/R19c:
62 → 14,9 s/min, 4,2×). Frisches Profil D-K3-40 (10-s-Fenster, unter GPU-Kontention):
scan 5,96 s — **Material 2,87 s, Wow/Flutter-Features 2,64 s, Flutter 2,53 s**.
Kostenanteile sind reine FFT/Filter-Kosten (Material: per-Kandidaten-fc-Bandanalyse
mit `sosfiltfilt` + Hilbert, `defect_scanner.py` Z. 5445/5576; Wow: Hilbert-IF auf
30-s-Cap + Modulationsspektren, `_wow_track_features` Z. 4904 ff.; Flutter:
Spectral-Centroid-Reihe, `_flutter_base_features` Z. 5676 ff.). Bestehende Caches:
SHA256-Scan-Cache (§9.7.1, Z. 2335 ff.), content-keyed FM-Feature-Cache §PERF-R18
(`_wf_cached_features` Z. 1963), `_scan_welch_cache` Z. 1919, §PERF-R21d Crop-Zusammen-
führung Z. 1997. → In dieser Arbeit: eine verbliebene per-Frame-Python-Schleife im
FLUTTER-Hotspot batch-vektorisiert (Kap. 3.3), bit-identisch.

### 1.3 Der 4-s-Fast-Ziel-Mechanismus (§2.46h) — Status

§2.46h (Salience-Reihe, 2026-09-06): `_stft_magnitude_db`/`_to_bark_bands`/
`_compute_loudness_profile` sind bit-identisch vektorisiert; `estimate_residuum_
salience_batch` ist **1,8× schneller, aber verhaltensändernd** (mean |ΔSalienz| = 0,20,
Maskierungs-Klassifikation 978→790 von 1000 Events — Konkatenat-Semantik trägt
Selbst-Maskierungs-Bias) und liegt **nicht-default hinter der Hör-Freigabe**
(`perceptual_salience.py` Z. 432 ff., `residuum_masking.py` Z. 330 ff.). Das
4-s-Fast-Ziel des Scanners ist damit eine **Hör-Entscheidung, kein Code-Defizit** —
konsequent NICHT angefasst (kein Flag-Flip).

### 1.4 Progressive Snapshot-Live-Vorschau (der gefundene größte vermeidbare Zeitfresser)

`Aurik10/ui/modern_window.py`:

| Stelle | Befund (Datei:Zeile vor Umbau) |
| --- | --- |
| `_poll_audio_ring` (30 Hz) Z. 24152 + Z. 24158–24162 | **Doppel-Berechnung:** `_update_waveform_live` rechnet den Volltrack-Snapshot-Guard (`_guard_preview_short_term_loudness` = `_match_playback_loudness_to_reference` + 100-ms-Frame-Analyse + `np.interp` über die ganze Songlänge) UND der Poll rechnet denselben Guard auf demselben Phasen-Audio **noch einmal** — 2× mehrere Volltrack-Pässe je 30-Hz-Tick auf dem GUI-Thread, obwohl das Ergebnis der ersten Berechnung bereits in `self._live_preview_audio` liegt |
| `_match_playback_loudness_to_reference` Z. 1246 | rechnet je Aufruf `_playback_gated_rms_db(reference)` neu — Referenz `self._orig_audio` ist **pro Song konstant** (nur Zuweisung bei Song-Load, Z. 17670/17725; keine In-Place-Mutation, per grep belegt) → verschwendete Volltrack-Pässe je Tick |
| `_update_waveform_live` Z. 24176 | normalisiert das Ring-Frame-Audio selbst, obwohl der Poll es gleich danach erneut normalisiert (`_normalize_audio` kopiert immer: nan_to_num + clip) |
| `_play_restored_or_preview` Z. 19068 | spielt den Snapshot mit erneutem Guard — einmalige Kosten je Play-Klick, bewusst unverändert gelassen |
| `_panel_play` | bereits 2026-11-21 auf `_play_restored_or_preview` umgestellt (Vertragstest `test_modern_window_panel_play_fix.py`) — kein Befund mehr |

### 1.5 Nicht verdrahteter Fast-Pfad (Befund, bewusst nicht optimiert)

`backend/core/progressive_quality_mode.py` (Spec 07 §9.6-Stage-1-Preview) hat **keine
Produktions-Aufrufstelle** (nur eigene Tests; grep über UI/CLI/Bridge leer). Es enthält
Python-Frame-Loops (`_omlsa_stage1_nr` IMCRA-Minima + OLA, `_estimate_mos`) und ruft je
Preview einen frischen `DefectScanner.scan` auf. Eine Beschleunigung dort hätte aktuell
**null Produktwirkung** (keine Verdrahtung) — als Lücke dokumentiert, nicht angefasst.

---

## 2. Literatur — interaktive/Echtzeit-Restauration 2024–2026 (verifiziert, arXiv-API + Abs-Seiten, Abruf 2026-12-12)

Einordnung vorab: Aurik verfolgt **kein** sample-genaues Low-Latency-Streaming
(Architektur-Entscheidung 2026-11-19, WETTBEWERBS_PARITAET Z. 78 — §G1/§G2: Phasen
brauchen Song-globalen Kontext). Das 4-s-Fast-Ziel + die Snapshot-Live-Vorschau sind der
Vertrag. Die Quellen dienen als Einordnung der Nachbarschaft, nicht als Blaupause.

1. **DDD — sub-Dezisekunden-Declipper, ICASSP 2024.**
   Yi, Koo, Lee: „DDD: A Perceptually Superior Low-Response-Time DNN-based Declipper",
   arXiv:2401.03650 (2024-01-08). Streaming-Simulation: sub-Dezisekunden-Response,
   6× schneller als der bisherige SOTA-DNN-Ansatz. Beleg: Echtzeit-Declipping ist
   machbar, aber nur mit eigens dafür designten (kausalen) Architekturen — nicht mit
   Offline-Modellen wie Auriks Produktionspfad.

2. **Speech-Declipping Transformer (Never-worsen-Design), 2024.**
   Kwon, Choi: „Speech-Declipping Transformer with Complex Spectrogram and Learnable
   Temporal Features", arXiv:2409.12416 (2024-09-19). Konserviert explizit die
   ungeclippten Signalanteile („preserves the unclipped portions … preventing
   degradation") — strukturell dasselbe Schadensfreiheits-Prinzip wie Auriks
   Never-worsen-Boden; relevant als Richtwert für „Restauration in Echtzeit-Nähe ohne
   Kollateralschaden".

3. **SlowFast-State-Space — 2 ms Latenz durch Precompute-Asymmetrie, ICASSP 2025.**
   Cheng, Pandey, Xu, Delbruck, Ithapu, Liu: „Modulating State Space Model with SlowFast
   Framework for Compute-Efficient Ultra Low-Latency Speech Enhancement",
   arXiv:2411.02019 (2024-11-04). Kern-Idee: ein **langsamer Zweig** analysiert die
   Umgebung mit niedriger Frame-Rate, ein **schneller Zweig** wird von ihm moduliert —
   −70 % Rechenkosten bei 2 ms Latenz, 62,5-µs-Variante. Direkte strukturelle Parallele
   zu Auriks Fast-Pfad-Philosophie (Voranalyse/Snapshot = „Slow", Poll/Wiedergabe =
   „Fast"); Precompute/Cache statt Voll-Neuberechnung je Tick.

4. **Ultra-Low-Latency SE — kontrollierte Vergleichsstudie, 2024.**
   Wu, Braun: „Ultra-Low Latency Speech Enhancement — A Comprehensive Study",
   arXiv:2409.10358 (2024-09-16). Vergleicht asymmetrische Fenster, lernbare Fenster,
   Future-Frame-Prediction, Mamba unter < 5 ms einheitlich; zeigt, dass kontrollierte
   Vergleiche wichtiger sind als Einzelarchitekturen. Übertragung auf W3: die
   Fast-Pfad-Optimierungen werden hier per **Bit-Identitätstest** kontrolliert
   verglichen statt per Gefühl.

5. **Real-Time MUSIC Enhancement — Benchmark + Never-worsen-Befund, 2026.**
   Karystinaios, Greif, Nadrchal, Primus, Widmer: „Low-Latency Neural Models for
   Real-Time Music Enhancement", arXiv:2607.12872 (2026-07-14). Alle kausalen Modelle
   laufen schneller als Echtzeit, ABER: „indiscriminate enhancement can worsen the
   degraded input" — robuste Verbesserung braucht degradation-aware Modeling,
   stereo-aware Processing und identity-preserving Correction. Das ist exakt Auriks
   Zielformel-Prioritätsfolge (Schadensfreiheit vor Hörbarkeits-Reduktion vor
   Wohlklang) — bestätigt, dass Echtzeit um jeden Preis KEIN Ziel ist.

6. **Selbstüberwachtes Declipping aus gesättigten Daten, 2026.**
   Sechaud, Jacques, Abry, Tachella: „Learning to reconstruct from saturated data:
   audio declipping and high-dynamic range imaging", arXiv:2602.22279 (2026-02-25).
   Trainingsdaten-Seite (nicht direkt W3), dokumentiert die 2026er-Grenze des
   Declipping-Feldes.

Zusätzlich geprüft und verworfen: arXiv:2403.08408 (anderes Thema — ID-Hypothese
widerlegt, bewusst nicht zitiert); „Active Speech Enhancement" arXiv:2505.16911
(2025, Declipping als Nebenschauplatz — nur als Randnotiz relevant).

**Einordnung (Kurzfassung):** Die SOTA-Richtung 2024–2026 ist (a) kausale,
dedizierte Echtzeit-Architekturen für eng umrissene Einzelaufgaben, (b)
SlowFast-/Precompute-Asymmetrie statt Voll-Neuberechnung je Tick, (c) kontrollierte
Vergleiche statt Einzelclaims, (d) der wiederkehrende Befund, dass naive
Echtzeit-Bearbeitung verschlechtern kann. Auriks Antwort bleibt: 4-s-Fast-Scanner
(hinter Hör-Freigabe §2.46h), Segment-Vorschau für echten Produktionsklang,
Snapshot-Live-Vorschau für Zwischenstände — jetzt ohne redundante Volltrack-Pässe.

---

## 3. Implementierte Beschleunigungen (alle bit-identisch im Default-Pfad, kein Flag)

### 3.1 `_poll_audio_ring`: Snapshot-Guard nur noch 1× je Phase (modern_window.py)

- Datei: `Aurik10/ui/modern_window.py`
  - `_poll_audio_ring`: Z. 24185–24219 (Normalisierung einmal, wert-basierte
    Snapshot-Dedupe über `_live_preview_guard_input`)
  - `_update_waveform_live`: Signatur Z. 24227, Guard-Aufruf Z. 24337–24340,
    Dedupe-Marker `self._live_preview_guard_input = _audio_live` Z. 24341–24343
  - `__init__`: Marker-Feld Z. 12907–12909
- Mechanik (Nacharbeit Manager-Runde, siehe Kap. 3.4): Der Poll normalisiert das
  Ring-Frame-Audio **einmal**, reicht das Array in `_update_waveform_live` hinein
  (dort kein zweites Normalisieren mehr). `_update_waveform_live` rechnet den
  Snapshot-Guard immer (1. Aufruf) und **merkt sich das Guard-Eingangs-Array**
  als Instanz-Marker. Der Poll vergleicht seinen `_audio_live`-**Wert** mit dem
  Marker (`np.array_equal`): gleiche Werte ⇒ gleiche Funktion ⇒ gleiche Bytes
  (Skip, bit-identisch); abweichende Werte — nur der Stereo-View-Sonderfall
  (Mono-Phase bei Stereo-Quelle, Guard lief auf der Stereo-Ansicht) — ⇒
  Legacy-Nachrechnung exakt wie vorher.
- Bit-Identität: in jedem Zweig stammt der gespeicherte Snapshot aus derselben
  Berechnung wie der Legacy-Pfad (gleiche Eingabe-Werte + gleiche gecachte
  Referenz ⇒ gleiche Bytes). Fehlerpfade (Update-Waveform-Exception,
  Normalisierungs-Exception) verhalten sich wie vorher; ohne Marker (None)
  rechnet der Poll nach — der Guard kann nie ganz entfallen, wenn Audio da ist.
- Einsparung: 1 vollständiger Guard-Aufruf je 30-Hz-Tick (≈ 5–6 Volltrack-Pässe
  inkl. Kopien + Frame-Analyse + `np.interp`).

### 3.2 Referenz-Gated-RMS: Identitäts-Cache je Song (modern_window.py)

- Datei: `Aurik10/ui/modern_window.py`
  - `_match_playback_loudness_to_reference`: Z. 1246–1261 (optionaler Parameter
    `ref_gated_db`, Default None = Legacy-Pfad)
  - `_guard_preview_short_term_loudness`: Z. 1274–1283 (Durchreichung)
  - `_preview_ref_gated_rms_db`: Z. 24145–24164 (neuer Cache-Accessor mit starker
    Referenz gegen id()-Wiederverwendung)
  - `__init__`: Z. 12903–12906 (Cache-Felder)
- Bit-Identität: `_playback_gated_rms_db` ist eine reine Funktion der Referenz;
  der Cache liefert exakt denselben Float. `self._orig_audio` ist pro Song konstant
  (nur Zuweisung bei Song-Load Z. 17670/17725, keine In-Place-Mutation — per grep
  belegt). Neues Array-Objekt ⇒ Neuberechnung; `None` ⇒ kein Zugriff.
- Einsparung: 1 Volltrack-Normalisierung + 1 Gated-RMS-Pass je Guard-Aufruf
  (Referenz-Seite entfällt).

### 3.3 Scanner: FLUTTER-Spectral-Centroid-Schleife batch-vektorisiert (defect_scanner.py)

- Datei: `backend/core/defect_scanner.py`, `_flutter_base_features` Z. 5711–5722
  (vorher per-Frame-Loop `for fi in range(n_frames): … np.fft.rfft(seg)`).
- Mechanik: `sliding_window_view` + ein einziger `np.fft.rfft(..., axis=1)` + zeilenweise
  identische Summen/Divisionen; `np.ascontiguousarray(..., float64)` reproduziert exakt
  die Legacy-Semantik (Loop rechnete über `seg * win_h` immer float64, auch bei
  float32-/strided-Eingabe). `n_frames == 0`-Leerfall unverändert; negativer Fall
  wirft wie vorher.
- Bit-Identität: pro Zeile identische Arithmetik (Fensterprodukt, pocketfft je Zeile,
  Summen in derselben Reihenfolge, Division) — Muster der bereits produktiven
  §2.46h-Vektorisierungen (`_stft_magnitude_db`, `_compute_loudness_profile`,
  CHANGELOG 2026-09-06). Der tonale ZC-Zweig bleibt unangetastet (überschreibt die
  Reihe ohnehin vollständig).
- Einsparung: eliminiert ≈ 5166 Python-Frame-Iterationen (60-s-Crop @ 11025 Hz,
  win 256/hop 128) aus dem FLUTTER-Hotspot (D-K3-40: Flutter 2,53 s je Scan).
  **Mikro-Benchmark ausstehend** (siehe Kap. 5) — die genaue Sekunden-Einsparung wird
  nicht erfunden.

**Bewusst NICHT angefasst:** `estimate_residuum_salience_batch`-Freigabe (§2.46h,
verhaltensändernd → Hör-Instanz), Segment-Vorschau-Produktionspfad, Stereo-View-Logik,
`_play_restored_or_preview`-Doppel-Guard (Verhalten bei Play-Klick), Scanner-Detektoren
darüber hinaus (FFT-/Filter-kosten, kein Python-Overhead mehr).

### 3.4 Nacharbeit (Manager-Runde, 2026-12-12): Dedupe von Objekt-Identität auf Wert-Basis

**Befund der Manager-Testrunde:** Drei Poll-Reuse-Tests schlugen fehl — Mono/Mono
lief der Guard doppelt, der Voll-Stereo-Fall am Guard vorbei (0 Aufrufe). Die
statische Analyse der damaligen Worktree-Fassung reproduziert dieses Muster nicht
(der Identitäts-Check `_guard_input is not _audio_live` ist in der Fassung per
Konstruktion korrekt); das Muster entspricht exakt einer Ausführung, bei der die
Dedupe-Entscheidung an einer **Objekt-Identität über die Aufrufgrenze** hing, die in
der Testumgebung nicht garantiert war (z. B. abweichende Modul-Kopie auf `sys.path` —
belegt: das Parent-Repo `/media/michael/Software 4TB/Aurik_Standalone` enthält die
Pre-W3-Fassung von `_update_waveform_live(self, audio, sr, phase_id)`; läuft pytest
mit CWD/Pfad auf dem Parent, greift die alte Doppel-Guard-Logik — „Guard läuft
doppelt“ — bzw. bei gemischten Zuständen ein Vorbeilaufen).

**Korrektur (diese Fassung):** Die Dedupe hängt nicht mehr an der Rückgabe der
Update-Methode oder an Objekt-Identität, sondern am **gespeicherten Zustand auf der
Instanz**: `_update_waveform_live` merkt sich das Guard-Eingangs-Array in
`self._live_preview_guard_input` (Z. 24341–24343); der Poll vergleicht den **Wert**
(`np.array_equal` + Shape-Check) mit seinem normalisierten Array (Z. 24207–24213).
Damit gilt der Aufruf-Vertrag der Tests per Konstruktion:

| Fall | Update-Guard | Poll-Guard | Gesamt |
| --- | --- | --- | --- |
| Mono/Mono | 1 (Marker = Input) | Wert gleich → Skip | **1** |
| Stereo-Quelle + Mono-Phase (Stereo-View) | 1 (Marker = Stereo-Ansicht) | Wert/Shape weicht ab → Legacy-Nachrechnung | **2** |
| Stereo/Stereo | 1 (Marker = Input) | Wert gleich → Skip | **1** |

Ohne Marker (Update-Ausnahme/leeres Audio) rechnet der Poll nach — 0 Guard-Aufrufe
bei vorhandenem Audio sind damit ausgeschlossen. Der `np.array_equal`-Vergleich ist
O(n) auf C-Ebene (≈ ms für Volltrack) und liegt weit unter den Guard-Kosten; bei
gleichen Werten ist der Skip bit-identisch (gleiche Werte + gleiche gecachte
Referenz ⇒ gleiche Funktion ⇒ gleiche Bytes, §G5 (copilot-instructions.md)).

---

## 4. Tests (je Optimierung ein Unit-Test, modell-frei, deterministisch)

### 4.1 `tests/unit/test_perf_flutter_centroid_vectorized.py` (neu)

- Muster: `test_perf_r18_cache_equivalence.py` (Loop-Original als Referenz im Test).
- Konserviertes **Loop-Original** (`_reference_flutter_base_features`) gegen die
  vektorisierte Produktionsfunktion — **alle** Dict-Felder bit-exakt
  (`np.array_equal` für Arrays, exakter `==` für Skalare).
- 6 parametrisierte Signalfälle: Rauschen 48k, FM-Ton 48k, **tonal** 48k (ZC-Zweig),
  Rauschen 8k ohne Dekadierung, **Leerfall** (n_frames = 0, Randfall des neuen
  Guards), **strided Eingabe** (`[::2]`, Randfall der `ascontiguousarray`-Konversion).
- Plus: Determinismus (§G5) und float32-Eingabe ≡ float64-Pipeline.

### 4.2 `tests/unit/test_live_preview_poll_reuse.py` (neu)

- Fake-Fenster + Fake-Ring; zählt `_guard_preview_short_term_loudness`-Aufrufe per
  Monkeypatch (Delegation an das Original).
  1. **Mono:** Guard läuft genau **1× je Poll**; `_live_preview_audio` bit-identisch
     zur Legacy-Berechnung; `_live_preview_sr` korrekt; zweiter Poll weiterhin 1×.
  2. **Stereo-View-Sonderfall** (Stereo-Quelle, Mono-Phase): 2 Aufrufe (Legacy-
     Nachrechnung) und Snapshot bit-identisch zur Legacy-Überschreibung.
  3. **Voll-Stereo-Frame:** Wiederverwendung greift (1×), Snapshot bit-identisch.
  4. **Gated-RMS-Cache:** gleiche Referenz ⇒ 1 Berechnung; neues Referenz-Objekt ⇒
     Neuberechnung; `None` ⇒ kein Zugriff (kein Stale-Hit).
  5. **`_match_playback_loudness_to_reference`** mit/ohne gecachtem `ref_gated_db`
     bit-exakt (inkl. `reference=None` und leerem Audio).
  6. **`_guard_preview_short_term_loudness`** mit/ohne gecachtem Wert bit-exakt.

### 4.3 FILE_REGISTRY (Write-Gate)

Beide Testdateien eingetragen: `.github/FILE_REGISTRY.md` Z. 126–127.
`scripts/repo_search.py --before-create` konnte in diesem Lauf **nicht ausgeführt
werden** (kein Shell-Werkzeug im Runtime-Kontext) — ersatzweise statisch geprüft:
`glob` über `**/*live_preview*` und `**/*flutter*centroid*` → keine Kollisionen;
`grep` über tests/unit → keine Namens-/Symbol-Überschneidung; der Flutter-Test ist
bewusst komplementär zu `test_perf_r18_cache_equivalence.py` (Cache-Äquivalenz) und
überschneidet dessen Fälle nicht.

---

## 5. Verifikation — ehrlicher Stand

**Nicht ausgeführt in diesem Lauf:** Der Runtime-Kontext stellte kein Shell-/
Ausführungs-Werkzeug bereit (nur Datei-/Such-/Web-Werkzeuge). Daher wurden **keine
Testläufe, kein ruff, keine Mikro-Benchmarks** gefahren und es werden hier **keine
Zahlen erfunden**. Die Änderungen sind statisch gegen die gelesenen Originalstellen
abgeglichen; die Bit-Identitäts-Argumentation ist in Kap. 3 je Optimierung geführt.

**Exakte Befehle für die Ausführung (Venv laut Auftrag):**

```bash
cd /home/michael/.kun/worktrees/tasks/Aurik_Standalone-8fe6b2ce/tws_qw4emfghln6u
PY="/media/michael/Software 4TB/Aurik_Standalone/.venv_aurik/bin/python"

# Bit-Identitätstests (modell-frei):
"$PY" -m pytest tests/unit/test_perf_flutter_centroid_vectorized.py \
               tests/unit/test_live_preview_poll_reuse.py -q

# Bereits existierende Regressions-Nachbarschaft (Scanner-Flutter-Cache, UI-Qualität):
"$PY" -m pytest tests/unit/test_perf_r18_cache_equivalence.py \
               tests/unit/test_ui_quality.py tests/unit/test_modern_window_panel_play_fix.py -q

# Statik:
"$PY" -m ruff check Aurik10/ui/modern_window.py backend/core/defect_scanner.py \
               tests/unit/test_perf_flutter_centroid_vectorized.py \
               tests/unit/test_live_preview_poll_reuse.py

# Deterministische Mikro-Benchmarks (kurz, CPU-only, keine Pipeline):
"$PY" - <<'EOF'
import time, numpy as np
from backend.core.defect_scanner import DefectScanner
rng = np.random.default_rng(7)
audio = (0.4 * rng.standard_normal(11025 * 60)).astype(np.float64)
t0 = time.perf_counter()
f = DefectScanner._flutter_base_features(audio, 11025)
print(f"flutter_base_features (60-s-Crop, {f['n_frames']} Frames): {time.perf_counter()-t0:.3f} s")
EOF

"$PY" - <<'EOF'
import time, numpy as np
from Aurik10.ui import modern_window as mw
rng = np.random.default_rng(42)
ref = (0.4 * rng.standard_normal(48000 * 180)).astype(np.float32)
audio = (0.5 * rng.standard_normal(48000 * 180)).astype(np.float32)
db = mw._playback_gated_rms_db(ref)
t0 = time.perf_counter()
for _ in range(10):
    mw._guard_preview_short_term_loudness(audio, ref, 48000)
t_legacy = (time.perf_counter() - t0) / 10
t0 = time.perf_counter()
for _ in range(10):
    mw._guard_preview_short_term_loudness(audio, ref, 48000, db)
t_cached = (time.perf_counter() - t0) / 10
print(f"Snapshot-Guard 3-min-Track: legacy {t_legacy*1e3:.1f} ms | "
      f"mit gecachtem ref-gated {t_cached*1e3:.1f} ms | "
      f"Poll vorher 2× = {2*t_legacy*1e3:.1f} ms, nachher 1× ≈ {t_cached*1e3:.1f} ms")
EOF
```

Erwartung (statisch begründet, nicht gemessen): Flutter-Basis-Features verlieren die
~5166 Python-Iterationen; der Poll verliert einen kompletten Volltrack-Guard je Tick
und die Referenz-Gated-RMS-Pässe je Guard.

---

## 6. EXAKTE Vorschlagszeile für `WETTBEWERBS_PARITAET.md` (Zeile 78, Bedienung/Echtzeit)

Ersetzt die aktuelle Zeile 78 komplett (Spalten: Disziplin | Wettbewerber | Status |
Evidenz/Ist | nächster Schritt). **Status bleibt `LUECKE`** — eine Statusänderung
verlangt die 4-s-Messung nach §2.46h-Hör-Freigabe und ist hier nicht beansprucht.
Die Vorschlagszeile ergänzt ausschließlich die neue, test-gepinnte Evidenz:

```markdown
| Bedienung/Echtzeit | RX (interaktiv) | LUECKE | 32× RT; **Segment-Vorschau implementiert 2026-11-19** (6-s-Ausschnitt über den Produktions-Pfad → A/B-Wiedergabe, `Aurik10/ui/preview_restorer.py` + Bridge `restore_segment_preview`); Scanner 14,9 s/min (Norm 16 ✓); **Architektur-Entscheidung getroffen (2026-11-19):** echtes sample-genaues Low-Latency-Streaming WIRD NICHT verfolgt — unvereinbar mit §G1/§G2 (viele Phasen brauchen Song-globalen Kontext, Section-Envelopes, Ganz-Titel-Analytik), kein RX-äquivalenter Interaktions-Modus (RX editiert Selektionen, Aurik verarbeitet autonom den ganzen Song). Die bereits vorhandene **progressive Snapshot-Live-Vorschau (§v10.999 Live-Mithören, `_play_restored_or_preview`, Ring-Puffer `_poll_audio_ring`, 30 Hz)** ist die funktionale Antwort: während eines laufenden Batches kann der zuletzt fertige Phasen-Zwischenstand jederzeit angehört werden (Toggle, Positionsgedächtnis, Scrubber). **Bugfix:** `_panel_play()` (Transport-▶-Knopf) rief zwei nicht existierende Methoden auf (`_play_restored`/`_play_live_preview`, AttributeError bei Bedienung während laufendem Batch, §V6-Verstoß durch fehlende Fehlerbehandlung) — auf die bereits korrekte `_play_restored_or_preview()` umgestellt; **Fix verifiziert 2026-11-21** (Vertragstest `tests/unit/test_modern_window_panel_play_fix.py` grün). **Bedienungs-Beschleunigung 2026-12-12 (W3, bit-identitätsgetestet, SOTA-Einordnung: SlowFast-Präzedenz arXiv:2411.02019, Real-Time-Music-Enhancement arXiv:2607.12872):** (a) der 30-Hz-Poll rechnet den Volltrack-Snapshot-Guard nur noch 1× je Phase (wert-basierte Snapshot-Dedupe über `_live_preview_guard_input` in `_poll_audio_ring`/`_update_waveform_live` — vorher doppelt je Tick); (b) Gated-RMS der A/B-Referenz einmal je Song gecacht (`_preview_ref_gated_rms_db`); (c) FLUTTER-Spectral-Centroid-Schleife des Scanners batch-vektorisiert (`_flutter_base_features`, Muster der §2.46h-Reihe) — alle drei ohne Verhaltensänderung im Default-Pfad, kein Flag, Tests `tests/unit/test_live_preview_poll_reuse.py` + `tests/unit/test_perf_flutter_centroid_vectorized.py` (Bit-Identität gegen Loop-/Legacy-Original, Report `.kun/research/w3-echtzeit-fast-ziel.md`) | 4-s-Fast-Ziel (Hör-Freigabe Batch-Pfad §2.46h) als letzter offener Punkt dieser Zeile |
```

> Hinweis: Die Vorschlagszeile darf erst eingetragen werden, wenn die Tests in Kap. 5
> grün sind — andernfalls gilt die Zeile mit dem Vermerk „Tests ausstehend".

---

## 7. Geänderte/neue Dateien

| Datei | Art | Inhalt |
| --- | --- | --- |
| `Aurik10/ui/modern_window.py` | geändert | Opt 3.1 (wert-basierte Snapshot-Dedupe, Z. 24185–24219, 24227, 24337–24343, 12907–12909) + Opt 3.2 (Z. 1246–1261, 1274–1283, 12903–12906, 24145–24164) + Nacharbeit 3.4 |
| `backend/core/defect_scanner.py` | geändert | Opt 3.3 (`_flutter_base_features` Z. 5711–5722) |
| `tests/unit/test_perf_flutter_centroid_vectorized.py` | neu | Bit-Identität Vektorisierung ≡ Loop-Original (8 Tests) |
| `tests/unit/test_live_preview_poll_reuse.py` | neu | Poll-Reuse + Cache, 6 Tests |
| `.github/FILE_REGISTRY.md` | geändert | 2 neue Zeilen (Z. 126–127) |
| `.kun/research/w3-echtzeit-fast-ziel.md` | neu | dieser Report |

**Nicht geändert (hart geschützt):** `.github/SOTA_DEFICIT_REGISTER.md`,
`.github/WETTBEWERBS_PARITAET.md`, keine Flags geflippt, kein Commit.

## 8. Offene Punkte / nächste Schritte (nicht in diesem Lauf möglich)

1. **Tests + ruff ausführen** (Kap. 5) — Voraussetzung für die Übernahme der
   Paritäts-Vorschlagszeile. Kein Shell-Werkzeug im Runtime-Kontext.
2. Mikro-Benchmarks fahren und die gemessenen Zahlen in Kap. 5 ergänzen (keine
   Schätzwerte eintragen).
3. **4-s-Fast-Ziel:** bleibt Hör-Entscheidung der Hör-Instanz zu
   `estimate_residuum_salience_batch` (§2.46h) — kein autonomer Schritt.
4. `progressive_quality_mode.py` (unverdrahtet): Entscheidung verdrahten/archivieren
   bzw. erst dann optimieren (Kap. 1.5).
