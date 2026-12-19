"""scripts/erstelle_witness_kopf_hoerproben.py — §4-Hörproben für die Witness-Kopf-Kanäle.

D-K3-95-Folge (2026-11-15), Produktions-Parität-Neubau (2026-11-28). Erzeugt
deterministische A/B-Proben-Paare für die Hör-Instanz (§4-Verfahren):
A = voller Schadens-Song MIT musikalischem Kontext (unverändert),
B = derselbe Song, wobei die Defekt-Region durch den gate-bestandenen
Witness-Kopf (Produktions-DSP-Modul, Trigger-Maske + Never-worsen) ersetzt ist.

Befund 28.11. (drei Runden der Hör-Instanz): die Vorgänger-Versionen waren
nicht hörbar — (a) nackte 0,1-s-Regionen ohne Kontext, (b) 1-s-Fenster, deren
reparierte Seite nach Pegel-Ausgleich zum immergleichen Verstärkungs-Rauschen
wurde, (c) Voll-Song-Anwendung ohne Trigger (Module feuern nur auf detektierten
Regionen). Diese Fassung baut das Fenster aus dem VOLLEN Song um die
Manifest-Region (start/end-Offsets) und wendet das Modul nur auf das 1-s-
Regions-Fenster an — exakt die Produktions-Semantik (gefensterte Anwendung).

Verblindet über manifest.jsonl (Zuordnung A/B → Kondition, Seed 42) — die
Hör-Instanz sieht nur die Nummern. Pegel-Ausgleich beider Seiten auf Ziel-RMS
0,15 mit Peak-Deckel 0,95 (Hörordnung §7 (hoerordnung.instructions.md):
Lautheit entscheidet nicht). CPU-only, Seed 42 (§G5 (copilot-instructions.md)),
kein Flag-Flip, keine Verdrahtung berührt.

Befund 2026-12-07 (D-K3-151): Die Voll-Song-Quellen der k398-Regionen fehlten
damals — VOLL_SONG_BASE enthielt nur 10-s-Schadens-Fenster. Seit 2026-12-13
liegen die Voll-Songs (186–514 s) wieder dort; der Ausschnitt-Modus mit
deterministischer Trigger-Suche (Mitte zuerst, dann aufsteigend, §V6-warning)
bleibt Fallback für Einträge, deren Offsets außerhalb der Quelle liegen.

Lade-Befund 2026-12-14 (D-K3-180): Bis dahin machte ``_lade_mono`` aus jeder
PCM_16-Quelle ein Rechtecksignal (float32-Cast vor der int16-Skalierung, dann
``clip(±1)``). Alle mit dieser Fassung erzeugten Haupt-Blöcke sind ungültig;
``scripts/pruefe_stimuli_gesundheit.py`` erkennt die Signatur.
"""

from __future__ import annotations

import argparse
import collections
import json
import logging
import subprocess
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parent.parent


def _code_rev() -> str:
    """Git-HEAD des Renders (fail-closed 'unbekannt', §V6 (copilot-instructions.md))."""
    try:
        return (
            subprocess.run(
                ["git", "rev-parse", "HEAD"], cwd=_ROOT, capture_output=True, text=True, check=False
            ).stdout.strip()
            or "unbekannt"
        )
    except Exception:  # pylint: disable=broad-except
        return "unbekannt"


def _aurik_version() -> str:
    """Aurik-Version des Renders (fail-closed 'unbekannt', §V6 (copilot-instructions.md))."""
    try:
        from backend.core.version import AURIK_VERSION  # pylint: disable=import-outside-toplevel

        return str(AURIK_VERSION)
    except Exception:  # pylint: disable=broad-except
        return "unbekannt"


