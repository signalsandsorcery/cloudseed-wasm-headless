/*
 * CloudSeed Headless WebAssembly FX ABI Wrapper (WEB_FX_ABI_V1 = 0x46574601)
 * Derived from CloudSeed by Valdemar Erlingsson (MIT License).
 * See license.txt in the repository root.
 */

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <memory>
#include <string>
#include <vector>

#include "AudioLib/ValueTables.h"
#include "Default.h"
#include "FastSin.h"
#include "Parameter.h"
#include "ReverbController.h"

#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#define WASM_EXPORT EMSCRIPTEN_KEEPALIVE
#else
#define WASM_EXPORT
#endif

namespace
{

constexpr int32_t kBlockSize = 32;
constexpr int32_t kMaxChunkFrames = 4096;
constexpr int32_t kParamCount = static_cast<int32_t>(Parameter::Count); // 46

constexpr std::array<const char *, 46> kParamNames = {{
    "InputMix",
    "PreDelay",
    "HighPass",
    "LowPass",
    "TapCount",
    "TapLength",
    "TapGain",
    "TapDecay",
    "DiffusionEnabled",
    "DiffusionStages",
    "DiffusionDelay",
    "DiffusionFeedback",
    "LineCount",
    "LineDelay",
    "LineDecay",
    "LateDiffusionEnabled",
    "LateDiffusionStages",
    "LateDiffusionDelay",
    "LateDiffusionFeedback",
    "PostLowShelfGain",
    "PostLowShelfFrequency",
    "PostHighShelfGain",
    "PostHighShelfFrequency",
    "PostCutoffFrequency",
    "EarlyDiffusionModAmount",
    "EarlyDiffusionModRate",
    "LineModAmount",
    "LineModRate",
    "LateDiffusionModAmount",
    "LateDiffusionModRate",
    "TapSeed",
    "DiffusionSeed",
    "DelaySeed",
    "PostDiffusionSeed",
    "CrossSeed",
    "DryOut",
    "PredelayOut",
    "EarlyOut",
    "MainOut",
    "HiPassEnabled",
    "LowPassEnabled",
    "LowShelfEnabled",
    "HighShelfEnabled",
    "CutoffEnabled",
    "LateStageTap",
    "Interpolation",
}};

// Clean default lush hall/plate state so a newly created instance produces valid stereo reverb
// immediately even before wasm_fx_load_preset() is called.
constexpr std::array<double, 46> kDefaultPreset = {{
    0.20,    // InputMix
    0.05,    // PreDelay
    0.10,    // HighPass
    0.80,    // LowPass
    0.45,    // TapCount
    0.55,    // TapLength
    0.85,    // TapGain
    0.90,    // TapDecay
    1.00,    // DiffusionEnabled
    0.71429, // DiffusionStages
    0.40,    // DiffusionDelay
    0.70,    // DiffusionFeedback
    0.72727, // LineCount
    0.58,    // LineDelay
    0.72,    // LineDecay
    1.00,    // LateDiffusionEnabled
    0.57143, // LateDiffusionStages
    0.48,    // LateDiffusionDelay
    0.68,    // LateDiffusionFeedback
    0.85,    // PostLowShelfGain
    0.22,    // PostLowShelfFrequency
    0.76,    // PostHighShelfGain
    0.58,    // PostHighShelfFrequency
    0.78,    // PostCutoffFrequency
    0.20,    // EarlyDiffusionModAmount
    0.28,    // EarlyDiffusionModRate
    0.25,    // LineModAmount
    0.26,    // LineModRate
    0.24,    // LateDiffusionModAmount
    0.30,    // LateDiffusionModRate
    0.00031, // TapSeed
    0.00019, // DiffusionSeed
    0.00034, // DelaySeed
    0.00050, // PostDiffusionSeed
    0.50,    // CrossSeed
    0.85,    // DryOut
    0.00,    // PredelayOut
    0.65,    // EarlyOut
    0.85,    // MainOut
    0.00,    // HiPassEnabled
    1.00,    // LowPassEnabled
    0.00,    // LowShelfEnabled
    0.00,    // HighShelfEnabled
    1.00,    // CutoffEnabled
    1.00,    // LateStageTap
    1.00,    // Interpolation
}};

bool g_tablesInitialized = false;

void ensureTablesInitialized()
{
    if (!g_tablesInitialized)
    {
        std::srand(0x434C5344);
        AudioLib::ValueTables::Init();
        CloudSeed::FastSin::Init();
        g_tablesInitialized = true;
    }
}

struct WasmCloudSeedInstance
{
    std::unique_ptr<CloudSeed::ReverbController> reverb;
    std::array<double, kMaxChunkFrames> inL{};
    std::array<double, kMaxChunkFrames> inR{};
    std::array<double, kMaxChunkFrames> outL{};
    std::array<double, kMaxChunkFrames> outR{};
};

std::vector<std::unique_ptr<WasmCloudSeedInstance>> g_instances;

WasmCloudSeedInstance *getInstance(int32_t handle)
{
    if (handle <= 0 || static_cast<size_t>(handle) > g_instances.size())
    {
        return nullptr;
    }
    return g_instances[static_cast<size_t>(handle - 1)].get();
}

int findParamIndex(const std::string &name)
{
    for (int i = 0; i < kParamCount; ++i)
    {
        if (name == kParamNames[static_cast<size_t>(i)])
        {
            return i;
        }
    }
    return -1;
}

double clamp01(double v)
{
    if (!(v >= 0.0))
        return 0.0;
    if (v > 1.0)
        return 1.0;
    return v;
}

// Parses CloudSeed JSON preset objects ({ "InputMix": 0.0, ... } or { "parameters": { ... } }).
int parseAndApplyJsonPreset(CloudSeed::ReverbController &reverb, const char *data, size_t len)
{
    int applied = 0;
    size_t pos = 0;

    auto skipWs = [&]() {
        while (pos < len && std::isspace(static_cast<unsigned char>(data[pos])))
        {
            ++pos;
        }
    };

    while (pos < len)
    {
        skipWs();
        if (pos >= len)
        {
            break;
        }

        std::string key;
        if (data[pos] == '"')
        {
            ++pos; // opening quote
            while (pos < len && data[pos] != '"')
            {
                if (data[pos] == '\\' && pos + 1 < len)
                {
                    ++pos;
                }
                key.push_back(data[pos++]);
            }
            if (pos >= len)
            {
                break;
            }
            ++pos; // closing quote
        }
        else if (std::isalpha(static_cast<unsigned char>(data[pos])))
        {
            while (pos < len &&
                   (std::isalnum(static_cast<unsigned char>(data[pos])) || data[pos] == '_'))
            {
                key.push_back(data[pos++]);
            }
        }
        else
        {
            ++pos;
            continue;
        }

        skipWs();
        if (pos >= len || data[pos] != ':')
        {
            continue;
        }
        ++pos; // ':'
        skipWs();
        if (pos >= len)
        {
            break;
        }

        const char c = data[pos];
        if (c == '-' || c == '+' || c == '.' || (c >= '0' && c <= '9'))
        {
            char *endPtr = nullptr;
            std::string numSlice(data + pos, std::min<size_t>(64, len - pos));
            const double val = std::strtod(numSlice.c_str(), &endPtr);
            if (endPtr != numSlice.c_str())
            {
                pos += static_cast<size_t>(endPtr - numSlice.c_str());
                const int idx = findParamIndex(key);
                if (idx >= 0)
                {
                    reverb.SetParameter(static_cast<Parameter>(idx), clamp01(val));
                    ++applied;
                }
            }
        }
    }

    return applied;
}

} // namespace

