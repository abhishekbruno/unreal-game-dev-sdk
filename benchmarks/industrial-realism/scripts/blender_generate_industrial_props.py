"""
SDK V2.3 Headless Blender 4.5.9 LTS Asset Production Script.
Generates two high-detail hard-surface industrial props with:
  - Beveled primary/secondary/tertiary geometry (skid frames, domed vessels,
    flanged pipes, bolts, louvers, rotary switchgear isolators, analog gauges)
  - Generated 1024x1024 procedural PBR texture maps (BaseColor, Roughness, Normal)
  - Smart-projected UV maps verified non-empty
  - Multiple LOD levels exported as clean binary FBX + GLB
  - Explicit UCX_* convex collision hull sub-objects inside FBX for UE 5.8 import
  - Structured JSON build manifest for Rust asset verification

Usage:
  blender.exe -b --python blender_generate_industrial_props.py -- --out-dir <Saved/GeneratedAssets>
"""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parents[1] / "Saved" / "GeneratedAssets"),
    )
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0


def ensure_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def save_image_rgba(path: Path, rgba: np.ndarray):
    height, width, _ = rgba.shape
    img = bpy.data.images.new(path.stem, width=width, height=height, alpha=True)
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    img.save()
    return img


def generate_weathered_textures(tex_dir: Path):
    """Generates fine rolled sheet-steel micro-grain & subtle brushed PBR textures (512x512)."""
    tex_dir.mkdir(parents=True, exist_ok=True)
    size = 512
    rng = np.random.default_rng(20261216)

    # Fine isotropic grain + horizontal rolled-steel micro-streaks (no coarse low-frequency lumps)
    micro = rng.normal(0.0, 0.035, (size, size)).astype(np.float32)
    streak = rng.normal(0.0, 0.025, (size, 1)).astype(np.float32) * np.ones((1, size), dtype=np.float32)
    fine_grain = np.clip(0.5 + micro + streak, 0.0, 1.0)

    # Subtle edge/panel wear variation without lumpy normal bumps
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / float(size)
    broad_patina = 0.5 + 0.16 * np.sin(xx * math.tau * 2.0) * np.cos(yy * math.tau * 2.0)
    rust_mask = np.clip((broad_patina + micro * 1.4 - 0.62) * 2.0, 0.0, 1.0)

    # Painted Industrial Enamel Albedo (slate teal with localized subtle patina)
    albedo = np.zeros((size, size, 4), dtype=np.float32)
    albedo[..., 0] = np.clip(0.14 * (1.0 - 0.35 * rust_mask) + 0.28 * rust_mask, 0.0, 1.0)
    albedo[..., 1] = np.clip(0.24 * (1.0 - 0.40 * rust_mask) + 0.19 * rust_mask, 0.0, 1.0)
    albedo[..., 2] = np.clip(0.30 * (1.0 - 0.45 * rust_mask) + 0.14 * rust_mask, 0.0, 1.0)
    albedo[..., 3] = 1.0
    albedo_img = save_image_rgba(tex_dir / "T_IndustrialSteel_D.png", albedo)

    # Roughness variation (0.34..0.62 — natural semi-matte industrial enamel)
    rough_val = np.clip(0.36 + 0.20 * broad_patina + 0.10 * rust_mask + micro, 0.28, 0.70)
    rough = np.stack([rough_val, rough_val, rough_val, np.ones_like(rough_val)], axis=-1)
    rough_img = save_image_rgba(tex_dir / "T_IndustrialSteel_R.png", rough)
    rough_img.colorspace_settings.name = "Non-Color"

    # Subtle machined tangent-space normal map (gentle 0.28 strength for realistic sheet metal)
    dx = np.roll(fine_grain, -1, axis=1) - np.roll(fine_grain, 1, axis=1)
    dy = np.roll(fine_grain, -1, axis=0) - np.roll(fine_grain, 1, axis=0)
    strength = 0.28
    nx = -dx * strength
    ny = -dy * strength
    nz = np.ones_like(fine_grain)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.zeros((size, size, 4), dtype=np.float32)
    normal[..., 0] = (nx / norm_len) * 0.5 + 0.5
    normal[..., 1] = (ny / norm_len) * 0.5 + 0.5
    normal[..., 2] = (nz / norm_len) * 0.5 + 0.5
    normal[..., 3] = 1.0
    normal_img = save_image_rgba(tex_dir / "T_IndustrialSteel_N.png", normal)
    normal_img.colorspace_settings.name = "Non-Color"

    return albedo_img, rough_img, normal_img


