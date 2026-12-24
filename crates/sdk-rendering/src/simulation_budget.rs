//! Simulation-side workload limits on the shared rendering profile names.
use crate::RenderingProfileId;
use sdk_core::{SdkError, SdkResult};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Workload {
    pub active_entities: usize,
    pub spatial_queries: usize,
    pub candidate_checks: usize,
    pub scheduled_tasks: usize,
    pub queued_events: usize,
    pub event_bytes: usize,
    pub replay_bytes: usize,
    pub snapshot_bytes: usize,
    pub background_work: u32,
    pub update_hz: u32,
}

impl Workload {
    pub fn limits(profile: RenderingProfileId) -> SdkResult<Self> {
        // Entity tiers reflect the sampled fixture populations. Other values are admission
        // policies, not hardware guarantees or measured frame rates.
        let (entities, queries, tasks, events, mib, work, hz) = match profile {
            RenderingProfileId::Eco => (1_000, 8, 32, 64, 1, 64, 10),
            RenderingProfileId::Balanced => (10_000, 16, 128, 256, 2, 256, 20),
            RenderingProfileId::Quality => (25_000, 32, 256, 512, 3, 512, 30),
            RenderingProfileId::Cinematic => (50_000, 64, 512, 1024, 4, 1024, 60),
            _ => {
                return Err(SdkError::Workflow(
                    "simulation profile must be eco, balanced, high (quality), or cinematic".into(),
                ));
            }
        };
        Ok(Self {
            active_entities: entities,
            spatial_queries: queries,
            candidate_checks: (entities * queries).min(1_000_000),
            scheduled_tasks: tasks,
            queued_events: events,
            event_bytes: events * 1024,
            replay_bytes: mib * 1024 * 1024,
            snapshot_bytes: mib * 1024 * 1024,
            background_work: work,
            update_hz: hz,
        })
    }

    pub fn violations(self, demand: Self) -> Vec<&'static str> {
        [
            (
                "active_entities",
                demand.active_entities > self.active_entities,
            ),
            (
                "spatial_queries",
                demand.spatial_queries > self.spatial_queries,
            ),
            (
                "candidate_checks",
                demand.candidate_checks > self.candidate_checks,
            ),
            (
                "scheduled_tasks",
                demand.scheduled_tasks > self.scheduled_tasks,
            ),
            ("queued_events", demand.queued_events > self.queued_events),
            ("event_bytes", demand.event_bytes > self.event_bytes),
            ("replay_bytes", demand.replay_bytes > self.replay_bytes),
            (
                "snapshot_bytes",
                demand.snapshot_bytes > self.snapshot_bytes,
            ),
            (
                "background_work",
                demand.background_work > self.background_work,
            ),
            (
                "update_hz",
                demand.update_hz == 0 || demand.update_hz > self.update_hz,
            ),
        ]
        .into_iter()
        .filter_map(|(field, invalid)| invalid.then_some(field))
        .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn hardware_presets_accept_at_limit_and_surface_backpressure() {
        let eco = Workload::limits(RenderingProfileId::Eco).unwrap();
        let high = Workload::limits(RenderingProfileId::Quality).unwrap();
        assert!(eco.violations(eco).is_empty());
        assert!(eco.violations(high).contains(&"active_entities"));
        assert!(high.violations(eco).is_empty());
        assert!(Workload::limits(RenderingProfileId::Ultra).is_err());
    }
}
