//! Bounded, engine-independent simulation checkpoint and forward delta contract.
use crate::{SdkError, SdkResult};
use serde::{Deserialize, Serialize, de::DeserializeOwned};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use uuid::Uuid;

const VERSION: u32 = 1;
pub const MAX_DOCUMENT: usize = 4 * 1024 * 1024;
const MAX_RECORDS: usize = 8192;
const MAX_STATE: usize = 64 * 1024;
pub(crate) const MAX_REVISION: u64 = (1 << 53) - 1;

#[derive(Clone, Debug, Deserialize, Eq, PartialEq, Serialize)]
#[serde(deny_unknown_fields)]
struct Record {
    id: String,
    owner: String,
    chunk: String,
    // An adapter-owned JSON document stored as exact UTF-8 text. None is a tombstone.
    #[serde(deserialize_with = "Option::deserialize")]
    state: Option<String>,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Snapshot {
    version: u32,
    world: String,
    revision: u64,
    records: Vec<Record>,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Delta {
    version: u32,
    world: String,
    base_revision: u64,
    revision: u64,
    base_sha256: String,
    target_sha256: String,
    upserts: Vec<Record>,
}

fn invalid(reason: &str) -> SdkError {
    SdkError::Workflow(format!("world state: {reason}"))
}

fn decode<T: DeserializeOwned>(input: &str) -> SdkResult<T> {
    if input.len() > MAX_DOCUMENT {
        return Err(invalid("document exceeds byte limit"));
    }
    Ok(serde_json::from_str(input)?)
}

fn encode<T: Serialize>(value: &T) -> SdkResult<String> {
    // Bound output during serialization, including JSON escaping expansion.
    struct Bounded(Vec<u8>);
    impl std::io::Write for Bounded {
        fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
            if bytes.len() > MAX_DOCUMENT - self.0.len() {
                return Err(std::io::Error::other("document exceeds byte limit"));
            }
            self.0.extend_from_slice(bytes);
            Ok(bytes.len())
        }
        fn flush(&mut self) -> std::io::Result<()> {
            Ok(())
        }
    }
    let mut output = Bounded(Vec::new());
    serde_json::to_writer(&mut output, value)?;
    String::from_utf8(output.0).map_err(|_| invalid("invalid UTF-8"))
}

fn stable_id(id: &str) -> bool {
    Uuid::parse_str(id).is_ok_and(|uuid| !uuid.is_nil() && uuid.to_string() == id)
}

fn label(value: &str) -> bool {
    !value.is_empty()
        && value.len() <= 64
        && value
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'-')
}

fn validate_header(version: u32, world: &str, revision: u64) -> SdkResult<()> {
    if version != VERSION || !stable_id(world) || revision > MAX_REVISION {
        return Err(invalid(
            "unsupported version, invalid world ID or invalid revision",
        ));
    }
    Ok(())
}

fn validate_records(records: &[Record]) -> SdkResult<()> {
    if records.len() > MAX_RECORDS {
        return Err(invalid("record count exceeds limit"));
    }
    if records.windows(2).any(|w| w[0].id >= w[1].id) {
        return Err(invalid("record IDs must be sorted and unique"));
    }
    for record in records {
        if !stable_id(&record.id) || !label(&record.owner) || !label(&record.chunk) {
            return Err(invalid("invalid record ID, owner or chunk"));
        }
        if let Some(state) = &record.state {
            if state.len() > MAX_STATE {
                return Err(invalid("record state exceeds byte limit"));
            }
            serde_json::from_str::<serde_json::Map<String, serde_json::Value>>(state)?;
        }
    }
    Ok(())
}

fn snapshot(input: &str) -> SdkResult<Snapshot> {
    let snapshot: Snapshot = decode(input)?;
    validate_header(snapshot.version, &snapshot.world, snapshot.revision)?;
    validate_records(&snapshot.records)?;
    Ok(snapshot)
}

pub(crate) fn digest(document: &str) -> String {
    use std::fmt::Write;
    let mut hex = String::with_capacity(64);
    for byte in Sha256::digest(document.as_bytes()) {
        write!(hex, "{byte:02x}").expect("writing to String cannot fail");
    }
    hex
}

/// Validate and normalize the envelope. Adapter-owned state text is preserved.
pub fn validate_snapshot(input: &str) -> SdkResult<String> {
    encode(&snapshot(input)?)
}

