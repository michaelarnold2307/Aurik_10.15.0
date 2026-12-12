# W2a — N7–N12-Konsolidierung (Tier-1-Rest), Ist-Stand 2026-12-12

**Rolle:** Security-Audit (read-only, Worker) + Manager-Umsetzung (Haupt-Checkout).

## Ist-Stand (Datei+Zeile)

- Register: D-K3-153 = `.github/SOTA_DEFICIT_REGISTER.md:405`; D-K3-151 = `:403`.
- N11-Gate/Allowlist: `tests/normative/test_bridge_single_definition.py` (`GEBUCHTE_DRIFT_PAARE`).
- Paar 1: `backend/api/bridge.py:984` vs. `backend/api/bridge_export.py:351` (GO/NO-GO + MTEF/TCG nur in bridge_export; MuQ-MOS-Zeuge nur in bridge.py); GUI-Drittfassung `Aurik10/ui/modern_window.py:326` (fail-safe-Stub); CLI-Aufruf `cli/aurik_cli.py:151`.
- Paar 2: `backend/api/bridge.py:601` vs. `backend/api/bridge_quality.py:170`.
- Analyse-Beleg: `docs/reports/current/2026-12-11_n11_abnahme_analyse_8_paare.md`.

## Umgesetzte Fixes (Manager, 2026-12-12)

1. **Paar 1 (Payload):** kanonisch in `bridge_export.py` — `muq_mos_witness`-Block (R2/WIT-M4, SOFT) in den Payload aufgenommen (nach `threshold_evidence`); `bridge.py` re-exportiert (`from .bridge_export import build_export_quality_gate_payload`); GUI-Stub unverändert (§0c-fail-safe).
2. **Paar 2 (Insights):** kanonisch in `bridge_quality.py` — der Kalibrierungs-/Quellen-Körper aus bridge.py übernommen; Lazy-Imports `_build_bridge_calibration_dict`, `_export_gate_kontext` (Zyklus-Schutz: bridge importiert bridge_quality), `normalize_pipeline_health_state` aus `.bridge_audio`; `bridge.py` re-exportiert über den bestehenden bridge_quality-Importblock.
3. **Allowlist geleert** (`GEBUCHTE_DRIFT_PAARE = frozenset()`).
4. **Drift-Gate-Test** `test_export_payload_includes_acoustic_validation_once`: Patch-Ziel auf die kanonische Quelle (`bridge_export.validate_export_quality`) umgestellt — Vertrag (genau ein Validator-Aufruf, Veto ⇒ passed=False + degraded) unverändert gepinnt.

## Testergebnisse

- `tests/normative/test_bridge_single_definition.py` + `test_canonical_contract_drift_gate.py` + `test_experience_propagation.py` + `test_sub_threshold_phases_e2e_wiring.py`: **50/50 grün**.
- Empirische Union-Prüfung: Payload enthält `muq_mos_witness` + `go_nogo` + `micro_temporal_envelope_fidelity` + `temporal_consistency` + `musiclover` + `user_confidence_summary` — keine fehlenden Keys.
- ruff clean (--fix auf den 5 geänderten Dateien).

## Register-Vorschlagszeilen (exakt)

Siehe Manager-Buchung in `.github/SOTA_DEFICIT_REGISTER.md` (D-K3-153 + D-K3-151, selber Commit wie die Allowlist-Leerung).
