"""FAD-Gate-Vertragstest. Spec 07 §7.8.

Status 2026-12-25: Es gibt KEINE FAD-Implementierung im Repo (kein
Frechet-Audio-Distance-Modul, keine Referenz-Embeddings). Der frühere Test
war eine Attrappe (``skipif(True, ...)`` + handgesetzter ``fad_value = 0.15``)
und maskierte damit ein fehlendes Produktmerkmal — Befund Skripte-CLI-GUI B16,
gebucht als Defizit D-K4-20.

Der Test überspringt jetzt ehrlich, solange ``backend.core.metrics.fad`` mit
``compute_fad`` fehlt, und wird automatisch aktiv, sobald die Implementierung
existiert (dann prüft er echte Embedding-Shape, Schwellwert und
Referenz-Konsistenz statt simulierter Werte).
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.heavy

# Pfad-Check statt import: das Elternpaket backend.core.metrics existiert ggf. nicht.
_HAS_FAD = (Path(__file__).resolve().parents[2] / "backend" / "core" / "metrics" / "fad.py").exists()


@pytest.mark.skipif(
    not _HAS_FAD,
    reason="FAD-Implementierung fehlt (Defizit D-K4-20) — Test wird aktiv, "
    "sobald backend.core.metrics.fad.compute_fad existiert.",
)
class TestFADGate:
    """FAD-Gate: Vergleicht Aurik-Ausgabe mit Referenz via Frechet Audio Distance."""

    def test_fad_embedding_shape(self):
        """FAD-Embedding muss korrekte Shape haben (echte Implementierung)."""
        from backend.core.metrics.fad import compute_embedding

        embedding = compute_embedding(_silent_audio())
        assert embedding.ndim == 2
        assert embedding.shape[0] == 1

    def test_fad_threshold(self):
        """FAD-Wert muss unter dem Spec-07-Schwellwert bleiben (echte Referenz)."""
        from backend.core.metrics.fad import compute_fad

        fad_value = compute_fad(_silent_audio())
        assert fad_value < 0.30, f"FAD {fad_value} exceeds threshold 0.30"

    def test_fad_reference_consistency(self):
        """Identische Eingabe gegen die Referenz muss reproduzierbar sein."""
        from backend.core.metrics.fad import compute_fad

        a = compute_fad(_silent_audio())
        b = compute_fad(_silent_audio())
        assert a == pytest.approx(b, rel=1e-4)


def _silent_audio():
    import numpy as np

    return np.zeros((48000,), dtype=np.float32)
