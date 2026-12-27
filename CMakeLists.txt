cmake_minimum_required(VERSION 3.20)
project(cloudseed-wasm-headless LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_library(cloudseed_core STATIC
  CloudSeed/FastSin.cpp
  CloudSeed/AudioLib/Biquad.cpp
  CloudSeed/AudioLib/ShaRandom.cpp
  CloudSeed/AudioLib/ValueTables.cpp
  CloudSeed/Utils/Sha256.cpp
)

target_include_directories(cloudseed_core PUBLIC
  ${CMAKE_CURRENT_SOURCE_DIR}/CloudSeed
)

target_compile_options(cloudseed_core PRIVATE -O3)
if(EMSCRIPTEN)
  target_compile_options(cloudseed_core PRIVATE -msimd128)
endif()

set(CLOUDSEED_WASM_SOURCE_COMMIT "unknown" CACHE STRING "Source commit hash embedded in wasm_fx_source_info()")
set(CLOUDSEED_WASM_SOURCE_URL "https://github.com/signalsandsorcery/cloudseed-wasm-headless" CACHE STRING "Source repository URL")

add_executable(cloudseed_fx
  src/cloudseed_wasm_abi.cpp
)

target_link_libraries(cloudseed_fx PRIVATE cloudseed_core)

target_compile_definitions(cloudseed_fx PRIVATE
  CLOUDSEED_WASM_SOURCE_COMMIT="${CLOUDSEED_WASM_SOURCE_COMMIT}"
  CLOUDSEED_WASM_SOURCE_URL="${CLOUDSEED_WASM_SOURCE_URL}"
)

target_compile_options(cloudseed_fx PRIVATE -O3)

if(EMSCRIPTEN)
  target_compile_options(cloudseed_fx PRIVATE -msimd128)
  set_target_properties(cloudseed_fx PROPERTIES
    OUTPUT_NAME "cloudseed_fx"
    SUFFIX ".mjs"
  )

  target_link_options(cloudseed_fx PRIVATE
    -O3
    -msimd128
    -sINITIAL_MEMORY=268435456
    -sALLOW_MEMORY_GROWTH=0
    -sSTACK_SIZE=2097152
    -sMODULARIZE=1
    -sEXPORT_ES6=1
    -sEXPORT_NAME=createCloudSeedFx
    -sENVIRONMENT=web,webview,worker,worklet,node
    -sNO_EXIT_RUNTIME=1
    -sFILESYSTEM=0
    -sEXPORTED_FUNCTIONS=['_malloc','_free','_wasm_fx_get_block_size','_wasm_fx_create','_wasm_fx_destroy','_wasm_fx_load_preset','_wasm_fx_param_count','_wasm_fx_param_name','_wasm_fx_set_param','_wasm_fx_get_param','_wasm_fx_process_32','_wasm_fx_source_info']
    -sEXPORTED_RUNTIME_METHODS=['HEAPF32','HEAPU8','UTF8ToString','stringToUTF8','lengthBytesUTF8']
  )

  configure_file(
    ${CMAKE_CURRENT_SOURCE_DIR}/src/cloudseed_fx.worklet.mjs
    ${CMAKE_CURRENT_BINARY_DIR}/cloudseed_fx.worklet.mjs
    COPYONLY
  )
endif()
