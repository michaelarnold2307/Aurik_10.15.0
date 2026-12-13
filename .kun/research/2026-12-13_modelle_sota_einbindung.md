# Modelle-SOTA-Einbindung — Aurik 10.15.0 (Analyse 2026-12-13)

> Worker-Analyse (dispatch_ff21b6598e99e6974960f63d18a5550d, read-only) +
> Manager-Verifikation. Verifikationsstatus je Punkt unten markiert:
> **[v]** = maschinell geprüft (Manager-Shell), **[d]** = aus Dokument-Artefakten
> repliziert (Worker hatte keine Shell).

## 1. Zusammenfassung

**Bestand:** 95 Verzeichnisse · 495 Artefakte · 60,0 GB (`.github/ML_ARTIFACT_FINGERPRINTS.md:9`) [d].
**Domänen (Registry):** 38 musik (≈61 %), 4 gemischt, 11 sprach, 8 audio-allgemein, 1 unüberwacht [d].

**Gesamt-Verdikt: Der Modell-Bestand ist im Kern SOTA-2026-konform verdrahtet und belegt.**

- ~78/95 Verzeichnisse haben aktive Produktionskonsumenten; ~11 bewusst-verwaist
  und im Defizit-Register/Registry begründet — **kein unbegründet verwaistes Modell**.
- Aktiver Signalpfad durchgängig musik-trainiert; Sprachmodelle nur Zeugenrollen.
- Jeder Nicht-CPU-ONNX-EP ist paritätsgescannt (rel ≤ 1e-3); die 6 gemessenen
  ORT-ROCm-Kernel-Defekte (bs_roformer, BANQUET, FCPE, basicpitch, Whisper,
  MuQ-MuLan) sind durch Torch-ROCm-Kerne ersetzt bzw. CPU-gepinnt [d].
- Bridge-Vertrag (§V4): `cli/`/`Aurik10/` ohne direkte `models/`-Referenzen [d].

**Zwei strukturelle Lücken:**

1. Unbelegte Vocoder-Domänen im aktiven Pfad: `bigvgan`-Basis + `hifi_gan`
   (D-K0-2/D-K2-1; BigVGAN-F3-Finetune per Hörurteil NO-GO, D-K0-1).
2. Kette fertig trainierter, aber hörabnahmeblockierter Kandidaten
   (VinylNet-Retrain, Declip-Kopf, vocos-FT, bw_v5, TP-V2) — Hebel nur per §4.

## 2. Verifikationsstatus (Manager, 2026-12-13)

| Prüfung | Ergebnis |
|---|---|
| `model_inventory.py --domains` | läuft (JSON-Ausgabe verifiziert); Domänen-Zählung wie Registry [v] |
| `use_miipher_dit = True` | `backend/core/music_model_flags.py:29` [v] |
| BANQUET-Modellpfad | `plugins/banquet_vinyl_plugin.py:53` (`models/banquet/banquet_vinyl_final.onnx`) [v] |
| Doku-Drift `witness_kanon_backup_20261210` | **BESTÄTIGT** [v]: Ordner existiert (13 `.pt.bak` + `SHA256SUMS`), 0 Treffer in `.github/ML_ARTIFACT_FINGERPRINTS.md` |
| GPU-Verdicts 52 cpu / 10 rocm / 0 migraphx | aus `backend/core/gpu_model_registry.json` [d] |
| Verdrahtungs-Audit | grep über backend/plugins/cli/Aurik10 [d] |

## 3. Verdikte je Verzeichnis (Auszug der Kernpfade)

