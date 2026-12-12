# SOTA-Inventur Disziplinen — Analyse WETTBEWERBS_PARITAET.md

Analysiert: `.github/WETTBEWERBS_PARITAET.md` (248 Zeilen, vollständig gelesen).
Einordnung: `AGENTS.md` §1 (normative Kette) gelesen.
Auftrag: rein lesend — keine Änderungen, keine Läufe, keine Messungen, Mess-Watchdog (Wohlklang-Ordnungs-Sweep) nicht gestört.

## 1. Zusammenfassende Tabelle: autonom-machbar vs. gebunden

| Disziplin | Status | Abhängigkeit | Nächster Schritt autonom ohne teure Läufe? |
|---|---|---|---|
| Declick | LUECKE | menschlich-Hör (Regel 6 → §4) | ❌ gebunden (A/B + Hör-Sign-off) |
| Decrackle | LUECKE | menschlich-Hör + GPU (Retrain fertig, Deployment §4) | ⚠️ teilweise (Deployment-Entscheidung menschlich) |
| Denoise | LUECKE | GPU-gebunden | ❌ gebunden (Witness-Kopf-Retrain im GPU-Fenster) |
| Declip | LUECKE | autonom-CPU + menschlich-Hör | ⚠️ teils autonom (Ursachenanalyse) → §4 gebunden |
| Dehum | LUECKE | Menschlich-Hör | ❌ gebunden (DRT-8 + A/B + §4) |
| Wow/Flutter | LUECKE | Menschlich-Hör | ❌ gebunden |
| HF/Bandbreite | LUECKE | GPU + menschlich-Hör | ⚠️ Gate bestanden, §4 offen |
| Stereo-Imaging | LUECKE | menschlich-Hör + autonom | ⚠️ teils (UAT-R5-Analyse) → §4 gebunden |
| Dereverb | GESICHERT | menschlich-Hör (nur noch RX-Vergleich) | ⚠️ intern fertig, Bestätigung extern |
| Pitch/Speed | OFFEN | autonom-CPU + GPU | ✅ ja (Kanalaufbau selbst) schrittweise |
| Dynamik-Rückbau | OFFEN | autonom-CPU | ✅ ja (mehr Titel) |
| Phasen/Kammfilter | OFFEN | autonom-CPU | ✅ ja (Kanalaufbau) |
| Dropout | LUECKE | autonom-CPU + menschlich-Hör | ⚠️ teils (ANT-A-Feinjustierung) → §4 gebunden |
| Master-Finish | OFFEN | autonom-CPU | ✅ ja (Kanal + Gate-Evidenz) |
| Bedienung/Echtzeit | LUECKE | autonom-CPU | ✅ ja (4-s-Fast-Ziel) |

**Autonom (ohne teure Läufe) machbar:** Pitch/Speed, Dynamik-Rückbau, Phasen/Kammfilter, Master-Finish, Bedienung/Echtzeit (Schritt-Aufbau/Kanal-Engineering bzw. kleinteilige Umschaltungen).
**Gebunden (GPU / menschlich-Hör / extern-RX / Lizenz-Daten):** Declick, Decrackle, Denoise, Declip, Dehum, Wow/Flutter, HF/Bandbreite, Stereo-Imaging, Dereverb, Dropout.

---

## 2. Disziplin-Zeilen (eine Zeile je Disziplin)

Quellenangabe in Klammern = Zeilennummer in WETTBEWERBS_PARITAET.md.

1. **Declick (Knackser)** — Status `LUECKE` (Z. 64). Amtsinhaber: RX De-click / Cedar.
   Evidenz: Witness-Kanal clicks Gate-bestanden (Q 1,19, nw 1,0) aber Flag AUS; Re-Gate 2026-11-23 (Schutz-Arm-Konvention DRT-4): q 1,1478, nw 1,0, mos +1,11 report-only. Sinn-Beweis 2026-11-18/20: 2/10 besser, ΔMOS −0,018 — Kriterium (a) verfehlt.
   Nächster Schritt: Kanalsatz-A/B-Wiederholung → §4-Sign-off nur nach A/B-Gewinn (Regel 6); clicks-Urteile 28.11. invalidiert (Lautheits-Konfundierung), Neumessung pegel-gematcht offen.
   Abhängigkeit: **menschlich-Hör**. Autonom ohne teure Läufe möglich: ❌ nein.

