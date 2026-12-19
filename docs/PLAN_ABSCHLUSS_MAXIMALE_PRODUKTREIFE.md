# Plan: Abschluss der maximalen Produktreife — null offene Nacharbeiten

Stand 2026-12-17. Ziel: Am Ende ist **jede** Register-Zeile entweder `geschlossen`
(mit Beleg) oder `bewusst-akzeptiert` (dokumentierte Entscheidung). Keine Zeile
bleibt `offen`/`in-arbeit`. Reihenfolge respektiert die User-Direktive:
Hörproben → GPU → CPU → Sweep ganz am Ende.

**Abgleich:** 219 Einträge, 164 geschlossen, 9 bewusst akzeptiert, **30 offen
+ 16 in Arbeit**. Von den ursprünglich 45 ist in dieser Runde keiner abgenommen.
D-K3-184/185 sind zusätzliche geschlossene Befunde, D-K3-186 ist neu.
Die Wellen beschreiben Arbeitsaufträge, keine laufenden Prozesse. Maßgeblich
ist [das Register](../.github/SOTA_DEFICIT_REGISTER.md).

Legende: 🤖 = Maschine autonom · 👤 = Mensch (§4-Hör-Instanz) · 🌐 = extern
(Lizenz/Panel/Beschaffung — geplant, Abschluss hängt an der Lieferung)

---

## Fortschreibung 2026-12-19 (Register ist maßgeblich — diese Zeilen sind bereits erledigt)

- ✅ **D-K4-14** (72 Phasen) und ✅ **D-K4-18** (25 Infra-Module): GESCHLOSSEN 2026-12-16 (P4/P5-Gates grün).
- ✅ **D-K3-161** (Zielformel 4+5): GESCHLOSSEN — Gegenprobe-Pflicht (12-08) + Witness-Gate-Volltitel-Arm (12-16); Rest = CPU-Messläufe nach Sweep.
- ✅ **D-K3-169** (Audit 12.12.): TRIAGE ABGESCHLOSSEN 2026-12-16 (alle Befunde geschlossen/begründet abgelehnt); Rest = E1-Real-Audio-Läufe/Extern-Benchmarks (menschlich/extern) + Audit-Tranche 2.
- ✅ **D-K3-113** Folge-Schritt ②: Spektral-Arm UMGESETZT 2026-12-19 (kalibriert, Schema `aurik.stimuli_gesundheit/3`, Commit `cc96c1ec`; Beleg `2026-12-19_spektral_arm_kalibrierung.md`).
- ⏳ **D-K3-153** (N7–N12): Vorlage `docs/reports/current/2026-12-19_n7_n12_freigabevorlage.md` liegt vor — wartet nur noch auf die **Maintainer-Freigabe**.
- ⏳ **Welle A / GPU**: Kette 1 läuft seit 2026-12-19 13:53 (R1–R3 übersprungen, R4 fine_tune aktiv; danach R5 domain_adapt, R6+, dann Kette 5 UTMOS-F8). Log `/tmp/gpu_ladder_20261219.log`.

**Betriebsregel gegen Wiederhol-Schleifen:** Nur das Register ist der Stand; dieser Plan
wird nicht mehr als Arbeitsliste benutzt, solange er nicht gegen das Register abgeglichen ist.

---

## Welle A — Hörpakete, GPU und Klassifikation

