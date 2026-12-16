"""Build IndustrialRealism textures, layered PBR materials, detailed facility geometry, lighting, and map in UE 5.8."""

from pathlib import Path
import unreal

ROOT = Path(unreal.Paths.project_dir()).resolve()
TEX_SRC = ROOT / "Saved" / "GeneratedTextures"
TEX_DEST = "/Game/IndustrialRealism/Textures"
MAT_DEST = "/Game/IndustrialRealism/Materials"
MAP_PATH = "/Game/IndustrialRealism/Maps/L_IndustrialRealism"

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def ensure_folder(path: str) -> None:
    if not EAL.does_directory_exist(path):
        EAL.make_directory(path)


def import_pbr_textures() -> dict[str, unreal.Texture2D]:
    ensure_folder(TEX_DEST)
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    imported: dict[str, unreal.Texture2D] = {}

    for png in sorted(TEX_SRC.glob("T_*.png")):
        asset_name = png.stem
        pkg_path = f"{TEX_DEST}/{asset_name}"
        if EAL.does_asset_exist(pkg_path):
            tex = unreal.load_asset(pkg_path)
        else:
            task = unreal.AssetImportTask()
            task.filename = str(png)
            task.destination_path = TEX_DEST
            task.destination_name = asset_name
            task.automated = True
            task.save = True
            task.replace_existing = True
            asset_tools.import_asset_tasks([task])
            tex = unreal.load_asset(pkg_path)

        if isinstance(tex, unreal.Texture2D):
            is_normal = asset_name.endswith("_Normal")
            is_orm = asset_name.endswith("_ORM")
            if is_normal:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
                tex.set_editor_property("srgb", False)
            elif is_orm:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
                tex.set_editor_property("srgb", False)
            else:
                tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
                tex.set_editor_property("srgb", True)
            tex.modify()
            EAL.save_asset(pkg_path, only_if_is_dirty=False)
            imported[asset_name] = tex
    return imported


def create_layered_pbr_master(textures: dict[str, unreal.Texture2D]) -> unreal.Material:
    ensure_folder(MAT_DEST)
    mat_path = f"{MAT_DEST}/M_IndustrialLayeredPBR"
    if EAL.does_asset_exist(mat_path):
        mat = unreal.load_asset(mat_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_IndustrialLayeredPBR", MAT_DEST, unreal.Material, factory
        )

    MEL.delete_all_material_expressions(mat)

    uv_node = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -950, 0)
    uv_scale = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -950, 140)
    uv_scale.set_editor_property("parameter_name", "UVScale")
    uv_scale.set_editor_property("default_value", 1.0)
    uv_mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -760, 40)
    MEL.connect_material_expressions(uv_node, "", uv_mul, "A")
    MEL.connect_material_expressions(uv_scale, "", uv_mul, "B")

    # Albedo * BaseColorTint
    albedo_tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, -280)
    albedo_tex.set_editor_property("parameter_name", "AlbedoMap")
    if "T_concrete_Albedo" in textures:
        albedo_tex.set_editor_property("texture", textures["T_concrete_Albedo"])
    MEL.connect_material_expressions(uv_mul, "", albedo_tex, "UVs")

    tint = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -520, -80)
    tint.set_editor_property("parameter_name", "BaseColorTint")
    tint.set_editor_property("default_value", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))

    col_mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, -200)
    MEL.connect_material_expressions(albedo_tex, "RGB", col_mul, "A")
    MEL.connect_material_expressions(tint, "", col_mul, "B")
    MEL.connect_material_property(col_mul, "", unreal.MaterialProperty.MP_BASE_COLOR)

    # Normal Map
    normal_tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, 140)
    normal_tex.set_editor_property("parameter_name", "NormalMap")
    normal_tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    if "T_concrete_Normal" in textures:
        normal_tex.set_editor_property("texture", textures["T_concrete_Normal"])
    MEL.connect_material_expressions(uv_mul, "", normal_tex, "UVs")
    MEL.connect_material_property(normal_tex, "", unreal.MaterialProperty.MP_NORMAL)

    # ORM Map (R=AO, G=Roughness, B=Metallic)
    orm_tex = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -520, 420)
    orm_tex.set_editor_property("parameter_name", "ORMMap")
    orm_tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    if "T_concrete_ORM" in textures:
        orm_tex.set_editor_property("texture", textures["T_concrete_ORM"])
    MEL.connect_material_expressions(uv_mul, "", orm_tex, "UVs")

    # AO -> MP_AMBIENT_OCCLUSION
    MEL.connect_material_property(orm_tex, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)

    # Roughness: Lerp(RoughnessMin, RoughnessMax, ORM.G)
    r_min = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -520, 660)
    r_min.set_editor_property("parameter_name", "RoughnessMin")
    r_min.set_editor_property("default_value", 0.35)
    r_max = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -520, 760)
    r_max.set_editor_property("parameter_name", "RoughnessMax")
    r_max.set_editor_property("default_value", 0.78)
    r_lerp = MEL.create_material_expression(mat, unreal.MaterialExpressionLinearInterpolate, -240, 560)
    MEL.connect_material_expressions(r_min, "", r_lerp, "A")
    MEL.connect_material_expressions(r_max, "", r_lerp, "B")
    MEL.connect_material_expressions(orm_tex, "G", r_lerp, "Alpha")
    MEL.connect_material_property(r_lerp, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Metallic: ORM.B * MetallicScale
    m_scale = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -520, 880)
    m_scale.set_editor_property("parameter_name", "MetallicScale")
    m_scale.set_editor_property("default_value", 0.0)
    m_mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, 820)
    MEL.connect_material_expressions(orm_tex, "B", m_mul, "A")
    MEL.connect_material_expressions(m_scale, "", m_mul, "B")
    MEL.connect_material_property(m_mul, "", unreal.MaterialProperty.MP_METALLIC)

    # Restrained optional Emissive
    em_col = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -520, 1020)
    em_col.set_editor_property("parameter_name", "EmissiveColor")
    em_col.set_editor_property("default_value", unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
    em_str = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -520, 1160)
    em_str.set_editor_property("parameter_name", "EmissiveStrength")
    em_str.set_editor_property("default_value", 0.0)
    em_mul = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -240, 1080)
    MEL.connect_material_expressions(em_col, "", em_mul, "A")
    MEL.connect_material_expressions(em_str, "", em_mul, "B")
    MEL.connect_material_property(em_mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    MEL.recompile_material(mat)
    EAL.save_asset(mat_path, only_if_is_dirty=False)
    return mat


def create_glass_material() -> unreal.Material:
    mat_path = f"{MAT_DEST}/MI_ObservationGlass"
    if EAL.does_asset_exist(mat_path):
        mat = unreal.load_asset(mat_path)
    else:
        factory = unreal.MaterialFactoryNew()
        mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "MI_ObservationGlass", MAT_DEST, unreal.Material, factory
        )
    MEL.delete_all_material_expressions(mat)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE)

    base = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -300, -100)
    base.set_editor_property("constant", unreal.LinearColor(0.18, 0.25, 0.28, 1.0))
    MEL.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    rough = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 40)
    rough.set_editor_property("r", 0.10)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    op = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant, -300, 140)
    op.set_editor_property("r", 0.28)
    MEL.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)

    MEL.recompile_material(mat)
    EAL.save_asset(mat_path, only_if_is_dirty=False)
    return mat


