"""D-K3-175: Quelltext-Ratchet der Kalibrierungs-Invariante 22 (Referenzkerne).

Die Invariante 22 in `scripts/horordnung_calibration.py` pinnt die gemeinsamen
physikalischen Messkerne auf ihre Referenzwerte (0-dBFS-Sinus = 100 dB SPL):
sone 1/4/16 bei 40/60/80 dB SPL, DIN-45692-Schärfe ≈ 1,0 acum, Rauigkeit
≈ 1,0 asper und Dauerinvarianz der Rauigkeit. Die Invariante läuft im
Pre-Commit nur bei backend/core-Änderungen — dieser Test pinnt sie
zusätzlich in CI (aurik-unit-smoke), damit sie weder entfernt noch
aufgeweicht werden kann, ohne dass ein Test rot wird.

Haus-Muster: Quelltext-Pins wie tests/normative/test_weltklasse_kette.py
(„Norm→Code-Instanz") bzw. tests/unit/test_performance_guard_budget_ledger.py
(„rein buchhalterisch per Quelltext-Pin"); mit Selbsttest, dass der Wächter
an synthetischen Verstößen auslöst.
"""

from __future__ import annotations

from pathlib import Path

_HARNESS = Path(__file__).resolve().parents[2] / "scripts" / "horordnung_calibration.py"

# Exakte Marker der Invariante 22 (Referenzkerne) inkl. Toleranzen.
_INV22_MARKERS: tuple[str, ...] = (
    "22) Referenzkerne (0-dBFS-Sinus=100 dB SPL)",
    "np.allclose(levels, [1.0, 4.0, 16.0], rtol=0.15)",
    "abs(sharpness - 1.0) < 0.1",
    "abs(asper - 1.0) < 0.15",
    "abs(repeated_asper - asper) < 0.02 * asper",
)

# Die Invariante muss die GEMEINSAMEN Messkerne messen, keine Eigenbauten.
_INV22_KERN_IMPORTS: tuple[str, ...] = (
    "from backend.core.dsp.zwicker_loudness import compute_loudness_sone",
    "from backend.core.dsp.zwicker_loudness import compute_sharpness_acum as iso_sharpness",
    "from backend.core.dsp.zwicker_metrics import compute_roughness_asper",
)


def _fehlende_marker(source: str) -> list[str]:
    """Liefert alle Invariante-22-Marker, die im Harness-Quelltext fehlen."""
    fehlend = [marker for marker in _INV22_MARKERS if marker not in source]
    fehlend += [import_ for import_ in _INV22_KERN_IMPORTS if import_ not in source]
    return fehlend


def test_invariante_22_referenzkerne_vollstaendig_im_harness() -> None:
    """Invariante 22 (Referenzkerne) ist mit allen Toleranzen im Harness verdrahtet."""
    source = _HARNESS.read_text(encoding="utf-8")
    fehlend = _fehlende_marker(source)
    assert not fehlend, f"Kalibrierungs-Invariante 22 unvollständig — fehlende Marker in {_HARNESS.name}: {fehlend}"


def test_invariante_22_waechter_loest_an_synthetischen_verstoessen_aus() -> None:
    """Selbsttest: der Ratchet schlägt an, wenn ein Marker fehlt oder abgeschwächt ist."""
    source = _HARNESS.read_text(encoding="utf-8")
    assert _fehlende_marker(source) == []

    entstellt = source.replace("abs(sharpness - 1.0) < 0.1", "abs(sharpness - 1.0) < 0.5")
    assert "abs(sharpness - 1.0) < 0.1" in _fehlende_marker(entstellt)

    entfernt = source.replace("22) Referenzkerne (0-dBFS-Sinus=100 dB SPL)", "22) Referenzkerne")
    assert "22) Referenzkerne (0-dBFS-Sinus=100 dB SPL)" in _fehlende_marker(entfernt)