if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from backend.core.dsp.witness_kopf_clicks import witness_kopf_clicks
from backend.core.dsp.witness_kopf_compression import witness_kopf_compression_artifacts
from backend.core.dsp.witness_kopf_dropout_head import witness_kopf_dropout_head_contact
from backend.core.dsp.witness_kopf_dropout_oxide import witness_kopf_dropout_oxide
from backend.core.dsp.witness_kopf_dropouts import witness_kopf_dropouts
from backend.core.dsp.witness_kopf_dynamic_compression import witness_kopf_dynamic_compression_excess
from backend.core.dsp.witness_kopf_groove_echo import witness_kopf_groove_echo
from backend.core.dsp.witness_kopf_hum import witness_kopf_hum
from backend.core.dsp.witness_kopf_jitter import witness_kopf_jitter_artifacts
from backend.core.dsp.witness_kopf_phase_rotation import witness_kopf_phase_rotation
from backend.core.dsp.witness_kopf_sibilance import witness_kopf_sibilance
from backend.core.dsp.witness_kopf_sticky_shed import witness_kopf_sticky_shed_residue
from backend.core.dsp.witness_kopf_tape_head import witness_kopf_tape_head_level_dip
from backend.core.dsp.witness_kopf_tape_head_clog import witness_kopf_tape_head_clog
from backend.core.dsp.witness_kopf_tape_splice_artifact import witness_kopf_tape_splice_artifact
from backend.core.dsp.witness_kopf_transport_bump import witness_kopf_transport_bump
from backend.core.dsp.witness_kopf_wow import witness_kopf_wow

MANIFEST = _ROOT / "data" / "klassen_paare" / "manifest.jsonl"
AUSGANG_BASE = _ROOT / "study_stimuli" / "hoerproben" / "witness_kopf"
# Voll-Song-Quellen der k398-Witness-Regionen (48 kHz; seit 2026-12-13 wieder
# vollständig, daneben 10-s-``_restauriert``-Fenster).
VOLL_SONG_BASE = Path.home() / "Musik" / "schadens_proben_k398"
# Rezept-Schaden für Kanäle, deren Witness-Modul auf clipping/kassette nicht
# triggert (D-K3-151-Folge 2026-12-07): zusätzliche 10-s-Schadens-Fenster aus
# `scripts/erstelle_schadens_proben.py --nur-schaden`.
RECEPT_BASE = Path.home() / "Musik" / "schadens_proben_k398_rezepte"
REZEPT_SUCHE: dict[str, tuple[str, ...]] = {
    "transport_bump": ("verzerrung", "kammfilter", "kassette", "vinyl", "dropout"),
    "tape_head_level_dip": ("amp_drift", "kassette", "vinyl"),
    "dropout_head_contact": ("dropout", "vinyl", "kassette"),
    "dropouts": ("dropout", "vinyl", "kassette"),
    "dropout_oxide": ("dropout", "vinyl", "kassette"),
    "tape_splice_artifact": ("dropout", "clicks", "kassette"),
}
SR = 44100
SR_QUELLE = 48000
SEED = 42
# /2 (2026-12-16): Checkpoint-Identität (SHA-256 von Kopf + Witness) je Klasse
# und Manifest-Zeile — ohne sie ist nach einem Re-Training nicht nachweisbar,
# welches Modell eine Probe erzeugt hat (Hörordnung §8d (hoerordnung.instructions.md)).
SCHEMA = "aurik.hoerproben_witness_kopf/2"
ZIEL_RMS = 0.15
PEAK_DECKEL = 0.95
KONTEXT_S = 2.5  # Sekunden Kontext je Seite um die Region (→ ~5-s-Fenster)
CROSSFADE_S = 0.010  # 10-ms-Linear-Crossfade an den Splice-Kanten

# Verwerfungs-Gründe je Klasse (§G8 (copilot-instructions.md), Befund 2026-12-16:
# sechs Klassen mit 0 Paaren ohne Begründung im Beleg). Die 17 Kopfmodule
# protokollieren den Grund einheitlich auf INFO; der Zähler ordnet ihn zu.
_KOPF_GRUENDE: tuple[tuple[str, str], ...] = (
    ("Kontext-Sperre", "kontext_sperre"),
    ("kein Schaden detektiert", "kein_trigger"),
    ("Energie-Plausibilit", "pegel_loch_guard"),
    ("Kandidat abgelehnt", "never_worsen"),
    ("Ersatzpfad", "ersatzpfad"),
)


class KopfGrundZaehler(logging.Handler):
    """Zählt die Ablehnungs-Gründe der Witness-Kopfmodule (Logger ``backend.core.dsp``)."""

    def __init__(self) -> None:
        super().__init__(level=logging.INFO)
        self.zaehler: collections.Counter[str] = collections.Counter()

    def emit(self, record: logging.LogRecord) -> None:
        if not record.name.startswith("backend.core.dsp.witness_kopf"):
            return
        text = record.getMessage()
        for muster, grund in _KOPF_GRUENDE:
            if muster in text:
                self.zaehler[grund] += 1
                return
        self.zaehler["sonstige_meldung"] += 1