| Register | Aktion | Wer |
|---|---|---|
| D-K3-178 (VinylNet-Deploy) | In Arbeit: Singleton-Invalidierung und Flip-Test vorhanden, kein Flip ohne Hörentscheidung zu D-K1-4 | 🤖+👤 |
| D-K4-19 (Freeze-Blend) | ✅ verdrahtet; Wirknachweis folgt in Welle C nach Sweep | 🤖 |
| D-K4-2 (TF-GridNet) | M9-Manifest erfolgreich. Zuordnung PT ↔ ONNX inkl. externer Gewichte, Musik-Gate und Hörbeleg ausstehend | 🤖+👤 |
| D-K4-16 (Cantus/Symphonia) | Cantus: Fine-Tune-Checkpoint, Domain-Lauf zweimal OOM. Fortsetzen erst nach Kapazitätsprüfung. Zoo-Aktivierung für beide separat belegen | 🤖+👤 |
| D-K4-4 (UTMOSv2-Musik) | Kette 5 F8-Finetune (Preflight verifiziert) → Musik-MOS-Validierung → Register; §4-Entscheid zum Flip | 🤖+👤 |
| D-K4-1 (A-SPADE Declip) | Wirkung im Produktionspfad und auf Holdout prüfen, mindestens 6+6 gebundene Vergleiche, DRT-8 und Hörabnahme | 🤖+👤 |
| D-K3-151, D-K3-183 (Witness-Paare/-Köpfe) | Erkennungs- und Energieverluste untersuchen, nicht nur WAV-Gesundheit: [Paarbestand](reports/current/2026-12-16_hoersitzungs_ablaufplan.md) | 🤖 |
| D-K3-176 (Wow/Flutter) | `traeger_vibrato_kalibrierung.py` C1–C5-Kampagne + RIR-nachgezogener RT60-Regressor | 🤖 |
| D-K0-8, D-K1-2, D-K1-3 (Klassifikator-Zeilen) | MediumDetector/Material-Klassifikator-Re-Train/-Audit auf den heute beschafften Korpora | 🤖 |

## Welle B — nach der GPU-Welle (CPU-Analyse-/Buchungs-Welle)

| Register | Aktion | Wer |
|---|---|---|
| D-K3-161 (Zielformel 4+5 unverdrahtet) | Verdrahtung der zwei Vertrags-Punkte + Tests + Register | 🤖 |
| D-K3-65 (P0-1-Abdeckungslücke) | UV3-Versuch und gebundener Hörkanal vorhanden, Default AUS; Volltitelpaare und Hörprobe fehlen. Zentrale 60 s sind kein lückenloser Volltitelbeleg | 🤖+👤 |
| D-K3-170 (Energie-Erhalt-Invariante) | Maschineller Nachweis vorhanden; Hörfreigabe ausstehend | 👤 |
| D-K4-14, D-K4-18 (Phasen-/Infra-Buchungen) | Buchungs-Welle: alle 72 Phasen + 25 Infra-Module in Register/FILE_REGISTRY | 🤖 |
| D-K3-110 (Kombinations-Audit) | Nach Sweep-Green auf finalem Stand (Bewegter-Boden-Schutz) | 🤖 |
| D-K3-175 (psychoakustische Einheiten) | Einheiten-/Zeitmodell-Vereinheitlichung (Analyse + Doku) | 🤖 |
| D-K3-97 (Clipping-Ursache) | Ursachen-Untersuchung mit korrigierter Hypothese → Beleg | 🤖 |
| D-K3-150 (IMD-Sprung) | [Beide Quellen gefunden](reports/current/2026-12-16_analyse_welle_b.md); 418,82 s benötigen 54,26 GiB, installiert 31,24 GiB. Vergleich nach System-Sweep auf geeigneter Hardware | 🤖 |
| D-K3-186 (Zeit-Band-Hörbarkeit) | Nullfall behoben, Vergleichssonden unten. Geänderte Musikpaare und Hörfreigabe vor jeder Umschaltung | 🤖+👤 |
| D-K3-174 (Literatur-Einordnung) | Bericht finalisieren (arXiv-IDs, Synthese R-1…R-7) | 🤖 |
| D-K3-169 (Audit-Befunde 12.12.) | Triage: jeder Befund → schließen oder begründet ablehnen | 🤖 |
| D-K3-153 (N7–N12 Norm-Vorschläge) | Entscheidungsvorlage erstellen → Annahme/Ablehnung dokumentieren | 🤖+👤 |
| D-K4-15 (Beschaffungs-Ausnahmen) | 7 Lizenz- + 5 externe Zeilen: Quellen/Lizenzen anfragen, ehrlich buchen | 🌐 |

## Welle C — final (Sweep + Abschluss)

