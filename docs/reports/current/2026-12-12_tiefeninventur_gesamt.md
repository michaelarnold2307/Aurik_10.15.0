# Aurik 10 — Kanonisches Inventar & SOTA-Roadmap (Stand 2026-12-12)

> **Zweck:** Dieses Dokument ist der dauerhafte Einstiegspunkt. Wer das Projekt
> verstehen oder weiterarbeiten will, liest ZUERST diese Datei — statt das ganze
> Repo neu zu analysieren. Detailbelege (vollständige Tabellen + Zeilennummern)
> liegen getrackt unter `docs/reports/current/2026-12-12_sota-inventur-*.md` und
> `…_sota-roadmap-*.md`; normative Kette in `AGENTS.md` §1. Commit-Basis: `53ac32e0`
> (lokal, nicht gepusht).

## 1. Was Aurik ist

Autonome Musik-Restaurierung: UV3-Pipeline (72 Phasen), 65 DefectTypes, ~96
Modellverzeichnisse, strenge psychoakustische Hörordnung (Ebene 1 Hör-Invarianten →
2 Audibility → 3 Wohlklang-Ordnung → 4 Einladungs-Gate). Zielformel: Defekte unter die
Maskierungsschwelle −6 dB, Musik/Gesang/Naturklang unangetastet; Priorität Schadensfreiheit
→ Hörbarkeits-Reduktion → Ordnungs-Konformität → Wohlklang-Steigerung (§G14).

## 2. Ist-Zustand je Bestandteil (kompakt)

| Bestandteil | Zustand | Offene Punkte (Kostenklasse) |
|---|---|---|
| **Disziplinen** (15) | 1× GESICHERT (Dereverb), 10× LUECKE, 4× OFFEN, 0× PARITAET | Declick/Decrackle/Dehum/Wow/Stereo: §4-Sign-off (menschlich); Denoise: GPU-Witness (teuer); RX-12: extern |
| **Defizit-Register** | 209 Zeilen; ~50 offen/in-arbeit/bewusst | 17 menschlich-Hör, 12 GPU, ~7 autonom-CPU, 7 Lizenz, 5 extern |
| **Phasen** | 72 UV3 + 30 Infra; P4-Gate grün (alle gebucht) | 11 Ungoverned (D-K4-17, Wirkungsnachweis nach Sweep); 25 Infra (D-K4-18, Scope-Entscheid); phase_42 §0a-VERBOTEN jetzt gebucht |
| **Modelle** | 96 Verzeichnisse, alle mit Registry-Zeile + Fingerabdruck | K0-„stilles Kapital": c4_head, BigVGAN-F3; Cantus/Symphonia Zoo-Aktivierung (GPU+§4) |
| **Metriken** | 2 richtungszertifiziert (musik_mos, defektlast; Spearman 0,9487) | D-K4-9 defekt_delta-Zertifikat; MUSHRA n≥30; Ohr-Prior-Panel (alle menschlich) |
| **Gates/CI** | 83 Pre-Commit-Hooks, 5 Workflows; Version 10.15.0 konsistent | SNYK_TOKEN abgelaufen (Secret); UAT NO-GO (Real-Audio-Lauf nötig) |
| **DSP-Algorithmik** | Je Defektklasse aktiver Pfad + Kandidat + Befund kartiert | Top-Hebel: VinylNet-Deploy (trainingsfrei, +4,89 dB SI-SDR, nur §4); Denoise-Witness (GPU); Declip-Q-Bewertung |
| **Messzustand** | Sweep 7/10 (10.14.1) durch 10.15.0-Bump invalidiert; Watchdog fail-closed | Neu-Sweep unter 10.15.0 (teuer, ans Ende) |

## 3. Kostenklassen & Reihenfolge

- **A — autonom, CPU-billig (jetzt):** Doku-/Governance-Fixes, Typ-/Test-Arbeit, Verdrahtung hinter Flags.
- **B — CPU-Messwellen (nach Sweep-Green):** D-K3-110-Paar-Ablationen (~105), Tier-1-Welle (D-K3-167), Volltitel-Gates (D-K3-161).
- **C — GPU/teuer (ganz ans Ende, gebündelt):** Denoise-Witness, A-SPADE, Cantus/Symphonia, UTMOS-Finetune, Neu-Sweep 10.15.0.
- **D — menschlich (gesammelt vorgelegt):** §4-Hör-Sign-offs A1–A3/B1–B4/C, MUSHRA n≥30, D-K4-9, Ohr-Prior-Panel, N1–N12, SNYK_TOKEN, RX-12 DRT-16, P4-Scope.

## 4. In dieser Session geschlossen (2026-12-12)

- `cc908173`: phase_42 als §0a-VERBOTEN gebucht; D-K4-17 (11 Ungoverned), D-K4-18 (25 Infra); USER_GUIDE 62→65 Defekttypen.
- `b3a011bc`: Handover §7 um Tiefeninventur ergänzt.
- `ed086eb8`: D-K3-159-Ereignis dokumentiert (10.15.0-Bump invalidierte Sweep-Beleg).
- `3b31ae02`: **BMLD-Entscheidungsverdrahtung** hinter `use_bmld_audibility` (Default AUS; EC-Modell Durlach 1963, NπS0 ≈ 15 dB; D-K3-177) + **§V5-Dither** im BANQUET-PCM16-Pfad + mypy-Fix. Tier 1, System-Abnahme: 91 Tests grün, Defizit-Gate 209/0, mypy 0.
- `f5010cd0`: **VinylNet-Retrain-Deploy** hinter `use_vinylnet_retrain` (Default AUS = Basis; AN = `final_infer.pt`, SI-SDR +4,89 dB, Clean repariert; D-K3-178). Tier 1, System-Abnahme: 21 Tests grün, Defizit-Gate 210/0, ruff clean.
- `53ac32e0`: **D-K3-179 — Neu-Erkenntnis:** BMLD erreicht den Produktions-Defekt-Audibility-Gate (MPEG-1-Modell in `audibility_gate.py`) nicht — zweites, bisher undokumentiertes Audibility-Modell; klangwirksame Folge-Messaufgabe nach dem Neu-Sweep.
- `4a0a9074`: die 8 Detail-Inventurberichte + Roadmap nach `docs/reports/current/` getragen (dauerhafte Belege).

## 5. Korrekturen aus der Querprüfung (Wichtig — nicht neu erheben)

- PHASE_PRIORITIES „9 tote Schlüssel": 3 sind LIVE (dehum, excellence_optimizer, harmonic_preservation).
- `models/ohr/ohr_prior.json` existiert auf der Maschine (615 B, gitignored).
- Maschine hat 96 Modellverzeichnisse (Worktree/Clone zeigt 26 wegen gitignore).
- §V5-Fallback-Export-Dither der Vorsession war am HEAD bereits gefixt.
- Mypy-Fehler `bridge_audio.py:279` war vorbestehend (aus 8982ce32), in 3b31ae02 behoben.

## 6. Mess-/Prozess-Vertrag (unverändert gültig)

- Während einer laufenden Messung: keine klangwirksame Änderung, keine parallele Last.
- Commit-Konvention während rotem Sweep-Gate: `SKIP=aurik-wohlklang-system-gate,snyk-guard` + `Abnahme-Tier:`-Zeile.
- Tier 1 (klangwirksam) braucht zusätzlich `System-Abnahme: <Beleg>`.
- Neu-Sweep unter 10.15.0 ist der „allerletzte Schritt"; erst danach B-/C-Wellen.
