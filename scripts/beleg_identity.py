"""scripts/beleg_identity.py — N8 Build-Identität für Belege (gemeinsamer Helper).

Norm-Vorschlag N8 (gebunden an §G5 (copilot-instructions.md) „gleiche Version
⇒ gleicher Output“): Jeder maschinenlesbare Beleg trägt Commit-Hash und
dirty-Flag NEBEN `version.py` — verglichen wird nur bei gleichem Hash. Dieser
Helper ist die EINE Quelle dafür; Beleg-Schreiber rufen `beleg_meta(schema=…)`
auf und bekommen den `build`-Block automatisch.
"""

from __future__ import annotations

import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import multiprocessing
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import numpy as np

_ROOT = Path(__file__).resolve().parent.parent


def build_identity(root: Path | None = None) -> dict[str, Any]:
    """Commit-Hash + dirty-Flag des Arbeitsbaums (report-only, kein Flag-Flip)."""
    root = root or _ROOT
    commit = "unbekannt"
    dirty = True
    try:
        commit = (
            subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.strip()
            or "unbekannt"
        )
    except Exception:
        commit = "unbekannt"
    try:
        dirty = (
            subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.strip()
            != ""
        )
    except Exception:
        dirty = True
    return {"commit": commit, "dirty": dirty}


def beleg_meta(schema: str, **extra: Any) -> dict[str, Any]:
    """Grundgerüst eines Belegs: Schema + Build-Identität + Zusatzfelder."""
    meta: dict[str, Any] = {"schema": schema, "build": build_identity()}
    meta.update(extra)
    return meta


@dataclass(frozen=True)
class HearingRenderSpec:
    """Vertrauenswürdiger Aufrufvertrag; niemals aus einem Hörbeleg ausführen."""

    channel: str
    renderer: str
    models: dict[str, Path]
    parameters: dict[str, Any]
    sample_rate: int = 48000
    seed: int = 42
    root: Path = _ROOT


def _identity_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))


def _file_stamp(path: Path) -> tuple[int, ...]:
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def stable_file_sha256(path: Path) -> str:
    """Inhaltsfingerabdruck; paralleles Schreiben/Ersetzen ist kein gültiger Snapshot."""
    before = _file_stamp(path)
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    if before != _file_stamp(path):
        raise ValueError(f"Datei während der Fingerabdruckmessung verändert: {path}")
    return digest.hexdigest()


def pcm_sha256(audio: np.ndarray, sample_rate: int) -> str:
    import numpy as np

    data = np.asarray(audio)
    digest = hashlib.sha256(f"{sample_rate}:{data.shape}".encode("ascii"))
    digest.update(np.ascontiguousarray(data, dtype="<f8").tobytes())
    return digest.hexdigest()


def _render_code_paths(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=root,
        capture_output=True,
        check=True,
    )
    runtime_roots = {"backend", "core", "plugins", "denker", "forensics", "scripts", "Aurik10", "cli", "config"}
    paths = set()
    for name in os.fsdecode(result.stdout).split("\0"):
        if not name:
            continue
        relative = Path(name)
        if (
            relative.parts[0] in runtime_roots and relative.suffix in {".py", ".json", ".toml", ".yaml", ".yml"}
        ) or name == "pyproject.toml":
            paths.add(root / relative)
    if not paths:
        raise ValueError("Kein versionierter Render-Code gefunden")
    return sorted(paths)


def _renderer_source(spec: HearingRenderSpec) -> Path:
    module, _ = spec.renderer.split(":")
    path = spec.root.joinpath(*module.split(".")).with_suffix(".py").resolve()
    if not path.is_relative_to(spec.root.resolve()) or not path.is_file():
        raise ValueError("Renderpfad besitzt keine Quelldatei im vertrauenswürdigen Codeverzeichnis")
    return path


def _model_files(path: Path) -> dict[str, Path]:
    if path.is_dir():
        return {file.relative_to(path).as_posix(): file for file in sorted(path.rglob("*")) if file.is_file()}
    files = {"model": path}
    if path.suffix.lower() == ".onnx" and path.is_file():
        import onnx
        from onnx.external_data_helper import _get_all_tensors

        model = onnx.load(str(path), load_external_data=False)
        for tensor in _get_all_tensors(model):
            for entry in tensor.external_data:
                if entry.key == "location":
                    relative = Path(entry.value)
                    if relative.is_absolute() or ".." in relative.parts:
                        raise ValueError(f"ONNX-Begleitdatei außerhalb des Modellpakets: {entry.value}")
                    files[f"external:{relative.as_posix()}"] = path.parent / relative
    return files


