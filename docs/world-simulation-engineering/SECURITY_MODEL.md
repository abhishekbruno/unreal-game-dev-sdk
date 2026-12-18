# Security model

The SDK archive auditor uses an exact name/size allowlist, bounds the expanded size and entry count, checks CRC, rejects Windows device names and traversal, and stages extraction in the ignored vault. Symlink entries are omitted. Existing extracted trees are retained on rerun. Treat all archive contents as untrusted inputs and keep private download metadata local.

The three Rust MCP tools accept bounded JSON documents and have no filesystem parameters. The limit applies to the decoded document after MCP transport parsing. Deploy an MCP message limit at the transport boundary for untrusted clients. CRC and SHA-256 detect accidental corruption and bind delta bytes to a base revision. An authenticated transport or signed checkpoint is required when hostile producers control both the bytes and their digest.

The SQLite template uses a caller-owned connection, validates stored byte lengths and requires a complete zlib stream with exact output size and SHA-256. Reject concatenated frames and trailing bytes. Before enabling LZ4 or Zstandard, require an explicit raw size and ceiling, header validation, exact input/output consumption and a bounded window size. Apply class and asset allowlists before any native restoration. Commit only complete, validated generations.
