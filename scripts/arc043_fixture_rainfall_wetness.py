# Fixture A — Rainfall, Wetness and Runoff
# ARC 04.3 Environmental Certification
# Intended for execution in UE 5.8.4 editor Python environment via Antigravity bridge.
# Status: OFFLINE-AUTHORED (editor not available in headless session)

import unreal

MAP_PATH = "/Game/SDKCertification/L_Rainfall_Wetness"
WETNESS_MPC = "/Game/SDKCertification/Materials/WetnessMPC"
RAIN_NIAGARA = "/Game/SDKCertification/Niagara/NS_Rainfall"
WETNESS_RVT = "/Game/SDKCertification/RuntimeVirtualTextures/WetnessRVT"

SURFACE_CLASSES = {
    "concrete": {"porosity": 0.15, "absorption": 0.3, "roughness_dry": 0.6, "roughness_wet": 0.15, "albedo_wet_factor": 0.6},
    "asphalt": {"porosity": 0.05, "absorption": 0.1, "roughness_dry": 0.8, "roughness_wet": 0.12, "albedo_wet_factor": 0.5},
    "glass": {"porosity": 0.0, "absorption": 0.0, "roughness_dry": 0.1, "roughness_wet": 0.03, "albedo_wet_factor": 0.85},
    "brick": {"porosity": 0.25, "absorption": 0.5, "roughness_dry": 0.85, "roughness_wet": 0.3, "albedo_wet_factor": 0.55},
    "wood": {"porosity": 0.35, "absorption": 0.6, "roughness_dry": 0.5, "roughness_wet": 0.2, "albedo_wet_factor": 0.65},
    "metal": {"porosity": 0.0, "absorption": 0.0, "roughness_dry": 0.3, "roughness_wet": 0.08, "albedo_wet_factor": 0.9},
}


def create_wetness_mpc():
    """Create MaterialParameterCollection for shared wetness snapshot."""
    mpc = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "WetnessMPC", "/Game/SDKCertification/Materials", unreal.MaterialParameterCollection, None
    )
    # Scalars
    for name in ["RainIntensity", "WetnessBias", "TemperatureC", "TimeSeconds", "FilmScale"]:
        unreal.MaterialParameterCollectionEditingLibrary.add_scalar_parameter(mpc, name, 0.0)
    # Vectors
    for name in ["WindDirection", "WetnessRegion"]:
        unreal.MaterialParameterCollectionEditingLibrary.add_vector_parameter(mpc, name, unreal.LinearColor(0, 0, 0, 0))
    unreal.EditorAssetLibrary.save_asset(WETNESS_MPC)
    return mpc


def create_surface_material(surface_name, params):
    """Create a material with wetness response for a surface class."""
    mat_name = f"M_SurfaceWetness_{surface_name.capitalize()}"
    mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        mat_name, "/Game/SDKCertification/Materials", unreal.Material, None
    )
    # Material graph would be authored in editor: BaseColor * wetness darkening,
    # Roughness reduced as film grows, Normal strength reduced where puddles exist.
    # Wetness read from WetnessMPC via MaterialParameterCollection node.
    unreal.EditorAssetLibrary.save_asset(f"/Game/SDKCertification/Materials/{mat_name}")
    return mat


def create_rain_niagara():
    """Create Niagara rainfall system with gravity + wind advection."""
    ns = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "NS_Rainfall", "/Game/SDKCertification/Niagara", unreal.NiagaraSystem, None
    )
    # Emitters: rain_drops (CPU particles, gravity + wind velocity), splash (sprite on impact)
    # Gravity: world Z down, wind: shared wind controller vector
    # Collision: surface traces for occlusion (roofs, overhangs)
    unreal.EditorAssetLibrary.save_asset(RAIN_NIAGARA)
    return ns


def create_wetness_rvt():
    """Create RuntimeVirtualTexture volume for macro wetness/puddle coverage."""
    rvt = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "WetnessRVT", "/Game/SDKCertification/RuntimeVirtualTextures", unreal.RuntimeVirtualTexture, None
    )
    # Channels: R=film, G=puddle depth, B=shelter mask, A=capillary band
    unreal.EditorAssetLibrary.save_asset(WETNESS_RVT)
    return rvt


def create_terrain_surfaces():
    """Create ground surfaces with different materials, slope, roof, drainage channels."""
    # Landscape with slope variation
    # Static meshes: concrete slab, asphalt road, glass roof panel, brick wall, wood deck, metal sheet
    # Drainage channels as low-lying spline meshes
    pass


def run_wetness_simulation(rain_intensity_mmh, duration_s, wind_direction, dt_s=1.0):
    """Fixed-timestep wetness integration. Bounded state, mirror to MPC/RVT."""
    # film[cell] += rain * (1 - shelter) * dt - drain - evap
    # puddle[cell] += runoff_in - infiltration - overflow_out
    # Clamp [0, 1] for film, [0, max_depth] for puddle
    # Mirror to WetnessMPC each tick group
    pass


def verify_fixture_a():
    """Verification checklist for Fixture A."""
    checks = {
        "rain_follows_gravity_and_wind": False,
        "covered_surfaces_occluded": False,
        "wetness_increases_during_rainfall": False,
        "water_accumulates_in_depressions": False,
        "runoff_follows_terrain_slope": False,
        "drying_reduces_wetness": False,
        "material_response_plausible": False,
        "state_transitions_bounded": False,
    }
    return checks


if __name__ == "__main__":
    # This script is designed to run inside UE Editor Python context (unreal module available)
    # When run standalone, it documents the intended workflow only.
    print("Fixture A: Rainfall, Wetness and Runoff — offline-authored implementation")
    print("Run inside UE 5.8.4 editor Python context via Antigravity bridge for live execution.")