KANAELE = frozenset(
    {
        "groove_echo",
        "tape_head_level_dip",
        "clicks",
        "compression_artifacts",
        "tape_head_clog",
        "phase_rotation",
        "sibilance",
        "transport_bump",
        "hum",
        "wow",
        "sticky_shed_residue",
        "dynamic_compression_excess",
        "dropouts",
        "dropout_oxide",
        "dropout_head_contact",
        "tape_splice_artifact",
        "jitter_artifacts",
    }
)

_LADE_FUNKTIONEN: dict[str, Callable] = {
    "clicks": witness_kopf_clicks,
    "compression_artifacts": witness_kopf_compression_artifacts,
    "dropout_head_contact": witness_kopf_dropout_head_contact,
    "dropout_oxide": witness_kopf_dropout_oxide,
    "dropouts": witness_kopf_dropouts,
    "dynamic_compression_excess": witness_kopf_dynamic_compression_excess,
    "groove_echo": witness_kopf_groove_echo,
    "hum": witness_kopf_hum,
    "jitter_artifacts": witness_kopf_jitter_artifacts,
    "phase_rotation": witness_kopf_phase_rotation,
    "sibilance": witness_kopf_sibilance,
    "sticky_shed_residue": witness_kopf_sticky_shed_residue,
    "tape_head_level_dip": witness_kopf_tape_head_level_dip,
    "tape_head_clog": witness_kopf_tape_head_clog,
    "tape_splice_artifact": witness_kopf_tape_splice_artifact,
    "transport_bump": witness_kopf_transport_bump,
    "wow": witness_kopf_wow,
}


def _parse_klassen(wert: str) -> list[str]:
    klassen = [k.strip() for k in wert.split(",") if k.strip()]
    unbekannt = [k for k in klassen if k not in KANAELE]
    if unbekannt:
        raise argparse.ArgumentTypeError(f"Unbekannte Klassen: {', '.join(unbekannt)}")
    doppelt = sorted({k for k in klassen if klassen.count(k) > 1})
    if doppelt:
        # Doppelte Klassen würden denselben Block zweimal rendern und das
        # Manifest der ersten Runde still überschreiben.
        raise argparse.ArgumentTypeError(f"Doppelte Klassen: {', '.join(doppelt)}")
    return klassen


def _lade_funktion(klasse: str) -> Callable:
    fun = _LADE_FUNKTIONEN.get(klasse)
    if fun is None:
        raise argparse.ArgumentTypeError(f"Keine Lade-Funktion für {klasse}")
    return fun


