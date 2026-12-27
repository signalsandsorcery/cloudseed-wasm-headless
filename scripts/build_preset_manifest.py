#!/usr/bin/env python3
"""
CloudSeed Headless Wasm Preset Manifest Generator (Schema v1)

Emits curated CloudSeed studio reverb programs alongside upstream Factory Programs
and builds Schema-v1 preset-manifest.json for lazy loading via WEB_FX_ABI_V1.

License: MIT
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any

EXTRA_STUDIO_PRESETS: dict[str, dict[str, float]] = {
    "Bright Plate": {
        "InputMix": 0.15,
        "PreDelay": 0.018,
        "HighPass": 0.22,
        "LowPass": 0.96,
        "TapCount": 0.55,
        "TapLength": 0.24,
        "TapGain": 0.88,
        "TapDecay": 0.92,
        "DiffusionEnabled": 1.0,
        "DiffusionStages": 0.85714287,
        "DiffusionDelay": 0.26,
        "DiffusionFeedback": 0.78,
        "LineCount": 1.0,
        "LineDelay": 0.34,
        "LineDecay": 0.62,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 0.71428573,
        "LateDiffusionDelay": 0.30,
        "LateDiffusionFeedback": 0.74,
        "PostLowShelfGain": 0.78,
        "PostLowShelfFrequency": 0.25,
        "PostHighShelfGain": 0.92,
        "PostHighShelfFrequency": 0.68,
        "PostCutoffFrequency": 0.94,
        "EarlyDiffusionModAmount": 0.18,
        "EarlyDiffusionModRate": 0.32,
        "LineModAmount": 0.22,
        "LineModRate": 0.34,
        "LateDiffusionModAmount": 0.20,
        "LateDiffusionModRate": 0.36,
        "TapSeed": 0.000412,
        "DiffusionSeed": 0.000229,
        "DelaySeed": 0.000517,
        "PostDiffusionSeed": 0.000611,
        "CrossSeed": 0.65,
        "DryOut": 0.86,
        "PredelayOut": 0.0,
        "EarlyOut": 0.74,
        "MainOut": 0.86,
        "HiPassEnabled": 1.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 1.0,
        "HighShelfEnabled": 1.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
    "Dark Plate": {
        "InputMix": 0.2347,
        "PreDelay": 0.012,
        "HighPass": 0.15,
        "LowPass": 0.62,
        "TapCount": 0.40,
        "TapLength": 0.28,
        "TapGain": 0.82,
        "TapDecay": 0.88,
        "DiffusionEnabled": 0.0,
        "DiffusionStages": 0.296,
        "DiffusionDelay": 0.3067,
        "DiffusionFeedback": 0.7707,
        "LineCount": 1.0,
        "LineDelay": 0.44,
        "LineDecay": 0.66,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 0.488,
        "LateDiffusionDelay": 0.24,
        "LateDiffusionFeedback": 0.8507,
        "PostLowShelfGain": 0.556,
        "PostLowShelfFrequency": 0.388,
        "PostHighShelfGain": 0.768,
        "PostHighShelfFrequency": 0.5134,
        "PostCutoffFrequency": 0.68,
        "EarlyDiffusionModAmount": 0.1439,
        "EarlyDiffusionModRate": 0.2467,
        "LineModAmount": 0.18,
        "LineModRate": 0.22,
        "LateDiffusionModAmount": 0.1468,
        "LateDiffusionModRate": 0.1667,
        "TapSeed": 0.000271,
        "DiffusionSeed": 0.000194,
        "DelaySeed": 0.000388,
        "PostDiffusionSeed": 0.000451,
        "CrossSeed": 0.50,
        "DryOut": 0.8706,
        "PredelayOut": 0.0,
        "EarlyOut": 0.0,
        "MainOut": 0.88,
        "HiPassEnabled": 0.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 0.0,
        "HighShelfEnabled": 1.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
    "Dark Cathedral": {
        "InputMix": 0.25,
        "PreDelay": 0.065,
        "HighPass": 0.18,
        "LowPass": 0.64,
        "TapCount": 0.72,
        "TapLength": 0.82,
        "TapGain": 0.86,
        "TapDecay": 0.84,
        "DiffusionEnabled": 1.0,
        "DiffusionStages": 0.85714287,
        "DiffusionDelay": 0.62,
        "DiffusionFeedback": 0.76,
        "LineCount": 1.0,
        "LineDelay": 0.82,
        "LineDecay": 0.84,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 0.85714287,
        "LateDiffusionDelay": 0.68,
        "LateDiffusionFeedback": 0.75,
        "PostLowShelfGain": 0.88,
        "PostLowShelfFrequency": 0.22,
        "PostHighShelfGain": 0.64,
        "PostHighShelfFrequency": 0.46,
        "PostCutoffFrequency": 0.66,
        "EarlyDiffusionModAmount": 0.22,
        "EarlyDiffusionModRate": 0.20,
        "LineModAmount": 0.28,
        "LineModRate": 0.18,
        "LateDiffusionModAmount": 0.26,
        "LateDiffusionModRate": 0.21,
        "TapSeed": 0.000604,
        "DiffusionSeed": 0.000319,
        "DelaySeed": 0.000742,
        "PostDiffusionSeed": 0.000815,
        "CrossSeed": 0.78,
        "DryOut": 0.82,
        "PredelayOut": 0.0,
        "EarlyOut": 0.58,
        "MainOut": 0.92,
        "HiPassEnabled": 1.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 0.0,
        "HighShelfEnabled": 1.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
    "80s Shimmer Pad": {
        "InputMix": 0.30,
        "PreDelay": 0.045,
        "HighPass": 0.35,
        "LowPass": 0.92,
        "TapCount": 0.84,
        "TapLength": 0.90,
        "TapGain": 0.94,
        "TapDecay": 0.92,
        "DiffusionEnabled": 1.0,
        "DiffusionStages": 1.0,
        "DiffusionDelay": 0.54,
        "DiffusionFeedback": 0.79,
        "LineCount": 1.0,
        "LineDelay": 0.74,
        "LineDecay": 0.86,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 1.0,
        "LateDiffusionDelay": 0.58,
        "LateDiffusionFeedback": 0.77,
        "PostLowShelfGain": 0.74,
        "PostLowShelfFrequency": 0.28,
        "PostHighShelfGain": 0.95,
        "PostHighShelfFrequency": 0.72,
        "PostCutoffFrequency": 0.90,
        "EarlyDiffusionModAmount": 0.48,
        "EarlyDiffusionModRate": 0.42,
        "LineModAmount": 0.62,
        "LineModRate": 0.46,
        "LateDiffusionModAmount": 0.56,
        "LateDiffusionModRate": 0.44,
        "TapSeed": 0.000518,
        "DiffusionSeed": 0.000407,
        "DelaySeed": 0.000629,
        "PostDiffusionSeed": 0.000733,
        "CrossSeed": 0.90,
        "DryOut": 0.72,
        "PredelayOut": 0.0,
        "EarlyOut": 0.68,
        "MainOut": 0.94,
        "HiPassEnabled": 1.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 1.0,
        "HighShelfEnabled": 1.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
    "Endless Ambience": {
        "InputMix": 0.40,
        "PreDelay": 0.08,
        "HighPass": 0.28,
        "LowPass": 0.86,
        "TapCount": 1.0,
        "TapLength": 1.0,
        "TapGain": 0.96,
        "TapDecay": 0.95,
        "DiffusionEnabled": 1.0,
        "DiffusionStages": 1.0,
        "DiffusionDelay": 0.70,
        "DiffusionFeedback": 0.82,
        "LineCount": 1.0,
        "LineDelay": 0.92,
        "LineDecay": 0.94,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 1.0,
        "LateDiffusionDelay": 0.74,
        "LateDiffusionFeedback": 0.80,
        "PostLowShelfGain": 0.82,
        "PostLowShelfFrequency": 0.24,
        "PostHighShelfGain": 0.84,
        "PostHighShelfFrequency": 0.62,
        "PostCutoffFrequency": 0.82,
        "EarlyDiffusionModAmount": 0.44,
        "EarlyDiffusionModRate": 0.28,
        "LineModAmount": 0.52,
        "LineModRate": 0.30,
        "LateDiffusionModAmount": 0.48,
        "LateDiffusionModRate": 0.29,
        "TapSeed": 0.000811,
        "DiffusionSeed": 0.000592,
        "DelaySeed": 0.000903,
        "PostDiffusionSeed": 0.000447,
        "CrossSeed": 1.0,
        "DryOut": 0.55,
        "PredelayOut": 0.0,
        "EarlyOut": 0.50,
        "MainOut": 0.96,
        "HiPassEnabled": 1.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 0.0,
        "HighShelfEnabled": 0.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
    "Lush Hall": {
        "InputMix": 0.18,
        "PreDelay": 0.032,
        "HighPass": 0.14,
        "LowPass": 0.84,
        "TapCount": 0.60,
        "TapLength": 0.62,
        "TapGain": 0.88,
        "TapDecay": 0.88,
        "DiffusionEnabled": 1.0,
        "DiffusionStages": 0.71428573,
        "DiffusionDelay": 0.45,
        "DiffusionFeedback": 0.72,
        "LineCount": 0.8181818,
        "LineDelay": 0.60,
        "LineDecay": 0.72,
        "LateDiffusionEnabled": 1.0,
        "LateDiffusionStages": 0.71428573,
        "LateDiffusionDelay": 0.50,
        "LateDiffusionFeedback": 0.70,
        "PostLowShelfGain": 0.85,
        "PostLowShelfFrequency": 0.22,
        "PostHighShelfGain": 0.78,
        "PostHighShelfFrequency": 0.58,
        "PostCutoffFrequency": 0.80,
        "EarlyDiffusionModAmount": 0.22,
        "EarlyDiffusionModRate": 0.27,
        "LineModAmount": 0.28,
        "LineModRate": 0.25,
        "LateDiffusionModAmount": 0.25,
        "LateDiffusionModRate": 0.28,
        "TapSeed": 0.000355,
        "DiffusionSeed": 0.000284,
        "DelaySeed": 0.000469,
        "PostDiffusionSeed": 0.000532,
        "CrossSeed": 0.68,
        "DryOut": 0.86,
        "PredelayOut": 0.0,
        "EarlyOut": 0.72,
        "MainOut": 0.88,
        "HiPassEnabled": 1.0,
        "LowPassEnabled": 1.0,
        "LowShelfEnabled": 0.0,
        "HighShelfEnabled": 1.0,
        "CutoffEnabled": 1.0,
        "LateStageTap": 1.0,
        "Interpolation": 1.0,
    },
}

CATEGORY_BY_NAME: dict[str, tuple[str, str]] = {
    "Small Room": ("Rooms", "room"),
    "Medium Space": ("Rooms", "room"),
    "Noise in the Hallway": ("Rooms", "room"),
    "Bright Plate": ("Plates", "plate"),
    "Dark Plate": ("Plates", "plate"),
    "Lush Hall": ("Halls", "hall"),
    "Dark Cathedral": ("Halls", "cathedral"),
    "Chorus Delay": ("Modulated & Delay", "delay"),
    "Dull Echoes": ("Modulated & Delay", "delay"),
    "The 90s Are Back": ("Shimmer & Pads", "shimmer"),
    "80s Shimmer Pad": ("Shimmer & Pads", "shimmer"),
    "Hyperplane": ("Ambience", "ambience"),
    "Rubi-Ka Fields": ("Ambience", "ambience"),
    "Through the Looking Glass": ("Ambience", "ambience"),
    "Endless Ambience": ("Ambience", "ambience"),
}


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "unnamed"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def ensure_studio_presets(factory_dir: Path) -> None:
    factory_dir.mkdir(parents=True, exist_ok=True)
    for name, params in EXTRA_STUDIO_PRESETS.items():
        target = factory_dir / f"{name}.json"
        if not target.exists():
            target.write_text(json.dumps(params, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Build Schema-v1 preset-manifest.json for CloudSeed headless WebAssembly."
    )
    parser.add_argument(
        "--presets-dir",
        type=Path,
        default=root / "presets",
        help="Path to presets directory containing factory/*.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "presets" / "preset-manifest.json",
        help="Output path for preset-manifest.json",
    )
    args = parser.parse_args()

    presets_dir = args.presets_dir.resolve()
    factory_dir = presets_dir / "factory"
    ensure_studio_presets(factory_dir)

    presets: list[dict[str, Any]] = []
    role_counts: dict[str, int] = {}

    for json_path in sorted(factory_dir.glob("*.json")):
        text = json_path.read_bytes().decode("utf-8-sig")
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            normalized = re.sub(r"(?m)^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:", r'  "\1":', text)
            parsed = json.loads(normalized)
            json_path.write_text(json.dumps(parsed, indent=2) + "\n", encoding="utf-8")
        raw = json_path.read_bytes()
        name = json_path.stem
        category, role = CATEGORY_BY_NAME.get(name, ("Reverb", "reverb"))
        rel_path = json_path.relative_to(presets_dir).as_posix()
        preset_id = f"factory/{slugify(category)}/{slugify(name)}"

        role_counts[role] = role_counts.get(role, 0) + 1
        presets.append(
            {
                "id": preset_id,
                "name": name,
                "source": "factory",
                "category": category,
                "role": role,
                "fxpPath": rel_path,
                "presetPath": rel_path,
                "sizeBytes": len(raw),
                "sha256": sha256_bytes(raw),
                "paramCount": len(parsed),
                "requiredAssets": [],
                "shuffleEligible": True,
            }
        )

    manifest = {
        "schemaVersion": 1,
        "engine": "cloudseed-wasm-headless",
        "abi": "WEB_FX_ABI_V1",
        "abiCode": "0x46574601",
        "effectId": "cloudseed-wasm",
        "license": "MIT",
        "stats": {
            "totalPresets": len(presets),
            "shuffleEligible": len(presets),
            "externalAssetCount": 0,
            "roles": dict(sorted(role_counts.items())),
        },
        "assets": {},
        "presets": presets,
    }

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(
        f"Wrote {args.output} ({args.output.stat().st_size / 1024:.1f} KB): "
        f"{len(presets)} CloudSeed presets"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
