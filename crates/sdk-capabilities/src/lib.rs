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
            "persistent damage",
            "destruction state",
            "debris persistence",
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

        // "water" only pulls in the shader department when the prompt is not
        // clearly about fluid simulation/interaction (those route to the
        // advanced physics fluid department below).
        let fluid_context = [
            "fluid",
            "buoyancy",
            "buoyant",
            "floating",
            "splash",
            "simulation",
            "wave",
            "physics",
            "interacting",
            "water body",
        ]
        .iter()
        .any(|term| lower.contains(term));
        let mentions_water = !fluid_context
            && lower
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

        // --- ARC 03: advanced physics, destruction and physical simulation ---
        if [
            "collision tunneling",
            "collision tunnelling",
            "passes through collision",
            "rigid body contact",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("chaos_contact_diagnostics".into());
            for skill in ["ue-physics-collision", "ue-physics-performance-validation"] {
                add_if_installed(skill, &mut candidates);
            }
        }
        if [
            "networked physics",
            "physics replication",
            "physics synchronization",
            "physics resimulation",
            "predictive interpolation",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("networked_chaos_physics".into());
            for skill in [
                "ue-networking-replication",
                "ue-physics-collision",
                "ue-physics-performance-validation",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }
        if [
            "persistent structural damage",
            "persistent destruction",
            "persistent environmental damage",
            "save fractured",
            "preserve destruction",
        ]
        .iter()
        .any(|term| lower.contains(term))
        {
            departments.push("persistent_chaos_state".into());
            for skill in [
                "ue-chaos-destruction-engineering",
                "ue-world-simulation-state",
                "ue-serialization-savegames",
            ] {
                add_if_installed(skill, &mut candidates);
            }
        }
        let structural_failure_terms = [
            "structural failure",
            "structural analysis",
            "structural support",
            "supports fail",
            "load path",
            "load-bearing",
            "load bearing",
            "progressive collapse",
            "collapsing building",
            "collapse",
            "truss",
            "statics",
            "load flow",
            "single point of failure",
        ];
        if structural_failure_terms
            .iter()
            .any(|term| lower.contains(term))
        {
            departments.push("structural_failure_analysis".into());
            for s in [
                "ue-structural-failure-engineering",
                "ue-structural-engineering",
                "ue-chaos-destruction-engineering",
            ] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Run physics_structure_analyze offline to find unsupported clusters, load paths and single points of failure before authoring Chaos destruction.".into());
        }

        let destruction_terms = [
            "destruction",
            "geometry collection",
            "chaos destruction",
            "debris",
            "destroyable",
            "breakable wall",
            "destruction state",
        ];
        if destruction_terms.iter().any(|term| lower.contains(term)) {
            departments.push("chaos_destruction_runtime".into());
            for s in ["ue-chaos-destruction-engineering", "ue-chaos-engineering"] {
                add_if_installed(s, &mut candidates);
            }
        }

        let fracture_terms = [
            "fracture",
            "shatter",
            "voronoi",
            "crack pattern",
            "mesh cutting",
            "break apart",
            "splinter",
            "fragmentation",
            "glass break",
        ];
        if fracture_terms.iter().any(|term| lower.contains(term)) {
            departments.push("fracture_engineering".into());
            for s in [
                "ue-fracture-engineering",
                "ue-chaos-destruction-engineering",
            ] {
                add_if_installed(s, &mut candidates);
            }
        }

        let soft_body_terms = [
            "soft body",
            "soft-body",
            "deformable",
            "xpbd",
            "position based dynamics",
            "shape matching",
            "finite element",
            "tetrahedral",
            "rubber",
            "jelly",
            "elastic deformation",
            "mesh deformation",
            "vertex animation",
            "tearing",
            "cloth simulation",
        ];
        if soft_body_terms.iter().any(|term| lower.contains(term)) {
            departments.push("soft_body_deformation".into());
            for s in [
                "ue-soft-body-deformation-engineering",
                "ue-chaos-cloth-and-flesh",
            ] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Check constraint stability with physics_stability_check (dt*omega < 2, XPBD compliance vs substeps) before tuning Chaos Flesh/Cloth in-engine.".into());
        }

        let granular_terms = [
            "granular",
            "sand simulation",
            "snow simulation",
            "mud",
            "footprint",
            "tire track",
            "rut",
            "soil deformation",
            "compaction",
            "material point method",
            "discrete element",
            "powder",
            "gravel",
            "wet soil",
        ];
        if granular_terms.iter().any(|term| lower.contains(term)) {
            departments.push("granular_surface_simulation".into());
            add_if_installed("ue-granular-simulation-engineering", &mut candidates);
            add_if_installed("ue-terrain-erosion-simulation", &mut candidates);
        }

        let fluid_terms = [
            "fluid simulation",
            "niagara fluid",
            "buoyancy",
            "buoyant",
            "floating",
            "splash",
            "water simulation",
            "water body",
            "wave simulation",
            "flip simulation",
            "fluid-solid",
            "fluid solid",
            "shallow water",
            "boat wake",
            "ship wake",
            "moving water",
        ];
        if fluid_terms.iter().any(|term| lower.contains(term)) {
            departments.push("fluid_interaction_simulation".into());
            for s in [
                "ue-fluid-interaction-engineering",
                "ue-geological-terrain-authoring",
            ] {
                add_if_installed(s, &mut candidates);
            }
        }

        let material_physics_terms = [
            "physics material",
            "friction coefficient",
            "restitution",
            "material strength",
            "hardness",
            "brittle",
            "ductile",
            "splinter",
            "shatter",
            "impact damage",
            "wet friction",
            "wet soil",
            "surface friction",
            "material response",
        ];
        if material_physics_terms
            .iter()
            .any(|term| lower.contains(term))
        {
            departments.push("material_physics_response".into());
            add_if_installed("ue-material-physics-engineering", &mut candidates);
            notes.push("Validate material profiles with physics_material_validate against the built-in reference table before wiring physics assets.".into());
        }

        let vehicle_terms = [
            "vehicle",
            "car physics",
            "suspension",
            "tire friction",
            "traction",
            "drivetrain",
            "wheel",
            "chaos vehicle",
            "modular vehicle",
            "boat physics",
            "airplane",
            "helicopter",
        ];
        if vehicle_terms.iter().any(|term| lower.contains(term)) {
            departments.push("vehicle_physics_dynamics".into());
            add_if_installed("ue-vehicle-physics-engineering", &mut candidates);
        }

        let constraint_terms = [
            "rope",
            "cable",
            "chain",
            "pulley",
            "physics constraint",
            "constraint component",
            "hinge",
            "ball and socket",
            "physics control",
            "mechanism",
            "winch",
            "tow",
        ];
        if constraint_terms.iter().any(|term| lower.contains(term)) {
            departments.push("constraint_rope_mechanisms".into());
            add_if_installed("ue-physics-constraints-engineering", &mut candidates);
        }

        let physics_performance_terms = [
            "physics optimization",
            "physics lod",
            "physics budget",
            "physics performance",
            "solver stability",
            "substepping",
            "continuous collision",
            "chaos insights",
            "physics debug",
            "physics profiling",
            "destruction optimization",
            "destruction-heavy",
            "low-memory",
            "low memory",
            "memory budget",
            "gpu physics",
            "physics tier",
            "automated validation",
            "simulation validation",
        ];
        if physics_performance_terms
            .iter()
            .any(|term| lower.contains(term))
        {
            departments.push("physics_performance_validation".into());
            for s in [
                "ue-physics-performance-validation",
                "ue-profiling-and-optimization",
            ] {
                add_if_installed(s, &mut candidates);
            }
            notes.push("Estimate workload cost with physics_budget_estimate for the target hardware tier; treat results as estimates, then validate with native profiling.".into());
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

        let environment_routes: &[(&str, &[&str], &[&str])] = &[
            (
                "environmental_weather",
                &[
                    "thunderstorm",
                    "rainstorm",
                    "weather",
                    "rainfall",
                    "rainy",
                    "snowfall",
                    "fog volume",
                    "fog bank",
                    "localized fog",
                    "volumetric fog",
                    "fog layer",
                    "foggy",
                    "heavy fog",
                    "rain and",
                    "rain,",
                    "rain/",
                ],
                &[
                    "ue-dynamic-weather",
                    "ue-volumetric-clouds",
                    "ue-volumetric-rendering",
                    "ue-environmental-wind",
                    "ue-precipitation-and-surface-response",
                ],
            ),
            (
                "environmental_surface_response",
                &[
                    "rainwater",
                    "wet road",
                    "wet terrain",
                    "wetness",
                    "puddle",
                    "drainage",
                    "snow accumulation",
                    "snow melt",
                    "window droplet",
                ],
                &[
                    "ue-precipitation-and-surface-response",
                    "ue-terrain-erosion-simulation",
                    "ue-material-physics-engineering",
                    "ue-materials-rendering",
                ],
            ),
            (
                "environmental_surface_water",
                &[
                    "rain on glass",
                    "rain, wind",
                    "window water",
                    "window droplet",
                    "window rivulet",
                    "rivulet",
                    "capillary",
                    "water film",
                    "wet surface",
                    "runoff mask",
                    "puddles",
                    "puddle",
                ],
                &[
                    "ue-surface-water-and-capillarity",
                    "ue-precipitation-and-surface-response",
                    "ue-materials-rendering",
                    "ue-dynamic-weather",
                ],
            ),
            (
                "environmental_ocean",
                &[
                    "ocean",
                    "shoreline",
                    "foam",
                    "coastal",
                    "coast",
                    "sea state",
                    "gerstner",
                    "tide",
                    "breaking wave",
                    "beach",
                ],
                &[
                    "ue-ocean-and-coastal-simulation",
                    "ue-fluid-interaction-engineering",
                    "ue-dynamic-weather",
                ],
            ),
            (
                "environmental_weathering",
                &[
                    "weathering",
                    "weathered",
                    "abandoned building",
                    "abandoned",
                    "patina",
                    "moss",
                    "lichen",
                    "decay",
                    "corroded",
                    "rusting",
                    "rust spots",
                    "rust streaks",
                    "iron rust",
                    "rust damage",
                ],
                &[
                    "ue-weathering-and-decay-simulation",
                    "pbr-patina-weathering",
                    "ue-materials-rendering",
                    "ue-terrain-erosion-simulation",
                ],
            ),
            (
                "environmental_snow",
                &[
                    "snow accumulation",
                    "snow melt",
                    "snow footprint",
                    "footprints in snow",
                    "snow",
                    "icy surface",
                    "icy road",
                    "icy ground",
                    "frozen",
                    "frost",
                    "glacier",
                    "cryosphere",
                ],
                &[
                    "ue-snow-ice-cryosphere",
                    "ue-precipitation-and-surface-response",
                    "ue-material-physics-engineering",
                    "ue-dynamic-weather",
                ],
            ),
            (
                "environmental_botany",
                &[
                    "procedural tree",
                    "trees",
                    "tree species",
                    "tree skeleton",
                    "botany",
                    "foliage",
                    "canopy",
                    "l-system",
                    "space colonization",
                    "branching",
                    "plant species",
                    "plant growth",
                    "plants",
                    "plant models",
                ],
                &[
                    "ue-computational-botany",
                    "ue-landscape-and-foliage",
                    "ue-procedural-generation",
                ],
            ),
            (
                "environmental_disturbance",
                &[
                    "wildfire",
                    "forest fire",
                    "fire spread",
                    "blowdown",
                    "succession",
                    "forest recovery",
                    "ecological recovery",
                    "burn scar",
                    "disturbance",
                ],
                &[
                    "ue-environmental-disturbance-recovery",
                    "ue-biome-ecosystem-engineering",
                    "ue-terrain-erosion-simulation",
                ],
            ),
            (
                "environmental_geospatial",
                &[
                    "geographic terrain",
                    "geographic",
                    "georeferenced",
                    "geospatial",
                    "gis data",
                    "gis layer",
                    "qgis",
                    "arcgis",
                    "openstreetmap",
                    "osm data",
                    "osm file",
                    "digital elevation",
                    "elevation model",
                    "dem file",
                    "dem data",
                    "coordinate system",
                    "wgs84",
                    "latitude",
                    "longitude",
                    "real-world terrain",
                ],
                &[
                    "ue-geospatial-world-integration",
                    "ue-terrain-erosion-simulation",
                    "ue-geological-terrain-authoring",
                ],
            ),
            (
                "environmental_photogrammetry",
                &[
                    "photogrammetry",
                    "drone survey",
                    "point cloud",
                    "lidar",
                    "structure from motion",
                    "sfm",
                    "orthophoto",
                    "dsm",
                    "dtm",
                ],
                &[
                    "ue-photogrammetry-terrain-reconstruction",
                    "ue-geospatial-world-integration",
                    "ue-geological-terrain-authoring",
                ],
            ),
            (
                "environmental_soil",
                &["soil", "mud", "infiltration", "sinkage", "soil moisture"],
                &[
                    "ue-soil-and-ground-interaction",
                    "ue-material-physics-engineering",
                    "ue-terrain-erosion-simulation",
                    "ue-vehicle-physics-engineering",
                ],
            ),
            (
                "environmental_multiscale",
                &[
                    "multiscale",
                    "multi-scale",
                    "large-world",
                    "environmental streaming",
                    "cell hierarchy",
                    "nested grid",
                    "simulation lod",
                ],
                &[
                    "ue-multiscale-environmental-simulation",
                    "ue-world-level-streaming",
                    "ue-world-simulation-state",
                ],
            ),
            (
                "environmental_assimilation",
                &[
                    "assimilat",
                    "reanalysis",
                    "weather data",
                    "forecast data",
                    "grib",
                    "netcdf",
                    "regrid",
                    "normalize weather",
                    "climate data",
                    "open-meteo",
                ],
                &[
                    "ue-environmental-data-assimilation",
                    "ue-dynamic-weather",
                    "ue-geospatial-world-integration",
                ],
            ),
            (
                "environmental_fluid_dynamics",
                &[
                    "water movement",
                    "fluid simulation",
                    "shallow water",
                    "dam break",
                    "flood simulation",
                    "flooding",
                    "splash",
                    "sph ",
                    "flip fluid",
                    "niagara fluids",
                    "mass conservation",
                    "incorrect water",
                ],
                &[
                    "ue-environmental-fluid-dynamics",
                    "ue-fluid-interaction-engineering",
                    "ue-niagara-effects",
                ],
            ),
            (
                "environmental_visual_assessment",
                &[
                    "visual quality",
                    "blurry",
                    "blur",
                    "visual defect",
                    "visual inspection",
                    "visual assessment",
                    "screenshot review",
                    "looks wrong",
                    "visual artifact",
                ],
                &[
                    "ue-environmental-visual-assessment",
                    "ue-visual-certification",
                    "ue-sdk-quality-certification",
                ],
            ),
            (
                "environmental_simulation_profiling",
                &[
                    "rtx 2050",
                    "frame time",
                    "gpu bottleneck",
                    "gpu-bound",
                    "gpu bound",
                    "volumetric cloud",
                    "volumetric fog",
                    "dense forest",
                    "benchmark",
                    "fps",
                    "simulation consistency",
                    "performance budget",
                ],
                &[
                    "ue-environmental-simulation-profiling",
                    "ue-profiling-and-optimization",
                    "ue-volumetric-clouds",
                    "ue-sdk-quality-certification",
                ],
            ),
            (
                "environmental_wind",
                &[
                    "wind-driven",
                    "wind field",
                    "wind forest",
                    "forest wind",
                    "windy forest",
                    "wind,",
                    "wind and",
                    "branch and leaf",
                    "canopy sway",
                ],
                &[
                    "ue-environmental-wind",
                    "ue-landscape-and-foliage",
                    "ue-dynamic-weather",
                ],
            ),
            (
                "biome_ecosystem",
                &[
                    "biome",
                    "ecosystem",
                    "forest",
                    "seasonal vegetation",
                    "habitat",
                ],
                &[
                    "ue-biome-ecosystem-engineering",
                    "ue-procedural-generation",
                    "ue-landscape-and-foliage",
                ],
            ),
            (
                "environmental_persistence",
                &[
                    "environmental changes",
                    "environmental state",
                    "persistent wetness",
                    "vegetation recovery",
                    "save/load",
                    "save and load",
                    "after reload",
                    "world reload",
                ],
                &[
                    "ue-world-simulation-state",
                    "ue-serialization-savegames",
                    "ue-world-level-streaming",
                ],
            ),
        ];
        for (department, terms, skills) in environment_routes {
            if terms.iter().any(|term| lower.contains(term)) {
                departments.push((*department).into());
                for name in *skills {
                    add_if_installed(name, &mut candidates);
                }
            }
        }
        if departments
            .iter()
            .any(|department| department == "environmental_surface_response")
            && (lower.contains("traction") || lower.contains("vehicle"))
        {
            add_if_installed("ue-vehicle-physics-engineering", &mut candidates);
        }
        if departments
            .iter()
            .any(|department| department == "environmental_weather")
        {
            if lower.contains("water") || lower.contains("rainfall") {
                add_if_installed("ue-fluid-interaction-engineering", &mut candidates);
            }
            if lower.contains("material") || lower.contains("surface") {
                add_if_installed("ue-material-physics-engineering", &mut candidates);
                add_if_installed("ue-materials-rendering", &mut candidates);
            }
            if lower.contains("lighting") {
                add_if_installed("ue-lighting-and-lumen", &mut candidates);
            }
        }
        if departments
            .iter()
            .any(|department| department == "biome_ecosystem")
            && (lower.contains("rtx") || lower.contains("optimize"))
        {
            add_if_installed("ue-profiling-and-optimization", &mut candidates);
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
    fn arc04_routes_environmental_intent_without_catching_unrelated_tasks() {
        let reg = registry();
        let cases = [
            (
                "Create a realistic forest during a thunderstorm",
                "biome_ecosystem",
                "ue-biome-ecosystem-engineering",
            ),
            (
                "Make rainwater flow down a window naturally",
                "environmental_surface_response",
                "ue-precipitation-and-surface-response",
            ),
            (
                "Create wind-driven trees with branch and leaf motion",
                "environmental_wind",
                "ue-environmental-wind",
            ),
            (
                "Make vehicle traction respond to wet terrain",
                "environmental_surface_response",
                "ue-vehicle-physics-engineering",
            ),
            (
                "Preserve environmental changes after saving and loading",
                "environmental_persistence",
                "ue-world-simulation-state",
            ),
            (
                "Optimize a dense rainy forest for RTX 2050",
                "environmental_simulation_profiling",
                "ue-profiling-and-optimization",
            ),
        ];
        for (prompt, department, expected) in cases {
            let route = reg.route_native_engineering_prompt(prompt);
            assert!(
                route.matched_departments.iter().any(|d| d == department),
                "{prompt}"
            );
            assert!(
                route.selected_skills.iter().any(|skill| skill == expected),
                "{prompt}"
            );
        }

        let arc042_cases = [
            (
                "Make rain on glass look realistic with rivulets",
                "environmental_surface_water",
                "ue-surface-water-and-capillarity",
            ),
            (
                "Create a stormy ocean with rolling waves",
                "environmental_ocean",
                "ue-ocean-and-coastal-simulation",
            ),
            (
                "Add shoreline foam where waves meet the beach",
                "environmental_ocean",
                "ue-ocean-and-coastal-simulation",
            ),
            (
                "Generate procedural trees with realistic branching",
                "environmental_botany",
                "ue-computational-botany",
            ),
            (
                "Create a wind forest with swaying trees",
                "environmental_wind",
                "ue-environmental-wind",
            ),
            (
                "Build a volumetric thunderstorm over the valley",
                "environmental_weather",
                "ue-volumetric-clouds",
            ),
            (
                "Add localized fog around the ruins",
                "environmental_weather",
                "ue-dynamic-weather",
            ),
            (
                "Simulate snow accumulation and melting on terrain",
                "environmental_snow",
                "ue-snow-ice-cryosphere",
            ),
            (
                "Show snow footprints after walking through fresh snow",
                "environmental_snow",
                "ue-snow-ice-cryosphere",
            ),
            (
                "Apply geological weathering to a cliff face",
                "environmental_weathering",
                "ue-weathering-and-decay-simulation",
            ),
            (
                "Build an abandoned weathered building",
                "environmental_weathering",
                "ue-weathering-and-decay-simulation",
            ),
            (
                "Grow moss by moisture on stone walls",
                "environmental_weathering",
                "ue-weathering-and-decay-simulation",
            ),
            (
                "Create forest recovery after a wildfire",
                "environmental_disturbance",
                "ue-environmental-disturbance-recovery",
            ),
            (
                "Import geographic terrain from coordinates",
                "environmental_geospatial",
                "ue-geospatial-world-integration",
            ),
            (
                "Plan photogrammetry reconstruction from a drone survey",
                "environmental_photogrammetry",
                "ue-photogrammetry-terrain-reconstruction",
            ),
            (
                "Simulate soil and mud response to rainfall",
                "environmental_soil",
                "ue-soil-and-ground-interaction",
            ),
            (
                "Coordinate rain, wind, materials and water state updates",
                "environmental_weather",
                "ue-material-physics-engineering",
            ),
            (
                "Preserve biome after save/load",
                "biome_ecosystem",
                "ue-world-simulation-state",
            ),
            (
                "Diagnose blurry environmental assets in screenshots",
                "environmental_visual_assessment",
                "ue-environmental-visual-assessment",
            ),
            (
                "Diagnose incorrect water movement in the river",
                "environmental_fluid_dynamics",
                "ue-environmental-fluid-dynamics",
            ),
            (
                "Optimize a dense forest for RTX 2050",
                "environmental_simulation_profiling",
                "ue-profiling-and-optimization",
            ),
            (
                "Optimize volumetric clouds and volumetric fog at 1080p",
                "environmental_simulation_profiling",
                "ue-volumetric-clouds",
            ),
            (
                "Diagnose GPU bottlenecks in the environment pass",
                "environmental_simulation_profiling",
                "ue-environmental-simulation-profiling",
            ),
            (
                "Implement large-world environmental streaming with a cell hierarchy",
                "environmental_multiscale",
                "ue-multiscale-environmental-simulation",
            ),
            (
                "Validate simulation consistency across weather and terrain",
                "environmental_simulation_profiling",
                "ue-environmental-simulation-profiling",
            ),
        ];
        for (prompt, department, expected) in arc042_cases {
            let route = reg.route_native_engineering_prompt(prompt);
            assert!(
                route.matched_departments.iter().any(|d| d == department),
                "{prompt:?} missed {department}: {:?}",
                route.matched_departments
            );
            assert!(
                route.selected_skills.iter().any(|skill| skill == expected),
                "{prompt:?} missed {expected}: {:?}",
                route.selected_skills
            );
        }

        let coordination = reg.route_native_engineering_prompt(
            "Coordinate rain, wind, materials and water state updates",
        );
        for expected in [
            "ue-dynamic-weather",
            "ue-environmental-wind",
            "ue-surface-water-and-capillarity",
            "ue-material-physics-engineering",
            "ue-materials-rendering",
        ] {
            assert!(
                coordination
                    .selected_skills
                    .iter()
                    .any(|skill| skill == expected),
                "coordination missed {expected}: {:?}",
                coordination.selected_skills
            );
        }
        let biome_persist = reg.route_native_engineering_prompt("Preserve biome after save/load");
        for expected in [
            "ue-biome-ecosystem-engineering",
            "ue-world-simulation-state",
            "ue-serialization-savegames",
        ] {
            assert!(
                biome_persist
                    .selected_skills
                    .iter()
                    .any(|skill| skill == expected),
                "biome persistence missed {expected}: {:?}",
                biome_persist.selected_skills
            );
        }

        for prompt in [
            "Configure gameplay ability cooldowns",
            "Pack UV islands",
            "Diagnose collision tunneling",
            "Generate a gameplay demo recording",
            "Register a new input action",
            "Review trust and safety policy",
            "Fog of war minimap",
            "Adjust post process exposure",
            "Create a sequencer cinematic camera move",
        ] {
            let route = reg.route_native_engineering_prompt(prompt);
            assert!(
                !route
                    .matched_departments
                    .iter()
                    .any(|d| d.starts_with("environmental_") || d == "biome_ecosystem"),
                "{prompt}: {:?} -> {:?}",
                route.matched_departments,
                route.selected_skills
            );
        }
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
    fn arc03_departments_route_to_installed_specialist_skills() {
        let reg = registry();
        let cases = [
            (
                "Diagnose collision tunneling in a staged game prop",
                "chaos_contact_diagnostics",
                "ue-physics-collision",
            ),
            (
                "Configure networked physics synchronization in a two-client fixture",
                "networked_chaos_physics",
                "ue-networking-replication",
            ),
            (
                "Implement persistent structural damage in a fictional environment",
                "persistent_chaos_state",
                "ue-world-simulation-state",
            ),
            (
                "Create a progressively collapsing building.",
                "structural_failure_analysis",
                "ue-structural-failure-engineering",
            ),
            (
                "Make a wooden door splinter differently from a concrete wall.",
                "material_physics_response",
                "ue-material-physics-engineering",
            ),
            (
                "Create realistic footprints in soft mud.",
                "granular_surface_simulation",
                "ue-granular-simulation-engineering",
            ),
            (
                "Simulate a deformable rubber object.",
                "soft_body_deformation",
                "ue-soft-body-deformation-engineering",
            ),
            (
                "Generate a glass window with physically believable fracture behavior.",
                "fracture_engineering",
                "ue-fracture-engineering",
            ),
            (
                "Create vehicle tire tracks in wet soil.",
                "vehicle_physics_dynamics",
                "ue-vehicle-physics-engineering",
            ),
            (
                "Build a bridge with structural failure and persistent damage.",
                "structural_failure_analysis",
                "ue-structural-failure-engineering",
            ),
            (
                "Create floating objects interacting with moving water.",
                "fluid_interaction_simulation",
                "ue-fluid-interaction-engineering",
            ),
            (
                "Optimize a destruction-heavy environment for a low-memory GPU.",
                "physics_performance_validation",
                "ue-physics-performance-validation",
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
    fn arc03_cross_domain_prompts_select_coordinating_skills() {
        let reg = registry();
        // tire tracks coordinate vehicle + granular + material departments
        let route = reg.route_native_engineering_prompt("Create vehicle tire tracks in wet soil.");
        assert!(
            route
                .matched_departments
                .iter()
                .any(|d| d == "granular_surface_simulation")
        );
        assert!(
            route
                .matched_departments
                .iter()
                .any(|d| d == "material_physics_response")
        );
        assert!(
            route
                .selected_skills
                .iter()
                .any(|s| s == "ue-granular-simulation-engineering")
        );
        // persistent damage coordinates with world simulation state
        let route = reg.route_native_engineering_prompt(
            "Build a bridge with structural failure and persistent damage.",
        );
        assert!(
            route
                .selected_skills
                .iter()
                .any(|s| s == "ue-world-simulation-state")
        );
        // splintering door coordinates fracture + material
        let route = reg.route_native_engineering_prompt(
            "Make a wooden door splinter differently from a concrete wall.",
        );
        assert!(
            route
                .matched_departments
                .iter()
                .any(|d| d == "fracture_engineering")
        );
        assert!(
            route
                .selected_skills
                .iter()
                .any(|s| s == "ue-fracture-engineering")
        );
    }

    #[test]
    fn fluid_interaction_prompts_do_not_trigger_shader_department() {
        let reg = registry();
        let route = reg.route_native_engineering_prompt(
            "Create floating objects interacting with moving water.",
        );
        assert!(
            !route
                .matched_departments
                .iter()
                .any(|d| d == "shader_and_gpu_compute"),
            "fluid prompt wrongly matched shader department: {:?}",
            route.matched_departments
        );
        // a water shader prompt still routes to the shader department
        let route =
            reg.route_native_engineering_prompt("Author a stylized water shader with caustics");
        assert!(
            route
                .matched_departments
                .iter()
                .any(|d| d == "shader_and_gpu_compute"),
            "water shader prompt lost shader department: {:?}",
            route.matched_departments
        );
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
