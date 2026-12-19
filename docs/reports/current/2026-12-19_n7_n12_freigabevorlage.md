# N7–N12 Norm-Vorschläge — Formale Freigabe-Vorlage (D-K3-153) — 2026-12-19

**Stand:** Die fachliche Vorlage liegt seit 2026-12-16 vor
(`docs/reports/current/2026-12-16_analyse_welle_b.md` §7): **alle sechs
Norm-Vorschläge N7–N12 sind zur Annahme empfohlen.** Einzig offener Schritt im
Register D-K3-153 ist die **Maintainer-Freigabe** als formaler Vollzug
(D-K3-153-Zeile: „Maintainer-Freigabe der N7–N12-Vorlage (kein Hören, formal)“).

## Übersicht

| Nr. | Vorschlag | Status heute | Empfehlung |
|---|---|---|---|
| N7 | Abnahme-Tiers (Commit deklariert Tier 0/1; Tier 1 braucht System-Abnahme-Zeile) | **Aktiv**: Hook `aurik-abnahme-tier` (commit-msg) blockt seit 2026-12-19 aktiv Commits ohne Deklaration | **Annahme** (Hook verifiziert wirkend) |
| N8 | Build-Identität (Belege an Build gebunden) | **Aktiv**: `beleg_identity.py` + Ratchet-Baseline 257 (Schema `aurik.beleg_build_inventar/1`) | **Annahme** |
| N9 | Worktree je Agent + getrackte Evidenz | **Aktiv**: AGENTS.md §3 Parallelbetrieb + getrackt-first im Wohlklang-Gate | **Annahme** |
| N10 | type-ignore-Politik (Ratchet ohne-Grund 3931 / misc 176) | **Aktiv**: Ratchet im Pre-Commit | **Annahme** |
| N11 | Bridge-Alles-Pfade (AST-Duplikat-Vergleich) | **Aktiv**: 34/34 Allowlist, Gate `test_bridge_single_definition.py` fail-closed im Unit-Smoke; Konsolidierung abgeschlossen (26 Re-Exports + 5 Trivial + 2 Tier-1-Unifikationen + 1 API-Migration) | **Annahme** |
| N12 | Doku-Zahlen + Test-Güte-Ratchet (tote Links) | **Aktiv**: Hook `aurik-doc-consistency` (Ratchet `aurik.doc_links/1`, Baseline 0) + Test-Güte-Ratchet 628 | **Annahme** |

Kein Rollback-Kandidat; N1–N6 sind separat in D-K4-13/D-K3-134/D-K3-152 gebucht
(N5 vorab umgesetzt).

## Formaler Vollzug

Mit der Freigabe wird D-K3-153 auf `geschlossen` gebucht (Annahme aller sechs
Vorschläge, Beleg diese Datei + `2026-12-16_analyse_welle_b.md` §7). Bei
teilweiser Ablehnung wird je abgelehntem Vorschlag ein begründeter
Ablehnungs-Eintrag gebucht.

**Maintainer-Freigabe:** ☑ angenommen (N7–N12) — vollzogen 2026-12-19 · ☐ abgelehnt/geändert (Begründung unten)

_Begründung/Änderungen: _________________________________________________________

_Freigegeben von: ____________________________ Datum: ____________
