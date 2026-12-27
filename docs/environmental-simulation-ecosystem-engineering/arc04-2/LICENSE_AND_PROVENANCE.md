# Licence and provenance (ARC 04.2)

Every inspected repository is pinned by commit, selected file path and SHA-256 in RESEARCH_MANIFEST.json; full checkouts remain in ignored .local/.

## Policy applied

- GPL-3.0, AGPL-3.0, LGPL-2.1/3.0, CeCILL-C, CC BY-NC-SA 4.0 and binary-only/no-reverse-engineering sources were consulted as references only. No code, solver inputs, binaries, headers or prose were copied into tracked files.
- MIT, BSD-3-Clause, Apache-2.0 and public-domain sources were inspected as engineering references; where concepts influenced a specialist skill, the skill records the source as conceptual background and no verbatim code or text was copied.
- CC BY 4.0 field-guide material (game-development-constitution) is cited as reference only; any future verbatim adaptation must carry attribution.
- OSM data (ODbL), imagery/DEM/LiDAR datasets and drone captures remain the user's responsibility for attribution, privacy and geolocation metadata. No datasets are bundled.
- GitHub API NOASSERTION licences were resolved from LICENSE files where present (PDAL BSD-3-Clause, GDAL MIT-style, gvdb-voxels Apache-2.0, mantaflow Apache-2.0, OpenAleaLab CeCILL-C); unresolved or missing licences (openalea umbrella, Leaf, lpy ambiguous LICENSE.txt, mrSutivu, HY031116) were never adapted.

## Provenance register

registry/skill-provenance.json gained a row for each of the 57 combined research records using ENVIRONMENTAL_ARC042_* dispositions (KNOWLEDGE_ADAPTATION, REFERENCE_ONLY, REJECTED, ALREADY_COVERED), plus 14 ORIGINAL_AUTHORED_ARC04_2 rows for the new specialist skills. The 84 master-archive quarantine rows and 3 Claude-hook quarantine rows required by regression tests are unchanged.

Every new skill package contains original prose, original JSON schemas/templates and original deterministic Python self-tests. No downloaded script was executed; templates run on synthetic data only.
