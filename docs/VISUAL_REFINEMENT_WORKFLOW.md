# Visual Refinement Workflow (SDK V2.2)

## Purpose
Standardize the iterative 14-stage visual critique and refinement loop in **Visual Studio** and **Production Studio** (`sdk-visual`).

## Loop
1. `Art Direction` → `Reference Analysis` → `Geometry Construction` → `Structural Detailing`
2. `Material Generation` → `Surface Imperfections` → `Physical Lighting` → `Occlusion & Atmosphere`
3. `Screenshot Capture` (multi-angle: exterior, interior hero, corridor/detail, overhead/transition — never one favorable angle)
4. `Visual Critique` (`uesdk visual inspect` + multimodal agent inspection checking smoothness, floating actors, missing contact shadows, blown emissives, excessive fog/bloom, UV stretch, density)
5. `Corrective Action Plan` → `Guarded Refinement` (preserving `SDK_MANAGED` ownership) → `Performance Validation` → `Quality Certification` (`uesdk visual certify`, separating automated checks, agent assessment, measured performance, and operator human rating).
