# Spec-Evidenz: Render-gebundener Hörbeleg als einziger Buchungsweg (Spec 07 §8.8)

## Befund (2026-12-14)

Seit 10.15.2 bucht `scripts/flag_freigabe.py` ausschließlich `aurik.hoerbeleg/1`
mit Renderbindung (`perzeptive_schranke.pruefe_hoerbeleg(..., render_spec=…)`).
Die Hörsitzung führte aber nicht dorthin:

1. `scripts/hoersitzung.py` lud nur ungebundene WAV-Pakete (`aurik.hoerpaare/1`);
   render-gebundene Sets aus `erstelle_hoerproben.py --gebunden` (`manifest.json`)
   wurden nicht gelesen. Ein gehörter Block belegte deshalb kein Modell.
2. `buchbar` hieß nur „signifikant + Richtung Kandidat“ — ohne Gegenprobe und
   ohne Renderbindung. Der Sign-off-Entwurf verwies auf `hoer_verdikt_*.json`
   (`aurik.ab_stats/2`), das `flag_freigabe.py` ablehnt.
3. Der Generator konnte eine Gegenprobe aus denselben Quelltiteln wie der
   Hauptblock erzeugen; `pruefe_hoerbeleg` prüfte weder einheitliches Renderziel
   noch doppelte Renderquellen.

Die Spec 07 §8.8 beschrieb noch `ab_stats/2` als buchbar — der Code war bereits
strenger als die Spec.

## Evidenzblock

