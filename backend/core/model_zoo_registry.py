"""Model-Zoo: rekursiver Bestand, Rollen und getrennte Aktivierungs-Policy.

``get_models()`` erfasst auch Unterordner, Root-Artefakte und Archive, ohne
Gewichte zu laden. Varianten einer Familie sind KEINE zusätzlichen aktiven
Modelle. Dateiexistenz und dokumentierter Einsatzzweck sind weder Lade- noch
Klangnachweise. Unbekannte Familien bleiben explizit ``unreviewed``.
``MODEL_ZOO`` enthält die kuratierten Einzelpfade; insbesondere die Freigabe
von Cantus/Symphonia wird niemals aus entdeckten Gewichten abgeleitet.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, replace
from pathlib import Path

from scripts.model_artifact_probe import SKIP_DIRS, is_artifact_candidate

logger = logging.getLogger(__name__)

# Dieses Modul liegt unter ``backend/core``. Der Model-Zoo ist repositoryweit
# unter ``models/`` abgelegt; ``parent.parent`` wäre nur ``backend/``.
_PROJECT = Path(__file__).resolve().parents[2]


@dataclass
class ModelEntry:
    name: str
    path: str
    purpose: str
    input_shapes: str
    status: str
    integration: str | None = None  # wo/wie aktiviert
    notes: str = ""
    artifacts: tuple[str, ...] = ()
    support_files: tuple[str, ...] = ()


# Verifizierte I/O-Shapes (gemessen via onnxruntime, 2026-08-13)
MODEL_ZOO: list[ModelEntry] = [
    ModelEntry(
        name="cantus",
        path="models/cantus/cantus_dit.onnx",
        purpose="repair",
        input_shapes=(
            "IN x [B,T,1], t [B], mert [B,F,1024], pitch [B,F,2], harm [B,768], use_cond [B] → OUT velocity [B,T,1]"
        ),
        status="training",
        integration="StemLevelRestorer: Torch-ROCm primär, ONNX-CPU nur nach Paritäts-Gate, DSP-Ersatzpfad (§V6 (copilot-instructions.md)).",
        notes=(
            "Gesangsrestaurierung; Training läuft. Kanonische Gewichte bleiben bis zur Freigabe deaktiviert. "
            "Produktiv erst nach abgeschlossenem Pretraining/Fine-Tuning "
            "und dokumentierter Hör- und ONNX-CPU-Parität."
        ),
    ),
    ModelEntry(
        name="symphonia",
        path="models/symphonia/symphonia.onnx",
        purpose="repair",
        input_shapes=(
            "IN x [B,T,1], t [B], mert [B,F,1024], rhythm [B,F,2], harm [B,768], use_cond [B] → OUT velocity [B,T,1]"
        ),
        status="pending_training",
        integration="StemLevelRestorer: Torch-ROCm primär, ONNX-CPU nur nach Paritäts-Gate, DSP-Ersatzpfad (§V6 (copilot-instructions.md)).",
        notes=(
            "Instrumentalrestaurierung; Training steht aus. Kanonische Gewichte bleiben bis zur Freigabe deaktiviert. "
            "Produktiv erst nach abgeschlossenem "
            "Pretraining/Fine-Tuning und dokumentierter Hör- und ONNX-CPU-Parität."
        ),
    ),
    ModelEntry(
        name="mp_senet",
        path="models/mp_senet/finetuned/mp_senet_musik.onnx",
        purpose="repair",
        input_shapes="IN (noisy_amp [B,201,T], noisy_pha [B,201,T]) → OUT denoised_amp [B,201,T]",
        status="available",
        integration="coordinated_repair._run_mp_senet_vocal (Opt-In use_mp_senet=True, §v10.994)",
        notes="Vokal-Denoising. n_fft=400 (201 Bins). Norm-Kalibrierung §v10.994: 99-Perzentil-Peak-Norm + Gain-Kompensation + Loudness-Guard.",
    ),
    ModelEntry(
        name="melbandroformer",
        path="models/melbandroformer/melbandroformer_optimized.onnx",
        purpose="separation",
        input_shapes="IN input [1, duration, 60, 384] → OUT 5-dim",
        status="active",
        notes="BS-Roformer (bs_roformer_plugin). Stem-aware Repair-Flow integriert (Rev. 2026-08-17): SLR-1-Pre-Phase (UV3) + Phase 66 Stem-Targeted-NR + StemRemixBalancer (Spec §1.4/§2.8, Quell-LUFS-korrekter Re-Mix mit Soft-Knee-Peak-Schutz).",
    ),
    ModelEntry(
        name="sgmse_plus",
        path="models/sgmse_plus/sgmse_musik_core.onnx",
        purpose="repair",
        input_shapes="via plugins/sgmse_plugin.py",
        status="gated",
        integration="coordinated_repair._run_denoise; Musik-Pfad unter use_sgmse_musik",
        notes="Musik-Finetune vorhanden, Hör-NO-GO im K0-B-Paket vom 2026-10-30; kein autonomer Flag-Flip.",
    ),
    ModelEntry(
        name="audioldm2",
        path="models/audioldm2/audioldm2.onnx",
        purpose="generation",
        input_shapes="Text-zu-Audio",
        status="generation_only",
        notes="Text-to-Audio-Generierung — KEIN Repair-Werkzeug. Korrekt NICHT in der Repair-Kette.",
    ),
    ModelEntry(
        name="cqtdiff",
        path="models/cqtdiff/score_network.pt",
        purpose="repair",
        input_shapes="Musik-Lücken-Inpainting; Shape-Vertrag im CQTDiff+-Plugin",
        status="registered",
        integration="phase_55_diffusion_inpainting → plugins.cqtdiff_plus_plugin",
        notes="Musik-Inpainting, keine reine Text-zu-Audio-Generation; Laufzeit-Gates der Reparaturkaskade bleiben maßgeblich.",
    ),
    ModelEntry(
        name="diffwave",
        path="models/diffwave/diffwave_vocal_ft.ckpt",
        purpose="repair",
        input_shapes="Gesangs-Finetune: Mel des gelochten Kontextfensters → Lückenfüllung",
        status="registered",
        integration="phase_55_diffusion_inpainting → backend.core.dsp.diffwave_torch_inpaint",
        notes="Nur Gesangs-Finetune für Reparatur; die Sprach-Basis ist keine Musik-Freigabe.",
    ),
]

# Dokumentierte Rollen aus ML_MODEL_DOMAIN_REGISTRY.md; keine Freigabeliste.
_MODEL_ROLES: dict[str, tuple[str, str]] = {
    "medium_shallow_v1.joblib": ("analysis", "scripts.golden_set_tool / Material- und Kettentiefen-Challenger"),
    "ear_vae2_upstream": ("reference", "Vergleichsbestand; Hör-NO-GO 2026-11-05, v1 bleibt aktiv"),
    "hubert": ("reference", "Herkunftsbeleg zum RVC-Backbone; keine belegte Musik-Freigabe"),
    "rvc": ("reference", "Backbone-/Pitch-Vergleichsbestand, kein Produktionskonsument"),
    "diffwave_vocal_inpaint": ("reference", "Trainings-Job-Verzeichnis; Gewichte liegen unter diffwave"),
    "witness_kanon_backup_20261210": ("reference", "Checkpoint-Sicherung, keine Produktionsgewichte"),
    "ast": ("analysis", "plugins.ast_plugin / AudioSet-Klassen"),
    "ast_perceptual_base": ("analysis", "AudioSet / Genre und Szene"),
    "beats": ("analysis", "plugins.beats_plugin / Encoder, kein 527-Tagger"),
    "clap": ("analysis", "plugins.laion_clap_plugin / Tagging-Zeuge"),
    "dac": ("analysis", "plugins.dac_plugin / Inpainting-Konditionierung"),
    "panns": ("analysis", "plugins.panns_plugin / AudioSet-Tags"),
    "rt60": ("analysis", "backend.core.dsp.rt60_regressor / Raumakustik"),
    "nara_wpe": ("repair", "plugins.wpe_plugin / unüberwacht, keine trainierten Gewichte"),
    "material_crnn.pt": ("analysis", "forensics.medium_detector; use_material_crnn"),
    "era_crnn.pt": ("analysis", "backend.core.era_classifier; use_era_crnn"),
    "defect_crnn.pt": ("analysis", "backend.core.defect_scanner; use_defect_crnn"),
    "loudness_dpn.pt": ("analysis", "Lautheits-Challenger; use_loudness_dpn"),
    "apollo": ("repair", "plugins.apollo_plugin / Phase 0"),
    "applade": ("repair", "Musik-Deklipper; Produktionskopie unter aspade"),
    "aspade": ("repair", "plugins.aspade_declipper_plugin / Phase 07; use_aspade_declipper"),
    "banquet": ("repair", "plugins.banquet_vinyl_plugin"),
    "basicpitch": ("analysis", "plugins.basicpitch_plugin / Multi-Pitch-Zeuge"),
    "bs_roformer": ("separation", "plugins.bs_roformer_plugin / Torch-ROCm"),
    "bw_reconstructor": ("repair", "plugins.bw_reconstructor_plugin; use_bw_v5"),
    "crackle_texture_removal": ("repair", "Phase 67"),
    "crepe": ("analysis", "plugins.crepe_plugin / Pitch-Zeuge"),
    "de_crackle": ("repair", "plugins.vinylnet_decrackle_plugin / Phase 68; Retrain unter use_vinylnet_retrain"),
    "deepfilternet_v3_ii": ("repair", "plugins.deepfilternet_v3_ii_plugin; Musik-Finetune"),
    "demucs": ("separation", "plugins.demucs_v4_plugin"),
    "ear_vae": ("repair", "plugins.ear_vae_denoiser / Phase 0"),
    "era_classifier": ("analysis", "plugins.era_classifier_plugin"),
    "fcpe": ("analysis", "plugins.fcpe_plugin / Pitch"),
    "flashsr": ("repair", "plugins.flashsr_plugin; BWE-Kandidat, Never-worsen-Abnahme erforderlich"),
    "forensics": ("analysis", "CLAP-Material-Kopf"),
    "gacela": ("repair", "plugins.gacela_plugin / Gap-Inpainting"),
    "harmonic_inpainting": ("repair", "plugins.harmonic_inpainting_plugin"),
    "kim_inst": ("repair", "plugins.kim_music_enhancer_plugin"),
    "kim_vocal_2": ("repair", "plugins.kim_vocal_enhancer_plugin"),
    "matchering2.0": ("reference", "plugins.matchering_plugin / Referenzvergleich"),
    "mert": ("analysis", "plugins.mert_plugin / Musik-Embedding"),
    "mert-v1-330m": ("reference", "Alternativpfad für MERT, keine zusätzliche Fähigkeit"),
    "mert_denoiser": ("repair", "plugins.mert_denoiser_plugin"),
    "miipher_dit": ("repair", "plugins.miipher_dit_plugin / Gesangsrestaurierung"),
    "muq_eval": ("analysis", "Musik-MOS-Zeuge"),
    "muq_mulan": ("analysis", "plugins.muq_mulan_plugin / Harmonie-Kontext"),
    "rmvpe": ("analysis", "plugins.rmvpe_plugin / Pitch"),
    "scnet_4stems": ("separation", "plugins.scnet_plugin; use_scnet_music, Hör-NO-GO K0-A"),
    "singmos": ("analysis", "Gesangs-MOS-Zeuge"),
    "uvr_mdx_net": ("separation", "plugins.uvr_mdxnet_plugin"),
    "bigvgan": ("vocoder", "plugins.bigvgan_v2_plugin; F3 ist keine Freigabe der Basis oder umgekehrt"),
    "whisper": ("analysis", "Wortgrenzen / Lyrics-Timeline; kein Reparaturnetz"),
    "wav2vec2": ("analysis", "Phonemerkennung"),
    "wav2vec2-base": ("reference", "Offline-Fallback für UTMOS"),
    "silero": ("analysis", "plugins.silero_plugin / VAD; Musik-Steuerung separat gesperrt"),
    "utmosv2": ("analysis", "plugins.utmos_plugin / MOS-Zeuge; kein Musik-Veto"),
    "resemblyzer": ("analysis", "plugins.resemblyzer_plugin; Musik-Freigabe separat"),
    "nvsr": ("repair", "plugins.nvsr_plugin; Artefakt-Alias und Sprach-Basis getrennt beurteilen"),
    "aero": ("repair", "plugins.aero_plugin; BWE-Challenger, Never-worsen-Gate verfehlt"),
    "vocos": ("vocoder", "plugins.vocos_plugin; Sprach-Basis nur begründeter Ersatzpfad"),
    "vocos_48khz": ("vocoder", "plugins.vocos_plugin; Musik-Finetune unter use_vocos_music_ft"),
    "versa": ("analysis", "Evaluations-Toolkit; Aurik nutzt SingMOS Pro"),
    "mpsenet": ("reference", "Upstream-Quelle; Musik-Finetune unter mp_senet"),
    "tf_gridnet": ("repair", "use_tf_gridnet_quality; Never-worsen-Gate verfehlt"),
    "tf_gridnet_v2": ("repair", "V2-Kandidat; Never-worsen-Gate verfehlt"),
    "tp_v2": ("analysis", "Phasenschätzer unter use_tp_v2_phase"),
    "wf4_warp_head": ("repair", "Warp-Kopf unter use_wf4_warp_head"),
    "ddsp_predictor": ("analysis", "Kein produktiver Konsument: Validierungs-MAE ohne Skill"),
    "gender_head": ("analysis", "Kein produktiver Konsument: Validierungsgenauigkeit zu schwach"),
    "ohr": ("calibration", "Hör-Prior, kein neuronales Modell und kein Signalpfad"),
    "klassen_koepfe": ("repair", "Reparatur-Kandidaten unter use_witness_kopf_*; Backups nicht aktivieren"),
    "gacela_upstream": ("reference", "Architekturquelle, kein eigener Laufzeitpfad"),
}


def get_models(models_dir: Path | None = None) -> list[ModelEntry]:
    """Erfasst Modellfamilien rekursiv ohne Modellladung oder Verzeichnis-Symlink-Folge."""
    from backend.core.dsp.witness_detektor import WITNESS_CHECKPOINT_PFADE

    root = models_dir if models_dir is not None else _PROJECT / "models"
    entries = {entry.name: replace(entry) for entry in MODEL_ZOO}
    artifacts: dict[str, list[str]] = {}
    support_files: dict[str, list[str]] = {}
    roles = dict(_MODEL_ROLES)
    for checkpoint in WITNESS_CHECKPOINT_PFADE.values():
        roles[Path(checkpoint).parts[1]] = ("analysis", "backend.core.dsp.witness_detektor / Report-only")

    def scan_error(error: OSError) -> None:
        logger.error("Modellbestand nicht vollständig lesbar: %s", error)
        raise error

    if not root.is_dir():
        logger.warning("Modellverzeichnis %s fehlt — Bestand unbewiesen", root)
    walk = os.walk(root, onerror=scan_error, followlinks=False) if root.is_dir() else ()
    for directory, children, files in walk:
        children[:] = sorted(name for name in children if name not in SKIP_DIRS)
        relative_dir = Path(directory).relative_to(root)
        if relative_dir.parts:
            artifacts.setdefault(relative_dir.parts[0], [])
        for filename in sorted(files):
            path = Path(directory) / filename
            relative = path.relative_to(root)
            name = relative.parts[0]
            model_path = (Path("models") / relative).as_posix()
            if is_artifact_candidate(path):
                artifacts.setdefault(name, []).append(model_path)
            elif ".onnx.data" in filename:
                support_files.setdefault(name, []).append(model_path)
    for name, paths in sorted(artifacts.items()):
        if name not in entries:
            purpose, integration = roles.get(name, ("unclassified", "Laufzeitrolle noch zu prüfen"))
            status = "registered" if name in roles else "unreviewed"
            if name.startswith("_archive_"):
                purpose, status, integration = "reference", "archive", "Archiv, kein Produktionspfad"
            entries[name] = ModelEntry(
                name=name,
                path=f"models/{name}",
                purpose=purpose,
                input_shapes="Nicht durch die Bestandserfassung geprüft",
                status=status,
                integration=integration,
                notes="Bestand und Rolle sind kein Lade-, Freigabe- oder Klangnachweis. Varianten separat beurteilen.",
            )
        entries[name].artifacts = tuple(sorted(paths))
        entries[name].support_files = tuple(sorted(support_files.get(name, [])))
    for entry in entries.values():
        if entry.status in {"active", "available"} and not (root / Path(entry.path).relative_to("models")).is_file():
            entry.status = "missing"
            entry.notes += " Kanonisches Laufzeit-Artefakt fehlt; Verfügbarkeit nicht belegt."
    return sorted(entries.values(), key=lambda entry: entry.name)


def probe_models() -> dict[str, str]:
    """Prüft nur die kuratierten Einzelpfade ohne Inferenz, nicht den Vollbestand.

    Returns:
        {name: "ok" | "missing" | "load_error:<msg>"}
    """
    import onnxruntime as ort

    results: dict[str, str] = {}
    for entry in MODEL_ZOO:
        path = _PROJECT / entry.path
        if not path.exists() or path.suffix != ".onnx":
            results[entry.name] = "missing" if not path.exists() else "non_onnx"
            continue
        try:
            ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
            results[entry.name] = "ok"
        except Exception as exc:
            results[entry.name] = f"load_error:{str(exc)[:60]}"
    return results


def get_model(name: str) -> ModelEntry | None:
    return next((entry for entry in get_models() if entry.name == name), None)


def report() -> str:
    """Text-Report für Logs/Startup."""
    entries = get_models()
    lines = [f"Model Zoo: {len(entries)} Modellfamilien, {sum(len(e.artifacts) for e in entries)} Artefakte erfasst"]
    by_status: dict[str, int] = {}
    for entry in entries:
        by_status[entry.status] = by_status.get(entry.status, 0) + 1
    lines.append("  Status: " + ", ".join(f"{k}={v}" for k, v in sorted(by_status.items())))
    return "\n".join(lines)
