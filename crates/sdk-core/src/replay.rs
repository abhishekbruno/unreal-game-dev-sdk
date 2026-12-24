//! Exact offline clock and canonical replay input. Engine simulation stays outside this module.
use std::collections::BTreeSet;

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use uuid::Uuid;

use crate::{SdkError, SdkResult, world_state};

const UNITS_PER_TICK: u128 = 1_000_000_000;
const MAX_RATE: u32 = 10_000;
const MAX_STEPS: u32 = 256;
const MAX_PENDING_TICKS: u128 = 1_000_000;
const MAX_EVENTS: usize = 8_192;
const MAX_EVENT_BYTES: usize = 4_096;
const MAX_PAYLOAD_BYTES: usize = 1024 * 1024;
const MAX_REPLAY_FRAMES: usize = 256;
const MAX_REPLAY_WORK_BYTES: usize = 128 * 1024 * 1024;

fn invalid(reason: &str) -> SdkError {
    SdkError::Workflow(format!("simulation replay: {reason}"))
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize)]
pub struct Advance {
    pub through_tick: u64,
    pub steps: u32,
    pub pending_ticks: u64,
    /// Excess accumulator units, with one billion units equal to one tick.
    pub fractional_units: u32,
}

pub struct FixedClock {
    tick: u64,
    rate_hz: u32,
    max_steps: u32,
    pending: u128,
}

impl FixedClock {
    pub fn new(initial_tick: u64, rate_hz: u32, max_steps: u32) -> SdkResult<Self> {
        if initial_tick > world_state::MAX_REVISION
            || !(1..=MAX_RATE).contains(&rate_hz)
            || !(1..=MAX_STEPS).contains(&max_steps)
        {
            return Err(invalid("invalid tick, rate or catch-up limit"));
        }
        Ok(Self {
            tick: initial_tick,
            rate_hz,
            max_steps,
            pending: 0,
        })
    }

