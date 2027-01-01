# Phase 1 Environment Audit

## Blender
- Executable: `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`
- Version: `5.3.1` (build hash `6dba84d904e6`, 2026-12-08)
- Python: `3.13.13`
- Only installation found under `C:\Program Files\Blender Foundation`.

## Canonical version
Blender `5.3.1` (README already states 5.3.1). No contradiction found for installed runtime. Note legacy docs may reference 4.5.9 LTS / 5.2; these are stale claims.

## Unreal
- README states UE `5.8.4` at `D:\UE_5.8`. Not live-verified in this phase.

## Tests
- `python -m pytest tests -q`: 51 passed, 7 failed (pre-existing registry/skill path failures due to consolidation moves).
