# Asset Detailing Checklist

- Verify collision complexity matches gameplay traversal (simple box/convex for props, per-poly only where needed).
- Verify `is_dirty == false` and on-disk SHA-256 via `uesdk assets inspect`.