| Register | Aktion | Wer |
|---|---|---|
| D-K4-17 (11 Phasen Wirknachweise) | Nach Sweep-Green messen (Bewegter-Boden-Schutz) → Register | 🤖 |
| D-K4-3 (chunked Audio-Pfad) | Audit + Fix `_restore_chunked` → Tests | 🤖 |
| D-K4-7 (WF-V4) | Detektor-Ursache fixen → Neumessung → §4-Entscheid | 🤖+👤 |
| D-K3-177, D-K3-179 (BMLD-Produktionspfad) | Produktions-Entscheidungspfad verdrahten → §4 + DRT-8 → Flip-Entscheid | 🤖+👤 |
| D-K3-114, D-K3-115, D-K3-116, D-K3-118, D-K3-119, D-K3-120, D-K3-121, D-K3-122, D-K3-123, D-K3-142, D-K3-143, D-K3-144, D-K3-145, D-K3-146, D-K3-147, D-K3-148 (16 Witness-Kanäle) | Nach Neu-Render: §4-Sitzungen je Kanal-Paket → Aktivierungs-Buchung | 👤 |
| D-K4-11 (Preference-Orakel Re-Train) | Hör-Urteile über die 63 balancierten Paare → BT-Re-Train → Gate | 👤+🤖 |
| D-K4-9 (MUSHRA n≥30) | Panel-Protokoll + Stimuli bereit; unabhängige Hörer einladen | 🌐+👤 |
| D-K3-154 (Metrik-Ohr-Diskrepanz) | Nach Witness-Neu-Render: neue §4-Sitzung → Diskrepanz-Analyse → Beleg | 👤+🤖 |
| D-K3-167 (Rezept-Aufschlüsselung) | Mit D-K4-11: Hör-Urteile über balancierte Paare → Rezept-Attribution | 👤+🤖 |
| D-K1-4 (VinylNet-Artefakte) | Schließt mit der VinylNet-§4-Entscheidung (Basis/Detektor/Retrain je mit Beleg) | 👤+🤖 |
| Sweep + Wohlklang-Gate | **Ein** finaler Ganz-Sweep auf finalem Code → Zähler 0 → Gate-Beleg | 🤖 |

## Bleiben dauerhaft `bewusst-akzeptiert` (keine Nacharbeit — dokumentierte Entscheidungen)

D-K0-6, D-K1-1, D-K2-5, D-K2-6, D-K3-2, D-K3-4, D-K3-21, D-K3-94, D-K4-10
(inkl. der heute gebuchten RT60-Erweiterung).

## Abnahme-Kriterium „nichts mehr übrig"

1. `python -B scripts/sota_deficit_gate.py --abschluss --json`: keine Verstöße und `pending_ids` leer. Ohne `--abschluss` wird nur die Registerkonsistenz verlangt.
2. Wohlklang-Sweep-Zähler = 0 auf finalem Code.
3. Alle §4-Flips: Sitzungs-Beleg (Anker 3/3, n ≥ 6, Gesundheits-Gate).
4. PARITAET-Aussagen nur mit DRT-16-JSON-Beleg.

### Zeit-Band-Hörbarkeit (D-K3-186, Vergleich ohne Aktivierung)

`python -B scripts/benchmark_audibility_first.py --lokalitaet --out <neue.json>`
misst einen 9-kHz-Burst bei 48 kHz. Die lokale Vergleichsmessung verwendet
4096er Hann-Fenster, 50 % Überlappung, Randpolster und je Zelle das Maximum
aus Maskierungs- und Ruhehörschwelle. Pegelbezug: Peak-1-Sinus = angenommene
100 dB SPL. Kein zeitlicher Boost, keine binaurale Freisetzung. Zahlen sind
Abstände zur jeweiligen Modellschwelle in dB, **keine Hörurteile**.

| Fall | A MPEG / Zwicker | B Luftband | C Rest | Lokal |
|---|---:|---:|---:|---:|
| 1,5-kHz-Kontext außerhalb des Defekts | −42,08 / +0,63 | — | — | +43,94 |
| 9-kHz-Masker mit Lücke | — | −13,86 | −13,76 | +43,94 |
| 9-kHz-Masker durchgehend | — | −26,35 | −26,35 | −26,34 |
| 9-kHz-Masker nur lokal | — | −11,63 | +0,59 | −0,24 |