/// Bind offline replay to an exact normalized checkpoint and its durable world/revision.
pub fn checkpoint_identity(input: &str) -> SdkResult<(Uuid, u64, String)> {
    let checkpoint = snapshot(input)?;
    let world = Uuid::parse_str(&checkpoint.world).expect("validated checkpoint world UUID");
    Ok((world, checkpoint.revision, digest(&encode(&checkpoint)?)))
}

/// Compare complete checkpoints. Deletion must be expressed as a tombstone.
pub fn create_delta(base: &str, target: &str) -> SdkResult<String> {
    let base = snapshot(base)?;
    let target = snapshot(target)?;
    if base.world != target.world || base.revision >= target.revision {
        return Err(invalid(
            "delta requires the same world and a newer revision",
        ));
    }
    let mut upserts = Vec::new();
    let mut previous = base.records.iter().peekable();
    for record in &target.records {
        if let Some(old) = previous.peek() {
            if old.id < record.id {
                return Err(invalid("missing record requires a tombstone"));
            }
            if old.id == record.id {
                let old = previous.next().expect("peeked record");
                if old.owner != record.owner {
                    return Err(invalid("owner cannot change"));
                }
                if old == record {
                    continue;
                }
            }
        }
        upserts.push(record.clone());
    }
    if previous.next().is_some() {
        return Err(invalid("missing record requires a tombstone"));
    }
    encode(&Delta {
        version: VERSION,
        world: base.world.clone(),
        base_revision: base.revision,
        revision: target.revision,
        base_sha256: digest(&encode(&base)?),
        target_sha256: digest(&encode(&target)?),
        upserts,
    })
}

/// Reconstruct a checkpoint only when the base and reconstructed target match.
pub fn apply_delta(base: &str, delta: &str) -> SdkResult<String> {
    let base = snapshot(base)?;
    let delta: Delta = decode(delta)?;
    validate_header(delta.version, &delta.world, delta.revision)?;
    validate_records(&delta.upserts)?;
    if delta.world != base.world
        || delta.base_revision != base.revision
        || delta.revision <= base.revision
        || delta.base_sha256 != digest(&encode(&base)?)
    {
        return Err(invalid("delta does not match the base"));
    }
    let mut records: BTreeMap<_, _> = base
        .records
        .into_iter()
        .map(|r| (r.id.clone(), r))
        .collect();
    for record in delta.upserts {
        if records
            .get(&record.id)
            .is_some_and(|old| old.owner != record.owner)
        {
            return Err(invalid("owner cannot change"));
        }
        records.insert(record.id.clone(), record);
    }
    if records.len() > MAX_RECORDS {
        return Err(invalid("reconstructed record count exceeds limit"));
    }
    let reconstructed = encode(&Snapshot {
        version: VERSION,
        world: base.world,
        revision: delta.revision,
        records: records.into_values().collect(),
    })?;
    if delta.target_sha256 != digest(&reconstructed) {
        return Err(invalid("reconstructed checkpoint digest mismatch"));
    }
    Ok(reconstructed)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fixture(revision: u64, state: serde_json::Value) -> String {
        serde_json::json!({
            "version": 1, "world": "86e40c6c-f264-4024-9cb5-38b874f0ff89",
            "revision": revision, "records": [{
                "id": "9aa01199-f368-4e94-9f10-0ef0e073e1d2",
                "owner": "vegetation", "chunk": "north", "state": state
            }]
        })
        .to_string()
    }

    #[test]
    fn round_trip_tombstone_and_reject_stale_or_corrupted_delta() {
        let base = fixture(0, serde_json::json!("{\"health\":42}"));
        let target = fixture(1, serde_json::Value::Null);
        let delta = create_delta(&base, &target).unwrap();
        assert_eq!(
            apply_delta(&base, &delta).unwrap(),
            validate_snapshot(&target).unwrap()
        );
        assert!(apply_delta(&target, &delta).is_err());
        assert!(apply_delta(&base, &delta.replace("north", "south")).is_err());
        assert!(create_delta(&base, &target.replace("vegetation", "terrain")).is_err());
    }

    #[test]
    fn rejects_invalid_schema_id_state_and_bounds() {
        let valid = fixture(0, serde_json::Value::Null);
        assert!(validate_snapshot(&valid.replace("\"version\":1", "\"version\":2")).is_err());
        assert!(validate_snapshot(&valid.replace("9aa01199", "9AA01199")).is_err());
        assert!(validate_snapshot(&fixture(0, serde_json::json!("[1]"))).is_err());
        assert!(validate_snapshot(&" ".repeat(MAX_DOCUMENT + 1)).is_err());
    }
}