2. **Decrackle (Knistern)** — Status `LUECKE` (Z. 65). Amtsinhaber: RX De-crackle.
   Evidenz: VinylNet synthetisch trainiert; CC0-Leerrillen-Bank seit 2026-11-17; Retrain mit `--noise-bank` fertig 2026-11-20 (SI-SDR 14,66→19,55 dB); Never-worsen-Re-Eval BESTANDEN 2026-11-23 (n=16); Hörtest RX 12 offen (D-K1-4).
   Nächster Schritt: Deployment-Entscheidung `final_infer.pt` → `vinylnet_base_best.pt` (klangwirksam ⇒ §4, nicht autonom) + RX-12-Vergleich (DRT-16).
   Abhängigkeit: **menschlich-Hör** (Deployment) + **extern-RX** (DRT-16). Autonom: ❌ nein (Deployment klangwirksam).

3. **Denoise (Breitband)** — Status `LUECKE` (Z. 66). Amtsinhaber: RX Spectral Denoise / Cedar DNS.
   Evidenz: DFN3 aktiv; M9-Gate 2026-11-18 gate_bestanden=false, vorteile_rauscharm=0; TF-GridNet V1+V2 gescheitert; „300-Paar-Retrain" unbelegt.
   Nächster Schritt: Witness-Kopf mit musik_mos-Loss (DRT-8/10, integriert) als nächster Kandidat im GPU-Fenster.
   Abhängigkeit: **GPU-gebunden**. Autonom: ❌ nein (GPU-Fenster).

4. **Declip (Clipping)** — Status `LUECKE` (Z. 67). Amtsinhaber: RX De-clip.
   Evidenz: k398-ΔSDR-Gate BESTANDEN 2026-11-17 (Träumer +0,81 dB, never-worse 3/3); n≥10-Rezept 1/10 besser; DRT-8-Ganz-Titel nie-schlechter NEIN; DRT-5-Q-Erstbeleg 0/10 Regionen Q-bewertbar.
   Nächster Schritt: Ursache der 0/10 Q-Bewertbarkeit ermitteln + ≥6 Schaden/Clean-Paare → DRT-8 n≥10 → A/B + §4 (Runbook `docs/guides/DECLIP_SIGNOFF_RUNBOOK.md`).
   Abhängigkeit: **autonom-CPU** (Ursachenanalyse) + **menschlich-Hör** (§4). Autonom: ⚠️ teilweise.

5. **Dehum (Netzbrummen)** — Status `LUECKE` (Z. 68). Amtsinhaber: RX De-hum.
   Evidenz: Bestands-Phase aktiv (CRITICAL); Sinn-Beweis 1/10 besser; Witness-Kanal hum Gate-bestanden 2026-11-23 (q 1,0475, nw 1,0, mos +0,27 report-only).
   Nächster Schritt: DRT-8-Ganz-Titel (n≥10) + Kanalsatz-A/B (DRT-12) + §4; hum-Urteile 28.11. invalidiert (Lautheits-Konfundierung), Neumessung offen.
   Abhängigkeit: **menschlich-Hör**. Autonom: ❌ nein.

6. **Wow/Flutter** — Status `LUECKE` (Z. 69). Amtsinhaber: Cedar / RX Wow&Flutter.
   Evidenz: Bestands-Phase aktiv (CRITICAL); Sinn-Beweis 3/10 besser; Witness wow Gate-bestanden 2026-11-23 (q 1,0035, nw 1,0, mos +0,35).
   Nächster Schritt: DRT-8 (n≥10) + Kanalsatz-A/B + §4 (WF4-Kopf-Neubewertung alternative).
   Abhängigkeit: **menschlich-Hör**. Autonom: ❌ nein.

7. **HF-/Bandbreiten-Rekonstruktion** — Status `LUECKE` (Z. 70). Amtsinhaber: RX (EQ-Match/Spectral Recovery).
   Evidenz: FlashSR −4,61 dB (Gate verfehlt); BW-V5 kein Kandidat (HF-Gain +17 dB unplausibel, `use_bw_v5` AUS); UMGESETZT 2026-12-02 (Loss-Cap + Natürlichkeits-Term); Gate BESTANDEN 2026-12-03; offen: §4-Hör-Sign-off (HNR toene −3.7 dB, breitband −1.7 dB).
   Nächster Schritt: §4-Hör-Sign-off (HNR-Zeugen).
   Abhängigkeit: **menschlich-Hör** (GPU-Retrain bereits abgeschlossen). Autonom: ⚠️ nein (§4 offen).

8. **Stereo-Imaging/Azimuth** — Status `LUECKE` (Z. 71). Amtsinhaber: RX Azimuth / Acon.
   Evidenz: Stereo-Kette implementiert + 3-Schicht-Fix 2026-11-18; Sinn-Beweis 3/3 `balance_besser`; n≥10 8/10 besser, ΔMOS −0,010 (sub-JND) — Kriterium (a) wegen ΔMOS knapp verfehlt; UAT-R5-Befund: Vocals-Stereo-Korrelation 0,595→0,758 (MUST-FAIL).
   Nächster Schritt: Hör-Vergleich (§4) + ΔMOS-Hebel/Titel-Erweiterung; danach GESICHERT.
   Abhängigkeit: **menschlich-Hör** + autonom. Autonom: ⚠️ teilweise (UAT-R5-Analyse).