Die letzte Zeile unterscheidet „unter der Schwelle“ von „−6 dB erreicht“.
Die Methoden unterscheiden sich auch in der Fensterung und im Schwellenboden;
die Differenzen sind keine isolierte Messung nur eines Effekts.

**Negativkontrolle:** Bei den lokalen 91 Clipping- und 91 Kassettenpaaren
in `data/musdb_schaden` war das dekodierte float32-PCM jeweils identisch.
Für die ersten sechs Titel je Rezept (lexikografisch, Mono 48 kHz) wurde
der ganze Verlauf in 1-s-Fenstern gemessen, das letzte endet am Titelende.
Luftband 8–20 kHz: 3/1.144 falsche Meldungen bei Clipping, 0/1.144 bei
Kassette. Ursache: FFT-Untergrenze −120 dB > Modellschwelle −131,5 dB
bei digitaler Stille. Nach expliziter Mess-Null: **0/2.288**, Kalibrierung
Nr. 27 bestanden. Keine Aussage zur heutigen Produktionskette oder zu
positiven Reparaturen aus diesen historischen Paaren.

### Träger und Vibrato (D-K3-176)

`scripts/traeger_vibrato_kalibrierung.py` vergleicht C4 mit gemeinsamer
linearer FM, C5 mit dem tatsächlich eingespeisten Cent-Sinus. Die bisherige
C5-Referenz (35,834 Cent) war eine Standardabweichung der falschen Kurve.
Auf dem IF-Zeitraster: C4/C5 Referenz-RMS 4,960/35,309 Cent, Fehler-RMS
0,178/5,044 Cent, Tiefenverhältnis (Standardabweichungen) 0,978/0,880.
Das sind synthetische Messwerte, keine Kalibrierung für Musik oder Freigabe
eines Detektors. Korpus-Messsperre und Klassifikationsschwellen unverändert.

### Volltitel-Hörbarkeit vor dem Export (D-K3-169, Tranche 2)

Einzelpfad und Chunk-Assembly prüfen nach der letzten Audiowahl alle vom
Post-Scan gemeldeten Stellen mit definiertem Messband. Die 32er-Grenze gilt
nur für die operative Nachbehandlung. `per_type.residual_db` ist der größte
gemessene Abstand zur effektiven Maskierungsschwelle in dB, **kein** Beleg
für die zusätzliche −6-dB-Zielmarge über alle Zeit-Frequenz-Zellen.
Fehlende Ortsmessungen, ungültige Zeitbereiche oder eine kleine positive
Severity allein belegen keine Maskierung. `gate_passed` ohne `gate_verified`
ist keine Freigabe: Die GUI kennzeichnet den fehlenden Nachweis, der Export
bleibt mit Begründung möglich (`degraded`). Regressionsfälle:
`tests/unit/test_defect_audibility_gate.py` und
`tests/unit/test_frontend_backend_harmony.py`. Volltitel-Hörabnahme,
Reparaturquote und Laufzeitbudget bleiben separat nachzuweisen.

Negativkontrolle 2026-12-16: je die erste 30-s-Datei (laut `metadata.json`
vom Typ `placeholder`, kein Real-Audio-Abnahmebeleg) aus
`tests/real_world_validation/test_library/` (Mono, 44,1 kHz, CPU, ein
OpenBLAS-/OMP-Thread, identischer Vor-/Nachscan **ohne** Reparatur).
Alle vier Signale blieben samplegleich und alle vier Berichte `degraded`.

| Testsignal | Scan (s) | Schlussprüfung (s) | Geprüfte Stellen über alle Typen | Unbewiesene Typen |
|---|---:|---:|---:|---:|
| Digital | 17,60 | 6,15 | 5622 | 3 |
| Tape | 12,89 | 2,69 | 2487 | 5 |
| Vinyl | 7,18 | 0,69 | 605 | 4 |
| Vocals | 6,59 | 0,71 | 629 | 4 |

Einzelmessungen, keine Warmstart-Benchmark: Digital und Tape überschritten
schon beim Scan die anteiligen 8 s aus Spec 07 §9. Die zusätzliche
Schlussprüfung ist separat ausgewiesen. Keine Aussage zur Klangverbesserung.
