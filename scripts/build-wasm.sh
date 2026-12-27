#!/usr/bin/env bash
# Reproducible Emscripten build script for CloudSeed headless WebAssembly FX (MIT).

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD_DIR="${BUILD_DIR:-${ROOT_DIR}/build-wasm}"

if ! command -v emcmake >/dev/null 2>&1; then
  EMSDK_ENV="${EMSDK:-${HOME}/emsdk}/emsdk_env.sh"
  if [ -f "${EMSDK_ENV}" ]; then
    # shellcheck source=/dev/null
    source "${EMSDK_ENV}" >/dev/null
  else
    echo "Error: emcmake not found on PATH. Source your emsdk_env.sh first." >&2
    exit 1
  fi
fi

python3 "${ROOT_DIR}/scripts/build_preset_manifest.py" \
  --presets-dir "${ROOT_DIR}/presets" \
  --output "${ROOT_DIR}/presets/preset-manifest.json"

emcmake cmake -S "${ROOT_DIR}" -B "${BUILD_DIR}" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCLOUDSEED_WASM_SOURCE_COMMIT="$(git -C "${ROOT_DIR}" rev-parse HEAD 2>/dev/null || echo unknown)"

cmake --build "${BUILD_DIR}" --target cloudseed_fx -j"$(nproc)"

cp "${ROOT_DIR}/presets/preset-manifest.json" "${BUILD_DIR}/preset-manifest.json"
