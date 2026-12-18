# Remaining integration work

- Verify capture and restoration in a disposable UE 5.8.4 project. Exercise placed and runtime identity, cell unload/reload, Mass representation transitions, damaged structures, vegetation and terrain.
- Measure entity throughput, memory, deterministic replay and streaming latency in the native environment. Compare Oodle and other enabled Unreal codecs against representative data.
- Exercise process termination, power-loss recovery and cross-partition publish semantics on the intended filesystem. Add retained revisions where recovery demands fallback.
- Define approved native payload schemas and migration policies per adapter. Test native C++ and Python clients with golden fixtures.
- Consider framed LZ4 or Zstandard after project measurements, review and bounded decoder integration. Current measurements cover local codec calls on synthetic data.
