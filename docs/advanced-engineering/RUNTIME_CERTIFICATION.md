# Runtime evidence and limits

| Workstream | Verified evidence | Remaining gap |
| --- | --- | --- |
| Advanced simulations | Release serial/parallel benchmark and identical staged output. Component tests cover cancellation, failure and read-only spatial concurrency. | No engine-owned parallel task graph or gameplay certification. |
| Native runtime | UE 5.8.4 editor commandlet read back a transform derived from a Rust MCP response. Versioned same-world exchange has offline tests. | No live PIE/standalone SDK-driven gameplay, editor restart/lifecycle verification or approved bridge application. |
| GPU compute | D3D11 physical RTX 2050 dispatch, independent CPU parity, GPU timestamp and full readback latency. DXC compiled the DXIL candidate. | No Unreal RDG dispatch, runtime shader binding, device-loss test or broad compute certification. |
| Creation and optimization | Dimensioned L1 housing, bounded asset/material audit, capture comparison and inventory review. | No authored hero/environment/character result, optimization/rollback run or end-to-end quality certification. |

No Ironvale changes, application deployment or push occurred. No subjective visual acceptance is claimed. The editor fixture uses NullRHI and therefore supplies no screenshot or rendering-quality evidence. Artifacts are reported in `.local/advanced-engineering-evidence`. Additional expenditure was ₹0.
