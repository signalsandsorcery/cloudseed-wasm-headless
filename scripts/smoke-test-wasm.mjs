#!/usr/bin/env node
/**
 * CloudSeed Headless WebAssembly FX Smoke Test (WEB_FX_ABI_V1 = 0x46574601)
 *
 * Verifies:
 *  - Block size (32), instantiation, 46 named parameters, get/set parameter round-trip
 *  - Loading Schema-v1 preset-manifest.json presets (Small Room, Chorus Delay, Bright Plate,
 *    Dark Cathedral, 80s Shimmer Pad, Endless Ambience, etc.)
 *  - Stereo chord burst -> sustained wet reverb tail energy after input drops to silence
 *  - Zero NaN/Inf samples and realtime quantum benchmark
 */

import fs from "node:fs";
import path from "node:path";
import { performance } from "node:perf_hooks";
import { fileURLToPath, pathToFileURL } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, "..");

const WASM_JS =
  process.env.CLOUDSEED_WASM_JS ||
  path.join(ROOT, "build-wasm", "cloudseed_fx.mjs");
const WORKLET_JS = path.join(ROOT, "build-wasm", "cloudseed_fx.worklet.mjs");
const MANIFEST_PATH = path.join(ROOT, "presets", "preset-manifest.json");

await import(pathToFileURL(WORKLET_JS).href);
const regEntry = globalThis.webEffects?.["cloudseed-wasm"];
if (!regEntry || regEntry.abi !== 0x46574601) {
  throw new Error(`Expected globalThis.webEffects["cloudseed-wasm"] with abi 0x46574601`);
}

const { default: createCloudSeedFx } = await import(pathToFileURL(WASM_JS).href);

const SAMPLE_RATE = 48000;
const QUANTUM_FRAMES = 128;
const BUDGET_MS = (QUANTUM_FRAMES / SAMPLE_RATE) * 1000;

function loadPresetBytes(Module, handle, bytes) {
  const ptr = Module._malloc(bytes.length);
  Module.HEAPU8.set(bytes, ptr);
  const ok = Module._wasm_fx_load_preset(handle, ptr, bytes.length);
  Module._free(ptr);
  return ok !== 0;
}

function testPresetTail(Module, handle, blockSize, buffers) {
  const { inLPtr, inRPtr, outLPtr, outRPtr } = buffers;
  const burstFrames = Math.floor(SAMPLE_RATE * 0.15); // 150 ms chord burst
  const tailFrames = Math.floor(SAMPLE_RATE * 0.85);  // 850 ms silent input tail
  const totalFrames = burstFrames + tailFrames;
  const blocks = Math.floor(totalFrames / blockSize);

  let burstSumSq = 0;
  let earlyTailSumSq = 0;
  let lateTailSumSq = 0;
  let earlyTailCount = 0;
  let lateTailCount = 0;
  let badSamples = 0;
  let peak = 0;

  const t0 = performance.now();
  for (let b = 0; b < blocks; b++) {
    const baseFrame = b * blockSize;
    const inLIdx = inLPtr >> 2;
    const inRIdx = inRPtr >> 2;

    for (let i = 0; i < blockSize; i++) {
      const n = baseFrame + i;
      if (n < burstFrames) {
        const env = Math.sin((Math.PI * n) / burstFrames);
        const chord =
          Math.sin((2 * Math.PI * 261.63 * n) / SAMPLE_RATE) +
          Math.sin((2 * Math.PI * 329.63 * n) / SAMPLE_RATE) +
          Math.sin((2 * Math.PI * 392.0 * n) / SAMPLE_RATE);
        Module.HEAPF32[inLIdx + i] = 0.25 * env * chord;
        Module.HEAPF32[inRIdx + i] = 0.25 * env * chord * 0.9;
      } else {
        Module.HEAPF32[inLIdx + i] = 0.0;
        Module.HEAPF32[inRIdx + i] = 0.0;
      }
    }

    Module._wasm_fx_process_32(handle, inLPtr, inRPtr, outLPtr, outRPtr, blockSize);

    const outLIdx = outLPtr >> 2;
    const outRIdx = outRPtr >> 2;
    for (let i = 0; i < blockSize; i++) {
      const n = baseFrame + i;
      const l = Module.HEAPF32[outLIdx + i];
      const r = Module.HEAPF32[outRIdx + i];
      if (!Number.isFinite(l) || !Number.isFinite(r)) {
        badSamples++;
        continue;
      }
      const energy = 0.5 * (l * l + r * r);
      const a = Math.max(Math.abs(l), Math.abs(r));
      if (a > peak) peak = a;

      if (n < burstFrames) {
        burstSumSq += energy;
      } else if (n < burstFrames + Math.floor(SAMPLE_RATE * 0.35)) {
        earlyTailSumSq += energy;
        earlyTailCount++;
      } else {
        lateTailSumSq += energy;
        lateTailCount++;
      }
    }
  }
  const elapsedMs = performance.now() - t0;
  const quanta = (blocks * blockSize) / QUANTUM_FRAMES;

  return {
    burstRms: Math.sqrt(burstSumSq / burstFrames),
    earlyTailRms: Math.sqrt(earlyTailSumSq / Math.max(1, earlyTailCount)),
    lateTailRms: Math.sqrt(lateTailSumSq / Math.max(1, lateTailCount)),
    peak,
    badSamples,
    msPerQuantum: elapsedMs / quanta,
  };
}

