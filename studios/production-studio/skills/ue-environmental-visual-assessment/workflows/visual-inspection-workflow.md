# Visual inspection workflow

1. **Define scenario matrix**: states (dry, rain onset, peak, drying; calm, storm; accumulation, melt; decay stages; day/dusk/night) x cameras (close-up, mid, wide/aerial, reverse/underwater) x quality tiers. Keep a manageable core set and record it.
2. **Lock capture conditions**: map/build commit, camera transforms/FOV, exposure settings, time-of-day, weather/time state, cvars, resolution, editor/PIE/game build method. Use fixed camera setup so before/after images align.
3. **Capture**: run fixture or editor capture; save images/sequences under `.local/evidence/...` (not tracked); generate metadata manifest with actual files, resolutions, timestamps, sha256, scenario/camera IDs (template `evidence-manifest.json`). Ensure screenshots actually rendered (not black/missing).
4. **Screen technical validity**: open images/logs, check they show the intended scene (not default map/black frame/UI blocking), check resolution and no obvious shader failure. If capture failed, mark NOT_VERIFIED and record the failure; do not fabricate.
5. **Inspect full frame**: composition, lighting, fog/exposure, weather readability, main simulation visible, performance tier context.
6. **Inspect 100% crops/details**: waterline/foam, puddles/trails, window droplets, snow edges/tracks, leaf alpha, rust/moss streaks, horizon/seams, fog bounds, aliasing/noise.
7. **Inspect sequences**: motion continuity, wave speed/loops, rain/wind alignment, track/melt progression, no popping/teleporting; step frames if needed.
8. **Cross-view/state/tier consistency**: compare close vs wide, state transitions, Low vs High visual differences; confirm no obvious cheating/faked state.
9. **Log defects**: use `templates/assessment-sheet.md`; assign ID/severity/evidence reference/owner; propose concrete fix and re-capture target.
10. **Re-verify fixes**: paired before/after at identical camera/state; mark defects fixed/open/regressed; update evidence manifest with real files/checksums; produce final verdict per scenario with honest limitations.
