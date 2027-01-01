"""Natürlichkeits-Guard (Wohlklang §G14, D-K3-197, 2026-12-31).

Prüft ob eine Reparatur die NATÜRLICHKEIT der Musik wahrt:
1. **Klangfarbe-Erhalt**: die spektrale Verteilung (Centroid/Band-Energie) darf
   sich nicht übermäßig ändern — eine Reparatur soll Defekte entfernen, nicht
   den musikalischen Charakter umfärben.
2. **Overprocessing-Schutz** (§G14): mehr Bearbeitung als nötig ist ein VERSTOSS,
   kein Optimum. Die Änderung muss minimal-invasiv sein.
3. **Natürlichkeit**: keine künstlichen Artefakte (über-restaurierte Klangflächen).

Der Guard ist report-only (keine Signal-Änderung, Tier 0/1): er bewertet
Eingang → Ausgang und meldet ein Verdict. Integration in die Reparatur-Kette
über `evaluate()` nach jeder Reparatur-Phase.

Nie der alleinige Ausschlag — die Hör-Instanz (§4/Hörordnung) entscheidet
letztlich; dieser Guard ist der maschinelle Früh-Indikator (Metriken sind
Zeugen, §G9).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field

import numpy as np

logger = logging.getLogger(__name__)

# Schwellen (kalibrierbar): maximale natürliche Änderung
# Kalibriert an realistischen Faellen (2026-12-31): minimale Reparatur ~0.05-0.15,
# Ueber-Restaurierung (Klangfarbe umgefaerbt) > 0.30.
_MAX_CENTROID_DRIFT = 0.22  # max. 22% Verschiebung des spektralen Schwerpunkts
_MAX_BAND_DRIFT_DB = 6.0  # max. 6 dB Aenderung je Band (log-Maß, sensitiv)
_MAX_KORRELATION_ABWEICHUNG = 0.15  # max. Abweichung der Wellenform-Struktur


@dataclass
class NatuerlichkeitsVerdict:
    """Bewertung ob eine Reparatur natürlich bleibt."""

    natuerlich: bool
    klangfarbe_drift: float
    ueberrestauriert: bool
    gruende: list[str] = field(default_factory=list)
    hinweis: str = ""


def _spektraler_schwerpunkt(audio: np.ndarray, sr: int) -> np.ndarray:
    """Spektraler Centroid je Zeitfenster (Klangfarbe-Maß)."""
    if audio.size == 0:
        return np.zeros(0, dtype=np.float64)
    fenster = max(256, int(sr * 0.02))  # 20 ms
    hop = fenster // 2
    freqs = np.fft.rfftfreq(fenster, 1.0 / sr)
    schwerpunkte = []
    for start in range(0, max(1, len(audio) - fenster + 1), hop):
        seg = audio[start : start + fenster]
        if len(seg) < fenster:
            break
        spektrum = np.abs(np.fft.rfft(seg * np.hanning(fenster)))
        gesamt = spektrum.sum()
        schwerpunkte.append(float((spektrum * freqs).sum() / gesamt) if gesamt > 1e-12 else 0.0)
    return np.asarray(schwerpunkte, dtype=np.float64)


def _band_energien(audio: np.ndarray, sr: int, baender: int = 6) -> np.ndarray:
    """Breitband-Energien (log-spaced) — Klangfarbe-Verteilung."""
    if audio.size == 0:
        return np.zeros(baender, dtype=np.float64)
    spektrum = np.abs(np.fft.rfft(audio)) ** 2
    freqs = np.fft.rfftfreq(len(audio), 1.0 / sr)
    kanten = np.geomspace(max(20.0, freqs[1] if len(freqs) > 1 else 20.0), max(freqs[-1], 40.0), baender + 1)
    energien = []
    for i in range(baender):
        maske = (freqs >= kanten[i]) & (freqs < kanten[i + 1])
        energien.append(10.0 * np.log10(float(spektrum[maske].sum()) + 1e-12))  # dB
    return np.asarray(energien, dtype=np.float64)


def bewerte_natuerlichkeit(
    eingang: np.ndarray,
    ausgang: np.ndarray,
    sr: int,
    material: str = "unbekannt",
) -> NatuerlichkeitsVerdict:
    """Prüft ob der Ausgang die Natürlichkeit des Eingangs wahrt.

    Minimal-invasiv = gut (nur Defekt entfernt). Große Klangfarben-Änderung =
    über-restauriert (§G14-Verstoß). Rückgabe: Verdict mit Begründung.
    """
    gruende: list[str] = []
    ueberrestauriert = False

    if eingang.size == 0 or ausgang.size == 0:
        return NatuerlichkeitsVerdict(
            natuerlich=True,
            klangfarbe_drift=0.0,
            ueberrestauriert=False,
            gruende=["leeres Signal — keine Bewertung moeglich"],
            hinweis="neutral",
        )

    # Ausrichtung (gleiche Länge für den Vergleich)
    n = min(len(eingang), len(ausgang))
    e = eingang[:n].astype(np.float64)
    a = ausgang[:n].astype(np.float64)

    # 1. Klangfarbe-Drift (spektraler Schwerpunkt)
    se = _spektraler_schwerpunkt(e, sr)
    sa = _spektraler_schwerpunkt(a, sr)
    if se.size > 0 and sa.size > 0 and se.mean() > 1e-6:
        drift = abs(sa.mean() - se.mean()) / se.mean()
    else:
        drift = 0.0

    if drift > _MAX_CENTROID_DRIFT:
        gruende.append(
            f"Klangfarbe-Drift {drift:.2%} > {_MAX_CENTROID_DRIFT:.0%} — Reparatur faerbt den Charakter um"
        )
        ueberrestauriert = True

    # 2. Band-Energie-Drift (Broadband-Klangfarbe)
    be = _band_energien(e, sr)
    ba = _band_energien(a, sr)
    band_drift_max = float(np.max(np.abs(ba - be)))  # dB-Differenz
    if band_drift_max > _MAX_BAND_DRIFT_DB:
        gruende.append(
            f"Band-Energie-Drift {band_drift_max:.1f} dB > {_MAX_BAND_DRIFT_DB:.0f} dB — spektrale Ueberformung"
        )
        ueberrestauriert = True

    # 3. Wellenform-Struktur (Korrelation — bleibt die musikalische Struktur?)
    if e.std() > 1e-9 and a.std() > 1e-9:
        korrelation = float(np.corrcoef(e, a)[0, 1])
        abweichung = abs(1.0 - korrelation)
        if abweichung > _MAX_KORRELATION_ABWEICHUNG:
            gruende.append(
                f"Struktur-Abweichung {abweichung:.2%} (Korrelation {korrelation:.3f}) — "
                "musikalische Identitaet veraendert"
            )
            ueberrestauriert = True

    natuerlich = not ueberrestauriert
    hinweis = (
        "natuerlich (minimal-invasiv)"
        if natuerlich
        else "ueber-restauriert (§G14: mehr Bearbeitung als noetig)"
    )
    return NatuerlichkeitsVerdict(
        natuerlich=natuerlich,
        klangfarbe_drift=float(drift),
        ueberrestauriert=ueberrestauriert,
        gruende=gruende,
        hinweis=hinweis,
    )


class NatuerlichkeitsGuard:
    """Guard-Objekt (Muster DoNoHarmGuardian): capture_input + evaluate."""

    def __init__(self, material: str = "unbekannt") -> None:
        self._material = material
        self._eingang: np.ndarray | None = None
        self._sr: int = 48000

    def capture_input(self, audio: np.ndarray, sr: int) -> None:
        """Eingang vor der Reparatur merken."""
        self._eingang = np.asarray(audio, dtype=np.float64).copy()
        self._sr = int(sr)

    def evaluate(self, ausgang: np.ndarray) -> NatuerlichkeitsVerdict:
        """Bewertet ob der Ausgang natürlich ist (gegen den gemerkten Eingang)."""
        if self._eingang is None:
            return NatuerlichkeitsVerdict(
                natuerlich=True,
                klangfarbe_drift=0.0,
                ueberrestauriert=False,
                gruende=["kein Eingang erfasst — keine Bewertung"],
                hinweis="neutral",
            )
        verdict = bewerte_natuerlichkeit(self._eingang, ausgang, self._sr, self._material)
        if not verdict.natuerlich:
            logger.info(
                "Natuerlichkeits-Guard %s: %s (%s)",
                self._material,
                verdict.hinweis,
                "; ".join(verdict.gruende),
            )
        return verdict