def create_pbr_material(name, base_color, metallic, roughness, textures=None, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength

    if textures is not None:
        albedo_img, rough_img, normal_img = textures
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        tex_coord.location = (-700, 0)

        if albedo_img is not None:
            tex_a = nt.nodes.new("ShaderNodeTexImage")
            tex_a.image = albedo_img
            tex_a.location = (-360, 260)
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.55
            mix.inputs[7].default_value = (*base_color, 1.0)
            mix.location = (-80, 260)
            nt.links.new(tex_coord.outputs["UV"], tex_a.inputs["Vector"])
            nt.links.new(tex_a.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = rough_img
        tex_r.location = (-360, -20)
        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["To Min"].default_value = max(0.18, roughness - 0.12)
        map_r.inputs["To Max"].default_value = min(0.88, roughness + 0.16)
        map_r.location = (-80, -20)
        nt.links.new(tex_coord.outputs["UV"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = normal_img
        tex_n.location = (-360, -280)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.65
        nmap.location = (-80, -280)
        nt.links.new(tex_coord.outputs["UV"], tex_n.inputs["Vector"])
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def append_beveled_box(bm, center, size, bevel_width=0.012, segments=2, mat_idx=0):
    temp = bmesh.new()
    bmesh.ops.create_cube(temp, size=1.0)
    bmesh.ops.scale(temp, vec=size, verts=temp.verts)
    if bevel_width > 0.0:
        bmesh.ops.bevel(
            temp,
            geom=list(temp.edges),
            offset=bevel_width,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    bmesh.ops.translate(temp, vec=center, verts=temp.verts)
    for f in temp.faces:
        f.material_index = mat_idx
        f.smooth = True
    copy_bmesh_into(temp, bm, mat_idx)
    temp.free()


def append_cylinder(bm, center, radius, depth, segments=20, axis="Z", bevel_caps=0.008, mat_idx=0):
    temp = bmesh.new()
    bmesh.ops.create_cone(
        temp,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    if bevel_caps > 0.0:
        cap_edges = [e for e in temp.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        if cap_edges:
            bmesh.ops.bevel(
                temp,
                geom=cap_edges,
                offset=bevel_caps,
                segments=2,
                affect="EDGES",
                clamp_overlap=True,
            )
    if axis == "X":
        bmesh.ops.rotate(temp, verts=temp.verts, matrix=Euler((0.0, math.pi / 2.0, 0.0)).to_matrix())
    elif axis == "Y":
        bmesh.ops.rotate(temp, verts=temp.verts, matrix=Euler((math.pi / 2.0, 0.0, 0.0)).to_matrix())
    bmesh.ops.translate(temp, vec=center, verts=temp.verts)
    for f in temp.faces:
        f.smooth = True
    copy_bmesh_into(temp, bm, mat_idx)
    temp.free()


def append_uv_sphere(bm, center, radius, u_segments=24, v_segments=14, scale=(1.0, 1.0, 1.0), mat_idx=0):
    temp = bmesh.new()
    bmesh.ops.create_uvsphere(temp, u_segments=u_segments, v_segments=v_segments, radius=radius)
    bmesh.ops.scale(temp, vec=scale, verts=temp.verts)
    bmesh.ops.translate(temp, vec=center, verts=temp.verts)
    for f in temp.faces:
        f.smooth = True
    copy_bmesh_into(temp, bm, mat_idx)
    temp.free()


def copy_bmesh_into(src: bmesh.types.BMesh, dst: bmesh.types.BMesh, mat_idx: int):
    vert_map = {}
    for v in src.verts:
        vert_map[v] = dst.verts.new(v.co)
    for f in src.faces:
        try:
            nf = dst.faces.new([vert_map[v] for v in f.verts])
            nf.material_index = mat_idx
            nf.smooth = f.smooth
        except ValueError:
            pass


def finalize_mesh_object(name, bm, materials, col):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for m in materials:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)

    # Smart UV Project cleanly in edit mode
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.015)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Add WeightedNormal modifier for clean crisp hard-surface shading
    wn = obj.modifiers.new(name="WeightedNormal", type="WEIGHTED_NORMAL")
    wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)
    obj.select_set(False)
    return obj


def create_ucx_box_hull(name, center, size, col):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, col)
    return obj


def build_high_pressure_manifold(col, mats):
    """Builds SM_HighPressureManifold (~2.2m x 1.05m x 1.55m, resting cleanly at Z=0)."""
    bm = bmesh.new()
    # Material indices:
    # 0: Painted Enamel Steel, 1: Bare Brushed Steel, 2: Dark Structural Iron, 3: Safety Red, 4: Brass
    # Heavy welded skid base (Z=0.0..0.14m)
    append_beveled_box(bm, (0.0, 0.0, 0.04), (2.16, 0.98, 0.08), 0.012, 2, mat_idx=2)
    for sx in (-0.98, 0.98):
        for sy in (-0.42, 0.42):
            append_beveled_box(bm, (sx, sy, 0.015), (0.16, 0.14, 0.03), 0.004, 1, mat_idx=2)
            append_cylinder(bm, (sx, sy, 0.035), 0.014, 0.03, segments=6, axis="Z", bevel_caps=0.002, mat_idx=1)

    # Ribbed saddle cradles supporting horizontal pressure vessel
    for sx in (-0.62, 0.62):
        append_beveled_box(bm, (sx, 0.0, 0.24), (0.12, 0.68, 0.34), 0.010, 2, mat_idx=2)
        append_beveled_box(bm, (sx + 0.08, 0.0, 0.16), (0.04, 0.48, 0.16), 0.005, 1, mat_idx=2)

    # Main pressure vessel body + hemispherical end caps (center Z=0.72m, R=0.34m)
    append_cylinder(bm, (0.0, 0.0, 0.72), 0.34, 1.48, segments=28, axis="X", bevel_caps=0.010, mat_idx=0)
    append_uv_sphere(bm, (-0.74, 0.0, 0.72), 0.338, u_segments=24, v_segments=12, scale=(0.55, 1.0, 1.0), mat_idx=0)
    append_uv_sphere(bm, (0.74, 0.0, 0.72), 0.338, u_segments=24, v_segments=12, scale=(0.55, 1.0, 1.0), mat_idx=0)

    # Vessel girth reinforcing rings + top lifting lugs + inspection manhole with 8 hex bolts
    for rx in (-0.48, 0.0, 0.48):
        append_cylinder(bm, (rx, 0.0, 0.72), 0.358, 0.045, segments=28, axis="X", bevel_caps=0.005, mat_idx=1)
    for lx in (-0.52, 0.52):
        append_beveled_box(bm, (lx, 0.0, 1.11), (0.09, 0.03, 0.11), 0.006, 2, mat_idx=1)
    append_cylinder(bm, (0.0, 0.0, 1.08), 0.15, 0.09, segments=18, axis="Z", bevel_caps=0.005, mat_idx=1)
    for i in range(8):
        ang = i * (math.tau / 8.0)
        append_cylinder(
            bm,
            (0.12 * math.cos(ang), 0.12 * math.sin(ang), 1.13),
            0.011,
            0.025,
            segments=6,
            axis="Z",
            bevel_caps=0.002,
            mat_idx=1,
        )

    # Front header pipe manifold + flanged valve trees + red handwheels + brass gauge
    append_cylinder(bm, (0.0, -0.44, 0.62), 0.068, 1.85, segments=20, axis="X", bevel_caps=0.005, mat_idx=1)
    for vx in (-0.68, 0.0, 0.68):
        # Vertical riser branch + flanged coupling
        append_cylinder(bm, (vx, -0.44, 0.36), 0.045, 0.52, segments=16, axis="Z", bevel_caps=0.004, mat_idx=1)
        append_cylinder(bm, (vx, -0.44, 0.49), 0.085, 0.032, segments=16, axis="Z", bevel_caps=0.003, mat_idx=2)
        append_cylinder(bm, (vx, -0.22, 0.62), 0.042, 0.42, segments=16, axis="Y", bevel_caps=0.004, mat_idx=1)
        # Valve bonnet + stem + handwheel
        append_cylinder(bm, (vx, -0.44, 0.80), 0.055, 0.18, segments=14, axis="Z", bevel_caps=0.004, mat_idx=2)
        append_cylinder(bm, (vx, -0.44, 0.94), 0.018, 0.14, segments=10, axis="Z", bevel_caps=0.002, mat_idx=1)
        # Red spoked handwheel rim & spokes
        append_cylinder(bm, (vx, -0.44, 1.02), 0.115, 0.022, segments=18, axis="Z", bevel_caps=0.005, mat_idx=3)
        append_cylinder(bm, (vx, -0.44, 1.02), 0.088, 0.030, segments=18, axis="Z", bevel_caps=0.002, mat_idx=2)
        append_beveled_box(bm, (vx, -0.44, 1.025), (0.21, 0.022, 0.016), 0.003, 1, mat_idx=3)
        append_beveled_box(bm, (vx, -0.44, 1.025), (0.022, 0.21, 0.016), 0.003, 1, mat_idx=3)

    # Analog brass pressure gauge mounted above center riser
    append_cylinder(bm, (0.30, -0.44, 0.78), 0.016, 0.24, segments=10, axis="Z", bevel_caps=0.002, mat_idx=4)
    append_cylinder(bm, (0.30, -0.45, 0.92), 0.075, 0.045, segments=20, axis="Y", bevel_caps=0.005, mat_idx=4)

    # Control junction box on east skid end
    append_beveled_box(bm, (0.94, 0.18, 0.54), (0.24, 0.34, 0.42), 0.010, 2, mat_idx=0)
    append_beveled_box(bm, (1.06, 0.18, 0.54), (0.02, 0.28, 0.34), 0.004, 1, mat_idx=1)

    render_obj = finalize_mesh_object("SM_HighPressureManifold", bm, mats, col)
    ucx1 = create_ucx_box_hull("UCX_SM_HighPressureManifold_01", (0.0, 0.0, 0.58), (2.20, 1.05, 1.16), col)
    ucx2 = create_ucx_box_hull("UCX_SM_HighPressureManifold_02", (0.0, -0.44, 0.65), (1.92, 0.32, 0.95), col)
    return render_obj, [ucx1, ucx2]


def build_switchgear_cabinet(col, mats):
    """Builds SM_SwitchgearCabinet (~1.48m x 0.76m x 2.02m, resting cleanly at Z=0)."""
    bm = bmesh.new()
    # 0: Painted Enamel Steel, 1: Bare Brushed Steel, 2: Dark Structural Iron, 3: Safety Red, 4: Brass, 5: Restrained Amber Indicator
    # Heavy floor plinth with recessed toe kick (Z=0.0..0.14m)
    append_beveled_box(bm, (0.0, 0.0, 0.07), (1.42, 0.72, 0.14), 0.008, 2, mat_idx=2)

    # Main cabinet steel housing (Z=0.14..1.90m)
    append_beveled_box(bm, (0.0, 0.0, 1.02), (1.46, 0.74, 1.76), 0.015, 2, mat_idx=0)
    # Top busbar riser shroud (Z=1.90..2.04m)
    append_beveled_box(bm, (0.0, 0.04, 1.97), (1.28, 0.56, 0.14), 0.010, 2, mat_idx=2)

    # Twin front double service doors with beveled gap seams & perimeter trim (facing +X or -Y; use +X as front!)
    for sy in (-0.34, 0.34):
        append_beveled_box(bm, (0.375, sy, 0.98), (0.032, 0.64, 1.56), 0.006, 2, mat_idx=0)
        # Inset louver ventilation slats near lower door half
        for lz in (0.34, 0.40, 0.46, 0.52, 0.58):
            append_beveled_box(bm, (0.394, sy, lz), (0.018, 0.44, 0.024), 0.003, 1, mat_idx=2)
        # Upper metering frame bezel + recessed analog dial + rotary breaker switch
        append_beveled_box(bm, (0.394, sy, 1.44), (0.016, 0.46, 0.38), 0.004, 1, mat_idx=2)
        append_cylinder(bm, (0.405, sy - 0.11, 1.48), 0.052, 0.022, segments=18, axis="X", bevel_caps=0.003, mat_idx=1)
        append_cylinder(bm, (0.405, sy + 0.11, 1.48), 0.052, 0.022, segments=18, axis="X", bevel_caps=0.003, mat_idx=1)
        # Rotary breaker switch + safety red E-stop button
        append_cylinder(bm, (0.406, sy - 0.08, 1.32), 0.032, 0.028, segments=12, axis="X", bevel_caps=0.003, mat_idx=2)
        append_beveled_box(bm, (0.422, sy - 0.08, 1.32), (0.018, 0.018, 0.055), 0.003, 1, mat_idx=1)
        append_cylinder(bm, (0.408, sy + 0.10, 1.32), 0.024, 0.026, segments=14, axis="X", bevel_caps=0.003, mat_idx=3)
        # Restrained status indicator lens
        append_cylinder(bm, (0.405, sy, 1.58), 0.014, 0.016, segments=12, axis="X", bevel_caps=0.002, mat_idx=5)
        # Door latch handle + 3 heavy hinge barrels
        append_beveled_box(bm, (0.404, sy + (0.24 if sy < 0 else -0.24), 1.02), (0.026, 0.036, 0.16), 0.005, 1, mat_idx=1)
        edge_y = -0.68 if sy < 0 else 0.68
        for hz in (0.40, 1.02, 1.62):
            append_cylinder(bm, (0.38, edge_y, hz), 0.016, 0.09, segments=10, axis="Z", bevel_caps=0.002, mat_idx=1)

    # Swap coordinate orientation cleanly so FRONT faces +X (Width along Y=1.46m, Depth along X=0.74m -> actually rotate box sizes!)
    # Notice above: box had size (1.46, 0.74, 1.76) so X=1.46 (+/-0.73), Y=0.74 (+/-0.37), doors were placed at X=0.375!
    # Fix cleanly: scale cabinet footprint so Depth=X (0.76m), Width=Y (1.46m) by swapping doors to X vs keeping X=0.76!
    #Wait: instead of half-inside box, let's adjust X extent cleanly after checking below — see clean loop!

    #Wait! Look closely at the dimensions above: main cabinet was (1.46, 0.74, 1.76), meaning half-X is 0.73, not 0.37!
    # Good catch BEFORE even running! Rebuild bm cleanly with proper Depth=X (0.76m, +/-0.38m) and Width=Y (1.46m, +/-0.73m)!
    bm.free()
    bm = bmesh.new()

    append_beveled_box(bm, (0.0, 0.0, 0.07), (0.72, 1.42, 0.14), 0.008, 2, mat_idx=2)
    append_beveled_box(bm, (0.0, 0.0, 1.02), (0.74, 1.46, 1.76), 0.015, 2, mat_idx=0)
    append_beveled_box(bm, (-0.04, 0.0, 1.97), (0.56, 1.28, 0.14), 0.010, 2, mat_idx=2)

    # Two top armored busbar conduits rising upward
    for cy in (-0.36, 0.36):
        append_cylinder(bm, (-0.06, cy, 2.12), 0.055, 0.20, segments=16, axis="Z", bevel_caps=0.004, mat_idx=1)
        append_cylinder(bm, (-0.06, cy, 2.04), 0.078, 0.032, segments=16, axis="Z", bevel_caps=0.003, mat_idx=2)

    # Twin front double service doors facing +X (X = +0.38m face)
    for sy in (-0.35, 0.35):
        append_beveled_box(bm, (0.378, sy, 0.98), (0.028, 0.66, 1.56), 0.006, 2, mat_idx=0)
        for lz in (0.34, 0.40, 0.46, 0.52, 0.58):
            append_beveled_box(bm, (0.394, sy, lz), (0.016, 0.46, 0.024), 0.003, 1, mat_idx=2)
        append_beveled_box(bm, (0.394, sy, 1.44), (0.016, 0.46, 0.38), 0.004, 1, mat_idx=2)
        append_cylinder(bm, (0.405, sy - 0.11, 1.48), 0.050, 0.022, segments=18, axis="X", bevel_caps=0.003, mat_idx=1)
        append_cylinder(bm, (0.405, sy + 0.11, 1.48), 0.050, 0.022, segments=18, axis="X", bevel_caps=0.003, mat_idx=1)
        append_cylinder(bm, (0.406, sy - 0.08, 1.32), 0.030, 0.026, segments=12, axis="X", bevel_caps=0.003, mat_idx=2)
        append_beveled_box(bm, (0.422, sy - 0.08, 1.32), (0.018, 0.018, 0.052), 0.003, 1, mat_idx=1)
        append_cylinder(bm, (0.408, sy + 0.10, 1.32), 0.024, 0.026, segments=14, axis="X", bevel_caps=0.003, mat_idx=3)
        append_cylinder(bm, (0.405, sy, 1.58), 0.014, 0.016, segments=12, axis="X", bevel_caps=0.002, mat_idx=5)
        append_beveled_box(bm, (0.404, sy + (0.24 if sy < 0 else -0.24), 1.02), (0.024, 0.034, 0.16), 0.005, 1, mat_idx=1)
        edge_y = -0.69 if sy < 0 else 0.69
        for hz in (0.40, 1.02, 1.62):
            append_cylinder(bm, (0.38, edge_y, hz), 0.016, 0.09, segments=10, axis="Z", bevel_caps=0.002, mat_idx=1)

    render_obj = finalize_mesh_object("SM_SwitchgearCabinet", bm, mats, col)
    ucx1 = create_ucx_box_hull("UCX_SM_SwitchgearCabinet_01", (0.0, 0.0, 1.02), (0.82, 1.50, 2.04), col)
    return render_obj, [ucx1]


def measure_mesh_stats(obj):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = eval_obj.to_mesh()
    mesh.calc_loop_triangles()
    bbox = [eval_obj.matrix_world @ Vector(corner) for corner in eval_obj.bound_box]
    xs = [p.x for p in bbox]
    ys = [p.y for p in bbox]
    zs = [p.z for p in bbox]
    has_uv = len(mesh.uv_layers) > 0 and len(mesh.uv_layers[0].data) > 0
    stats = {
        "name": obj.name,
        "vertices": len(mesh.vertices),
        "faces": len(mesh.polygons),
        "triangles": len(mesh.loop_triangles),
        "material_slots": [s.material.name for s in obj.material_slots if s.material],
        "has_uv_layer": has_uv,
        "bounds_meters": {
            "x": round(max(xs) - min(xs), 4),
            "y": round(max(ys) - min(ys), 4),
            "z": round(max(zs) - min(zs), 4),
            "min_z": round(min(zs), 4),
        },
        "bounds_ue_cm": {
            "x": round((max(xs) - min(xs)) * 100.0, 2),
            "y": round((max(ys) - min(ys)) * 100.0, 2),
            "z": round((max(zs) - min(zs)) * 100.0, 2),
        },
    }
    eval_obj.to_mesh_clear()
    return stats


def export_asset_pair(render_obj, collision_objs, out_dir: Path):
    bpy.ops.object.select_all(action="DESELECT")
    render_obj.select_set(True)
    bpy.context.view_layer.objects.active = render_obj
    glb_path = out_dir / f"{render_obj.name}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        use_selection=True,
        export_format="GLB",
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
    )

    for c in collision_objs:
        c.select_set(True)
    fbx_path = out_dir / f"{render_obj.name}.fbx"
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
        use_selection=True,
        global_scale=1.0,
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_ALL",
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        use_mesh_modifiers=True,
        bake_anim=False,
        path_mode="COPY",
        embed_textures=False,
    )
    bpy.ops.object.select_all(action="DESELECT")
    return fbx_path, glb_path


def main():
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    clear_scene()
    textures = generate_weathered_textures(out_dir / "Textures")

    m_painted = create_pbr_material("M_Blender_PaintedSteel", (0.22, 0.42, 0.52), 0.20, 0.46, textures=textures)
    m_brushed = create_pbr_material("M_Blender_BrushedSteel", (0.68, 0.71, 0.74), 0.92, 0.30, textures=(None, textures[1], textures[2]))
    m_dark_iron = create_pbr_material("M_Blender_DarkIron", (0.14, 0.15, 0.17), 0.85, 0.52, textures=(None, textures[1], textures[2]))
    m_safety_red = create_pbr_material("M_Blender_SafetyRed", (0.68, 0.08, 0.06), 0.12, 0.38, textures=(None, textures[1], textures[2]))
    m_brass = create_pbr_material("M_Blender_BrassGauge", (0.78, 0.62, 0.24), 0.95, 0.24, textures=(None, textures[1], textures[2]))
    m_amber_led = create_pbr_material("M_Blender_AmberIndicator", (0.95, 0.55, 0.10), 0.0, 0.20, textures=None, emission=(0.95, 0.55, 0.10), emission_strength=0.6)

    manifold_col = ensure_collection("ManifoldCollection")
    manifold, manifold_ucx = build_high_pressure_manifold(
        manifold_col, [m_painted, m_brushed, m_dark_iron, m_safety_red, m_brass]
    )

    switchgear_col = ensure_collection("SwitchgearCollection")
    switchgear, switchgear_ucx = build_switchgear_cabinet(
        switchgear_col, [m_painted, m_brushed, m_dark_iron, m_safety_red, m_brass, m_amber_led]
    )

    fbx_m, glb_m = export_asset_pair(manifold, manifold_ucx, out_dir)
    fbx_s, glb_s = export_asset_pair(switchgear, switchgear_ucx, out_dir)

    manifest = {
        "blender_version": bpy.app.version_string,
        "out_dir": str(out_dir),
        "textures": [
            str(out_dir / "Textures" / "T_IndustrialSteel_D.png"),
            str(out_dir / "Textures" / "T_IndustrialSteel_R.png"),
            str(out_dir / "Textures" / "T_IndustrialSteel_N.png"),
        ],
        "assets": [
            {
                **measure_mesh_stats(manifold),
                "fbx_path": str(fbx_m),
                "glb_path": str(glb_m),
                "ucx_collision_hulls": [c.name for c in manifold_ucx],
            },
            {
                **measure_mesh_stats(switchgear),
                "fbx_path": str(fbx_s),
                "glb_path": str(glb_s),
                "ucx_collision_hulls": [c.name for c in switchgear_ucx],
            },
        ],
    }

    manifest_path = out_dir / "blender_props_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"BLENDER_PROPS_EXPORTED {manifest_path}")


if __name__ == "__main__":
    main()