async function main() {
  console.log(`Loading Wasm FX module: ${WASM_JS}`);
  const Module = await createCloudSeedFx();

  const sourceInfo = Module.UTF8ToString(Module._wasm_fx_source_info());
  console.log(`Source info: ${sourceInfo}`);
  if (!sourceInfo.startsWith("MIT ")) {
    throw new Error(`Unexpected wasm_fx_source_info: ${sourceInfo}`);
  }

  const blockSize = Module._wasm_fx_get_block_size();
  if (blockSize !== 32) {
    throw new Error(`Expected BLOCK_SIZE=32, got ${blockSize}`);
  }

  const fx = Module._wasm_fx_create(SAMPLE_RATE);
  if (!fx) {
    throw new Error("wasm_fx_create returned 0");
  }

  const paramCount = Module._wasm_fx_param_count(fx);
  if (paramCount !== 46) {
    throw new Error(`Expected 46 CloudSeed parameters, got ${paramCount}`);
  }
  const firstParam = Module.UTF8ToString(Module._wasm_fx_param_name(fx, 0));
  const lastParam = Module.UTF8ToString(Module._wasm_fx_param_name(fx, 45));
  console.log(`Verified ${paramCount} parameters (${firstParam} .. ${lastParam}), blockSize=${blockSize}`);

  Module._wasm_fx_set_param(fx, 0, 0.42);
  const readBack = Module._wasm_fx_get_param(fx, 0);
  if (Math.abs(readBack - 0.42) > 1e-5) {
    throw new Error(`Param get/set mismatch: expected 0.42, got ${readBack}`);
  }

  const manifest = JSON.parse(fs.readFileSync(MANIFEST_PATH, "utf-8"));
  if (manifest.schemaVersion !== 1 || manifest.presets.length < 12) {
    throw new Error("Invalid preset-manifest.json");
  }

  const requiredNames = [
    "Small Room",
    "Chorus Delay",
    "Bright Plate",
    "Dark Cathedral",
    "80s Shimmer Pad",
    "Endless Ambience",
  ];
  for (const reqName of requiredNames) {
    if (!manifest.presets.some((p) => p.name === reqName)) {
      throw new Error(`Missing required preset in manifest: ${reqName}`);
    }
  }

  const buffers = {
    inLPtr: Module._malloc(blockSize * 4),
    inRPtr: Module._malloc(blockSize * 4),
    outLPtr: Module._malloc(blockSize * 4),
    outRPtr: Module._malloc(blockSize * 4),
  };

  let failures = 0;
  for (const preset of manifest.presets) {
    const absPreset = path.join(ROOT, "presets", preset.presetPath);
    const bytes = fs.readFileSync(absPreset);
    if (!loadPresetBytes(Module, fx, bytes)) {
      console.error(`[FAIL] Could not load preset ${preset.name}`);
      failures++;
      continue;
    }
    // Set DryOut=0.0 temporarily if needed? No — after the 150ms burst stops, input is 0.0,
    // so ANY signal during earlyTail / lateTail is 100% pure wet reverb tail!
    const res = testPresetTail(Module, fx, blockSize, buffers);
    const ok = res.badSamples === 0 && res.earlyTailRms > 1e-4 && res.peak < 10.0;
    console.log(
      `[${preset.name.padEnd(25)}] ok=${ok} tailEarly=${res.earlyTailRms.toFixed(5)} ` +
        `tailLate=${res.lateTailRms.toFixed(5)} peak=${res.peak.toFixed(4)} bad=${res.badSamples} ` +
        `avg=${res.msPerQuantum.toFixed(3)}ms/128f (budget ${BUDGET_MS.toFixed(2)}ms)`
    );
    if (!ok) failures++;
  }

  Module._free(buffers.inLPtr);
  Module._free(buffers.inRPtr);
  Module._free(buffers.outLPtr);
  Module._free(buffers.outRPtr);
  Module._wasm_fx_destroy(fx);

  if (failures > 0) {
    console.error(`\nCloudSeed Wasm smoke test FAILED with ${failures} error(s).`);
    process.exit(1);
  }
  console.log(`\nAll ${manifest.presets.length} CloudSeed Wasm presets PASSED.`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
