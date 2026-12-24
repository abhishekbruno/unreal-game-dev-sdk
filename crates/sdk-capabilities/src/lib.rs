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

        if [
            "spatial grid",
            "spatial index",
            "radius query",
            "region query",
            "nearest entity",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("spatial_queries".into());
            add_if_installed("ue-mass-entity", &mut candidates);
        }
        if [
            "fixed-step",
            "fixed timestep",
            "simulation clock",
            "deterministic replay",
            "replay event",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("deterministic_replay".into());
            add_if_installed("ue-world-simulation-state", &mut candidates);
        }
        if [
            "navmesh",
            "detour crowd",
            "navigation tile",
            "crowd avoidance",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("navigation".into());
            add_if_installed("ue-ai-navigation", &mut candidates);
        }
        for (terms, department, skill) in [
            (
                &["parallel simulation", "worker pool"][..],
                "parallel_simulation",
                "ue-async-threading",
            ),
            (
                &["runtime exchange", "stage checkpoint"][..],
                "runtime_exchange",
                "ue-world-simulation-state",
            ),
            (
                &[
                    "hardware pressure",
                    "compute fallback",
                    "compare performance capture",
                ][..],
                "engineering_profiling",
                "ue-profiling-and-optimization",
            ),
            (
                &["geometry quality", "hero detail"][..],
                "asset_quality",
                "ue-asset-import-validation",
            ),
            (
                &["maintenance inventory", "asset redirector"][..],
                "maintenance_review",
                "ue-testing-debugging",
            ),
            (
                &["philox", "simulation random", "replay divergence"][..],
                "reproducible_simulation",
                "ue-world-simulation-state",
            ),
            (
                &[
                    "simulation scheduler",
                    "task dependency",
                    "simulation task graph",
                ][..],
                "simulation_scheduling",
                "ue-async-threading",
            ),
            (
                &[
                    "typed simulation event",
                    "simulation event queue",
                    "event backpressure",
                ][..],
                "simulation_events",
                "ue-gameplay-tags-messaging",
            ),
            (
                &[
                    "simulation budget",
                    "simulation workload",
                    "simulation profiling",
                ][..],
                "simulation_budgets",
                "ue-profiling-and-optimization",
            ),
        ] {
            if terms.iter().any(|term| lower.contains(term)) {
                departments.push(department.into());
                add_if_installed(skill, &mut candidates);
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

        let mentions_water = lower
            .split(|c: char| !c.is_ascii_alphanumeric())
            .any(|word| word == "water" || word == "underwater" || word == "waterfall");
        if lower.contains("shader")
            || lower.contains("hlsl")
            || lower.contains("compute")
            || mentions_water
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

        let geometry_core = [
            "computational geometry",
            "mesh topology",
            "mesh analysis",
            "mesh inspection",
            "mesh repair",
            "mesh cleanup",
            "non-manifold",
            "nonmanifold",
            "watertight mesh",
            "euler characteristic",
            "vertex cache",
            "acmr",
            "cluster lod",
            "mesh weld",
            "weld vertices",
            "mesh decimat",
            "mesh simplif",
            "mesh optimiz",
            "mesh boolean",
            "delaunay triangulat",
            "ear clipping",
            "constrained triangulat",
        ];
        if geometry_core.iter().any(|term| lower.contains(term)) {
            departments.push("computational_geometry".into());
            add_if_installed("ue-computational-geometry-core", &mut candidates);
            if [
                "topology",
                "optimiz",
                "decimat",
                "simplif",
                "cache",
                "cluster",
                "weld",
                "non-manifold",
                "nonmanifold",
                "watertight",
                "acmr",
                "uv",
            ]
            .iter()
            .any(|term| lower.contains(term))
            {
                add_if_installed("ue-mesh-topology-and-uv-engineering", &mut candidates);
            }
            add_if_installed("ue-procedural-mesh-engineering", &mut candidates);
            notes.push("Run geometry_mesh_inspect and geometry_mesh_optimize offline before committing the mesh to a native Unreal asset.".into());
        }

        let procedural_mesh = [
            "procedural mesh",
            "dynamic mesh",
            "geometry script",
            "procedural geometry",
            "parametric mesh",
            "mesh primitive",
            "mesh boolean",
            "boolean operation",
            "realtime mesh",
            "sweep profile",
            "loft profile",
            "buffer mesh",
            "append box",
        ];
        if procedural_mesh.iter().any(|term| lower.contains(term)) {
            departments.push("procedural_mesh_construction".into());
            for skill in [
                "ue-procedural-mesh-engineering",
                "ue-procedural-generation",
                "ue-procedural-asset-generation",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }

        let sdf_terms = [
            "sdf",
            "signed distance field",
            "signed-distance field",
            "signed distance function",
            "surface nets",
            "isosurface",
            "iso-surface",
            "implicit surface",
            "marching cubes",
            "volumetric modeling",
            "volumetric mesh",
            "volume modeling",
            "voxel sculpt",
            "voxel model",
            "voxel terrain",
            "smooth union",
            "smin",
            "csg",
        ];
        if sdf_terms.iter().any(|term| lower.contains(term)) {
            departments.push("sdf_volumetric_modeling".into());
            for skill in [
                "ue-sdf-volumetric-modeling",
                "ue-procedural-mesh-engineering",
            ] {
                add_if_installed(skill, &mut candidates);
            }
            notes.push("Evaluate SDF CSG offline with geometry_sdf_mesh, then rebuild or import the returned mesh as a native UStaticMesh asset.".into());
        }

        let erosion_terms = [
            "erosion",
            "erode",
            "talus",
            "droplet",
            "sediment",
            "hydraulic droplet",
            "thermal erosion",
            "hydraulic erosion",
            "heightfield erosion",
            "heightmap erosion",
        ];
        if erosion_terms.iter().any(|term| lower.contains(term)) {
            departments.push("terrain_erosion_simulation".into());
            for skill in [
                "ue-terrain-erosion-simulation",
                "ue-geological-terrain-authoring",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }

        let terrain_terms = [
            "geolog",
            "strata",
            "stratigraph",
            "hydrology",
            "watershed",
            "drainage",
            "flow accumulation",
            "depression filling",
            "priority-flood",
            "priority flood",
            "river network",
            "river basin",
            "heightfield",
            "height field",
            "heightmap",
            "height map",
            "terrain",
            "landscape sculpt",
            "landscape import",
            "terrace",
            "barrier island",
            "cliff",
            "geomorphic",
        ];
        if terrain_terms.iter().any(|term| lower.contains(term)) {
            departments.push("terrain_and_geology_authoring".into());
            for skill in [
                "ue-geological-terrain-authoring",
                "ue-procedural-generation",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }

        let architecture_terms = [
            "procedural architecture",
            "procedural building",
            "building facade",
            "facade generation",
            "facade kit",
            "building kit",
            "parametric building",
            "building massing",
            "massing",
            "modular building",
            "storey",
            "storeys",
            "mullion",
            "window opening",
            "gable roof",
            "hip roof",
            "parapet",
            "architecture generation",
            "architectural kit",
            "modular facade",
        ];
        if architecture_terms.iter().any(|term| lower.contains(term)) {
            departments.push("procedural_architecture".into());
            for skill in [
                "ue-procedural-architecture-generation",
                "ue-architectural-intelligence",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }

        let uv_terms = [
            "uv atlas",
            "uv pack",
            "uv layout",
            "uv unwrap",
            "uv island",
            "uv channel",
            "uv seam",
            "uv mapping",
            "uv coordinate",
            "lightmap uv",
            "texel density",
            "texture atlas pack",
        ];
        if uv_terms.iter().any(|term| lower.contains(term)) {
            departments.push("uv_and_topology_engineering".into());
            for skill in [
                "ue-mesh-topology-and-uv-engineering",
                "ue-computational-geometry-core",
            ] {
                add_if_installed(skill, &mut candidates);
            }
            notes.push("Pack UV islands with geometry_uv_pack, then bake final UVs into the native mesh with Geometry Script before creating the asset.".into());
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

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn registry() -> CapabilityRegistry {
        let root = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../..");
        CapabilityRegistry::load_from_root(&root).expect("registry loads")
    }

    #[test]
    fn arc02_departments_route_to_installed_specialist_skills() {
        let reg = registry();
        let cases = [
            (
                "Inspect this watertight mesh for non-manifold edges and optimize vertex cache order",
                "computational_geometry",
                "ue-computational-geometry-core",
            ),
            (
                "Pack lightmap UV islands into a UV atlas with consistent texel density",
                "uv_and_topology_engineering",
                "ue-mesh-topology-and-uv-engineering",
            ),
            (
                "Build procedural furniture with Geometry Script primitives and bevels",
                "procedural_mesh_construction",
                "ue-procedural-mesh-engineering",
            ),
            (
                "Model a smooth union SDF of a vase and extract an isosurface mesh",
                "sdf_volumetric_modeling",
                "ue-sdf-volumetric-modeling",
            ),
            (
                "Simulate hydraulic erosion on a heightmap with thermal talus relaxation",
                "terrain_erosion_simulation",
                "ue-terrain-erosion-simulation",
            ),
            (
                "Author geological terrain with strata, hydrology and watershed drainage",
                "terrain_and_geology_authoring",
                "ue-geological-terrain-authoring",
            ),
            (
                "Generate a procedural architecture building facade with storeys, mullions and gable roof",
                "procedural_architecture",
                "ue-procedural-architecture-generation",
            ),
        ];
        let installed: HashSet<&str> = reg.skills().iter().map(|s| s.name.as_str()).collect();
        for (prompt, department, skill) in cases {
            let route = reg.route_native_engineering_prompt(prompt);
            assert!(
                route.matched_departments.iter().any(|d| d == department),
                "{prompt:?} did not match {department}: {:?}",
                route.matched_departments
            );
            assert!(
                route.selected_skills.iter().any(|s| s == skill),
                "{prompt:?} did not select {skill}: {:?}",
                route.selected_skills
            );
            assert!(
                route
                    .selected_skills
                    .iter()
                    .all(|s| installed.contains(s.as_str())),
                "route selected an uninstalled skill"
            );
        }
    }

    #[test]
    fn watertight_and_watershed_do_not_trigger_shader_department() {
        let reg = registry();
        for prompt in [
            "Inspect this watertight mesh for non-manifold edges",
            "Author geological terrain with watershed drainage",
        ] {
            let route = reg.route_native_engineering_prompt(prompt);
            assert!(
                !route
                    .matched_departments
                    .iter()
                    .any(|d| d == "shader_and_gpu_compute"),
                "{prompt:?} wrongly matched shader department: {:?}",
                route.matched_departments
            );
        }
        let route = reg.route_native_engineering_prompt("Build a water simulation compute shader");
        assert!(
            route
                .matched_departments
                .iter()
                .any(|d| d == "shader_and_gpu_compute")
        );
    }
}
