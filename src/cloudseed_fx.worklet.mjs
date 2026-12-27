// CloudSeed Headless WebAssembly FX engine: AudioWorklet registration (MIT)
//
// Load this with audioWorklet.addModule() before the host's processor module.
// Registers globalThis.webEffects["cloudseed-wasm"] under WEB_FX_ABI_V1 (0x46574601).
import createCloudSeedFx from "./cloudseed_fx.mjs";

if (typeof globalThis.performance === "undefined" || typeof globalThis.performance?.now !== "function") {
  const start = Date.now();
  Object.defineProperty(globalThis, "performance", {
    value: { now: () => Date.now() - start, timeOrigin: start },
    configurable: true,
    writable: true,
  });
}
if (typeof globalThis.crypto?.getRandomValues !== "function") {
  Object.defineProperty(globalThis, "crypto", {
    value: {
      getRandomValues(view) {
        const bytes = new Uint8Array(view.buffer, view.byteOffset, view.byteLength);
        for (let i = 0; i < bytes.length; i++) bytes[i] = (Math.random() * 256) | 0;
        return view;
      },
    },
    configurable: true,
    writable: true,
  });
}

const registry = (globalThis.webEffects ??= {});
registry["cloudseed-wasm"] = {
  abi: 0x46574601, // WEB_FX_ABI_V1
  kind: "emscripten",
  license: "MIT",
  create: createCloudSeedFx,
};
