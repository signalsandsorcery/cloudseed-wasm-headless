# Source & License Information

- **Repository:** `https://github.com/signalsandsorcery/cloudseed-wasm-headless`
- **Upstream:** [ValdemarOrn/CloudSeed](https://github.com/ValdemarOrn/CloudSeed/tree/legacy-v1) (`CloudSeed.Native` C++ DSP core & Factory Programs)
- **License:** MIT (`license.txt`)

## Rebuilding the WebAssembly FX Module

```bash
source /path/to/emsdk/emsdk_env.sh
./scripts/build-wasm.sh
node scripts/smoke-test-wasm.mjs
```

Outputs in `build-wasm/`:
- `cloudseed_fx.wasm` (SIMD128 `-O3` WebAssembly binary)
- `cloudseed_fx.mjs` (ES6 module factory `createCloudSeedFx`)
- `cloudseed_fx.worklet.mjs` (AudioWorklet registration under `globalThis.webEffects["cloudseed-wasm"]`, ABI `0x46574601`)
- `preset-manifest.json` (Schema-v1 factory & studio reverb preset manifest)

## Headless Stereo FX ABI (`WEB_FX_ABI_V1` = `0x46574601`)

| Export | Signature | Description |
|---|---|---|
| `wasm_fx_get_block_size` | `() -> int32_t` | Preferred render block size (`32` frames). |
| `wasm_fx_create` | `(float sample_rate) -> int32_t` | Creates a stereo CloudSeed reverb instance. |
| `wasm_fx_destroy` | `(int32_t handle)` | Frees the instance. |
| `wasm_fx_load_preset` | `(int32_t handle, const uint8_t* bytes, int32_t len) -> int32_t` | Loads a CloudSeed `.json` preset buffer (`1` = ok). |
| `wasm_fx_param_count` | `(int32_t handle) -> int32_t` | Number of normalized `[0..1]` parameters (`46`). |
| `wasm_fx_param_name` | `(int32_t handle, int32_t index) -> const char*` | Parameter identifier string. |
| `wasm_fx_set_param` | `(int32_t handle, int32_t index, float normalized_0_to_1)` | Updates a parameter in `[0..1]`. |
| `wasm_fx_get_param` | `(int32_t handle, int32_t index) -> float` | Reads current normalized parameter value. |
| `wasm_fx_process_32` | `(int32_t handle, const float* in_l, const float* in_r, float* out_l, float* out_r, int32_t frames)` | Processes `frames` of stereo float32 audio. |
| `wasm_fx_source_info` | `() -> const char*` | License, repository URL, and source commit identifier. |