def create_material_instances(
    master: unreal.Material, textures: dict[str, unreal.Texture2D]
) -> dict[str, unreal.MaterialInterface]:
    specs = {
        "MI_ConcreteSlab": ("concrete", (0.85, 0.85, 0.85), 0.0, 0.70, 0.92, 0.45, (0.0, 0.0, 0.0), 0.0),
        "MI_ConcreteWall": ("concrete", (0.78, 0.80, 0.82), 0.0, 0.74, 0.94, 0.65, (0.0, 0.0, 0.0), 0.0),
        "MI_BrushedSteel": ("brushed_steel", (0.95, 0.96, 0.98), 1.0, 0.28, 0.54, 1.0, (0.0, 0.0, 0.0), 0.0),
        "MI_DarkStructuralSteel": ("brushed_steel", (0.36, 0.39, 0.43), 0.95, 0.34, 0.58, 1.0, (0.0, 0.0, 0.0), 0.0),
        "MI_MachineryEnamelBlue": ("painted_steel", (0.88, 0.92, 0.98), 0.35, 0.36, 0.62, 1.0, (0.0, 0.0, 0.0), 0.0),
        "MI_HazardSafetyTrim": ("hazard_trim", (1.0, 0.98, 0.92), 0.25, 0.42, 0.68, 1.0, (0.0, 0.0, 0.0), 0.0),
        "MI_OxidizedCopperPipe": ("rusted_copper", (1.0, 0.95, 0.90), 0.95, 0.34, 0.66, 1.0, (0.0, 0.0, 0.0), 0.0),
        "MI_FloorGrating": ("floor_grate", (0.92, 0.92, 0.94), 1.0, 0.32, 0.58, 1.4, (0.0, 0.0, 0.0), 0.0),
        "MI_ControlIndicatorCyan": ("brushed_steel", (0.20, 0.32, 0.38), 0.3, 0.25, 0.42, 1.0, (0.18, 0.72, 0.92), 1.55),
        "MI_WarmFixtureLens": ("brushed_steel", (0.95, 0.85, 0.65), 0.0, 0.25, 0.40, 1.0, (1.0, 0.82, 0.55), 1.45),
    }

    instances: dict[str, unreal.MaterialInterface] = {}
    factory = unreal.MaterialInstanceConstantFactoryNew()
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

    for name, (preset, tint, metal, r_min, r_max, uv_scale, em_col, em_str) in specs.items():
        pkg = f"{MAT_DEST}/{name}"
        if EAL.does_asset_exist(pkg):
            mi = unreal.load_asset(pkg)
        else:
            mi = asset_tools.create_asset(name, MAT_DEST, unreal.MaterialInstanceConstant, factory)
        MEL.set_material_instance_parent(mi, master)
        MEL.set_material_instance_texture_parameter_value(mi, "AlbedoMap", textures[f"T_{preset}_Albedo"])
        MEL.set_material_instance_texture_parameter_value(mi, "NormalMap", textures[f"T_{preset}_Normal"])
        MEL.set_material_instance_texture_parameter_value(mi, "ORMMap", textures[f"T_{preset}_ORM"])
        MEL.set_material_instance_vector_parameter_value(mi, "BaseColorTint", unreal.LinearColor(tint[0], tint[1], tint[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "MetallicScale", metal)
        MEL.set_material_instance_scalar_parameter_value(mi, "RoughnessMin", r_min)
        MEL.set_material_instance_scalar_parameter_value(mi, "RoughnessMax", r_max)
        MEL.set_material_instance_scalar_parameter_value(mi, "UVScale", uv_scale)
        MEL.set_material_instance_vector_parameter_value(mi, "EmissiveColor", unreal.LinearColor(em_col[0], em_col[1], em_col[2], 1.0))
        MEL.set_material_instance_scalar_parameter_value(mi, "EmissiveStrength", em_str)
        MEL.update_material_instance(mi)
        EAL.save_asset(pkg, only_if_is_dirty=False)
        instances[name] = mi

    instances["MI_ObservationGlass"] = create_glass_material()
    return instances


def spawn_proc(
    label: str,
    shape: unreal.SDKProceduralShape,
    loc: tuple[float, float, float],
    rot: tuple[float, float, float],
    dims: tuple[float, float, float],
    mat_primary: unreal.MaterialInterface,
    mat_secondary: unreal.MaterialInterface | None = None,
    bevel: float = 3.0,
    detail_count: int = 8,
    folder: str = "Facility/Structure",
) -> unreal.SDKProceduralMeshActor:
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.SDKProceduralMeshActor,
        unreal.Vector(*loc),
        unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2]),
    )
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    actor.set_editor_property("shape_type", shape)
    actor.set_editor_property("dimensions", unreal.Vector(*dims))
    actor.set_editor_property("bevel_size", bevel)
    actor.set_editor_property("detail_count", detail_count)
    actor.set_editor_property("primary_material", mat_primary)
    if mat_secondary:
        actor.set_editor_property("secondary_material", mat_secondary)
    actor.rebuild_geometry()
    return actor