extern "C"
{

    WASM_EXPORT int32_t wasm_fx_get_block_size() { return kBlockSize; }

    WASM_EXPORT int32_t wasm_fx_create(float sample_rate)
    {
        if (!(sample_rate > 0.0f))
        {
            sample_rate = 48000.0f;
        }

        try
        {
            ensureTablesInitialized();
            auto inst = std::make_unique<WasmCloudSeedInstance>();
            inst->reverb =
                std::make_unique<CloudSeed::ReverbController>(static_cast<int>(sample_rate));

            for (int i = 0; i < kParamCount; ++i)
            {
                inst->reverb->SetParameter(static_cast<Parameter>(i),
                                           kDefaultPreset[static_cast<size_t>(i)]);
            }
            inst->reverb->ClearBuffers();

            for (size_t i = 0; i < g_instances.size(); ++i)
            {
                if (!g_instances[i])
                {
                    g_instances[i] = std::move(inst);
                    return static_cast<int32_t>(i + 1);
                }
            }
            g_instances.push_back(std::move(inst));
            return static_cast<int32_t>(g_instances.size());
        }
        catch (...)
        {
            return 0;
        }
    }

    WASM_EXPORT void wasm_fx_destroy(int32_t handle)
    {
        if (handle <= 0 || static_cast<size_t>(handle) > g_instances.size())
        {
            return;
        }
        g_instances[static_cast<size_t>(handle - 1)].reset();
    }

    WASM_EXPORT int32_t wasm_fx_load_preset(int32_t handle, const uint8_t *bytes, int32_t len)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst || !bytes || len <= 0)
        {
            return 0;
        }

        try
        {
            const int applied = parseAndApplyJsonPreset(
                *inst->reverb, reinterpret_cast<const char *>(bytes), static_cast<size_t>(len));
            if (applied > 0)
            {
                inst->reverb->ClearBuffers();
                return 1;
            }

            // Fallback: raw float32 array of all 46 parameters
            if (len == kParamCount * static_cast<int32_t>(sizeof(float)))
            {
                float vals[kParamCount];
                std::memcpy(vals, bytes, sizeof(vals));
                for (int i = 0; i < kParamCount; ++i)
                {
                    inst->reverb->SetParameter(static_cast<Parameter>(i),
                                               clamp01(static_cast<double>(vals[i])));
                }
                inst->reverb->ClearBuffers();
                return 1;
            }

            return 0;
        }
        catch (...)
        {
            return 0;
        }
    }

    WASM_EXPORT int32_t wasm_fx_param_count(int32_t handle)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst)
        {
            return 0;
        }
        return kParamCount;
    }

    WASM_EXPORT const char *wasm_fx_param_name(int32_t handle, int32_t index)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst || index < 0 || index >= kParamCount)
        {
            return "";
        }
        return kParamNames[static_cast<size_t>(index)];
    }

    WASM_EXPORT void wasm_fx_set_param(int32_t handle, int32_t index, float normalized_0_to_1)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst || index < 0 || index >= kParamCount)
        {
            return;
        }
        inst->reverb->SetParameter(static_cast<Parameter>(index),
                                   clamp01(static_cast<double>(normalized_0_to_1)));
    }

    WASM_EXPORT float wasm_fx_get_param(int32_t handle, int32_t index)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst || index < 0 || index >= kParamCount)
        {
            return 0.0f;
        }
        return static_cast<float>(inst->reverb->GetAllParameters()[index]);
    }

    WASM_EXPORT void wasm_fx_process_32(int32_t handle, const float *in_l, const float *in_r,
                                        float *out_l, float *out_r, int32_t frames)
    {
        WasmCloudSeedInstance *inst = getInstance(handle);
        if (!inst || !in_l || !in_r || !out_l || !out_r || frames <= 0)
        {
            return;
        }

        int32_t offset = 0;
        while (offset < frames)
        {
            const int32_t chunk = std::min<int32_t>(kMaxChunkFrames, frames - offset);
            for (int32_t i = 0; i < chunk; ++i)
            {
                inst->inL[static_cast<size_t>(i)] = static_cast<double>(in_l[offset + i]);
                inst->inR[static_cast<size_t>(i)] = static_cast<double>(in_r[offset + i]);
            }

            double *inputs[2] = {inst->inL.data(), inst->inR.data()};
            double *outputs[2] = {inst->outL.data(), inst->outR.data()};
            inst->reverb->Process(inputs, outputs, static_cast<int>(chunk));

            for (int32_t i = 0; i < chunk; ++i)
            {
                out_l[offset + i] = static_cast<float>(inst->outL[static_cast<size_t>(i)]);
                out_r[offset + i] = static_cast<float>(inst->outR[static_cast<size_t>(i)]);
            }
            offset += chunk;
        }
    }

    WASM_EXPORT const char *wasm_fx_source_info()
    {
#ifndef CLOUDSEED_WASM_SOURCE_COMMIT
#define CLOUDSEED_WASM_SOURCE_COMMIT "unknown"
#endif
#ifndef CLOUDSEED_WASM_SOURCE_URL
#define CLOUDSEED_WASM_SOURCE_URL "https://github.com/signalsandsorcery/cloudseed-wasm-headless"
#endif
        return "MIT " CLOUDSEED_WASM_SOURCE_URL " " CLOUDSEED_WASM_SOURCE_COMMIT;
    }

} // extern "C"
