# Maintenance and repair

`maintenance_inventory_review` accepts exported asset IDs, content digests, references and optional redirector targets. It finds missing references, naming violations, duplicate-content candidates and redirectors with bounded input and output. Identical digests establish a review candidate. They do not authorize deduplication or redirector repair.

The operator flow is detect, diagnose, propose, authorize, repair, verify. Keep each edit reversible and verify native readback before accepting it. The new handler always returns `mutation_authorized: false`. Blueprint/cook diagnostics, live Asset Registry enumeration, dependency audits and cache maintenance still use the existing tooling or require separate native integration. No automatic repair occurred.