def _lade_mono(pfad: str) -> np.ndarray:
    """Mono-float32 einer WAV-Quelle bei ``SR_QUELLE`` (48 kHz).

    Lade-Befund 2026-12-14 (D-K3-180): Die Vorgänger-Fassung castete die
    int16-Samples VOR der dtype-Prüfung nach float32 — die Skalierung griff
    nie, ``clip(±1)`` machte aus Musik ein Rechtecksignal (PCM_16-Quelle:
    99,7 % der Samples auf ±1, RMS 0,999 statt 0,087), und 44,1-kHz-Quellen
    wurden als 48 kHz behandelt (Tonhöhe/Tempo −8,8 %). libsndfile skaliert
    jeden PCM-Subtyp korrekt nach [−1, 1); es wird nicht geclippt, die echte
    Quellrate wird auf ``SR_QUELLE`` umgerechnet.
    """
    import soundfile as sf  # pylint: disable=import-outside-toplevel

    daten, sr = sf.read(str(pfad), dtype="float32", always_2d=True)
    mono = np.asarray(daten, dtype=np.float64).mean(axis=1)
    if int(sr) != SR_QUELLE:
        teiler = int(np.gcd(SR_QUELLE, int(sr)))
        mono = resample_poly(mono, SR_QUELLE // teiler, int(sr) // teiler)
    return np.asarray(mono, dtype=np.float32)


def _lade_quelle(pfad: Path | str) -> np.ndarray:
    """Mono-float32 einer beliebigen WAV-Quelle bei der Modul-Rate ``SR``."""
    x48 = _lade_mono(str(pfad))
    return np.asarray(resample_poly(x48.astype(np.float64), SR, SR_QUELLE), dtype=np.float32)


def _schreibe_wav(pfad: Path, x: np.ndarray) -> None:
    """16-bit-Hörprobe mit noise-geformtem TPDF-Dither (§V5 (copilot-instructions.md)).

    Seed aus dem Audio-Hash (§G5 (copilot-instructions.md)): gleiche Probe ⇒ gleiche Bytes.
    """
    from backend.core.dsp.powr_dither import quantize_to_int  # pylint: disable=import-outside-toplevel

    wavfile.write(str(pfad), SR, quantize_to_int(np.asarray(x, dtype=np.float32), 16, SR))


def gemeinsamer_pegel(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """EIN Gain, vom Bestand A abgeleitet, für beide Seiten (Hörordnung §7 (hoerordnung.instructions.md)).

    Ziel-RMS 0,15 mit Peak-Deckel 0,95 auf A. Getrennte Gains je Seite
    (Befund 2026-12-16, Gegenprobe) heben ein Pegel-Loch der Reparatur auf
    Ganzfenster-Ebene wieder an und verschieben den Ruhepegel des Kontexts —
    der Vergleich hört dann einen Skalen-Unterschied statt der Reparatur.
    """
    r_a = float(np.sqrt(np.mean(np.asarray(a, dtype=np.float64) ** 2)) + 1e-12)
    pk = max(float(np.max(np.abs(a))), float(np.max(np.abs(b)))) + 1e-12
    g = min(ZIEL_RMS / r_a, PEAK_DECKEL / pk) if r_a > 1e-9 else 1.0
    return (np.asarray(a, dtype=np.float32) * np.float32(g), np.asarray(b, dtype=np.float32) * np.float32(g))


def _sha256(pfad: Path) -> str:
    import hashlib  # pylint: disable=import-outside-toplevel

    h = hashlib.sha256()
    with pfad.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def checkpoint_identitaet(klasse: str) -> dict[str, str]:
    """SHA-256 von Kopf- und Witness-Checkpoint des Produktions-Moduls der Klasse.

    Fehlt eine Datei, steht ``"fehlt"`` (fail-closed, §V6 (copilot-instructions.md)):
    das Modul läuft dann im Ersatzpfad und die Probe belegt nicht den Kanal.
    """
    modul = sys.modules[_lade_funktion(klasse).__module__]
    ident: dict[str, str] = {}
    for schluessel, attr in (("kopf_sha256", "_KOPF_CKPT"), ("witness_sha256", "_WITNESS_CKPT")):
        pfad = getattr(modul, attr, None)
        ident[schluessel] = _sha256(Path(pfad)) if pfad is not None and Path(pfad).is_file() else "fehlt"
    return ident


def entferne_verwaiste_proben(ziel: Path, zeilen: list[dict]) -> list[str]:
    """Löscht ``probeNN_[ab].wav`` im Klassen-Ordner, die das neue Manifest nicht nennt.

    Ein Neu-Render mit weniger Paaren ließ bisher alte WAVs liegen — sie sahen
    aus wie gültige Proben, gehörten aber zu einem anderen Modell-/Guard-Stand.
    """
    behalten = {Path(z[s]).name for z in zeilen for s in ("a", "b")}
    entfernt = []
    for pfad in sorted(ziel.glob("probe*_[ab].wav")):
        if pfad.name not in behalten:
            pfad.unlink()
            entfernt.append(pfad.name)
    if entfernt:
        logger.info("Verwaiste Proben entfernt (%s): %s", ziel.name, ", ".join(entfernt))
    return entfernt


def _splice(basis: np.ndarray, ersatz: np.ndarray, von: int, fade_n: int) -> np.ndarray:
    """Ersetzt basis[von:von+len(ersatz)] durch ersatz mit Linear-Crossfade."""
    out = basis.copy()
    n = min(len(ersatz), len(basis) - von)
    if n <= 0:
        return out
    fade_n = max(0, min(fade_n, n // 2))
    seg = ersatz[:n].astype(np.float32)
    if fade_n > 0:
        rampe = np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        seg[:fade_n] = seg[:fade_n] * rampe + basis[von : von + fade_n] * (1.0 - rampe)
        seg[-fade_n:] = seg[-fade_n:] * rampe[::-1] + basis[von + n - fade_n : von + n] * (1.0 - rampe[::-1])
    out[von : von + n] = seg
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--klassen",
        type=_parse_klassen,
        default=["groove_echo", "tape_head_level_dip"],
        help="Komma-Liste",
    )
    ap.add_argument("--paare", type=int, default=6, help="A/B-Paare je Klasse")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument(
        "--ausgang",
        type=Path,
        default=AUSGANG_BASE,
        help="Zielwurzel der Klassen-Ordner (Trockenlauf: eigenes Verzeichnis unter dem Repo)",
    )
    ap.add_argument("--beleg", type=Path, default=None, help="Beleg-JSON (Default: docs/reports/current/<Datum>_…)")
    args = ap.parse_args(argv)
    ausgang = args.ausgang.resolve()
    # Konsole wie Pythons lastResort (WARNING, nur Nachricht) — der Zähler-Handler
    # unten würde den lastResort sonst für ``backend.core.dsp`` abschalten.
    # §V6 (copilot-instructions.md): Warnungen der Kopfmodule bleiben sichtbar.
    _root = logging.getLogger()
    if not _root.handlers:
        _konsole = logging.StreamHandler()
        _konsole.setLevel(logging.WARNING)
        _konsole.setFormatter(logging.Formatter("%(message)s"))
        _root.addHandler(_konsole)
    _dsp_logger = logging.getLogger("backend.core.dsp")
    _dsp_level_vorher = _dsp_logger.level
    kopf_zaehler = KopfGrundZaehler()
    _dsp_logger.addHandler(kopf_zaehler)
    _dsp_logger.setLevel(logging.INFO)
    try:
        return _erzeuge(args, ausgang, kopf_zaehler)
    finally:
        _dsp_logger.removeHandler(kopf_zaehler)
        _dsp_logger.setLevel(_dsp_level_vorher)


def _erzeuge(args: argparse.Namespace, ausgang: Path, kopf_zaehler: KopfGrundZaehler) -> int:

    eintraege: dict[str, list[dict]] = {}
    for line in MANIFEST.open(encoding="utf-8"):
        d = json.loads(line)
        eintraege.setdefault(d["klasse"], []).append(d)

    gesamt = {
        "schema": SCHEMA,
        "datum": date.today().isoformat(),
        "seed": args.seed,
        "paare_je_klasse": args.paare,
        "code_rev": _code_rev(),
        "aurik_version": _aurik_version(),
        "klassen": {},
    }
    for klasse in args.klassen:
        f = _lade_funktion(klasse)
        ckpt = checkpoint_identitaet(klasse)
        regionen = [e for e in eintraege.get(klasse, []) if Path(e["schaden"]).is_file()]
        rng = np.random.default_rng(args.seed)
        kandidaten = [regionen[i] for i in rng.permutation(len(regionen))]
        ziel = ausgang / klasse
        ziel.mkdir(parents=True, exist_ok=True)
        zeilen = []
        # Ein Paar je (Titel, Rezept)-Kombination: echter Musik-Kontext.
        # Befund 2026-12-14: tape_head_level_dip hat nur 4 Kombinationen im
        # Manifest — n=4 < 6 wäre nie entscheidbar. Zweit-Paar je Kombination
        # erlaubt (andere Region = anderer Dip und anderer Kontext; Offsets
        # werden im Manifest belegt).
        gesehen: dict[tuple[str, str], int] = {}
        ausgang_kand: collections.Counter[str] = collections.Counter()
        suchfenster: collections.Counter[str] = collections.Counter()
        kopf_zaehler.zaehler.clear()
        for e in kandidaten:
            if len(zeilen) >= args.paare:
                break
            schluessel = (str(e["titel"]), str(e["rezept"]))
            if gesehen.get(schluessel, 0) >= 2:
                ausgang_kand["kombination_ausgeschoepft"] += 1
                continue
            voll_pfad = VOLL_SONG_BASE / f"{e['titel']} ({e['rezept']}).wav"
            if not voll_pfad.is_file():
                ausgang_kand["voll_song_fehlt"] += 1
                continue
            try:
                x48 = _lade_mono(str(voll_pfad))
            except Exception as _voll_exc:
                logger.warning("VOLL_SONG-Lader fehlgeschlagen fuer %s: %s — ueberspringe Paar", voll_pfad, _voll_exc)
                ausgang_kand["voll_song_ladefehler"] += 1
                continue
            # 48 kHz → Modul-Rate; Offsets mitskalieren.
            x = np.asarray(resample_poly(x48.astype(np.float64), SR, SR_QUELLE), dtype=np.float32)
            skala = float(SR) / float(SR_QUELLE)
            start = int(round(int(e["start"]) * skala))
            end = int(round(int(e["end"]) * skala))
            if 0 < start < end <= len(x):
                s0 = max(0, start - int(KONTEXT_S * SR))
                s1 = min(len(x), end + int(KONTEXT_S * SR))
                if s1 - s0 < 2 * SR:
                    ausgang_kand["kontext_zu_kurz"] += 1
                    continue
                fenster = x[s0:s1]
                # Training-Parität (§G5 (copilot-instructions.md), Befund 2026-11-15):
                # der Witness sieht im Training die kurze k398-Region mit Nullen auf
                # 1 s gepaddet — die Produktion muss das DETEKTIERTE Regionen-Fenster
                # (start..end) ebenso padden, NICHT ein mittelpunkt-zentriertes 1-s-Fenster
                # (sonst andere Repräsentation ⇒ P≈0).
                _rs = max(0, int(start))
                _re = min(len(x), int(end))
                if _re - _rs < 1:
                    ausgang_kand["region_leer"] += 1
                    continue
                _reg_len = _re - _rs
                von = _rs - s0
                _defekt_quelle = "voll_song"
                region = x[_rs:_re]
                if len(region) < SR:
                    region = np.pad(region, (0, SR - len(region)))
                region = np.asarray(region[:SR], dtype=np.float32)
                repariert = f(region, SR)
                if repariert is None:
                    # Datenbefund 2026-12-14 (docs/reports/current/
                    # 2026-12-14_tape_head_hoerproben_datenbefund.md): die
                    # Voll-Songs tragen die Klassen-Defekte an den Manifest-
                    # Offsets nicht (Detektor P≈0; Korrelation Region-Datei vs.
                    # Song-Ausschnitt 0,03). Splice-Verfahren: die Region-DATEI
                    # ist der Detektor-validierte Original-Defekt (P≈1) — sie
                    # wird in den Musikkontext eingesetzt (A) und dann durch den
                    # Witness repariert (B). §V6 (copilot-instructions.md):
                    # Übergang mit warning + Begründung.
                    _rd_pfad = Path(e["schaden"])
                    if not _rd_pfad.is_file():
                        ausgang_kand["region_datei_fehlt"] += 1
                        continue
                    try:
                        _rd = _lade_quelle(_rd_pfad)
                    except Exception as _rd_exc:
                        logger.warning(
                            "Region-Datei %s nicht ladbar (%s) — Kandidat übersprungen",
                            _rd_pfad,
                            _rd_exc,
                        )
                        ausgang_kand["region_datei_ladefehler"] += 1
                        continue
                    _rd = np.asarray(_rd, dtype=np.float32).reshape(-1)
                    if len(_rd) != _reg_len:
                        _rd = _rd[:_reg_len] if len(_rd) > _reg_len else np.pad(_rd, (0, _reg_len - len(_rd)))
                    logger.warning(
                        "Voll-Song-Region %d..%d ohne Detektor-Trigger — Splice der "
                        "Region-Datei %s in den Kontext (Datenbefund 2026-12-14).",
                        _rs,
                        _re,
                        _rd_pfad.name,
                    )
                    fenster = _splice(fenster, _rd, von, int(CROSSFADE_S * SR))
                    region = _rd
                    if len(region) < SR:
                        region = np.pad(region, (0, SR - len(region)))
                    region = np.asarray(region[:SR], dtype=np.float32)
                    _defekt_quelle = "region_datei_splice"
                    repariert = f(region, SR)
                    if repariert is None:
                        # Trigger ohne Gewinn/Never-worsen ⇒ nur WIRKSAME Paare.
                        ausgang_kand["kopf_ohne_ergebnis"] += 1
                        continue
                repariert = np.asarray(repariert, dtype=np.float32).reshape(-1)[:SR]
                # Qualitäts-Filter (Befund 2026-12-13, tape_head-Validierung):
                # nur der REGIONEN-Anteil zählt — Pad-Änderungen am 1-s-Polster
                # erzeugen sonst A=B-Duds (max|delta| auf der Region bleibt
                # Pflicht).
                _delta = np.abs(repariert[:_reg_len] - region[:_reg_len])
                if float(_delta.max()) < 1e-4:
                    ausgang_kand["a_gleich_b"] += 1
                    continue
                # Splice: nur der Regionen-Anteil (ohne Trainings-Pad) ersetzt das
                # Regionen-Fenster im Kontext (10-ms-Crossfade).
                b = _splice(fenster, repariert[:_reg_len], von, int(CROSSFADE_S * SR))
                # Lokalitäts-Guard auf dem KONTEXT (Befund 2026-12-15, wow):
                # eine Warp-/Dip-Reparatur darf die ganze DEFEKT-Region
                # umschreiben (wow-Regionen sind ~1,6 s lang) — chirurgisch ist
                # der Eingriff, solange er den 5-s-Kontext nicht überwiegend
                # ändert. > 50 % Kontext-Änderung = Voll-Umschreibung ⇒ verwerfen.
                _delta_kontext = np.abs(b - fenster)
                if float(np.mean(_delta_kontext > 1e-4)) > 0.5:
                    ausgang_kand["kontext_umschreibung"] += 1
                    continue
            else:
                # Fallback (2026-12-07, D-K3-151): Manifest-Offsets liegen
                # außerhalb der Quelle (Quelle kürzer als die Region, z. B. ein
                # 10-s-Schadens-Fenster). Ausschnitt-Modus: der
                # 10-s-Ausschnitt IST der Schadens-Kontext (A); das Witness-Modul
                # wird deterministisch auf 1-s-Fenstern gesucht (Mitte zuerst,
                # dann aufsteigend), gespleißt wird an der ersten Trigger-Position.
                # §V6 (copilot-instructions.md): Fallback mit warning + Begründung.
                logger.warning(
                    "Voll-Song-Fenster %d..%d liegt ausserhalb der Quelle %s (%d Samples): "
                    "Ausschnitt-Modus mit Trigger-Suche (D-K3-151)",
                    start,
                    end,
                    voll_pfad.name,
                    len(x),
                )
                suchfenster["eintritte"] += 1
                # Quellen-Reihenfolge deterministisch: zuerst der direkte
                # 10-s-Ausschnitt des Manifest-Eintrags, dann die Rezept-Fenster
                # der Klasse (REZEPT_SUCHE). Erste Quelle mit Trigger liefert das
                # Paar; A = diese Quelle (Schadens-Kontext), B = Witness-Reparatur
                # an der Trigger-Position (10-ms-Crossfade).
                quellen: list[tuple[str, np.ndarray]] = [(voll_pfad.name, x)]
                for rezept in REZEPT_SUCHE.get(klasse, ()):
                    alt = RECEPT_BASE / f"{e['titel']} ({rezept}).wav"
                    if not alt.is_file():
                        suchfenster["rezept_quelle_fehlt"] += 1
                        continue
                    try:
                        _x48 = _lade_mono(str(alt))
                        _x = np.asarray(resample_poly(_x48.astype(np.float64), SR, SR_QUELLE), dtype=np.float32)
                    except Exception as _rezept_exc:
                        logger.warning("Rezept-Quelle %s nicht ladbar: %s", alt, _rezept_exc)
                        suchfenster["rezept_quelle_ladefehler"] += 1
                        continue
                    if len(_x) >= 2 * SR:
                        quellen.append((alt.name, _x))
                fund = None
                for _name, _x in quellen:
                    _schritt = SR // 2
                    _mitte = max(0, min(len(_x) - SR, len(_x) // 2))
                    _kandidaten = list(range(_mitte, -1, -_schritt)) + list(
                        range(_mitte + _schritt, len(_x) - SR + 1, _schritt)
                    )
                    for r0 in _kandidaten:
                        if r0 < 0 or r0 + SR > len(_x):
                            continue
                        region = np.asarray(_x[r0 : r0 + SR], dtype=np.float32)
                        repariert = f(region, SR)
                        if repariert is None:
                            suchfenster["kopf_ohne_ergebnis"] += 1
                            continue
                        repariert = np.asarray(repariert, dtype=np.float32).reshape(-1)[:SR]
                        # Qualitäts-Filter wie Voll-Song-Pfad: keine A=B-Duds,
                        # keine Voll-Umschreibung (Befund 2026-12-13).
                        _delta = np.abs(repariert - region)
                        if float(_delta.max()) < 1e-4:
                            suchfenster["a_gleich_b"] += 1
                            continue
                        if float(np.mean(_delta > 1e-4)) > 0.9:
                            suchfenster["voll_umschreibung"] += 1
                            continue
                        fund = (_x, r0, repariert)
                        break
                    if fund is not None:
                        break
                if fund is None:
                    ausgang_kand["trigger_suche_ohne_fund"] += 1
                    continue
                fenster, von, repariert = fund
                _defekt_quelle = "trigger_suche"
                b = _splice(fenster, repariert, von, int(CROSSFADE_S * SR))
            # Gemeinsames Lautheits-Normalisieren BEIDER Seiten (Befund 28.11.):
            # A (Schaden-Fenster) ist teils vollgesättigt (rms ≈ 0,97, Peak 1,0)
            # und bis zu ~6 dB lauter als B — Lautheit entscheidet nicht
            # (Hörordnung §7 (hoerordnung.instructions.md)). Beide Seiten auf
            # Ziel-RMS 0,15 (Peak-Deckel 0,95) — der Charakter-Unterschied
            # (Defekt vs. repariert) bleibt vollständig hörbar.
            # Befund 2026-12-14 (groove_echo-Analyse): je-Seite-Gains erzeugen
            # einen Gain-Versatz (0,94…1,02) — EIN gemeinsamer Gain, vom Bestand
            # abgeleitet, hält beide Seiten exakt vergleichbar.
            fenster, b = gemeinsamer_pegel(fenster, b)
            n = len(zeilen) + 1
            a_pfad = ziel / f"probe{n:02d}_a.wav"
            b_pfad = ziel / f"probe{n:02d}_b.wav"
            _schreibe_wav(a_pfad, fenster)
            _schreibe_wav(b_pfad, b)
            zeilen.append(
                {
                    "probe": n,
                    "a": str(a_pfad.relative_to(_ROOT)),
                    "b": str(b_pfad.relative_to(_ROOT)),
                    "titel": e["titel"],
                    "defekt_quelle": _defekt_quelle,
                    "start": e["start"],
                    "end": e["end"],
                    **ckpt,
                }
            )
            gesehen[schluessel] = gesehen.get(schluessel, 0) + 1
            ausgang_kand["angenommen"] += 1
        (ziel / "manifest.jsonl").write_text(
            "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8"
        )
        entfernt = entferne_verwaiste_proben(ziel, zeilen)
        gesamt["klassen"][klasse] = {
            "paare": len(zeilen),
            "ziel": str(ziel.relative_to(_ROOT)),
            "verwaist_entfernt": len(entfernt),
            # Additiv (Schema bleibt /2): Begründung jeder Paar-Zahl < Ziel.
            # Einheiten: ``kandidaten`` zählt Manifest-Regionen (Summe = besucht),
            # ``kopf_gruende``/``suchfenster`` zählen Kopf-Aufrufe bzw. Such-Schritte
            # des Ausschnitt-Modus (mehrere je Region möglich).
            "verwerfungen": {
                "kandidaten_gesamt": len(kandidaten),
                "kandidaten_besucht": int(sum(ausgang_kand.values())),
                "kandidaten": dict(sorted(ausgang_kand.items())),
                "kopf_gruende": dict(sorted(kopf_zaehler.zaehler.items())),
                "suchfenster": dict(sorted(suchfenster.items())),
            },
            **ckpt,
        }
        print(json.dumps({klasse: gesamt["klassen"][klasse]}, ensure_ascii=False))
    beleg = args.beleg or (
        _ROOT / "docs" / "reports" / "current" / f"{date.today().isoformat()}_hoerproben_witness_kopf.json"
    )
    beleg.write_text(json.dumps(gesamt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Beleg: {beleg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
