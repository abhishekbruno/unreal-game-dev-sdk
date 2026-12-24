//! Versioned, data-only exchange for an isolated Unreal adapter.
use sdk_core::{SdkError, SdkResult, world_state};
use serde::{Deserialize, Serialize};

#[derive(Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct WorldContext {
    pub project_sha256: String,
    pub world_id: String,
    pub instance_id: String,
    pub generation: u64,
    pub mode: WorldMode,
}

#[derive(Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum WorldMode {
    Editor,
    Pie,
    Standalone,
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Exchange {
    pub version: u32,
    pub captured: WorldContext,
    pub current: WorldContext,
    pub tick: u64,
    pub base_checkpoint: String,
    pub expected_base_sha256: String,
    pub state_delta: String,
    pub cancelled: bool,
    pub world_closing: bool,
}

#[derive(Debug, Serialize)]
pub struct StagedCheckpoint {
    pub context: WorldContext,
    pub tick: u64,
    pub revision: u64,
    pub sha256: String,
    pub checkpoint: String,
}

/// Produce a validated candidate only. The owning Unreal thread must recheck
/// context/generation and have explicit approval before applying it.
pub fn stage(input: Exchange) -> SdkResult<StagedCheckpoint> {
    let fail = |message| SdkError::Workflow(format!("runtime exchange: {message}"));
    if input.cancelled {
        return Err(SdkError::Cancelled);
    }
    let context = input.captured;
    if input.version != 1
        || input.world_closing
        || context != input.current
        || context.generation > (1 << 53) - 1
        || input.tick > (1 << 53) - 1
        || context.instance_id.is_empty()
        || context.instance_id.len() > 64
        || !context
            .instance_id
            .bytes()
            .all(|b| b.is_ascii_alphanumeric() || b == b'-')
        || context.project_sha256.len() != 64
        || !context
            .project_sha256
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err(fail("invalid version, closing world or stale context"));
    }
    let (world, _, identity) = world_state::checkpoint_identity(&input.base_checkpoint)?;
    if context.world_id != world.to_string() || identity != input.expected_base_sha256 {
        return Err(fail("base checkpoint identity does not match capture"));
    }
    let checkpoint = world_state::apply_delta(&input.base_checkpoint, &input.state_delta)?;
    let (_, revision, sha256) = world_state::checkpoint_identity(&checkpoint)?;
    Ok(StagedCheckpoint {
        context,
        tick: input.tick,
        revision,
        sha256,
        checkpoint,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn rejects_context_switch_and_stages_valid_delta() {
        let world = "00000000-0000-0000-0000-000000000001";
        let base = json!({"version":1,"world":world,"revision":1,"records":[]}).to_string();
        let target = json!({"version":1,"world":world,"revision":2,"records":[]}).to_string();
        let (_, _, hash) = world_state::checkpoint_identity(&base).unwrap();
        let context = |id| {
            json!({"project_sha256":"a".repeat(64),"world_id":world,
            "instance_id":id,"generation":1,"mode":"pie"})
        };
        let request = |id| {
            serde_json::from_value(json!({"version":1,"captured":context("pie-1"),
            "current":context(id),"tick":1,"base_checkpoint":base,"expected_base_sha256":hash,
            "state_delta":world_state::create_delta(&base,&target).unwrap(),"cancelled":false,"world_closing":false
        })).unwrap()
        };
        assert_eq!(stage(request("pie-1")).unwrap().revision, 2);
        assert!(stage(request("pie-2")).is_err());
    }
}
