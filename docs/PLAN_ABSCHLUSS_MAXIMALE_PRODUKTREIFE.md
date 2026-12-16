# Plan: Abschluss der maximalen Produktreife — null offene Nacharbeiten

Stand 2026-12-16. Ziel: Am Ende ist **jede** Register-Zeile entweder `geschlossen`
(mit Beleg) oder `bewusst-akzeptiert` (dokumentierte Entscheidung). Keine Zeile
bleibt `offen`/`in-arbeit`. Reihenfolge respektiert die User-Direktive:
Hörproben → GPU → CPU → Sweep ganz am Ende.

Legende: 🤖 = Maschine autonom · 👤 = Mensch (§4-Hör-Instanz) · 🌐 = extern
(Lizenz/Panel/Beschaffung — geplant, Abschluss hängt an der Lieferung)

---

## Welle A — läuft bereits autonom (Master-Sequenzer 52lsst8s)

| Register | Aktion | Wer |
|---|---|---|
| D-K3-178 (VinylNet-Deploy) | ✅ geschlossen (12dc4631: Invaliderung + Stufe D + Paare mit Nachweis) | 🤖 |
| D-K4-19 (Freeze-Blend) | ✅ verdrahtet; Wirknachweis folgt in Welle C nach Sweep | 🤖 |
| D-K4-2 (TF-GridNet) | Kette 1, Job m9 (30 Epochen, 300 Paare bereit) → B3 + Register | 🤖 |
| D-K4-16 (Cantus/Symphonia) | Kette 1, Jobs c2/c4 + Daten-Generierung (`generate_synthetic_degraded_vocals`/`_instrumentals`) | 🤖 |
| D-K4-4 (UTMOSv2-Musik) | Kette 5 F8-Finetune (Preflight verifiziert) → Musik-MOS-Validierung → Register; §4-Entscheid zum Flip | 🤖+👤 |
| D-K4-1 (A-SPADE Declip) | Declip-Paket auf 6 Paare erweitern (neue Clipping-Quellen) → §4-Sitzung → Register | 🤖+👤 |
| D-K3-151, D-K3-183 (Witness-Paare/-Köpfe) | Witness-Neu-Render nach Rechteck-Fix + Gesundheits-Gate (D-K3-180) | 🤖 |
| D-K3-176 (Wow/Flutter) | `traeger_vibrato_kalibrierung.py` C1–C5-Kampagne + RIR-nachgezogener RT60-Regressor | 🤖 |
| D-K0-8, D-K1-2, D-K1-3 (Klassifikator-Zeilen) | MediumDetector/Material-Klassifikator-Re-Train/-Audit auf den heute beschafften Korpora | 🤖 |

## Welle B — nach der GPU-Welle (CPU-Analyse-/Buchungs-Welle)

| Register | Aktion | Wer |
|---|---|---|
| D-K3-94 (FlashSR −4,61 dB) | Kette 2 FlashSR-Finetune mit Gate-Fix ODER ehrliche Ablehnung mit Beleg; Register-Entscheid | 🤖 |
| D-K3-161 (Zielformel 4+5 unverdrahtet) | Verdrahtung der zwei Vertrags-Punkte + Tests + Register | 🤖 |
| D-K3-65 (P0-1-Abdeckungslücke) | EmotionalArc/Goosebumps/MDEM-Blöcke auf P0-1 ziehen (Analyse + Code) | 🤖 |
| D-K3-170 (Energie-Erhalt-Invariante) | Messung + Festschreibung in die Invarianten | 🤖 |
| D-K4-14, D-K4-18 (Phasen-/Infra-Buchungen) | Buchungs-Welle: alle 72 Phasen + 25 Infra-Module in Register/FILE_REGISTRY | 🤖 |
| D-K3-110 (Kombinations-Audit) | Nach Sweep-Green auf finalem Stand (Bewegter-Boden-Schutz) | 🤖 |
| D-K3-175 (psychoakustische Einheiten) | Einheiten-/Zeitmodell-Vereinheitlichung (Analyse + Doku) | 🤖 |
| D-K3-97 (Clipping-Ursache) | Ursachen-Untersuchung mit korrigierter Hypothese → Beleg | 🤖 |
| D-K3-150 (IMD-Sprung) | Kontext-Diagnose mit identischem Eingang (wie D-K3-106-Verfahren) | 🤖 |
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

D-K0-6, D-K1-1, D-K2-5, D-K2-6, D-K3-2, D-K3-4, D-K3-21, D-K4-10
(inkl. der heute gebuchten RT60-Erweiterung).

## Abnahme-Kriterium „nichts mehr übrig"

1. Register-Scan `offen/in-arbeit` = 0 (maschinell prüfbar, wird Teil des Abschluss-Audits).
2. Wohlklang-Sweep-Zähler = 0 auf finalem Code.
3. Alle §4-Flips: Sitzungs-Beleg (Anker 3/3, n ≥ 6, Gesundheits-Gate).
4. PARITAET-Aussagen nur mit DRT-16-JSON-Beleg.