9. **Dereverb (Nachhall)** — Status `GESICHERT` (Z. 72). Amtsinhaber: RX De-reverb / Acon DeVerberate.
   Evidenz: WPE-DSP aktiv; SGMSE+-Musik abgelehnt (K0-B NO-GO); Sinn-Beweis `raum` Kriterium (a): 6/10 besser, ΔDefektlast −0,346, ΔMOS +0,639, 0 Überrestaurationen.
   Nächster Schritt: §4-Runbook `docs/guides/GO_NO_GO_DECISION_PROTOCOL.md`; Hör-/RX-Vergleichshörtest als Bestätigung.
   Abhängigkeit: **menschlich-Hör** (nur RX-Vergleich/Bestätigung ausstehend). Autonom: ⚠️ intern fertig, extern gebunden.

10. **Pitch/Speed-Korrektur** — Status `OFFEN` (Z. 73). Amtsinhaber: RX / Cedar.
    Evidenz: Bestands-Phase aktiv, unbelegt; pitch_drift 0/3 besser; n=10 1/10 besser — Kriterium (a) verfehlt.
    Nächster Schritt: defekt-spezifischer Kanal (Witness/DRT-Zyklus).
    Abhängigkeit: **autonom-CPU** + GPU (Kanal-Training). Autonom: ✅ ja (Kanalaufbau schrittweise).

11. **Dynamik-Rückbau (Überkompression)** — Status `OFFEN` (Z. 74). Amtsinhaber: RX.
    Evidenz: Sinn-Beweis 0/3 besser, ΔMOS −0,023 (neutral).
    Nächster Schritt: mehr Titel je Klasse.
    Abhängigkeit: **autonom-CPU**. Autonom: ✅ ja.

12. **Phasen-/Kammfilter-Artefakte** — Status `OFFEN` (Z. 75). Amtsinhaber: RX Phase / Acon.
    Evidenz: kammfilter 1/3 besser; n≥10 3/10 besser, ΔMOS +0,021, 0 Überrestaurationen.
    Nächster Schritt: defekt-spezifischer Kanal (Witness/DRT-Zyklus); danach §4.
    Abhängigkeit: **autonom-CPU**. Autonom: ✅ ja (Kanalaufbau).

13. **Dropout-/Riss-Reparatur** — Status `LUECKE` (Z. 76). Amtsinhaber: RX De-click (Riss) / Cedar.
    Evidenz: Erkannt, konservativ behandelt (§V6); dropout 0/3 besser; n=10 0/10 besser; Witness-Kanäle dropouts/dropout_oxide/tape_splice Gate-bestanden 2026-11-22/23 (q 0,71/0,81/2,0-Clip, nw 1,0, mos +1,35/+1,09/+1,49).
    Nächster Schritt: ANT-A-Feinjustierung (q<0,95) + DRT-8 n≥10 + §4.
    Abhängigkeit: **autonom-CPU** (Feinjustierung) + **menschlich-Hör** (§4). Autonom: ⚠️ teilweise.

14. **Master-Finish/Lautheit** — Status `OFFEN` (Z. 77). Amtsinhaber: RX Loudness Control.
    Evidenz: Glue-Stage aktiv, Hör-Invarianten geschützt; lautheit 0/3 besser; n=10 2/10 besser — Kriterium (a) verfehlt.
    Nächster Schritt: defekt-spezifischer Kanal + Loudness-Gate-Evidenz.
    Abhängigkeit: **autonom-CPU**. Autonom: ✅ ja.

15. **Bedienung/Echtzeit** — Status `LUECKE` (Z. 78). Amtsinhaber: RX (interaktiv).
    Evidenz: 32× RT; Segment-Vorschau implementiert 2026-11-19; Scanner 14,9 s/min (Norm 16 ✓); echte Low-Latency-Streaming NICHT verfolgt (Architektur); progressive Snapshot-Live-Vorschau; `_panel_play`-Bugfix verifiziert 2026-11-21.
    Nächster Schritt: 4-s-Fast-Ziel (Hör-Freigabe Batch-Pfad §2.46h).
    Abhängigkeit: **autonom-CPU**. Autonom: ✅ ja.

---

## 3. Verstöße gegen die harten Regeln 1–9

Regeln 1–9 stehen in `.github/WETTBEWERBS_PARITAET.md` im Abschnitt „Harte Regeln" (Abschnitts-Überschrift Z. 125); Regel-Nummern belegen die Zeilen 127, 129, 131, 136, 155, 160, 163, 167.

