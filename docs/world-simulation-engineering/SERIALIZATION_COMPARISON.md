# Serialization selection

Version 1 uses strict JSON envelopes and an adapter-owned JSON object encoded as exact UTF-8 text. Rust MCP, Unreal C++, Python and offline workers can exchange these documents with their existing JSON libraries. Integer revisions stop at 2^53−1 for cross-language exactness. Use SDK-normalized envelope bytes for delta hashes. Inner JSON whitespace and key order are part of the payload bytes, so producers should use stable formatting.

rkyv can access archived data after byte validation. It requires a pinned archive format, configuration, alignment and endianness. It remains a candidate for Rust-owned bulk data. FlatBuffers offers C++, Rust and Python schema interoperability. Use its verifier with explicit vector, depth and table limits. Preserve field IDs, append compatible fields, and negotiate the root identifier and schema version. It remains a candidate for a measured inter-language bottleneck.

Version 1 rejects unknown envelope fields and versions. Adapter-specific upgrades must occur on validated data and be independently versioned. The producing adapter should validate duplicate keys, numeric range, references and value semantics before trusting its payload.
