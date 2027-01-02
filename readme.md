> **This is a fork of [ValdemarOrn/CloudSeed](https://github.com/ValdemarOrn/CloudSeed) that adds a headless WebAssembly build** of
> the Cloud Seed reverb for AudioWorklet hosts, under the same MIT licence. It is not
> affiliated with or endorsed by Ghost Note Audio. What it contains and how to build it: [SOURCE.md](SOURCE.md). Everything
> below is the original project's README, with a section on this build added.

# Cloud Seed has moved to a new home

For the latest version of Cloud Seed, please visit **[Ghost Note Audio](https://ghostnoteaudio.uk/products/cloudseed)**.

This is my new business, where Cloud Seed development will continue and new versions will be published.

![](interface.png)

Cloud Seed is an algorithmic reverb plugin built in C# and C++ for emulating huge, endless spaces and modulated echoes. The algorithms are based on the same principles as manu classic studio reverb units from the 1980's, but Cloud Seed does not attempt to model any specific device, or even to be a general-purpose reverb plugin at all. It is best employed as a special effect, for creating thick, lush pads out of simple input sounds. 

## Cloud Seed Core - Open Source

If you are interested in using Cloud Seed in your own software, you can download the latest version of the core algorithm from the repository:

https://github.com/GhostNoteAudio/CloudSeedCore

## Legacy Code

If you would like to study the legacy C# code and the original Cloud Seed plugin, the last released version is available on this branch:

https://github.com/ValdemarOrn/CloudSeed/tree/legacy-v1

## Headless WebAssembly FX Build (`WEB_FX_ABI_V1`)

This repository packages the MIT `CloudSeed/` C++ DSP core for headless WebAssembly and AudioWorklet hosts (`globalThis.webEffects["cloudseed-wasm"]`, ABI `0x46574601`). See [`SOURCE.md`](SOURCE.md) for the exported C ABI and Schema-v1 `preset-manifest.json` details.

```bash
source /path/to/emsdk/emsdk_env.sh
./scripts/build-wasm.sh
node scripts/smoke-test-wasm.mjs
```