def spawn_light(
    label: str,
    cls,
    loc: tuple[float, float, float],
    rot: tuple[float, float, float],
    intensity: float,
    color: tuple[float, float, float],
    radius: float = 850.0,
    folder: str = "Lighting",
    fixture_mats: tuple[unreal.MaterialInterface, unreal.MaterialInterface] | None = None,
):
    actor = unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2])
    )
    actor.set_actor_label(label)
    actor.set_folder_path(folder)
    comp = actor.get_component_by_class(unreal.LightComponent)
    if comp:
        if hasattr(comp, "set_intensity_units"):
            comp.set_intensity_units(unreal.LightUnits.LUMENS)
        comp.set_editor_property("intensity", intensity)
        comp.set_editor_property("light_color", unreal.Color(int(color[0] * 255), int(color[1] * 255), int(color[2] * 255), 255))
        comp.set_editor_property("contact_shadow_length", 0.08)
        if hasattr(comp, "set_attenuation_radius"):
            comp.set_attenuation_radius(radius)
    if fixture_mats:
        spawn_proc(
            f"{label}_Housing",
            unreal.SDKProceduralShape.BEVELED_PANEL,
            (loc[0], loc[1], loc[2] + 18),
            (0, 0, 0),
            (130, 44, 14),
            fixture_mats[0],
            fixture_mats[1],
            bevel=2.0,
            folder=folder,
        )
    return actor


def assign_component_materials(
    actor: unreal.Actor, overrides: dict[str, unreal.MaterialInterface], default_mat: unreal.MaterialInterface
) -> None:
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        cname = comp.get_name()
        mat = overrides.get(cname, default_mat)
        for slot_idx in range(max(1, comp.get_num_materials())):
            comp.set_material(slot_idx, mat)