def hearing_render_identity(spec: HearingRenderSpec) -> dict[str, Any]:
    """Bindet Codeinhalt (auch dirty), Modelle, Aufrufparameter und CPU-Laufzeit.

    Ergänzende dynamisch geladene Abhängigkeiten werden beim Annahme-Gate
    zusätzlich durch den exakten PCM-Neurender geprüft, nicht als vollständig
    inventarisierte Modellartefakte ausgegeben.
    """
    code = {
        path.relative_to(spec.root).as_posix(): stable_file_sha256(path) if path.is_file() else "deleted"
        for path in sorted(set(_render_code_paths(spec.root)) | {_renderer_source(spec)})
    }
    models: dict[str, Any] = {}
    for role, path in sorted(spec.models.items()):
        models[role] = (
            {name: stable_file_sha256(file) for name, file in _model_files(path).items()}
            if path.exists()
            else {"status": "absent"}
        )
    versions: dict[str, str | None] = {}
    for package in ("numpy", "scipy", "soundfile", "librosa", "torch", "onnxruntime"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = None  # no-log: Abwesenheit ist Teil der Identität, kein Ersatzpfad.
    identity: dict[str, Any] = json.loads(
        _identity_json(
            {
                "schema": "aurik.hearing_render_target/1",
                "channel": spec.channel,
                "renderer": spec.renderer,
                "models": models,
                "parameters": spec.parameters,
                "sample_rate": spec.sample_rate,
                "seed": spec.seed,
                "scope": "full_source_file_mono_component",
                "code_sha256": hashlib.sha256(_identity_json(code).encode("ascii")).hexdigest(),
                "runtime": {
                    "python": list(sys.version_info[:3]),
                    "packages": versions,
                    "environment": {
                        key: hashlib.sha256(value.encode("utf-8")).hexdigest()
                        for key, value in sorted(os.environ.items())
                        if key.startswith(("AURIK_", "OMP_", "MKL_", "OPENBLAS_", "CUBLAS_"))
                        and not any(word in key.upper() for word in ("TOKEN", "SECRET", "PASSWORD", "KEY"))
                    },
                },
            }
        )
    )
    if spec.channel == "goosebumps_mdem":
        from plugins.apollo_phase0_integration import phase0_render_binding

        binding = phase0_render_binding()
        if not binding or not binding.get("digest"):
            raise ValueError("D-K3-65: Phase-0-Bindung für den UV3-Vergleich fehlt")
        identity["phase0_render_binding"] = {"schema": binding["schema"], "digest": binding["digest"]}
    return identity


def _render_stamps(spec: HearingRenderSpec, source: Path) -> dict[str, tuple[int, ...] | None]:
    paths = set(_render_code_paths(spec.root)) | {source, _renderer_source(spec)}
    for path in spec.models.values():
        paths.update(_model_files(path).values())
    return {str(path): _file_stamp(path) if path.is_file() else None for path in sorted(paths)}


def _hearing_render_worker(spec: HearingRenderSpec, source: Path) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    import numpy as np
    import soundfile as sf

    if os.environ.get("AURIK_FORCE_CPU") != "1" or os.environ.get("AURIK_MODEL_DOWNLOAD") != "0":
        raise ValueError("Gebundene Hör-Render benötigen AURIK_FORCE_CPU=1 und AURIK_MODEL_DOWNLOAD=0")
    if spec.sample_rate <= 0:
        raise ValueError("Render-Abtastrate muss positiv sein")
    stamps = _render_stamps(spec, source)
    identity = hearing_render_identity(spec)
    source_sha = stable_file_sha256(source)
    audio, source_rate = sf.read(source, dtype="float64", always_2d=False)
    if audio.size == 0 or not np.all(np.isfinite(audio)):
        raise ValueError("Renderquelle leer oder nicht endlich")
    source_pcm = pcm_sha256(audio, source_rate)
    mono = audio.mean(axis=1) if audio.ndim == 2 else audio
    if source_rate != spec.sample_rate:
        from scipy.signal import resample_poly

        gcd = int(np.gcd(source_rate, spec.sample_rate))
        mono = resample_poly(mono, spec.sample_rate // gcd, source_rate // gcd)
    mono = np.asarray(mono, dtype=np.float32)
    module, name = spec.renderer.split(":")
    random.seed(spec.seed)
    np.random.seed(spec.seed)
    if importlib.util.find_spec("torch") is not None:
        import torch

        torch.manual_seed(spec.seed)
        torch.use_deterministic_algorithms(True)
    sys.path.insert(0, str(spec.root.resolve()))
    renderer_module = importlib.import_module(module)
    if not renderer_module.__file__ or Path(renderer_module.__file__).resolve() != _renderer_source(spec):
        raise ValueError("Importierter Renderpfad stammt nicht aus dem gebundenen Codeverzeichnis")
    renderer = getattr(renderer_module, name)
    before, after = renderer(mono.copy(), spec.sample_rate, spec.models, spec.parameters)
    outputs = tuple(np.asarray(value, dtype=np.float32) for value in (before, after))
    if any(value.shape != mono.shape or not np.all(np.isfinite(value)) for value in outputs):
        raise ValueError("Renderausgabe nicht endlich oder nicht längen-/layouttreu")
    if np.array_equal(*outputs):
        raise ValueError("Render ist A=B: kein unterscheidbares Hörpaar")
    from scripts.pruefe_stimuli_gesundheit import hat_pegel_loch, ist_zerstoert, pegel_loch_db, rechteck_signatur

    for role, data in zip(("Bestand", "Kandidat"), outputs, strict=True):
        signature = rechteck_signatur(data)
        if signature is None or ist_zerstoert(signature):
            raise ValueError(f"{role}: stummer oder zerstörter Hörstimulus")
    if "class" in spec.parameters:
        hole = pegel_loch_db(outputs[0], outputs[1], spec.sample_rate)
        if hole is None or hat_pegel_loch(hole):
            raise ValueError("Witness-Vergleich: Pegel-Loch oder keine vergleichbaren Musikfenster")
    if stamps != _render_stamps(spec, source) or identity != hearing_render_identity(spec):
        raise ValueError("Code, Quelle oder Modell während des Renderns verändert; Beleg verworfen")
    evidence = {
        "schema": "aurik.hearing_render/1",
        "target": identity,
        "source": {
            "path": str(source.resolve()),
            "sha256": source_sha,
            "pcm_sha256": source_pcm,
            "sample_rate": source_rate,
            "shape": list(audio.shape),
        },
        "pcm_sha256_bestand": pcm_sha256(outputs[0], spec.sample_rate),
        "pcm_sha256_kandidat": pcm_sha256(outputs[1], spec.sample_rate),
        "execution": "fresh_spawned_interpreter",
        "dependency_evidence": "declared_artifact_hashes_plus_required_exact_pcm_replay",
        "build": build_identity(spec.root),
    }
    return outputs[0], outputs[1], evidence


def run_hearing_render(spec: HearingRenderSpec, source: Path) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """Ein neuer Prozess je Paar verhindert alte Modell-/Song-Caches (§G5 (copilot-instructions.md))."""
    with ProcessPoolExecutor(max_workers=1, mp_context=multiprocessing.get_context("spawn")) as pool:
        return pool.submit(_hearing_render_worker, spec, source.resolve()).result()


def write_hearing_render(spec: HearingRenderSpec, source: Path, directory: Path) -> dict[str, str]:
    """Schreibt nur neu gerendertes Float-PCM; ein Alt-WAV bekommt hier keinen Beleg."""
    import soundfile as sf
    from filelock import FileLock

    directory.parent.mkdir(parents=True, exist_ok=True)
    with FileLock(str(directory.with_name(f".{directory.name}.lock")), timeout=0):
        if directory.exists():
            raise FileExistsError(directory)
        with tempfile.TemporaryDirectory(prefix=".hearing-render-", dir=directory.parent) as temporary:
            staging = Path(temporary)
            before, after, evidence = run_hearing_render(spec, source)
            for role, data in (("bestand", before), ("kandidat", after)):
                path = staging / f"{role}.wav"
                sf.write(path, data, spec.sample_rate, subtype="FLOAT")
                evidence[f"sha256_{role}"] = stable_file_sha256(path)
            (staging / "render.json").write_text(_identity_json(evidence) + "\n", encoding="utf-8")
            staging.rename(directory)
    paths = {"bestand": directory / "bestand.wav", "kandidat": directory / "kandidat.wav"}
    receipt = directory / "render.json"
    return {"a": str(paths["bestand"]), "b": str(paths["kandidat"]), "render_beleg": str(receipt)}


def check_hearing_render(
    evidence: dict[str, Any], before_path: Path, after_path: Path, spec: HearingRenderSpec | None = None
) -> None:
    """Prüft Artefaktbindung; mit trusted Spec außerdem den tatsächlichen Neurender."""
    import soundfile as sf

    if evidence.get("schema") != "aurik.hearing_render/1" or evidence.get("execution") != "fresh_spawned_interpreter":
        raise ValueError("Modell-/Renderbindung fehlt oder nicht aus einem isolierten Render")
    for role, path in (("bestand", before_path), ("kandidat", after_path)):
        data, sr = sf.read(path, dtype="float64", always_2d=False)
        if stable_file_sha256(path) != evidence.get(f"sha256_{role}") or pcm_sha256(data, sr) != evidence.get(
            f"pcm_sha256_{role}"
        ):
            raise ValueError(f"Render-Audio verändert: {role}")
    source = Path(evidence["source"]["path"])
    if stable_file_sha256(source) != evidence["source"]["sha256"]:
        raise ValueError("Ursprüngliche Renderquelle verändert")
    if spec is not None:
        if evidence.get("target") != hearing_render_identity(spec):
            raise ValueError("Modell, Code, Parameter, Laufzeit oder Renderpfad weicht vom Annahmeziel ab")
        _, _, replay = run_hearing_render(spec, source)
        for key in ("target", "source", "pcm_sha256_bestand", "pcm_sha256_kandidat"):
            if evidence.get(key) != replay[key]:
                raise ValueError(f"Render nicht exakt reproduziert: {key}")