### Regel 1 — „Kein Status-Downgrade ohne Beleg"
Alle Statuswechsel tragen Mess-Evidenz (Sinn-Beweis-Daten, Gates, JSON-Belege). **Kein Verstoß gefunden.**

### Regel 2 — „GESICHERT ⇒ §4-Pfad (Runbook-Verweis)"
Einziger GESICHERT-Eintrag ist **Dereverb** (Z. 72, Zeile 9 der Tabelle). Der nächste Schritt verweist auf `docs/guides/GO_NO_GO_DECISION_PROTOCOL.md` als „§4-Runbook". **Kommentar:** Der Runbook-Verweis ist vorhanden, verweist jedoch auf das generische GO/NO-GO-Protokoll statt auf ein defekt-spezifisches Dereverb-§4-Runbook (vgl. DECLIP_SIGNOFF_RUNBOOK.md bei Declip). Ob das Gate dieses generische Protokoll als erfüllten Hör-Runbook-Verweis akzeptiert, ist aus dem Registertext nicht abschließend belegbar — **potenzieller Punkt, offen**; kein eindeutiger Regel-Verstoß belegbar.

### Regel 3 — „LUECKE ⇒ Schritt-Pflicht"
Alle LUECKE-Zeilen tragen einen konkreten nächsten Schritt (Declick, Decrackle, Denoise, Declip, Dehum, Wow/Flutter, HF, Stereo, Dropout, Bedienung). **Kein Verstoß gefunden.**

### Regel 6 — „Kanalsatz-A/B-Pflicht (DRT-12)"
- **Declick:** Der A/B wird explizit als „verloren" beschrieben („mos 9/17/19", Analyse `2026-11-23_kanalsatz_ab_voll_analyse.md`) und Neumessung ist offen — dies ist eine korrekte, ehrliche Abbildung des NO-GO, **kein Verstoß**.
- **Dehum / Wow/Flutter:** A/B ist als nächster Schritt genannt, noch nicht bestanden — konform.

### Regel 7 — „Kombinierter §4-Batch"
Witness-Kanäle (clicks, hum, wow, dropouts, dropout_oxide, tape_splice) werden als §4-Pakete erwähnt; die Zeilen benennen keine getrennte Einzel-Gehörung. **Kein belastbarer Verstoß belegbar.**

### Regel 8 — „RX-/Wettbewerbs-Parität via DRT-16"
Kein Eintrag behauptet `PARITAET` ohne DRT-16-Beleg. **Kein Verstoß gefunden** (konsistent: 0 PARITAET-Zeilen).

### Regel 9 — „GESICHERT ≠ RX-Parität"
Dereverb-GESICHERT wird ausdrücklich als interner Nachweis (Kriterium (a)) geführt, RX-Vergleich als „ausstehende Bestätigung". **Kein Verstoß.**

### Regel 5 — „Interner GESICHERT-Nachweis"
Dereverb erfüllt Kriterium (a): 6/10 besser (≥5), ΔMOS-Mittel +0,639 (≥+0,05), ΔDefektlast −0,346 (≤0), 0 Überrestaurationen — **konsistent, kein Verstoß**.

**Gesamtergebnis Regel-Prüfung:** Keine belastbaren Verstöße gegen die Regeln 1–9 nachgewiesen. Ein nennenswerter Punkt bleibt als „offen" dokumentiert: die Frage, ob der generische GO/NO-GO-Runbook-Verweis bei Dereverb (Regel 2) den Anspruch eines defekt-spezifischen §4-Runbooks erfüllt.

---

## 4. Offene Punkte / Hinweise

- **Lautheits-Konfundierung (28.11.):** Declick- und Dehum-Urteile sind vorläufig invalidiert; Neumessung mit pegel-gematchten 1-s-Proben offen (→ beide Zeilen blockieren auf demselben Metrik-Fix).
- **Dereverb-Runbook (Regel 2):** generischer GO/NO-GO-Verweis — Prüfung empfohlen, ob defekt-spezifisches Runbook nachgereicht werden muss (transparent, nicht als Verstoß gewertet).
- **Stereo UAT-R5:** konkreter MUST-FAIL-Befund (Korrelation 0,595→0,758) ist der eigentliche Schließ-Blocker dieser Zeile, nicht ΔMOS allein.
- **Bedienung/Echtzeit:** kein akustischer Paritätsstatus ableitbar (laut Vertrag Produktdisziplin, nicht RX-kompatibel per Design).

_Erstellt: 2026-12-12 · rein lesend · keine Pipeline-/Mess-/Trainings-Aktionen ausgeführt._