def build_facility_map(mats: dict[str, unreal.MaterialInterface]) -> None:
    ensure_folder("/Game/IndustrialRealism/Maps")
    level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if EAL.does_asset_exist(MAP_PATH):
        EAL.delete_asset(MAP_PATH)
    ok = level_sub.new_level(MAP_PATH)
    if not ok:
        raise RuntimeError(f"Failed to create level at {MAP_PATH}")

    # Environment Sky / Sun / Restrained Volumetric Atmosphere / PostProcess
    sun = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.DirectionalLight, unreal.Vector(0, 0, 1500), unreal.Rotator(pitch=-42, yaw=-35, roll=0)
    )
    sun.set_actor_label("Sun_Overcast5600K")
    sun.set_folder_path("Atmosphere")
    sun_comp = sun.get_component_by_class(unreal.DirectionalLightComponent)
    sun_comp.set_editor_property("intensity", 8.0)
    sun_comp.set_editor_property("use_temperature", True)
    sun_comp.set_editor_property("temperature", 5600.0)
    sun_comp.set_editor_property("contact_shadow_length", 0.08)

    sky_atm = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky_atm.set_actor_label("SkyAtmosphere_Industrial")
    sky_atm.set_folder_path("Atmosphere")

    clouds = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0))
    clouds.set_actor_label("VolumetricCloud_IndustrialDeck")
    clouds.set_folder_path("Atmosphere")
    cloud_comp = clouds.get_component_by_class(unreal.VolumetricCloudComponent)
    if cloud_comp:
        cloud_comp.set_editor_property("layer_bottom_altitude", 5.0)
        cloud_comp.set_editor_property("layer_height", 5.5)

    local_fog_1 = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(1640, -180, 95))
    local_fog_1.set_actor_label("LocalFog_TurbineSump")
    local_fog_1.set_folder_path("Atmosphere")
    local_fog_1.set_actor_scale3d(unreal.Vector(1.2, 1.2, 0.7))
    lf1 = local_fog_1.get_component_by_class(unreal.LocalFogVolumeComponent)
    if lf1:
        lf1.set_radial_fog_extinction(0.20)
        lf1.set_height_fog_extinction(0.15)
        lf1.set_fog_phase_g(0.35)

    local_fog_2 = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.LocalFogVolume, unreal.Vector(-220, 0, 110))
    local_fog_2.set_actor_label("LocalFog_YardMist")
    local_fog_2.set_folder_path("Atmosphere")
    local_fog_2.set_actor_scale3d(unreal.Vector(1.8, 1.8, 0.8))
    lf2 = local_fog_2.get_component_by_class(unreal.LocalFogVolumeComponent)
    if lf2:
        lf2.set_radial_fog_extinction(0.12)
        lf2.set_height_fog_extinction(0.10)

    env_ctrl = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SDKEnvironmentController, unreal.Vector(0, 0, 0))
    env_ctrl.set_actor_label("EnvController_NativeDayWeather")
    env_ctrl.set_folder_path("Atmosphere")

    cine_cam = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.CineCameraActor, unreal.Vector(880, -680, 310), unreal.Rotator(pitch=-14, yaw=34, roll=0)
    )
    cine_cam.set_actor_label("CineCam_MachineryShowcase")
    cine_cam.set_folder_path("Cameras")
    cine_comp = cine_cam.get_cine_camera_component()
    if cine_comp:
        cine_comp.set_editor_property("current_focal_length", 28.0)
        cine_comp.set_editor_property("current_aperture", 5.6)

    sky_light = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 1200))
    sky_light.set_actor_label("SkyLight_Overcast")
    sky_light.set_folder_path("Atmosphere")
    sky_light_comp = sky_light.get_component_by_class(unreal.SkyLightComponent)
    sky_light_comp.set_editor_property("real_time_capture", True)
    sky_light_comp.set_editor_property("intensity", 2.2)

    fog = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 120))
    fog.set_actor_label("Fog_RestrainedHaze")
    fog.set_folder_path("Atmosphere")
    fog_comp = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog_comp.set_fog_density(0.005)
    fog_comp.set_fog_height_falloff(0.35)
    fog_comp.set_volumetric_fog(True)
    fog_comp.set_volumetric_fog_scattering_distribution(0.35)
    fog_comp.set_volumetric_fog_extinction_scale(0.35)

    ppv = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(1400, 0, 300))
    ppv.set_actor_label("PPV_IndustrialRealistic")
    ppv.set_folder_path("Atmosphere")
    ppv.set_editor_property("unbound", True)
    settings = ppv.get_editor_property("settings")
    settings.set_editor_property("override_auto_exposure_min_brightness", True)
    settings.set_editor_property("auto_exposure_min_brightness", 0.08)
    settings.set_editor_property("override_auto_exposure_max_brightness", True)
    settings.set_editor_property("auto_exposure_max_brightness", 1.4)
    settings.set_editor_property("override_auto_exposure_bias", True)
    settings.set_editor_property("auto_exposure_bias", 0.55)
    settings.set_editor_property("override_indirect_lighting_intensity", True)
    settings.set_editor_property("indirect_lighting_intensity", 1.75)
    settings.set_editor_property("override_bloom_intensity", True)
    settings.set_editor_property("bloom_intensity", 0.22)
    settings.set_editor_property("override_ambient_occlusion_intensity", True)
    settings.set_editor_property("ambient_occlusion_intensity", 0.45)
    settings.set_editor_property("override_ambient_occlusion_radius", True)
    settings.set_editor_property("ambient_occlusion_radius", 110.0)
    ppv.set_editor_property("settings", settings)

    # PlayerStart in Exterior Loading Yard
    ps = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PlayerStart, unreal.Vector(-750, 0, 110), unreal.Rotator(0, 0, 0)
    )
    ps.set_actor_label("PlayerStart_LoadingYard")

    # 1. Floor Slabs across all 6 zones
    spawn_proc("Yard_ConcreteApron", unreal.SDKProceduralShape.BEVELED_PANEL, (-450, 0, -20), (0, 0, 0), (1500, 1800, 40), mats["MI_ConcreteSlab"], bevel=4.0, folder="Facility/Floors")
    spawn_proc("Airlock_FloorSlab", unreal.SDKProceduralShape.BEVELED_PANEL, (525, 0, -20), (0, 0, 0), (450, 800, 40), mats["MI_ConcreteSlab"], bevel=3.0, folder="Facility/Floors")
    spawn_proc("MachineryHall_FloorSlab", unreal.SDKProceduralShape.BEVELED_PANEL, (1625, 0, -20), (0, 0, 0), (1750, 1800, 40), mats["MI_ConcreteSlab"], bevel=4.0, folder="Facility/Floors")
    spawn_proc("Corridor_FloorSlab", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, 0, -20), (0, 0, 0), (1100, 650, 40), mats["MI_ConcreteSlab"], bevel=3.0, folder="Facility/Floors")
    spawn_proc("PowerRoom_FloorSlab", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, 950, -20), (0, 0, 0), (1100, 1100, 40), mats["MI_ConcreteSlab"], bevel=3.0, folder="Facility/Floors")
    spawn_proc("ControlRoom_SubFloor", unreal.SDKProceduralShape.BEVELED_PANEL, (4000, 0, 244), (0, 0, 0), (860, 1120, 14), mats["MI_DarkStructuralSteel"], bevel=2.0, folder="Facility/Floors")
    spawn_proc("ControlRoom_FloorDeck", unreal.SDKProceduralShape.GRATED_DECK, (4000, 0, 260), (0, 0, 0), (850, 1100, 22), mats["MI_FloorGrating"], mats["MI_DarkStructuralSteel"], detail_count=16, folder="Facility/Floors")
    spawn_proc("ControlRoom_UnderWall", unreal.SDKProceduralShape.BEVELED_PANEL, (3595, 0, 128), (0, 0, 0), (45, 1120, 256), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")

    # Staircase from Corridor/Hall up to Elevated Control Room
    spawn_proc("ControlRoom_Staircase", unreal.SDKProceduralShape.STAIRCASE_RUN, (3440, 0, 130), (0, 0, 0), (320, 220, 260), mats["MI_BrushedSteel"], mats["MI_HazardSafetyTrim"], detail_count=10, folder="Facility/Architecture")

    # 2. Perimeter Concrete Walls & Roofs (Interior Halls)
    # Exterior Yard retaining walls + dock canopy
    spawn_proc("Yard_Wall_North", unreal.SDKProceduralShape.BEVELED_PANEL, (-450, 880, 180), (0, 0, 0), (1500, 45, 360), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Yard")
    spawn_proc("Yard_Wall_South", unreal.SDKProceduralShape.BEVELED_PANEL, (-450, -880, 180), (0, 0, 0), (1500, 45, 360), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Yard")
    spawn_proc("Yard_Wall_West", unreal.SDKProceduralShape.BEVELED_PANEL, (-1180, 0, 180), (0, 0, 0), (45, 1800, 360), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Yard")

    # Dock Facade separating Yard (X=300) with door aperture
    spawn_proc("Facade_NorthWall", unreal.SDKProceduralShape.BEVELED_PANEL, (300, 525, 280), (0, 0, 0), (50, 750, 560), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Airlock")
    spawn_proc("Facade_SouthWall", unreal.SDKProceduralShape.BEVELED_PANEL, (300, -525, 280), (0, 0, 0), (50, 750, 560), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Airlock")
    spawn_proc("Facade_Header", unreal.SDKProceduralShape.BEVELED_PANEL, (300, 0, 445), (0, 0, 0), (50, 320, 230), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/Airlock")
    spawn_proc("Yard_CanopyRoof", unreal.SDKProceduralShape.BEVELED_PANEL, (80, 0, 410), (0, 0, 0), (440, 620, 28), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/Yard")

    # Machinery Hall Enclosure (X: 750..2500)
    spawn_proc("Hall_Wall_North", unreal.SDKProceduralShape.BEVELED_PANEL, (1625, 880, 310), (0, 0, 0), (1750, 50, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/MachineryHall")
    spawn_proc("Hall_Wall_South", unreal.SDKProceduralShape.BEVELED_PANEL, (1625, -880, 310), (0, 0, 0), (1750, 50, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/MachineryHall")
    spawn_proc("Hall_RoofSlab", unreal.SDKProceduralShape.BEVELED_PANEL, (1625, 0, 625), (0, 0, 0), (1800, 1820, 40), mats["MI_DarkStructuralSteel"], bevel=4.0, folder="Facility/MachineryHall")

    # Partition Wall between Hall and Corridor (X=2500)
    spawn_proc("HallEast_North", unreal.SDKProceduralShape.BEVELED_PANEL, (2500, 525, 310), (0, 0, 0), (50, 750, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Corridor")
    spawn_proc("HallEast_South", unreal.SDKProceduralShape.BEVELED_PANEL, (2500, -525, 310), (0, 0, 0), (50, 750, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/Corridor")
    spawn_proc("HallEast_Header", unreal.SDKProceduralShape.BEVELED_PANEL, (2500, 0, 470), (0, 0, 0), (50, 320, 290), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/Corridor")

    # Corridor & Power Room Walls + Roof
    spawn_proc("Corridor_Wall_South", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, -320, 260), (0, 0, 0), (1100, 45, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/Corridor")
    spawn_proc("Corridor_NorthLeft", unreal.SDKProceduralShape.BEVELED_PANEL, (2720, 340, 260), (0, 0, 0), (420, 45, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/Corridor")
    spawn_proc("Corridor_NorthRight", unreal.SDKProceduralShape.BEVELED_PANEL, (3380, 340, 260), (0, 0, 0), (420, 45, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/Corridor")
    spawn_proc("Corridor_NorthHeader", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, 340, 420), (0, 0, 0), (300, 45, 200), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/Corridor")
    spawn_proc("PowerRoom_Wall_North", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, 1480, 260), (0, 0, 0), (1100, 45, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/PowerRoom")
    spawn_proc("PowerRoom_Wall_West", unreal.SDKProceduralShape.BEVELED_PANEL, (2510, 950, 260), (0, 0, 0), (45, 1100, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/PowerRoom")
    spawn_proc("PowerRoom_Wall_East", unreal.SDKProceduralShape.BEVELED_PANEL, (3590, 950, 260), (0, 0, 0), (45, 1100, 520), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/PowerRoom")
    spawn_proc("PowerCorridor_Roof", unreal.SDKProceduralShape.BEVELED_PANEL, (3050, 580, 525), (0, 0, 0), (1150, 1850, 40), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/PowerRoom")

    # Airlock Side Walls & Control Room Enclosure + Observation Glass overlooking Machinery/Corridor
    spawn_proc("Airlock_Wall_North", unreal.SDKProceduralShape.BEVELED_PANEL, (525, 390, 280), (0, 0, 0), (450, 45, 560), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/Airlock")
    spawn_proc("Airlock_Wall_South", unreal.SDKProceduralShape.BEVELED_PANEL, (525, -390, 280), (0, 0, 0), (450, 45, 560), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/Airlock")
    spawn_proc("HallWest_North", unreal.SDKProceduralShape.BEVELED_PANEL, (750, 625, 310), (0, 0, 0), (50, 520, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/MachineryHall")
    spawn_proc("HallWest_South", unreal.SDKProceduralShape.BEVELED_PANEL, (750, -625, 310), (0, 0, 0), (50, 520, 620), mats["MI_ConcreteWall"], bevel=4.0, folder="Facility/MachineryHall")
    spawn_proc("ControlRoom_Wall_East", unreal.SDKProceduralShape.BEVELED_PANEL, (4420, 0, 450), (0, 0, 0), (45, 1150, 420), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_North", unreal.SDKProceduralShape.BEVELED_PANEL, (4000, 550, 450), (0, 0, 0), (880, 45, 420), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_South", unreal.SDKProceduralShape.BEVELED_PANEL, (4000, -550, 450), (0, 0, 0), (880, 45, 420), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_West_N", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, 345, 450), (0, 0, 0), (45, 390, 420), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_West_S_Sill", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, -345, 312), (0, 0, 0), (45, 390, 76), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_West_S_Header", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, -345, 592), (0, 0, 0), (45, 390, 145), mats["MI_ConcreteWall"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Wall_West_S_Pier", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, -515, 435), (0, 0, 0), (45, 70, 175), mats["MI_ConcreteWall"], bevel=2.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_DoorHeader", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, 0, 610), (0, 0, 0), (45, 300, 110), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_Roof", unreal.SDKProceduralShape.BEVELED_PANEL, (4000, 0, 665), (0, 0, 0), (920, 1180, 36), mats["MI_DarkStructuralSteel"], bevel=3.0, folder="Facility/ControlRoom")
    spawn_proc("ControlRoom_ObsWindow", unreal.SDKProceduralShape.BEVELED_PANEL, (3585, -335, 435), (0, 0, 0), (12, 310, 170), mats["MI_ObservationGlass"], bevel=1.0, folder="Facility/ControlRoom")

    # 3. Secondary Structural Detail: Steel I-Beams, Ceiling Trusses, Catwalks, Flanged Pipes, Vents, Machinery
    for idx, x in enumerate((950, 1450, 1950, 2350)):
        spawn_proc(f"Hall_Column_N_{idx}", unreal.SDKProceduralShape.I_BEAM, (x, 825, 300), (0, 0, 0), (48, 48, 600), mats["MI_DarkStructuralSteel"], mats["MI_HazardSafetyTrim"], bevel=2.0, folder="Facility/Structure")
        spawn_proc(f"Hall_Column_S_{idx}", unreal.SDKProceduralShape.I_BEAM, (x, -825, 300), (0, 0, 0), (48, 48, 600), mats["MI_DarkStructuralSteel"], mats["MI_HazardSafetyTrim"], bevel=2.0, folder="Facility/Structure")
        spawn_proc(f"Hall_RoofTruss_{idx}", unreal.SDKProceduralShape.I_BEAM, (x, 0, 585), (0, 0, 90), (42, 42, 1650), mats["MI_DarkStructuralSteel"], bevel=2.0, folder="Facility/Structure")

    # Elevated Catwalk + Grounded Support Columns in Machinery Hall
    spawn_proc("Hall_Catwalk_North", unreal.SDKProceduralShape.GRATED_DECK, (1625, 680, 260), (0, 0, 0), (1200, 220, 24), mats["MI_FloorGrating"], mats["MI_HazardSafetyTrim"], detail_count=14, folder="Facility/Structure")
    for idx, cx in enumerate((1060, 1625, 2190)):
        spawn_proc(f"Catwalk_Post_{idx}", unreal.SDKProceduralShape.I_BEAM, (cx, 590, 125), (0, 0, 0), (24, 24, 250), mats["MI_DarkStructuralSteel"], bevel=1.5, folder="Facility/Structure")

    # Turbine & Generator Assemblies (Machinery Hall + Power Room)
    for idx, (gx, gy) in enumerate(((1320, -340), (1960, -340), (3050, 1020))):
        spawn_proc(f"Turbine_Plinth_{idx}", unreal.SDKProceduralShape.BEVELED_PANEL, (gx, gy, 24), (0, 0, 0), (420, 280, 48), mats["MI_ConcreteSlab"], bevel=4.0, folder="Facility/Machinery")
        spawn_proc(f"Turbine_Body_{idx}", unreal.SDKProceduralShape.BEVELED_PANEL, (gx, gy, 115), (0, 0, 0), (340, 200, 135), mats["MI_MachineryEnamelBlue"], bevel=5.0, folder="Facility/Machinery")
        spawn_proc(f"Turbine_Rotor_{idx}", unreal.SDKProceduralShape.FLANGED_PIPE, (gx, gy, 205), (0, 0, 0), (300, 90, 90), mats["MI_BrushedSteel"], mats["MI_DarkStructuralSteel"], detail_count=6, folder="Facility/Machinery")
        spawn_proc(f"Turbine_Vent_{idx}", unreal.SDKProceduralShape.LOUVERED_VENT, (gx, gy + 102, 120), (0, 0, 0), (180, 20, 88), mats["MI_DarkStructuralSteel"], mats["MI_BrushedSteel"], detail_count=7, folder="Facility/Machinery")

    # Flanged Copper Pipe Manifolds connecting Yard -> Hall -> Power Room
    spawn_proc("Pipe_YardManifold", unreal.SDKProceduralShape.FLANGED_PIPE, (-200, -760, 160), (0, 0, 0), (1100, 32, 32), mats["MI_OxidizedCopperPipe"], mats["MI_DarkStructuralSteel"], detail_count=8, folder="Facility/Piping")
    spawn_proc("Pipe_HallHeader", unreal.SDKProceduralShape.FLANGED_PIPE, (1625, 760, 410), (0, 0, 0), (1650, 36, 36), mats["MI_OxidizedCopperPipe"], mats["MI_DarkStructuralSteel"], detail_count=10, folder="Facility/Piping")
    spawn_proc("Pipe_PowerRiser", unreal.SDKProceduralShape.FLANGED_PIPE, (3050, 620, 415), (0, 90, 0), (800, 30, 30), mats["MI_OxidizedCopperPipe"], mats["MI_DarkStructuralSteel"], detail_count=6, folder="Facility/Piping")

    # Yard Safety Bollards & Cargo Crates (beveled, grounded)
    for idx, bx in enumerate((-150, -30, 90)):
        spawn_proc(f"Yard_Bollard_N_{idx}", unreal.SDKProceduralShape.FLANGED_PIPE, (bx, 220, 48), (90, 0, 0), (96, 22, 22), mats["MI_HazardSafetyTrim"], mats["MI_DarkStructuralSteel"], detail_count=3, folder="Facility/Yard")
        spawn_proc(f"Yard_Bollard_S_{idx}", unreal.SDKProceduralShape.FLANGED_PIPE, (bx, -220, 48), (90, 0, 0), (96, 22, 22), mats["MI_HazardSafetyTrim"], mats["MI_DarkStructuralSteel"], detail_count=3, folder="Facility/Yard")
    spawn_proc("Yard_CargoSkid_01", unreal.SDKProceduralShape.BEVELED_PANEL, (-520, -420, 55), (0, 18, 0), (140, 120, 110), mats["MI_MachineryEnamelBlue"], bevel=4.0, folder="Facility/Yard")
    spawn_proc("Yard_CargoSkid_02", unreal.SDKProceduralShape.BEVELED_PANEL, (-660, 380, 50), (0, -12, 0), (160, 110, 100), mats["MI_HazardSafetyTrim"], bevel=4.0, folder="Facility/Yard")
    spawn_proc("Yard_IntakeVent", unreal.SDKProceduralShape.LOUVERED_VENT, (270, 520, 200), (0, 90, 0), (220, 26, 140), mats["MI_DarkStructuralSteel"], mats["MI_BrushedSteel"], detail_count=9, folder="Facility/Yard")
    spawn_proc("Yard_PortalColumn_N", unreal.SDKProceduralShape.I_BEAM, (268, 175, 200), (0, 0, 0), (32, 32, 400), mats["MI_DarkStructuralSteel"], mats["MI_HazardSafetyTrim"], bevel=2.0, folder="Facility/Yard")
    spawn_proc("Yard_PortalColumn_S", unreal.SDKProceduralShape.I_BEAM, (268, -175, 200), (0, 0, 0), (32, 32, 400), mats["MI_DarkStructuralSteel"], mats["MI_HazardSafetyTrim"], bevel=2.0, folder="Facility/Yard")

    # 4. Interactive Gameplay Doors, Diagnostic Cores, and Extraction Console
    door_mats = {
        "DoorLeaf": mats["MI_MachineryEnamelBlue"],
        "ReinforceRib": mats["MI_HazardSafetyTrim"],
        "ThresholdPlate": mats["MI_HazardSafetyTrim"],
    }
    for label, loc, rot, locked in (
        ("Door_AirlockBulkhead", (300, 0, 0), (0, 0, 0), False),
        ("Door_PowerWing", (3050, 340, 0), (0, 90, 0), False),
        ("Door_ControlRoom", (3600, 0, 260), (0, 0, 0), True),
    ):
        d = unreal.EditorLevelLibrary.spawn_actor_from_class(
            unreal.RealismDoor, unreal.Vector(*loc), unreal.Rotator(pitch=rot[0], yaw=rot[1], roll=rot[2])
        )
        d.set_actor_label(label)
        d.set_editor_property("door_label", label.replace("Door_", "").replace("_", " "))
        d.set_editor_property("requires_all_cores", locked)
        assign_component_materials(d, door_mats, mats["MI_DarkStructuralSteel"])

    core_mats = {
        "CoreOrb": mats["MI_ControlIndicatorCyan"],
        "Pedestal": mats["MI_DarkStructuralSteel"],
        "CapRing": mats["MI_BrushedSteel"],
    }
    core_specs = [
        ("Core_YardIntake", "Yard Intake Core", (-320, 310, 0)),
        ("Core_MachineryHall", "Turbine Hall Core", (1620, 180, 0)),
        ("Core_PowerRoom", "Generator Bus Core", (3050, 820, 0)),
        ("Core_CorridorRelay", "Corridor Relay Core", (2950, -140, 0)),
    ]
    for label, clabel, loc in core_specs:
        c = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.RealismCollectible, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
        c.set_actor_label(label)
        c.set_editor_property("core_label", clabel)
        assign_component_materials(c, core_mats, mats["MI_BrushedSteel"])

    exit_zone = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.RealismExitZone, unreal.Vector(4150, 0, 274), unreal.Rotator(0, 0, 0))
    exit_zone.set_actor_label("Exit_EvacuationConsole")
    assign_component_materials(
        exit_zone,
        {
            "ScreenMesh": mats["MI_ControlIndicatorCyan"],
            "ConsoleDesk": mats["MI_MachineryEnamelBlue"],
            "BasePlate": mats["MI_HazardSafetyTrim"],
        },
        mats["MI_DarkStructuralSteel"],
    )

    # 5. Physically Motivated Interior Lighting (Lumens + Physical Housings)
    fixture_pair = (mats["MI_DarkStructuralSteel"], mats["MI_WarmFixtureLens"])
    spawn_light("Light_AirlockBay", unreal.RectLight, (520, 0, 360), (-90, 0, 0), 3200.0, (0.95, 0.90, 0.82), 750.0, fixture_mats=fixture_pair)
    spawn_light("Light_HallHighBay_1", unreal.RectLight, (1300, 0, 560), (-90, 0, 0), 6500.0, (0.98, 0.92, 0.80), 1500.0, fixture_mats=fixture_pair)
    spawn_light("Light_HallHighBay_2", unreal.RectLight, (1980, 0, 560), (-90, 0, 0), 6500.0, (0.98, 0.92, 0.80), 1500.0, fixture_mats=fixture_pair)
    spawn_light("Light_CorridorWarm", unreal.PointLight, (3050, 0, 410), (0, 0, 0), 2400.0, (1.0, 0.85, 0.68), 850.0, fixture_mats=fixture_pair)
    spawn_light("Light_PowerRoomTask", unreal.RectLight, (3050, 950, 470), (-90, 0, 0), 4800.0, (1.0, 0.88, 0.72), 1200.0, fixture_mats=fixture_pair)
    spawn_light("Light_ControlRoomTask", unreal.RectLight, (4000, 0, 610), (-90, 0, 0), 4200.0, (0.90, 0.95, 1.0), 1100.0, fixture_mats=fixture_pair)

    if not level_sub.save_current_level():
        world = unreal.EditorLevelLibrary.get_editor_world()
        if not unreal.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
            raise RuntimeError(f"Failed to save level to {MAP_PATH}")


def main() -> None:
    textures = import_pbr_textures()
    master = create_layered_pbr_master(textures)
    mats = create_material_instances(master, textures)
    build_facility_map(mats)
    print("INDUSTRIAL_REALISM_BUILD_COMPLETE", len(textures), len(mats))


if __name__ == "__main__":
    main()
