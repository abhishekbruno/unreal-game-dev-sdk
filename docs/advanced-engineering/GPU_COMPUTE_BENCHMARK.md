# Standalone GPU compute benchmark

NVIDIA RTX 2050 on Windows. DXC compiled the HLSL candidate as shader model 6.0. D3DCompile compiled the same source for the D3D11 hardware fixture. Every GPU output word matched the independent CPU reference. One warm-up and eight timed repetitions per size. Buffer bytes cover the requested output, readback and constants and exclude driver allocations.

| Elements | CPU median µs | Upload submission median µs | GPU dispatch median µs | Readback and wait median µs | GPU total median µs | Buffer bytes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 1.25 | 1.40 | 5.12 | 45.70 | 47.40 | 8,016 |
| 10,000 | 11.85 | 1.55 | 5.12 | 38.85 | 41.00 | 80,016 |
| 50,000 | 67.50 | 2.05 | 7.17 | 66.45 | 73.60 | 400,016 |

The CPU led end-to-end at all three sizes. The SDK keeps its bounded CPU fallback. The standalone benchmark reports device/API failures. Unreal RDG dispatch remains unverified.

In an x64 Visual Studio Developer Command Prompt, compile with **cl /std:c++17 /EHsc /O2 benchmarks/sdk-compute/NoiseD3D11.cpp /link d3d11.lib d3dcompiler.lib dxgi.lib** and run **NoiseD3D11.exe unreal/Shaders/SdkNoiseFixture.hlsl**. DXC validation used **dxc -T cs_6_0 -E MainCS**. Raw results are in the ignored evidence vault.
