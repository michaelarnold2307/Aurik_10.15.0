"""Vertragstests `_eval_chunked` in `train_witness_kopf.py` (CUDA-OOM-Fix 2026-12-26).

Befund: Der resize_linear_skip_v2-Kopf hält im Vorwärtsweg große Feature-Maps;
der Gesamtstapel großer Klassen (clicks ≈ 1970 Regionen) sprengte 24 GiB VRAM
(Allokation 8,18 GiB scheiterte, Kette-3-Befund 2026-12-25). Fix: Stapel-Forward
in Chunks im eval-Modus — ergebnisgleich, weil die Batches ohne
Statistik-Kopplung sind (BatchNorm auf Running-Statistiken im eval-Modus).

Pin: Chunking darf das Ergebnis gegenüber dem Gesamtstapel-Forward nicht
ändern (eval-Modus, no_grad) — sonst wäre die Modellauswahl im Training
geräte-/speicherabhängig (Verstoß gegen §G5 (GEBOTE.md)).
"""

import torch

from scripts.train_witness_kopf import WitnessKopf, _eval_chunked


def _modell() -> torch.nn.Module:
    m = WitnessKopf(hidden=8, stufen=2, arch="resize_linear_skip_v2")
    m.eval()
    return m


def test_chunked_ist_bitgleich_zum_gesamtstapel():
    """Chunks (32) liefern im eval/no_grad exakt das Gesamtstapel-Ergebnis."""
    torch.manual_seed(42)
    model = _modell()
    x = torch.randn(77, 1, 1024)  # 77 > 2 × 32 ⇒ mindestens 3 Chunks
    with torch.no_grad():
        gesamt = model(x)
        chunked = _eval_chunked(model, x, chunk=32)
    assert torch.equal(gesamt, chunked)
    assert chunked.shape == (77, 1, 1024)


def test_chunked_mit_stapel_kleiner_chunk():
    """Stapel ≤ chunk ⇒ ein einziger Chunk, unveränderte Form."""
    torch.manual_seed(7)
    model = _modell()
    x = torch.randn(5, 1, 512)
    with torch.no_grad():
        out = _eval_chunked(model, x, chunk=32)
    assert out.shape == (5, 1, 512)


def test_chunked_mit_leerem_stapel():
    """Leerer Stapel bleibt leer (kein cat-Fehler)."""
    model = _modell()
    x = torch.zeros(0, 1, 512)
    out = _eval_chunked(model, x)
    assert out.shape == (0, 1, 512)


def test_chunked_grenze_teilbar():
    """Stapel exakt teilbar durch chunk (64 = 2 × 32) bleibt bitgleich."""
    torch.manual_seed(123)
    model = _modell()
    x = torch.randn(64, 1, 768)
    with torch.no_grad():
        gesamt = model(x)
        chunked = _eval_chunked(model, x, chunk=32)
    assert torch.equal(gesamt, chunked)
