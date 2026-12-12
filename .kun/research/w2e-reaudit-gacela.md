# W2e — Re-Audit D-K3-4/D-K3-21 + GACELA-Fenster-Messplan (2026-12-12)

> **Rolle:** Manager-Direktarbeit (Welle-2-Worker starb am Provider-402; Analyse hier
> eigenständig auf Basis der Register-Zeilen und des SOTA-2026-Kanons).
> Reine Analyse + Dokumentation — keine Code-Änderungen, keine Messungen.

## 1. Re-Audit der bewusst-belassenen Einträge

### D-K3-4 — `backend/core/dsp/bandwidth_artifact_remover.py` (No-Op im compression-Modus)

**Befund 2026-12-12:** Der Status „bewusst-akzeptiert" bleibt **korrekt**.

- Der No-Op (`audio_out = audio`) ist never-worsen per Konstruktion und folgt dem
  Audibility-Prinzip der Hörordnung (kein Defekt → keine Änderung) — Register-Zeile 164
  dokumentiert die Deklaration im Code.
- Die SOTA-2026-Welle hat an diesem Modul nichts geändert; der Kanon (W7) nennt für
  Bandbreiten-Artefakte keine neue Architektur, die einen Aktivierungsdruck begründen
  würde (HF-Linie bleibt DSP-SBR, BW-V5-Gate bestanden, §4 offen).
- **Vorschlag:** Status unverändert; Folgeschritt bleibt „Neubau nur mit A/B-Beleg".

### D-K3-21 — SNR-adaptive `CAUSE_PARAMS` (toter Zweig, `self._last_snr_estimate` nie gesetzt)

**Befund 2026-12-12:** Der Status „bewusst-akzeptiert" bleibt **korrekt**.

- Der tote Zweig ist nicht stumm (getestet) und nicht aktivierbar (Gate); eine
  Aktivierung wäre eine klangverändernde Stufe (strength/boost bis ×1,5) und braucht die
  fünf Belege des Wohlklang-Vertrags über das §4-Verfahren.
- Der Kanon liefert dafür den passenden Literatur-Anker: DRC-Inversion (TASLP 2026,
  DOI 10.1109/taslpro.2026.3759768) und DDD/Declipping-Linien belegen, dass adaptive
  Parameter-Steuerung lembasiert möglich ist — das ändert aber NICHT den Prozess:
  Erst Beleg, dann Aktivierung (§V7 (copilot-instructions.md), Workaround-Verbot).
- **Vorschlag:** Status unverändert; der Kanon-Verweis wird in die Register-Zeile
  aufgenommen (Roadmap-Anker bleibt bestehen).

## 2. GACELA-Tier-Fenster — Messplan (Vorbereitung, keine Messung)

**Ausgangslage (Kanon §5):** Aurik testet die Dropout-/Reparatur-Tiers auf
50–750-ms-Fenstern; GACELA (2005.05032) wurde auf 375–1500 ms evaluiert. Die
Aurik-Fenster sind damit SCHMALER als der publiziert getestete Bereich — ein
Beleg-Loch für lange Lücken (> 750 ms), kein Fehler der kürzeren Fenster.

**Messplan (CPU-Messwelle, NACH Sweep-Green — D-K3-159):**

| Element | Festlegung |
|---|---|
| Sonden | deterministische Synthetik: 1-kHz-Träger + Musik-Mock (pink, 2 Akkorde) |
| Fenster-Raster | 50 / 100 / 200 / 375 / 500 / 750 / 1000 / 1500 ms — je Lücke 2 Positionen (Taktanfang, Taktmitte) |
| Metriken | Zeugen: SDR/SI-SDR + Hüllkurven-Fehler; Richtung: Never-worsen (A-Seite = Original, B = repariert) |
| Vergleich | Aurik-Reparaturpfad (Janssen-AR / SimDPS-Kandidaten aus dem Kanon §8) gegen Fenster-Scan |
| Belegpfad | `docs/reports/current/<datum>_gacela_fenster_raster.jsonl` (Schema wie Haus-Sweep) |
| Gate | Bit-Identität Wiederholung; Nie-worsen; Dokumentation der ≥750-ms-Lücke bis zur Schließung |

**Erwartung:** Falls der bestehende Pfad auf 750–1500 ms unter den Kanon-Referenzwert
fällt, ist der Kanon-Kandidat „Janssen-AR-Upgrade sofort + SimDPS für >750 ms" (Rang 3
der Top-10-Hebel) der nächste GPU-Kandidat — nicht umgekehrt (kein Modellwechsel ohne
Messung, §V7).

## 3. Register-Vorschlagszeilen (exakt, Manager bucht zentral)

- **D-K3-4 / D-K3-21:** Status bleibt `bewusst-akzeptiert`; je ein Bestätigungs-Satz
  „Re-Audit 2026-12-12 (W2e): Status bestätigt — <Begründung kurz>" wird in die
  Folgeschritt-Zelle eingefügt (siehe Manager-Buchung).
- **GACELA:** Referenz auf diesen Messplan in der Wow/Flutter-Paritäts-Zeile bzw. als
  Anhang der B-Wellen-Planung (kein neuer Register-Eintrag nötig — der Befund gehört
  zum Kanon, der Plan zur B-Welle).