- Spec-Datei: `.github/specs/07_quality_and_tests.md`
- Abschnitt: Spec 07 §8.8 — Bullet „Richtung explizit“ gekürzt; neues Bullet „Buchbar ist nur der render-gebundene Hörbeleg (seit 10.15.3)“; Enforcement-Absatz um Renderbindung und Gegenprobe ergänzt
- Aenderungstyp: Sonstiges — Beleg-/Buchungsvertrag für Hörurteile; kein Schwellwert, keine Signalverarbeitung, keine Flag-Änderung
- Alte Regel: `aurik.ab_stats/2` mit `siege_kandidat > siege_bestand` galt als buchbar, `aurik.ab_stats/1` mit `kandidat_seite`. Gegenprobe und Renderbindung waren für die Buchbarkeit der Hörsitzung nicht verlangt.
- Neue Regel: `ab_stats/1|2` sind beschreibende Statistik. Buchbar ist nur `hoerbeleg_<kanal>.json` (`aurik.hoerbeleg/1`) mit (a) gültigem `aurik.hearing_render/1` je Paar (defekter Beleg schließt nur dieses Paar aus), (b) Hauptblock plus render-gebundener Gegenprobe desselben Kanals auf fremdem Material, (c) einheitlichem Renderziel und jeder Renderquelle höchstens einmal. Gebundene Sets ersetzen gleichnamige Alt-Pakete (Warnung). Fehlende Voraussetzungen erscheinen als `buchungs_luecken`; dann entsteht kein Sign-off-Entwurf.
- Hypothese: Ein Hörurteil ist nur dann ein Modellbeleg, wenn die gehörten Dateien nachweisbar aus dem Produktionsvertrag des Flags stammen und das Urteil auf unabhängigem Material reproduziert wird (Zielformel-Vertrag Punkte 2 und 5, copilot-instructions.md). Ohne diese Bindung kann ein signifikanter Block an veralteten oder fremden Renderings hängen.
- Referenzen/Standards: Zielformel-Maschinen-Verdrahtungs-Vertrag Punkte 1, 2, 5 (copilot-instructions.md); Hörordnung §7 (Zwei-Ebenen-Zeugen-Pflicht); Spec 07 §8.8; ITU-R BS.1534 (Blindheit, unabhängige Trials) als methodische Schranke; D-K3-159 (Hörpakete sind code-/modellgebunden).
- Datensaetze/Szenarien: Synthetische gebundene Sets in `tmp_path` (Witness-Kanal `clicks` mit echtem `hearing_render_spec`, gemockter Neurender) für Positiv- und Negativfälle: ohne Gegenprobe, Gegenprobe mit gemeinsamem Material, uneinheitliches Renderziel (parametrisiert), doppelte Renderquelle und gemeinsame Renderquelle zwischen Haupt- und Gegenprobe (`renderbindung_luecke`), defekter Renderbeleg eines Paares, Alt-Paket gleicher ID; Generator-Materialtest; Integrationstest der Hörkette.
- Umfang (n): 137 Tests (bestanden, 1 deselektiert) in fünf Testdateien (`test_hoersitzung.py`, `test_flag_freigabe.py`, `test_flag_freigabe_witness_kanaele.py`, `test_perzeptive_schranke_norm.py`, `test_hoerproben_b3c4.py`); kein Hörurteil, kein Panel.
- Primarmetrik: Vertragseigenschaften bestanden/nicht bestanden (Buchbarkeit, `buchungs_luecken`, Sign-off-Entwurf, `pruefe_hoerbeleg`-Status).
- Effektstaerke: N/A — Vertragsänderung ohne Effektmessung; keine Klang- oder Wohlklangaussage.
- 95 %-CI: N/A — deterministische Vertragstests ohne Stichprobenstatistik.
- Signifikanztest + p-Wert: N/A — keine Hörstudie durchgeführt; die Vorzeichentest-Logik der Hörsitzung ist unverändert.
- Seed(s): 42 (Plan-Seed der Hörsitzung und Render-Seed in den Tests, §G5 (copilot-instructions.md)).
- Commit: Basis `4930e085` (10.15.2); Änderungen im Release-Commit 10.15.3.
- Skript/Befehl: `PYTHONPATH=. AURIK_FORCE_CPU=1 .venv_aurik/bin/python -B -m pytest -q -p no:cacheprovider tests/unit/test_hoersitzung.py tests/unit/test_flag_freigabe.py tests/unit/test_flag_freigabe_witness_kanaele.py tests/normative/test_perzeptive_schranke_norm.py tests/unit/test_hoerproben_b3c4.py`
- Artefaktpfade: `scripts/hoersitzung.py`; `scripts/perzeptive_schranke.py`; `scripts/erstelle_hoerproben.py`; `scripts/hoer_entscheidung.py`; `tests/unit/test_hoersitzung.py`; `docs/guides/HOERSITZUNG.md`; `docs/guides/DECLIP_SIGNOFF_RUNBOOK.md`; `docs/guides/HOERBATCH_DECLIP_MUSHRA_W1.md`; `.github/WOHLKLANG_CLAIMS.md`; `docs/SOTA_HANDOVER.md`
- Risiko fuer P1/P2: Keines für Audio — kein Signalpfad, kein Flag und kein Gewicht geändert. Prozessrisiko: Bestehende ungebundene Hörpakete sind nicht mehr buchbar und müssen gebunden neu erzeugt werden (bewusst fail-closed).
- Risiko fuer Artefakte: Keines im Signal. Ein gebundenes Set verdrängt ein gleichnamiges Alt-Paket in der Sitzung (Warnung im Log); dessen WAVs bleiben unverändert auf der Platte.
- Bekannte Unsicherheiten: Die Tests mocken den Neurender; der echte Neurender gegen den Produktionsvertrag läuft erst beim Buchen mit `flag_freigabe.py`. „Fremdes Material“ ist auf Quelltitel-Ebene definiert (Quell-Hash), nicht auf Interpret- oder Genre-Ebene. Ein buchbarer Block bleibt ein Komponentenbeleg für die gehörten Paare — keine Gesamtketten- und keine Panelfreigabe; `--commit` verlangt weiterhin `--system-abnahme`.
- Rollback-Kriterium: Rücknahme, falls ein gültiger gebundener Block mit Gegenprobe fälschlich als nicht buchbar gilt oder ein ungebundener/fremdgebundener Block als buchbar durchgeht (Gegenbeispiel = Testfall).
- Entscheidung: umgesetzt — Spec an den bereits strengeren Code und an die korrigierte Hörsitzung angeglichen; keine Freigabe eines Flags.
- Maintainer Sign-off: Maintainer-Auftrag Michael Arnold (2026-12-14): „commit + push aller Änderungen … Weiter mit den entdeckten offenen Punkten“. Ein Hörpanel-, Flag- oder Release-Sign-off ist damit nicht verbunden.
- Datum: 2026-12-14
