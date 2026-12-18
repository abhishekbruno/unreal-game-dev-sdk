use sdk_core::{
    CapabilityPriority, CapabilityStatus, CapabilityV2, SdkError, SdkResult, SkillRecord, StudioId,
    is_valid_identifier,
};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet, HashSet};
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CapabilitySummary {
    pub total: usize,
    pub by_status: BTreeMap<String, usize>,
    pub by_studio: BTreeMap<String, usize>,
    pub by_priority: BTreeMap<String, usize>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct NativeSkillRoute {
    pub prompt: String,
    pub matched_departments: Vec<String>,
    pub selected_skills: Vec<String>,
    pub matching_capabilities: Vec<String>,
    pub notes: Vec<String>,
}

#[derive(Debug, Clone)]
pub struct CapabilityRegistry {
    capabilities: Vec<CapabilityV2>,
    skills: Vec<SkillRecord>,
}

impl CapabilityRegistry {
    pub fn load_from_root(sdk_root: &Path) -> SdkResult<Self> {
        let v2_path = sdk_root.join("registry").join("capabilities-v2.json");
        let skills_path = sdk_root.join("registry").join("skills-v2.json");
        let capabilities: Vec<CapabilityV2> = if v2_path.is_file() {
            let raw = std::fs::read_to_string(&v2_path)?;
            serde_json::from_str(&raw)?
        } else {
            return Err(SdkError::Registry(format!(
                "missing V2 capability registry: {}",
                v2_path.display()
            )));
        };

        let skills: Vec<SkillRecord> = if skills_path.is_file() {
            let raw = std::fs::read_to_string(&skills_path)?;
            serde_json::from_str(&raw)?
        } else {
            Vec::new()
        };

        let reg = Self {
            capabilities,
            skills,
        };
        reg.validate()?;
        Ok(reg)
    }

    pub fn validate(&self) -> SdkResult<()> {
        let mut seen_ids = HashSet::new();
        for cap in &self.capabilities {
            if !is_valid_identifier(&cap.id) {
                return Err(SdkError::InvalidIdentifier(cap.id.clone()));
            }
            if !seen_ids.insert(cap.id.as_str()) {
                return Err(SdkError::Registry(format!(
                    "duplicate capability id: {}",
                    cap.id
                )));
            }
            if cap.status == CapabilityStatus::LiveVerified && cap.test_evidence.is_empty() {
                return Err(SdkError::Registry(format!(
                    "LIVE_VERIFIED capability '{}' lacks test_evidence",
                    cap.id
                )));
            }
        }
        Ok(())
    }

    pub fn all(&self) -> &[CapabilityV2] {
        &self.capabilities
    }

    pub fn skills(&self) -> &[SkillRecord] {
        &self.skills
    }

    pub fn get(&self, id: &str) -> SdkResult<&CapabilityV2> {
        self.capabilities
            .iter()
            .find(|c| c.id == id)
            .ok_or_else(|| SdkError::CapabilityNotFound(id.to_string()))
    }

    pub fn filter(
        &self,
        studio: Option<StudioId>,
        status: Option<CapabilityStatus>,
        priority: Option<CapabilityPriority>,
        query: Option<&str>,
    ) -> Vec<&CapabilityV2> {
        let q = query.map(|s| s.to_ascii_lowercase());
        self.capabilities
            .iter()
            .filter(|c| studio.is_none_or(|s| c.studio == s))
            .filter(|c| status.is_none_or(|st| c.status == st))
            .filter(|c| priority.is_none_or(|pr| c.priority == pr))
            .filter(|c| match &q {
                None => true,
                Some(needle) => {
                    c.id.to_ascii_lowercase().contains(needle)
                        || c.description.to_ascii_lowercase().contains(needle)
                        || c.primary_skill.to_ascii_lowercase().contains(needle)
                        || c.specialist_skills
                            .iter()
                            .any(|sk| sk.to_ascii_lowercase().contains(needle))
                }
            })
            .collect()
    }

    pub fn summary(&self) -> CapabilitySummary {
        let mut by_status = BTreeMap::new();
        let mut by_studio = BTreeMap::new();
        let mut by_priority = BTreeMap::new();
        for cap in &self.capabilities {
            let st = format!("{:?}", cap.status);
            *by_status.entry(st).or_insert(0) += 1;
            *by_studio.entry(cap.studio.to_string()).or_insert(0) += 1;
            let pr = format!("{:?}", cap.priority);
            *by_priority.entry(pr).or_insert(0) += 1;
        }
        CapabilitySummary {
            total: self.capabilities.len(),
            by_status,
            by_studio,
            by_priority,
        }
    }

    /// Routes natural-language Unreal engineering prompts across all studios,
    /// returning strictly skills installed in `registry/skills-v2.json`.
    pub fn route_native_engineering_prompt(&self, prompt: &str) -> NativeSkillRoute {
        let lower = prompt.to_ascii_lowercase();
        let installed: HashSet<&str> = self.skills.iter().map(|s| s.name.as_str()).collect();
        let mut candidates = BTreeSet::new();
        let mut departments = Vec::new();
        let mut notes = Vec::new();

        let add_if_installed = |name: &str, set: &mut BTreeSet<String>| {
            if installed.contains(name) {
                set.insert(name.to_string());
            }
        };

        let mass = [
            "mass entity",
            "mass ecs",
            "simulated entities",
            "data-oriented",
            "entity simulation",
            "crowd simulation",
        ];
        let persistence = [
            "persistent world",
            "persistent destruction",
            "persistent environmental",
            "environmental state",
            "world persistence",
            "world state",
            "world-state",
            "world checkpoint",
            "save and load",
            "save/load",
            "savegame",
            "simulation snapshot",
            "compressed snapshot",
            "compressed world snapshot",
            "world streaming",
            "incremental save",
        ];
        if mass.iter().any(|term| lower.contains(term)) {
            departments.push("entity_simulation".into());
            add_if_installed("ue-mass-entity", &mut candidates);
        }
        let world_persistence = persistence.iter().any(|term| lower.contains(term));
        if world_persistence {
            departments.push("persistent_world_simulation".into());
            for skill in ["ue-serialization-savegames", "ue-world-simulation-state"] {
                add_if_installed(skill, &mut candidates);
            }
            if ["streaming", "partition"]
                .iter()
                .any(|term| lower.contains(term))
            {
                add_if_installed("ue-world-level-streaming", &mut candidates);
            }
        }

        if lower.contains("metahuman")
            || lower.contains("dna")
            || lower.contains("riglogic")
            || lower.contains("cloth")
            || lower.contains("movement")
            || lower.contains("character")
        {
            departments.push("character_and_metahuman".into());
            for s in [
                "sdk-character-workflow",
                "ue-metahuman-intelligence",
                "ue-metahuman-pipeline",
                "ue-metahuman-dna",
                "ue-riglogic",
                "ue-legacy-dna-compatibility",
                "ue-human-motion-intelligence",
                "ue-human-locomotion",
                "ue-motion-matching",
                "ue-chaos-cloth-and-flesh",
                "ue-character-certification",
            ] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Use OpenRigLogic (MIT) for modern MetaHuman DNA; legacy DNA calibration stays isolated/read-only.".into());
        }

        if lower.contains("shader")
            || lower.contains("hlsl")
            || lower.contains("compute")
            || lower.contains("water")
            || lower.contains("dxil")
            || lower.contains("spirv")
            || lower.contains("rdg")
        {
            departments.push("shader_and_gpu_compute".into());
            for s in [
                "ue-shader-engineering",
                "ue-compute-shaders",
                "ue-render-dependency-graph",
                "ue-materials-rendering",
                "ue-gpu-intelligence",
            ] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Validate standalone HLSL/compute shaders via Windows SDK dxc.exe before Unreal Editor testing.".into());
        }

        if (!world_persistence && lower.contains("crash"))
            || lower.contains("debug")
            || lower.contains("plugin")
            || lower.contains("c++")
            || lower.contains("cpp")
            || lower.contains("compile")
            || lower.contains("symbol")
        {
            departments.push("native_debugging_and_source".into());
            for s in [
                "ue-native-source-intelligence",
                "ue-native-api-discovery",
                "ue-plugin-architecture",
                "ue-engine-version-compatibility",
                "ue-native-debugging",
                "ue-cpp-foundations",
                "ue-module-build-system",
            ] {
                add_if_installed(s, &mut candidates);
            }
        }

        if lower.contains("destruction")
            || lower.contains("chaos")
            || lower.contains("fracture")
            || lower.contains("structural")
            || lower.contains("physics")
        {
            departments.push("chaos_and_structural_physics".into());
            for s in [
                "ue-chaos-engineering",
                "ue-structural-engineering",
                "ue-physics-collision",
                "ue-world-level-streaming",
            ] {
                add_if_installed(s, &mut candidates);
            }
        }

        if lower.contains("blender")
            || lower.contains("send to unreal")
            || lower.contains("rigify")
            || lower.contains("fbx")
            || lower.contains("import")
        {
            departments.push("blender_and_asset_pipeline".into());
            for s in [
                "ue-send-to-unreal",
                "ue-rigify-integration",
                "ue-asset-import-validation",
                "ue-blender-character-pipeline",
                "ue-guarded-asset-import",
            ] {
                add_if_installed(s, &mut candidates);
            }
        }

        if lower.contains("lore")
            || (!world_persistence && (lower.contains("version") || lower.contains("checkpoint")))
            || lower.contains("asset integrity")
        {
            departments.push("asset_version_control".into());
            for s in ["ue-asset-version-management", "ue-source-governance"] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Git remains primary VCS; Lore integration is optional only.".into());
        }

        if candidates.is_empty() {
            departments.push("general_native_orchestration".into());
            add_if_installed("ue-native-source-intelligence", &mut candidates);
            add_if_installed("ue-source-governance", &mut candidates);
        }

        let matching_caps = self
            .capabilities
            .iter()
            .filter(|c| candidates.contains(&c.primary_skill))
            .map(|c| c.id.clone())
            .collect();

        NativeSkillRoute {
            prompt: prompt.to_string(),
            matched_departments: departments,
            selected_skills: candidates.into_iter().collect(),
            matching_capabilities: matching_caps,
            notes,
        }
    }
}