| Pfad | Domäne | Deploy | GPU-Pfad | Verdikt |
|---|---|---|---|---|
| banquet | musik (Vinyl) | aktiv | Torch-ROCm bevorzugt, ONNX-CPU-Fallback | OK (Hang-Fix 2026-12-13) |
| bs_roformer / melbandroformer | musik | aktiv/ersetzt | Torch-ROCm (`bsr317_torch_rocm.py`) | OK (Defekt ersetzt) |
| cantus / symphonia | musik | aktiv | In-Plugin-Torch-ROCm + ONNX-CPU | OK |
| miipher_dit | musik | aktiv (Flag AN) | ONNX-CPU | OK |
| deepfilternet_v3_ii | gemischt→Musik-Finetune | aktiv | ONNX-CPU | OK |
| de_crackle (VinylNet) | musik | aktiv; Retrain hinter Flag AUS | Torch | OK; Retrain-Gate bestanden, §4 offen (D-K1-4) |
| aspade/applade (Declip) | musik | verdrahtet, Flag AUS | ONNX-CPU | Gate + Q-Witness bestanden; §4 offen (D-K4-1) |
| bigvgan | **unbekannt** (Basis) | aktiv (Basis) | ONNX-ROCm (Parität) | LUECKE (bewusst; F3 NO-GO) |
| hifi_gan | **unbekannt** | aktiv (Fallback) | ONNX-CPU | LUECKE (belegt dokumentiert) |
| vocos_48khz | sprache (belegt) | aktiv (Basis) | ONNX-CPU | LUECKE: Sprach-Basis; FT §4 offen (D-K2-3) |
| sgmse_plus / scnet_4stems | musik-Finetune | Flag AUS | ONNX-CPU / Torch | bewusst AUS (Hörurteile NO-GO) |
| witness_* (18) + klassen_koepfe | musik | Report-only / Flag AUS | Torch-CPU | OK als Zeugen; §4-Träger offen |
| utmosv2 | sprache | Musik-Finetune offen | Torch | LUECKE (D-K4-4, Ratings liegen bereit) |
| whisper/fcpe/muq_mulan/basicpitch | gemischt | aktiv/Zeuge | Torch-ROCm bzw. CPU-Pin | OK (Defekte ersetzt/gepinnt) |

## 4. Top-10-Wohlklang-Hebel (Zielformel-Reihenfolge)

1. **VinylNet-Retrain freigeben** (D-K1-4) — +2,66…+3,77 dB SI-SDR, nie-schlechter repariert; menschlich (RX-12-Hörtest + §4).
2. **Musik-Declip-Kopf §4** (D-K4-1) — k398-ΔSDR-Gate bestanden, Q-Witness 10/10; blindes A/B + Sign-off (menschlich).
3. **UTMOS-Musik-Finetune** (D-K4-4) — 4.246 Ratings bereit; GPU-Fenster (Finetune + DRT-Gate).
4. **vocos48-FT-Rollenentscheid** (D-K2-3) — Modus-A p=0,007 akzeptiert; menschlich.
5. **TP-V2 §4-Flip** (D-K4-8) — p=0,035 akzeptiert; menschlich.
6. **bw_v5 Sign-off** (D-K1-5) — Gate bestanden; +17-dB-HF-Risiko; Zeiger-Deployment autonom + menschlich.
7. **material_crnn** (D-K1-3) — 95,3 % vs. 59–63 %; menschlich-gated.
8. **Preference-Orakel als Vorfilter** (D-K4-11) — BT 0,6985 vs. 0,509; Rollout-Code autonom.
9. **medium_shallow_v2** (D-K0-8) — Daten fertig; Training autonom, dann §4.
10. **K0-Bestandspflege** — `witness_kanon_backup_20261210` in Fingerprints nachziehen (nächster Prober-Lauf), Symphonia-Zoo-Pfad präzisieren, `distutils-precedence.pth` verwerfen (Sign-off).

**Nicht neu aufrollen (Hörurteil + Register-Beleg):** SCNet (K0-A), SGMSE-Musik (K0-B), BigVGAN-F3 (K0-C), EAR-VAE2, vocos-Rekonstruktions-Challenger.

## 5. Einschränkungen

Keine Laufzeit-Messungen neuer Art durchgeführt; GPU-Verdict-Zählung und
Verdrahtungs-Audit basieren auf den dokumentierten Scan-Artefakten bzw. grep
des Workers — die drei Stichproben des Managers ([v]) bestätigen die Methode.
