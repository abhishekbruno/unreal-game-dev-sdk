//! Bounded, typed offline event routing. Consumers own the simulation effects.
use std::collections::{BTreeMap, BTreeSet};

use sdk_core::SdkResult;
use serde::{Deserialize, Serialize};
use uuid::Uuid;

use super::{invalid, label};

pub const MAX_EVENTS: usize = 2048;
const MAX_SUBSCRIBERS: usize = 64;
const MAX_SUBSCRIBERS_PER_KIND: usize = 16;
const MAX_QUEUE_BYTES: usize = 1024 * 1024;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum Kind {
    RainfallChanged,
    TemperatureChanged,
    SurfaceWetnessChanged,
    MaterialFrictionChanged,
    TerrainDeformed,
    VegetationDamaged,
    StructureCollapsed,
    EntityDestroyed,
    WorldChunkLoaded,
    WorldChunkUnloaded,
    SimulationZoneActivated,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Payload {
    RainfallChanged {
        micrometres_per_hour: u32,
    },
    TemperatureChanged {
        milli_celsius: i32,
    },
    SurfaceWetnessChanged {
        basis_points: u16,
    },
    MaterialFrictionChanged {
        basis_points: u16,
    },
    TerrainDeformed {
        region: String,
        displacement_cm: i32,
    },
    VegetationDamaged {
        entity: Uuid,
        damage_basis_points: u16,
    },
    StructureCollapsed {
        entity: Uuid,
    },
    EntityDestroyed {
        entity: Uuid,
    },
    WorldChunkLoaded {
        chunk: String,
    },
    WorldChunkUnloaded {
        chunk: String,
    },
    SimulationZoneActivated {
        zone: String,
    },
}

impl Payload {
    fn kind(&self) -> Kind {
        match self {
            Self::RainfallChanged { .. } => Kind::RainfallChanged,
            Self::TemperatureChanged { .. } => Kind::TemperatureChanged,
            Self::SurfaceWetnessChanged { .. } => Kind::SurfaceWetnessChanged,
            Self::MaterialFrictionChanged { .. } => Kind::MaterialFrictionChanged,
            Self::TerrainDeformed { .. } => Kind::TerrainDeformed,
            Self::VegetationDamaged { .. } => Kind::VegetationDamaged,
            Self::StructureCollapsed { .. } => Kind::StructureCollapsed,
            Self::EntityDestroyed { .. } => Kind::EntityDestroyed,
            Self::WorldChunkLoaded { .. } => Kind::WorldChunkLoaded,
            Self::WorldChunkUnloaded { .. } => Kind::WorldChunkUnloaded,
            Self::SimulationZoneActivated { .. } => Kind::SimulationZoneActivated,
        }
    }

    fn valid(&self) -> bool {
        match self {
            Self::RainfallChanged {
                micrometres_per_hour,
            } => *micrometres_per_hour <= 10_000_000,
            Self::TemperatureChanged { milli_celsius } => {
                (-273_150..=1_000_000).contains(milli_celsius)
            }
            Self::SurfaceWetnessChanged { basis_points } => *basis_points <= 10_000,
            Self::MaterialFrictionChanged { basis_points } => *basis_points <= 50_000,
            Self::TerrainDeformed {
                region,
                displacement_cm,
            } => label(region) && displacement_cm.unsigned_abs() <= 100_000,
            Self::VegetationDamaged {
                entity,
                damage_basis_points,
            } => !entity.is_nil() && *damage_basis_points <= 10_000,
            Self::StructureCollapsed { entity } | Self::EntityDestroyed { entity } => {
                !entity.is_nil()
            }
            Self::WorldChunkLoaded { chunk } | Self::WorldChunkUnloaded { chunk } => label(chunk),
            Self::SimulationZoneActivated { zone } => label(zone),
        }
    }
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Event {
    pub version: u32,
    pub world: Uuid,
    pub tick: u64,
    pub phase: u16,
    pub source: String,
    pub sequence: u32,
    pub payload: Payload,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Subscription {
    pub subscriber: String,
    pub kind: Kind,
}

#[derive(Debug, Serialize)]
pub struct Delivery {
    pub event: Event,
    pub subscribers: Vec<String>,
}

pub struct EventQueue {
    world: Uuid,
    closed_through: u64,
    max_count: usize,
    max_bytes: usize,
    occupied: usize,
    subscribers: BTreeMap<Kind, BTreeSet<String>>,
    pending: BTreeMap<(u64, String, u32), (Event, usize)>,
}

impl EventQueue {
    pub fn new(
        world: Uuid,
        since_tick: u64,
        max_count: usize,
        max_bytes: usize,
        subscriptions: Vec<Subscription>,
    ) -> SdkResult<Self> {
        if world.is_nil()
            || since_tick > (1 << 53) - 1
            || max_count > MAX_EVENTS
            || max_bytes > MAX_QUEUE_BYTES
            || subscriptions.len() > MAX_SUBSCRIBERS
        {
            return Err(invalid("invalid queue limits or scope"));
        }
        let mut subscribers = BTreeMap::<Kind, BTreeSet<String>>::new();
        for subscription in subscriptions {
            let group = subscribers.entry(subscription.kind).or_default();
            if !label(&subscription.subscriber)
                || group.len() >= MAX_SUBSCRIBERS_PER_KIND
                || !group.insert(subscription.subscriber)
            {
                return Err(invalid("invalid or duplicate subscription"));
            }
        }
        Ok(Self {
            world,
            closed_through: since_tick,
            max_count,
            max_bytes,
            occupied: 0,
            subscribers,
            pending: BTreeMap::new(),
        })
    }

    pub fn publish(&mut self, event: Event) -> SdkResult<()> {
        if event.version != 1
            || event.world != self.world
            || event.tick <= self.closed_through
            || event.tick > (1 << 53) - 1
            || !label(&event.source)
            || !event.payload.valid()
        {
            return Err(invalid("invalid, stale or out-of-scope event"));
        }
        let key = (event.tick, event.source.clone(), event.sequence);
        if self.pending.contains_key(&key) {
            return Err(invalid("duplicate event identity"));
        }
        // Account for routing records, including copies of subscriber labels at delivery.
        let subscriber_bytes: usize = self
            .subscribers
            .get(&event.payload.kind())
            .into_iter()
            .flatten()
            .map(|id| id.capacity() + 32)
            .sum();
        let charge = 384 + serde_json::to_vec(&event)?.len() + subscriber_bytes;
        if self.pending.len() >= self.max_count || charge > self.max_bytes - self.occupied {
            return Err(invalid("event queue backpressure"));
        }
        self.pending.insert(key, (event, charge));
        self.occupied += charge;
        Ok(())
    }

    /// Close a causal window. Late events for closed ticks are rejected, including retries.
    pub fn drain_through(&mut self, tick: u64) -> SdkResult<Vec<Delivery>> {
        if tick < self.closed_through || tick > (1 << 53) - 1 {
            return Err(invalid("invalid event watermark"));
        }
        let mut out = Vec::new();
        while self
            .pending
            .first_key_value()
            .is_some_and(|(key, _)| key.0 <= tick)
        {
            let (_, (event, charge)) = self.pending.pop_first().expect("pending event");
            self.occupied -= charge;
            let subscribers = self
                .subscribers
                .get(&event.payload.kind())
                .into_iter()
                .flatten()
                .cloned()
                .collect();
            out.push(Delivery { event, subscribers });
        }
        out.sort_unstable_by(|a, b| {
            let a = &a.event;
            let b = &b.event;
            (a.tick, a.phase, &a.source, a.sequence).cmp(&(b.tick, b.phase, &b.source, b.sequence))
        });
        self.closed_through = tick;
        Ok(out)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use sdk_core::{replay, world_state};
    use serde_json::json;

    fn event(world: Uuid, phase: u16, sequence: u32, payload: Payload) -> Event {
        Event {
            version: 1,
            world,
            tick: 1,
            phase,
            source: "weather-fixture".into(),
            sequence,
            payload,
        }
    }

    #[test]
    fn ordering_duplicate_queue_limits_and_closed_ticks() {
        let world = Uuid::from_u128(1);
        let mut q = EventQueue::new(world, 0, 2, 8192, vec![]).unwrap();
        let make = |phase, seq| {
            event(
                world,
                phase,
                seq,
                Payload::SurfaceWetnessChanged { basis_points: 100 },
            )
        };
        q.publish(make(2, 0)).unwrap();
        assert!(q.publish(make(1, 0)).is_err());
        q.publish(make(1, 1)).unwrap();
        assert!(q.publish(make(3, 2)).is_err());
        assert_eq!(q.drain_through(1).unwrap()[0].event.phase, 1);
        assert!(q.publish(make(1, 1)).is_err());
        let mut tiny = EventQueue::new(world, 0, 2, 1, vec![]).unwrap();
        assert!(tiny.publish(make(1, 1)).is_err());
        let mut queue = EventQueue::new(world, 0, 2, 8192, vec![]).unwrap();
        assert!(
            queue
                .publish(event(
                    world,
                    1,
                    0,
                    Payload::SurfaceWetnessChanged {
                        basis_points: 10_001
                    }
                ))
                .is_err()
        );
    }

    #[test]
    fn offline_rainfall_wetness_friction_and_delta_replay() {
        let world = Uuid::from_u128(1);
        let mut q = EventQueue::new(
            world,
            0,
            8,
            8192,
            vec![
                Subscription {
                    subscriber: "terrain".into(),
                    kind: Kind::RainfallChanged,
                },
                Subscription {
                    subscriber: "materials".into(),
                    kind: Kind::SurfaceWetnessChanged,
                },
            ],
        )
        .unwrap();
        let rain = Payload::RainfallChanged {
            micrometres_per_hour: 25_000,
        };
        let Payload::RainfallChanged {
            micrometres_per_hour,
        } = rain
        else {
            unreachable!()
        };
        let wetness = (micrometres_per_hour / 5).min(10_000) as u16;
        let friction = 8000 - wetness / 2;
        q.publish(event(
            world,
            2,
            2,
            Payload::MaterialFrictionChanged {
                basis_points: friction,
            },
        ))
        .unwrap();
        q.publish(event(world, 0, 0, rain)).unwrap();
        q.publish(event(
            world,
            1,
            1,
            Payload::SurfaceWetnessChanged {
                basis_points: wetness,
            },
        ))
        .unwrap();
        let delivered = q.drain_through(1).unwrap();
        assert_eq!(delivered[0].subscribers, ["terrain"]);
        assert_eq!(delivered[1].subscribers, ["materials"]);
        let snapshot = |revision, wet, friction| {
            json!({
                "version":1, "world":world, "revision":revision, "records":[{
                    "id": Uuid::from_u128(2), "owner":"materials", "chunk":"fixture",
                    "state":json!({"wetness":wet,"friction":friction}).to_string()
                }]
            })
            .to_string()
        };
        let base = snapshot(0, 0, 8000);
        let target = snapshot(1, wetness, friction);
        let (_, _, base_hash) = world_state::checkpoint_identity(&base).unwrap();
        let (_, _, target_hash) = world_state::checkpoint_identity(&target).unwrap();
        let mut events: Vec<_> = delivered.into_iter().map(|d| json!({
            "tick":1,"phase":d.event.phase,"producer":Uuid::from_u128(3),"sequence":d.event.sequence,
            "kind":"WeatherFixture","payload":serde_json::to_string(&d.event.payload).unwrap()
        })).collect();
        events.push(
            json!({"tick":1,"phase":3,"producer":Uuid::from_u128(3),"sequence":3,
            "kind":"StateDelta","payload":world_state::create_delta(&base,&target).unwrap()}),
        );
        let input = json!({"version":1,"world":world,"seed":1,"initial_tick":0,"through_tick":1,
            "rate_hz":60,"max_steps":1,"base_revision":0,"base_sha256":base_hash,"events":events});
        let hash = replay::prepare_replay(&base, serde_json::from_value(input.clone()).unwrap())
            .unwrap()
            .transcript_sha256;
        let verify = |count, expected: &str, digest: &str| {
            replay::verify_delta_replay(
                &base,
                serde_json::from_value(json!({
                    "version":1, "input":input, "transcript_sha256":digest,
                    "frames":[{"tick":1,"event_count":count,"expected_state_sha256":expected}]
                }))
                .unwrap(),
            )
        };
        let outcome = verify(4, &target_hash, &hash).unwrap();
        assert!(
            matches!(outcome, replay::ReplayOutcome::Matched { checkpoint, .. }
            if checkpoint == world_state::validate_snapshot(&target).unwrap())
        );
        assert!(matches!(
            verify(4, &base_hash, &hash).unwrap(),
            replay::ReplayOutcome::Diverged {
                first_divergent_tick: 1,
                ..
            }
        ));
        assert!(
            verify(5, &target_hash, &hash)
                .unwrap_err()
                .to_string()
                .contains("missing or extra events at tick 1")
        );
        assert!(verify(4, &target_hash, &"z".repeat(64)).is_err());
    }
}