    /// Excess work stays queued and may be drained with an advance of zero nanoseconds.
    /// Over-limit calls leave both the clock and accumulated debt unchanged.
    pub fn advance_ns(&mut self, elapsed: u64) -> SdkResult<Advance> {
        let pending = self.pending + u128::from(elapsed) * u128::from(self.rate_hz);
        let whole = pending / UNITS_PER_TICK;
        if whole > MAX_PENDING_TICKS || whole > u128::from(world_state::MAX_REVISION - self.tick) {
            return Err(invalid("clock debt or tick range exceeded"));
        }
        let steps = whole.min(u128::from(self.max_steps)) as u32;
        self.tick += u64::from(steps);
        self.pending = pending - u128::from(steps) * UNITS_PER_TICK;
        Ok(Advance {
            through_tick: self.tick,
            steps,
            pending_ticks: (self.pending / UNITS_PER_TICK) as u64,
            fractional_units: (self.pending % UNITS_PER_TICK) as u32,
        })
    }
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct EventV1 {
    pub tick: u64,
    pub phase: u16,
    pub producer: Uuid,
    pub sequence: u32,
    pub kind: String,
    /// Exact adapter-owned object JSON. Runtime owners still validate the kind-specific schema.
    pub payload: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReplayV1 {
    pub version: u32,
    pub world: Uuid,
    pub seed: u64,
    pub initial_tick: u64,
    pub through_tick: u64,
    pub rate_hz: u32,
    pub max_steps: u32,
    pub base_revision: u64,
    pub base_sha256: String,
    pub events: Vec<EventV1>,
}

#[derive(Debug, Serialize)]
pub struct OrderedReplayV1 {
    pub version: u32,
    pub world: Uuid,
    pub seed: u64,
    pub initial_tick: u64,
    pub through_tick: u64,
    pub rate_hz: u32,
    pub max_steps: u32,
    pub base_revision: u64,
    pub base_sha256: String,
    pub events: Vec<EventV1>,
}

#[derive(Debug, Serialize)]
pub struct PreparedReplay {
    pub transcript_sha256: String,
    pub transcript: OrderedReplayV1,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ReplayFrame {
    pub tick: u64,
    pub event_count: usize,
    pub expected_state_sha256: String,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct DeltaReplayV1 {
    pub version: u32,
    pub input: ReplayV1,
    pub transcript_sha256: String,
    pub frames: Vec<ReplayFrame>,
}

#[derive(Debug, Serialize)]
#[serde(tag = "replay_status", rename_all = "snake_case")]
pub enum ReplayOutcome {
    Matched {
        through_tick: u64,
        checkpoint: String,
    },
    Diverged {
        first_divergent_tick: u64,
        expected_state_hash: String,
        actual_state_hash: String,
    },
}

/// Reconstruct an offline checkpoint by applying recorded StateDelta events. Other events are
/// notifications bound to the transcript and do not execute adapter-specific simulation.
pub fn verify_delta_replay(base: &str, envelope: DeltaReplayV1) -> SdkResult<ReplayOutcome> {
    if envelope.version != 1 || envelope.frames.len() > MAX_REPLAY_FRAMES {
        return Err(invalid("unsupported delta replay version or frame limit"));
    }
    let prepared = prepare_replay(base, envelope.input)?;
    let transcript = prepared.transcript;
    if transcript.through_tick - transcript.initial_tick != envelope.frames.len() as u64 {
        return Err(invalid("missing or extra replay frames"));
    }
    let mut cursor = 0;
    for (i, frame) in envelope.frames.iter().enumerate() {
        let tick = transcript.initial_tick + 1 + i as u64;
        if frame.tick != tick {
            return Err(invalid("missing or out-of-order replay frame"));
        }
        let count = transcript.events[cursor..].partition_point(|event| event.tick == tick);
        if count != frame.event_count {
            return Err(invalid(&format!("missing or extra events at tick {tick}")));
        }
        if frame.expected_state_sha256.len() != 64
            || !frame
                .expected_state_sha256
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        {
            return Err(invalid("invalid expected state digest"));
        }
        cursor += count;
    }
    if prepared.transcript_sha256 != envelope.transcript_sha256 {
        return Err(invalid("transcript digest mismatch"));
    }
    let mut current = world_state::validate_snapshot(base)?;
    let mut hash = world_state::digest(&current);
    let mut work = MAX_REPLAY_WORK_BYTES;
    let mut cursor = 0;
    for frame in envelope.frames {
        for event in &transcript.events[cursor..cursor + frame.event_count] {
            if event.kind == "StateDelta" {
                work = work
                    .checked_sub(current.len() + event.payload.len() + world_state::MAX_DOCUMENT)
                    .ok_or_else(|| invalid("reconstruction work budget exceeded"))?;
                current = world_state::apply_delta(&current, &event.payload).map_err(|error| {
                    invalid(&format!(
                        "invalid state delta at tick {}: {error}",
                        frame.tick
                    ))
                })?;
                hash = world_state::digest(&current);
            }
        }
        cursor += frame.event_count;
        if hash != frame.expected_state_sha256 {
            return Ok(ReplayOutcome::Diverged {
                first_divergent_tick: frame.tick,
                expected_state_hash: frame.expected_state_sha256,
                actual_state_hash: hash,
            });
        }
    }
    Ok(ReplayOutcome::Matched {
        through_tick: transcript.through_tick,
        checkpoint: current,
    })
}

/// Prepare deterministic input for an offline consumer. The digest covers SDK serialization
/// of the ordered transcript, not the simulation outcome or the source JSON representation.
pub fn prepare_replay(base: &str, mut request: ReplayV1) -> SdkResult<PreparedReplay> {
    FixedClock::new(request.initial_tick, request.rate_hz, request.max_steps)?;
    if request.version != 1
        || request.seed > world_state::MAX_REVISION
        || request.events.len() > MAX_EVENTS
        || request.through_tick < request.initial_tick
        || request.through_tick - request.initial_tick > MAX_PENDING_TICKS as u64
        || request.through_tick > world_state::MAX_REVISION
    {
        return Err(invalid("unsupported version, event count or replay window"));
    }
    let (world, revision, sha256) = world_state::checkpoint_identity(base)?;
    if (
        request.world,
        request.base_revision,
        request.base_sha256.as_str(),
    ) != (world, revision, sha256.as_str())
    {
        return Err(invalid("checkpoint identity does not match replay base"));
    }
    let mut identities = BTreeSet::new();
    let mut bytes_left = MAX_PAYLOAD_BYTES;
    for event in &request.events {
        if event.tick <= request.initial_tick
            || event.tick > request.through_tick
            || event.producer.is_nil()
            || event.kind.is_empty()
            || event.kind.len() > 64
            || !event
                .kind
                .bytes()
                .all(|b| b.is_ascii_alphanumeric() || b == b'-')
            || event.payload.len() > MAX_EVENT_BYTES
        {
            return Err(invalid(
                "invalid event bounds, producer, kind or payload length",
            ));
        }
        bytes_left = bytes_left
            .checked_sub(event.payload.len())
            .ok_or_else(|| invalid("event batch exceeds payload budget"))?;
        serde_json::from_str::<serde_json::Map<String, serde_json::Value>>(&event.payload)?;
        if !identities.insert((event.tick, event.producer, event.sequence)) {
            return Err(invalid("duplicate event identity"));
        }
    }
    request
        .events
        .sort_unstable_by_key(|e| (e.tick, e.phase, e.producer, e.sequence));
    let transcript = OrderedReplayV1 {
        version: request.version,
        world,
        seed: request.seed,
        initial_tick: request.initial_tick,
        through_tick: request.through_tick,
        rate_hz: request.rate_hz,
        max_steps: request.max_steps,
        base_revision: revision,
        base_sha256: sha256,
        events: request.events,
    };
    let serialized = serde_json::to_string(&transcript)?;
    if serialized.len() > world_state::MAX_DOCUMENT {
        return Err(invalid("ordered transcript exceeds document budget"));
    }
    Ok(PreparedReplay {
        transcript_sha256: world_state::digest(&serialized),
        transcript,
    })
}

/// Philox4x32-shaped input. Integers and word order are stable across host endianness.
#[derive(Debug, PartialEq, Eq)]
pub struct CounterAddress {
    pub counter: [u32; 4],
    pub key: [u32; 2],
}

/// Implementations must pin the algorithm/rounds and pass their published known-answer vectors
/// before being approved for use by a replay consumer.
pub trait CounterRandom {
    fn generate(&self, address: CounterAddress) -> [u32; 4];
}

/// V1 derivation uses a domain-separated key over world/producer/entity and seed. Tick and draw
/// occupy separate 64-bit lanes. Each draw addresses four raw words from an approved backend.
pub fn counter_address(
    seed: u64,
    world: Uuid,
    producer: Uuid,
    entity: Uuid,
    tick: u64,
    draw: u64,
) -> SdkResult<CounterAddress> {
    if world.is_nil() || producer.is_nil() || entity.is_nil() || tick > world_state::MAX_REVISION {
        return Err(invalid("invalid random stream identity"));
    }
    let mut hash = Sha256::new();
    hash.update(b"uesdk/simulation/random123-address/v1");
    hash.update(seed.to_le_bytes());
    hash.update(world.as_bytes());
    hash.update(producer.as_bytes());
    hash.update(entity.as_bytes());
    let digest = hash.finalize();
    Ok(CounterAddress {
        counter: [
            tick as u32,
            (tick >> 32) as u32,
            draw as u32,
            (draw >> 32) as u32,
        ],
        key: [
            u32::from_le_bytes(digest[..4].try_into().expect("four bytes")),
            u32::from_le_bytes(digest[4..8].try_into().expect("four bytes")),
        ],
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rational_clock_retains_debt_and_pacing_partitions_agree() {
        let mut a = FixedClock::new(0, 60, 2).unwrap();
        let mut b = FixedClock::new(0, 60, 256).unwrap();
        assert_eq!(a.advance_ns(1_000_000_001).unwrap().pending_ticks, 58);
        let mut resumed = a.advance_ns(0).unwrap();
        while resumed.pending_ticks > 0 {
            resumed = a.advance_ns(0).unwrap();
        }
        for _ in 0..20 {
            b.advance_ns(50_000_000).unwrap();
        }
        let split = b.advance_ns(1).unwrap();
        assert_eq!((resumed.through_tick, resumed.fractional_units), (60, 60));
        assert_eq!((split.through_tick, split.fractional_units), (60, 60));
        assert!(a.advance_ns(u64::MAX).is_err());
        assert_eq!(a.advance_ns(0).unwrap().through_tick, 60);
        assert!(FixedClock::new(0, 0, 1).is_err());
        let mut end = FixedClock::new(world_state::MAX_REVISION, 60, 1).unwrap();
        assert!(end.advance_ns(1_000_000_000).is_err());
    }

    const BASE: &str =
        r#"{"version":1,"world":"86e40c6c-f264-4024-9cb5-38b874f0ff89","revision":7,"records":[]}"#;

    fn fixture(order: [u32; 3]) -> ReplayV1 {
        let (world, base_revision, base_sha256) = world_state::checkpoint_identity(BASE).unwrap();
        ReplayV1 {
            version: 1,
            world,
            seed: 7,
            initial_tick: 0,
            through_tick: 9,
            rate_hz: 60,
            max_steps: 4,
            base_revision,
            base_sha256,
            events: order
                .into_iter()
                .map(|sequence| EventV1 {
                    tick: 8,
                    phase: 3,
                    producer: Uuid::from_u128(2),
                    sequence,
                    kind: "RainfallChanged".into(),
                    payload: "{}".into(),
                })
                .collect(),
        }
    }

    #[test]
    fn event_order_is_reproducible_and_bound_to_exact_checkpoint() {
        let a = prepare_replay(BASE, fixture([2, 0, 1])).unwrap();
        let b = prepare_replay(BASE, fixture([1, 2, 0])).unwrap();
        assert_eq!(a.transcript_sha256, b.transcript_sha256);
        assert_eq!(
            a.transcript
                .events
                .iter()
                .map(|e| e.sequence)
                .collect::<Vec<_>>(),
            [0, 1, 2]
        );
        assert!(prepare_replay(BASE, fixture([0, 0, 1])).is_err());
        assert!(prepare_replay(&BASE.replace(":7", ":8"), fixture([0, 1, 2])).is_err());
        let mut invalid_payload = fixture([0, 1, 2]);
        invalid_payload.events[0].payload = "[]".into();
        assert!(prepare_replay(BASE, invalid_payload).is_err());
    }

    #[test]
    fn counter_key_is_stable_and_draw_and_tick_are_independent() {
        let w = Uuid::from_u128(1);
        let p = Uuid::from_u128(2);
        let e = Uuid::from_u128(3);
        let a = counter_address(7, w, p, e, (1 << 32) + 9, (2 << 32) + 11).unwrap();
        assert_eq!(a.counter, [9, 1, 11, 2]);
        let b = counter_address(7, w, p, e, 9, 12).unwrap();
        assert_eq!(a.key, b.key);
        assert_ne!(a.counter, b.counter);
        assert_ne!(a.key, counter_address(7, w, e, p, 9, 12).unwrap().key);
        assert!(counter_address(7, Uuid::nil(), p, e, 9, 12).is_err());
    }
}
