# License compliance

See [the resource audit](RESOURCE_AUDIT.md) for pinned license evidence. MIT references require retaining applicable copyright and permission notices when redistributing covered material. Apache-2.0 references require the license, applicable notices and modified-file marking where relevant. Follow the file-specific terms for bundled dependencies and Unreal assets.

For redb, retain the selected license terms if redistributed. Zstandard has BSD and GPL alternatives subject to file-level terms. LZ4 separates BSD library code from tools, examples and tests that default to GPL terms. Any future vendoring requires component-level review.

This change adds original SDK material and uses the already-locked sha2 dependency. The raw archives, extracted sources and local benchmark DLL remain in the ignored vault.
