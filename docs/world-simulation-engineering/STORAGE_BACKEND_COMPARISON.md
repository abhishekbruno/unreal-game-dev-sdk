# Storage backend selection

The SDK already uses Python SQLite for the native source index. The checkpoint template uses a separate operator-authorized SQLite database and the same standard-library driver. Use an immediate transaction and expected-revision comparison. Test directory permissions, durability modes and process termination on the target filesystem before deployment.

redb's transactions and page-store design offer Rust-native ordered keys, transactional updates and reopen recovery. The incoming Cargo manifest declares Rust 1.90 and optional features. Its disposition is reference-only. The SDK has no workload measurement that justifies a second database engine.

Production candidates should measure write amplification, p95 commit latency, reopen time, snapshot consistency and peak memory with the same spatial distribution and durability settings. The current SQLite template tests logical rollback and stale revisions. Process/power-loss and long-term retention remain integration tests.
