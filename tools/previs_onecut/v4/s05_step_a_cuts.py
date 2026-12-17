#!/usr/bin/env python3
"""Scene 5 Step A (r12+): Photorealistic 6 cuts on Colab L4 Cycles GPU (OptiX, 48 samples, 720p).

Pro VFX & asset architecture:
- Dedicated Tripo Max HD (300K / 8K PBR FBX): full Saturn V, spent Stage 1, and dedicated Upper Stage (no duplicate fins)
- Continuous 3D domain-warped volume slabs/cones for clouds, smoke columns, and deluge steam (ZERO cotton-ball spheres)
- Physical Blackbody (1500K..6800K) vertically-streaked Mach-diamond rocket fire
- LightPath.IsShadowRay soft cloud shadow attenuation (eliminates black-hole dots on Cape Canaveral)
- 3-sphere 8K satellite Earth with micro-detail cloud enhancement & Rayleigh cyan-cobalt atmospheric limb
- Anchored cabin hardware (flush overhead hatch, bolted console+stick, world-space 2-bone IK foreground grip, 35mm grading)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

import bpy  # type: ignore[import-not-found]
from mathutils import Matrix, Vector  # type: ignore[import-not-found]

SCRIPT_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = SCRIPT_DIR.parent
REPO_ROOT = SCRIPT_DIR.parents[2]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
if str(PREVIS_ROOT) not in sys.path:
    sys.path.insert(0, str(PREVIS_ROOT))

from s05_step_a import DURATIONS, configure_camera, plan, render_still
from v4.blender_common import apply_mirror_gold_visor, load_tripo_asset, pose_tripo_biped, set_smooth_shading
from v4.s04_launchpad import _build_tripo_lut_tower, _load_trimmed_saturn_v, _make_saturn_aerospace_materials


# ---------------------------------------------------------------------------
# Strict SHA-256 verification & linked GLB/FBX prototype cache
# ---------------------------------------------------------------------------
def load_sha_table(sha_file: Path) -> dict[str, str]:
    table: dict[str, str] = {}
    if not sha_file.is_file():
        return table
    for line in sha_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            table[Path(parts[1].strip()).name] = parts[0].strip()
    return table


def verify_file_sha(path: Path, sha_table: dict[str, str]) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    digest = h.hexdigest()
    expected = sha_table.get(path.name)
    if expected and digest != expected:
        raise ValueError(f"SHA mismatch for {path.name}: got {digest}, expected {expected}")
    return digest


class AssetLibrary:
    """Loads GLB/FBX assets once into prototype collections and places linked instances."""

    def __init__(self, tripo_dir: Path, sha_table: dict[str, str]):
        self.tripo_dir = tripo_dir
        self.sha_table = sha_table
        self.groups: dict[tuple[str, float, tuple[float, float, float]], bpy.types.Collection] = {}
        self.verified: dict[str, str] = {}

    def verify(self, filename: str, base_dir: Path | None = None) -> Path:
        p = (base_dir or self.tripo_dir) / filename
        if not p.is_file():
            raise FileNotFoundError(f"Missing asset: {p}")
        if filename not in self.verified:
            self.verified[filename] = verify_file_sha(p, self.sha_table)
        return p

    def prototype(
        self,
        key: str,
        height: float,
        base_rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        filename: str | None = None,
        tint_rgb: tuple[float, float, float] | None = None,
        tint_strength: float = 0.0,
    ) -> bpy.types.Collection:
        fname = filename or f"s05_{key}.glb"
        cache_key = (fname, round(height, 4), tuple(round(a, 2) for a in base_rot_deg))
        if cache_key in self.groups and tint_rgb is None:
            return self.groups[cache_key]

        path = self.verify(fname)
        before = set(bpy.data.objects)
        if path.suffix.lower() == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False, use_image_search=True)
        else:
            bpy.ops.import_scene.gltf(filepath=str(path))
        objs = set(bpy.data.objects) - before
        meshes = [o for o in objs if o.type == "MESH"]
        if not meshes:
            raise ValueError(f"No meshes in {fname}")

        # Optional material weathering / tint (e.g. NASA red hold-down clamp)
        if tint_rgb is not None and tint_strength > 0.0:
            for mobj in meshes:
                for slot in mobj.material_slots:
                    mat = slot.material
                    if not mat or not mat.use_nodes:
                        continue
                    nt = mat.node_tree
                    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if not bsdf:
                        continue
                    mix = nt.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs[0].default_value = tint_strength
                    mix.inputs[7].default_value = (*tint_rgb, 1.0)
                    if bsdf.inputs["Base Color"].is_linked:
                        src = bsdf.inputs["Base Color"].links[0].from_socket
                        nt.links.new(src, mix.inputs[6])
                    else:
                        mix.inputs[6].default_value = bsdf.inputs["Base Color"].default_value
                    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])

        root = bpy.data.objects.new(f"Proto_{key}", None)
        bpy.context.scene.collection.objects.link(root)
        for o in objs:
            if o.parent is None:
                o.parent = root
        root.rotation_euler = tuple(math.radians(a) for a in base_rot_deg)
        bpy.context.view_layer.update()

        corners = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
        low = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
        high = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
        span_z = max(high.z - low.z, 1e-4)
        scale = height / span_z
        pivot = Vector(((low.x + high.x) * 0.5, (low.y + high.y) * 0.5, low.z))
        root.scale = (scale, scale, scale)
        root.location = -pivot * scale
        bpy.context.view_layer.update()

        group = bpy.data.collections.new(f"Col_{key}_{len(self.groups)}")
        for o in [root, *objs]:
            group.objects.link(o)
            for col in list(o.users_collection):
                if col != group:
                    col.objects.unlink(o)
        if tint_rgb is None:
            self.groups[cache_key] = group
        return group

    def place(
        self,
        key: str,
        height: float,
        xyz: tuple[float, float, float],
        rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
        scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
        filename: str | None = None,
        parent: Any = None,
        tint_rgb: tuple[float, float, float] | None = None,
        tint_strength: float = 0.0,
    ) -> Any:
        group = self.prototype(key, height, filename=filename, tint_rgb=tint_rgb, tint_strength=tint_strength)
        inst = bpy.data.objects.new(f"{key}_inst", None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = group
        inst.location = xyz
        inst.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        inst.scale = scale
        bpy.context.scene.collection.objects.link(inst)
        if parent is not None:
            inst.parent = parent
        return inst


# ---------------------------------------------------------------------------
# Common scene / cinematic compositor / lighting / PBR utilities
# ---------------------------------------------------------------------------
def reset_scene(frame: int) -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 420
    scene.frame_set(frame)

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.volume_bounces = 8
    scene.cycles.volume_step_rate = 0.30
    scene.cycles.volume_max_steps = 512
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.sample_clamp_direct = 18.0
    scene.cycles.sample_clamp_indirect = 8.0

    cam_data = bpy.data.cameras.new("S05_Camera")
    cam_data.clip_start = 0.05
    cam_data.clip_end = 900000.0
    cam_obj = bpy.data.objects.new("S05_Camera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene


def setup_cinematic_compositor(
    scene: Any,
    glare_threshold: float = 2.0,
    glare_mix: float = -0.34,
    glare_size: int = 7,
    add_streaks: bool = False,
    vignette_strength: float = 0.18,
    lens_dispersion: float = 0.0,
    lens_distort: float = 0.0,
    lift: tuple[float, float, float] = (0.98, 0.99, 1.01),
    gamma: tuple[float, float, float] = (1.0, 1.0, 1.0),
    gain: tuple[float, float, float] = (1.03, 1.01, 0.97),
) -> None:
    scene.use_nodes = True
    nt = scene.node_tree
    nt.nodes.clear()
    rl = nt.nodes.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]

    glare = nt.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = glare_threshold
    glare.size = glare_size
    glare.mix = glare_mix
    nt.links.new(cur, glare.inputs["Image"])
    cur = glare.outputs["Image"]

    if add_streaks:
        streaks = nt.nodes.new("CompositorNodeGlare")
        streaks.glare_type = "STREAKS"
        streaks.quality = "HIGH"
        streaks.streaks = 4
        streaks.threshold = glare_threshold * 1.4
        streaks.fade = 0.86
        streaks.mix = -0.58
        nt.links.new(cur, streaks.inputs["Image"])
        cur = streaks.outputs["Image"]

    cb = nt.nodes.new("CompositorNodeColorBalance")
    cb.correction_method = "LIFT_GAMMA_GAIN"
    cb.lift = lift
    cb.gamma = gamma
    cb.gain = gain
    nt.links.new(cur, cb.inputs["Image"])
    cur = cb.outputs["Image"]

    if lens_dispersion > 0.0 or lens_distort != 0.0:
        ld = nt.nodes.new("CompositorNodeLensdist")
        if hasattr(ld, "use_fit"):
            ld.use_fit = True
        for k in ("Distortion", "Distort"):
            if k in ld.inputs:
                ld.inputs[k].default_value = lens_distort
        if "Dispersion" in ld.inputs:
            ld.inputs["Dispersion"].default_value = lens_dispersion
        nt.links.new(cur, ld.inputs["Image"])
        cur = ld.outputs["Image"]

    comp = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(cur, comp.inputs["Image"])


def make_light(
    name: str,
    kind: str,
    loc: tuple[float, float, float],
    rot_deg: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    size: float = 1.0,
    spot_deg: float = 45.0,
    spot_blend: float = 0.4,
    angle_deg: float = 1.0,
    visible_volume: bool = True,
) -> Any:
    ld = bpy.data.lights.new(name, type=kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    elif kind == "POINT":
        ld.shadow_soft_size = size
    elif kind == "SPOT":
        ld.spot_size = math.radians(spot_deg)
        ld.spot_blend = spot_blend
        ld.shadow_soft_size = size
    elif kind == "SUN":
        ld.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if not visible_volume:
        obj.visible_volume_scatter = False
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_aimed_light(
    name: str,
    kind: str,
    loc: tuple[float, float, float],
    target: tuple[float, float, float],
    energy: float,
    color: tuple[float, float, float] = (1.0, 1.0, 1.0),
    **kwargs: Any,
) -> Any:
    obj = make_light(name, kind, loc, (0.0, 0.0, 0.0), energy, color, **kwargs)
    direction = Vector(target) - Vector(loc)
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = direction.to_track_quat("-Z", "Y")
    return obj


def make_pbr_mat(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.5,
    metallic: float = 0.0,
    noise_scale: float = 0.0,
    noise_amp: float = 0.16,
    bump_strength: float = 0.0,
    use_world_pos: bool = False,
    ao_darken: float = 0.0,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    col_sock = None
    if noise_scale > 0.0:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 9.0
        n.inputs["Roughness"].default_value = 0.68
        if use_world_pos:
            g = nt.nodes.new("ShaderNodeNewGeometry")
            nt.links.new(g.outputs["Position"], n.inputs["Vector"])
        else:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*color, 1.0)
        mix.inputs[7].default_value = (color[0] * 0.38, color[1] * 0.38, color[2] * 0.38, 1.0)
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.22
        mr.inputs["From Max"].default_value = 0.78
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = noise_amp
        nt.links.new(n.outputs["Fac"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix.inputs[0])
        col_sock = mix.outputs[2]

        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.clamp = True
        rmap.inputs["To Min"].default_value = max(0.06, roughness - 0.16)
        rmap.inputs["To Max"].default_value = min(0.98, roughness + 0.16)
        nt.links.new(n.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

        if bump_strength > 0.0:
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = bump_strength
            bump.inputs["Distance"].default_value = 0.10
            nt.links.new(n.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if ao_darken > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.45
        if col_sock is not None:
            nt.links.new(col_sock, ao.inputs["Color"])
        else:
            ao.inputs["Color"].default_value = (*color, 1.0)
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs[0].default_value = ao_darken
        if col_sock is not None:
            nt.links.new(col_sock, mix_ao.inputs[6])
        else:
            mix_ao.inputs[6].default_value = (*color, 1.0)
        nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    elif col_sock is not None:
        nt.links.new(col_sock, bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    return mat


def make_emissive_mat(name: str, color: tuple[float, float, float], strength: float) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------
# PRO CONTINUOUS 3D VOLUME SHADERS (Zero Cotton Balls / Zero Polygon Spheres!)
# ---------------------------------------------------------------------------
def _build_domain_warped_fbm(nt: Any, pos_sock: Any, base_scale: float, warp_strength: float = 0.45) -> Any:
    """3D Domain-Warped fBm noise: warps world Position with a coarse Noise before sampling fine fBm."""
    n_warp = nt.nodes.new("ShaderNodeTexNoise")
    n_warp.inputs["Scale"].default_value = base_scale * 0.55
    n_warp.inputs["Detail"].default_value = 4.0
    n_warp.inputs["Roughness"].default_value = 0.55
    nt.links.new(pos_sock, n_warp.inputs["Vector"])

    # Center warp around 0 (-0.5) and scale by warp_strength / base_scale
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(n_warp.outputs["Color"], sub.inputs[0])

    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs["Scale"].default_value = warp_strength / max(base_scale, 1e-5)
    nt.links.new(sub.outputs["Vector"], sc.inputs[0])

    warped = nt.nodes.new("ShaderNodeVectorMath")
    warped.operation = "ADD"
    nt.links.new(pos_sock, warped.inputs[0])
    nt.links.new(sc.outputs["Vector"], warped.inputs[1])

    n_main = nt.nodes.new("ShaderNodeTexNoise")
    n_main.inputs["Scale"].default_value = base_scale
    n_main.inputs["Detail"].default_value = 11.0
    n_main.inputs["Roughness"].default_value = 0.65
    nt.links.new(warped.outputs["Vector"], n_main.inputs["Vector"])
    return n_main.outputs["Fac"]


def make_continuous_cloud_deck_mat(
    name: str,
    density: float = 0.28,
    color: tuple[float, float, float] = (0.99, 0.97, 0.94),
    noise_scale: float = 0.008,
    coverage_min: float = 0.44,
    coverage_max: float = 0.68,
    anisotropy: float = 0.65,
    shadow_density_mult: float = 0.30,
) -> bpy.types.Material:
    """Single continuous 3D horizontal cloud-deck slab with noise-perturbed Z/XY borders (ZERO box walls or flat seams!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1.0)
    pv.inputs["Anisotropy"].default_value = anisotropy

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    fbm = _build_domain_warped_fbm(nt, geom.outputs["Position"], noise_scale, warp_strength=0.48)

    # Remap Blender Noise actual 0.28..0.72 output to -1..+1 so Z & XY borders billow dramatically (ZERO flat seams!)
    fbm_c = nt.nodes.new("ShaderNodeMapRange")
    fbm_c.clamp = True
    fbm_c.inputs["From Min"].default_value = 0.28
    fbm_c.inputs["From Max"].default_value = 0.72
    fbm_c.inputs["To Min"].default_value = -1.0
    fbm_c.inputs["To Max"].default_value = 1.0
    nt.links.new(fbm, fbm_c.inputs["Value"])

    z_jit = nt.nodes.new("ShaderNodeMath")
    z_jit.operation = "MULTIPLY"
    z_jit.inputs[1].default_value = 0.34
    nt.links.new(fbm_c.outputs["Result"], z_jit.inputs[0])

    z_pert = nt.nodes.new("ShaderNodeMath")
    z_pert.operation = "ADD"
    nt.links.new(sep.outputs["Z"], z_pert.inputs[0])
    nt.links.new(z_jit.outputs["Value"], z_pert.inputs[1])

    z_ramp = nt.nodes.new("ShaderNodeValToRGB")
    z_ramp.color_ramp.elements[0].position = 0.10
    z_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    z_ramp.color_ramp.elements[1].position = 0.86
    z_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    ze1 = z_ramp.color_ramp.elements.new(0.30)
    ze1.color = (1.0, 1.0, 1.0, 1.0)
    ze2 = z_ramp.color_ramp.elements.new(0.56)
    ze2.color = (0.88, 0.88, 0.88, 1.0)
    nt.links.new(z_pert.outputs["Value"], z_ramp.inputs["Fac"])

    # Noise-perturbed horizontal radial edge fade -> density guaranteed 0.0 well inside cube walls!
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], dx.inputs[0])
    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "SUBTRACT"
    dy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], dy.inputs[0])
    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    nt.links.new(dx.outputs["Value"], dx2.inputs[0])
    nt.links.new(dx.outputs["Value"], dx2.inputs[1])
    dy2 = nt.nodes.new("ShaderNodeMath")
    dy2.operation = "MULTIPLY"
    nt.links.new(dy.outputs["Value"], dy2.inputs[0])
    nt.links.new(dy.outputs["Value"], dy2.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx2.outputs["Value"], r2.inputs[0])
    nt.links.new(dy2.outputs["Value"], r2.inputs[1])

    r_jit = nt.nodes.new("ShaderNodeMath")
    r_jit.operation = "MULTIPLY"
    r_jit.inputs[1].default_value = 0.09
    nt.links.new(fbm_c.outputs["Result"], r_jit.inputs[0])
    r2_pert = nt.nodes.new("ShaderNodeMath")
    r2_pert.operation = "ADD"
    nt.links.new(r2.outputs["Value"], r2_pert.inputs[0])
    nt.links.new(r_jit.outputs["Value"], r2_pert.inputs[1])

    edge_fade = nt.nodes.new("ShaderNodeMapRange")
    edge_fade.clamp = True
    edge_fade.inputs["From Min"].default_value = 0.05
    edge_fade.inputs["From Max"].default_value = 0.20
    edge_fade.inputs["To Min"].default_value = 1.0
    edge_fade.inputs["To Max"].default_value = 0.0
    nt.links.new(r2_pert.outputs["Value"], edge_fade.inputs["Value"])

    cloud_mask = nt.nodes.new("ShaderNodeMapRange")
    cloud_mask.clamp = True
    cloud_mask.inputs["From Min"].default_value = coverage_min
    cloud_mask.inputs["From Max"].default_value = coverage_max
    cloud_mask.inputs["To Min"].default_value = 0.0
    cloud_mask.inputs["To Max"].default_value = 1.0
    nt.links.new(fbm, cloud_mask.inputs["Value"])

    m1 = nt.nodes.new("ShaderNodeMath")
    m1.operation = "MULTIPLY"
    nt.links.new(cloud_mask.outputs["Result"], m1.inputs[0])
    nt.links.new(z_ramp.outputs["Color"], m1.inputs[1])
    m2 = nt.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    nt.links.new(m1.outputs["Value"], m2.inputs[0])
    nt.links.new(edge_fade.outputs["Result"], m2.inputs[1])

    # LightPath shadow ray attenuation so clouds cast realistic soft atmospheric shadows (NEVER pitch-black holes!)
    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mix = nt.nodes.new("ShaderNodeMix")
    sh_mix.data_type = "FLOAT"
    sh_mix.inputs[2].default_value = density
    sh_mix.inputs[3].default_value = density * shadow_density_mult
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs[0])

    dmul = nt.nodes.new("ShaderNodeMath")
    dmul.operation = "MULTIPLY"
    nt.links.new(m2.outputs["Value"], dmul.inputs[0])
    nt.links.new(sh_mix.outputs[0], dmul.inputs[1])
    nt.links.new(dmul.outputs["Value"], pv.inputs["Density"])

    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def make_continuous_plume_mat(
    name: str,
    density: float = 1.6,
    color: tuple[float, float, float] = (0.98, 0.94, 0.88),
    noise_scale: float = 0.05,
    anisotropy: float = 0.62,
    fire_length_z: float = 0.22,
    fire_strength: float = 5.0,
    is_fire_only: bool = False,
    shadow_density_mult: float = 0.25,
    taper_ratio: float = 0.20,
) -> bpy.types.Material:
    """Single continuous tapered cone rocket exhaust + billowing smoke column with taper-normalized radial falloff!

    taper_ratio = radius2 / radius1 of the cone mesh.
    Normalizing radial distance by r_wall(z) guarantees ZERO straight geometric cone edges at ANY height!
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pv = nt.nodes.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1.0)
    pv.inputs["Anisotropy"].default_value = anisotropy

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Radial distance from cone centerline in Generated XY [0..1] -> center (0.5, 0.5)
    dx = nt.nodes.new("ShaderNodeMath")
    dx.operation = "SUBTRACT"
    dx.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["X"], dx.inputs[0])
    dy = nt.nodes.new("ShaderNodeMath")
    dy.operation = "SUBTRACT"
    dy.inputs[1].default_value = 0.5
    nt.links.new(sep.outputs["Y"], dy.inputs[0])
    dx2 = nt.nodes.new("ShaderNodeMath")
    dx2.operation = "MULTIPLY"
    nt.links.new(dx.outputs["Value"], dx2.inputs[0])
    nt.links.new(dx.outputs["Value"], dx2.inputs[1])
    dy2 = nt.nodes.new("ShaderNodeMath")
    dy2.operation = "MULTIPLY"
    nt.links.new(dy.outputs["Value"], dy2.inputs[0])
    nt.links.new(dy.outputs["Value"], dy2.inputs[1])
    r2 = nt.nodes.new("ShaderNodeMath")
    r2.operation = "ADD"
    nt.links.new(dx2.outputs["Value"], r2.inputs[0])
    nt.links.new(dy2.outputs["Value"], r2.inputs[1])
    r = nt.nodes.new("ShaderNodeMath")
    r.operation = "SQRT"
    nt.links.new(r2.outputs["Value"], r.inputs[0])

    # Actual normalized cone wall radius at height Z: r_wall(z) = 0.5 * (1 - z * (1 - taper_ratio))
    r_wall = nt.nodes.new("ShaderNodeMapRange")
    r_wall.clamp = True
    r_wall.inputs["From Min"].default_value = 0.0
    r_wall.inputs["From Max"].default_value = 1.0
    r_wall.inputs["To Min"].default_value = 0.5
    r_wall.inputs["To Max"].default_value = max(0.02, 0.5 * taper_ratio)
    nt.links.new(sep.outputs["Z"], r_wall.inputs["Value"])

    # r_norm = r / r_wall(z) -> 0.0 on centerline, 1.0 at cone surface for EVERY Z!
    r_norm = nt.nodes.new("ShaderNodeMath")
    r_norm.operation = "DIVIDE"
    nt.links.new(r.outputs["Value"], r_norm.inputs[0])
    nt.links.new(r_wall.outputs["Result"], r_norm.inputs[1])

    geom = nt.nodes.new("ShaderNodeNewGeometry")
    wmap = nt.nodes.new("ShaderNodeMapping")
    wmap.inputs["Scale"].default_value = (1.0, 1.0, 0.38 if is_fire_only else 0.78)
    nt.links.new(geom.outputs["Position"], wmap.inputs["Vector"])
    fbm = _build_domain_warped_fbm(nt, wmap.outputs["Vector"], noise_scale, warp_strength=0.58)

    # Strong radial turbulence on r_norm (remapped from Blender Noise actual 0.30..0.70 range -> dramatic billowing cauliflower smoke & jagged fire!)
    n_off = nt.nodes.new("ShaderNodeMapRange")
    n_off.clamp = True
    n_off.inputs["From Min"].default_value = 0.28
    n_off.inputs["From Max"].default_value = 0.72
    n_off.inputs["To Min"].default_value = -0.68
    n_off.inputs["To Max"].default_value = 0.68
    nt.links.new(fbm, n_off.inputs["Value"])

    r_pert = nt.nodes.new("ShaderNodeMath")
    r_pert.operation = "ADD"
    nt.links.new(r_norm.outputs["Value"], r_pert.inputs[0])
    nt.links.new(n_off.outputs["Result"], r_pert.inputs[1])

    rad_mask = nt.nodes.new("ShaderNodeMapRange")
    rad_mask.clamp = True
    rad_mask.inputs["From Min"].default_value = 0.18
    rad_mask.inputs["From Max"].default_value = 0.62
    rad_mask.inputs["To Min"].default_value = 1.0
    rad_mask.inputs["To Max"].default_value = 0.0
    nt.links.new(r_pert.outputs["Value"], rad_mask.inputs["Value"])

    # Smooth longitudinal fade to 0.0 at BOTH ends (Z=0.0 AND Z=1.0) -> ZERO circular cap oval boundary!
    z_fade = nt.nodes.new("ShaderNodeValToRGB")
    z_fade.color_ramp.elements[0].position = 0.0
    z_fade.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    z_fade.color_ramp.elements[1].position = 1.0
    z_fade.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    zf1 = z_fade.color_ramp.elements.new(0.07)
    zf1.color = (1.0, 1.0, 1.0, 1.0)
    zf2 = z_fade.color_ramp.elements.new(0.93)
    zf2.color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs["Z"], z_fade.inputs["Fac"])

    col_shape = nt.nodes.new("ShaderNodeMath")
    col_shape.operation = "MULTIPLY"
    nt.links.new(rad_mask.outputs["Result"], col_shape.inputs[0])
    nt.links.new(z_fade.outputs["Color"], col_shape.inputs[1])

    # Internal density variation so billowing puffs have rich sunlit crests & shadowed crevices
    dens_var = nt.nodes.new("ShaderNodeMapRange")
    dens_var.clamp = True
    dens_var.inputs["From Min"].default_value = 0.28
    dens_var.inputs["From Max"].default_value = 0.78
    dens_var.inputs["To Min"].default_value = 0.25
    dens_var.inputs["To Max"].default_value = 1.15
    nt.links.new(fbm, dens_var.inputs["Value"])

    col_dens = nt.nodes.new("ShaderNodeMath")
    col_dens.operation = "MULTIPLY"
    nt.links.new(col_shape.outputs["Value"], col_dens.inputs[0])
    nt.links.new(dens_var.outputs["Result"], col_dens.inputs[1])

    lp = nt.nodes.new("ShaderNodeLightPath")
    sh_mix = nt.nodes.new("ShaderNodeMix")
    sh_mix.data_type = "FLOAT"
    sh_mix.inputs[2].default_value = density
    sh_mix.inputs[3].default_value = density * shadow_density_mult
    nt.links.new(lp.outputs["Is Shadow Ray"], sh_mix.inputs[0])

    dmul = nt.nodes.new("ShaderNodeMath")
    dmul.operation = "MULTIPLY"
    nt.links.new(col_dens.outputs["Value"], dmul.inputs[0])
    nt.links.new(sh_mix.outputs[0], dmul.inputs[1])
    nt.links.new(dmul.outputs["Value"], pv.inputs["Density"])

    # Physical Blackbody fire concentrated in hot core (r_norm < 0.55) near nozzle -> rich orange outer flame + golden core!
    if fire_strength > 0.0:
        z_fire = nt.nodes.new("ShaderNodeMapRange")
        z_fire.clamp = True
        z_fire.inputs["From Min"].default_value = max(0.0, 1.0 - fire_length_z)
        z_fire.inputs["From Max"].default_value = 0.98
        z_fire.inputs["To Min"].default_value = 0.0
        z_fire.inputs["To Max"].default_value = 1.0
        nt.links.new(sep.outputs["Z"], z_fire.inputs["Value"])

        # Tighter radial core mask for emission so outer smoke catches warm light without turning solid white!
        fire_rad = nt.nodes.new("ShaderNodeMapRange")
        fire_rad.clamp = True
        fire_rad.inputs["From Min"].default_value = 0.14
        fire_rad.inputs["From Max"].default_value = 0.58
        fire_rad.inputs["To Min"].default_value = 1.0
        fire_rad.inputs["To Max"].default_value = 0.0
        nt.links.new(r_pert.outputs["Value"], fire_rad.inputs["Value"])

        # Subtle Mach-diamond modulation (0.94..1.06 -> smooth turbulent fire, ZERO horizontal sprite striping!)
        m_wave = nt.nodes.new("ShaderNodeMath")
        m_wave.operation = "MULTIPLY"
        m_wave.inputs[1].default_value = 18.0
        nt.links.new(sep.outputs["Z"], m_wave.inputs[0])
        m_sin = nt.nodes.new("ShaderNodeMath")
        m_sin.operation = "SINE"
        nt.links.new(m_wave.outputs["Value"], m_sin.inputs[0])
        m_mod = nt.nodes.new("ShaderNodeMapRange")
        m_mod.inputs["From Min"].default_value = -1.0
        m_mod.inputs["From Max"].default_value = 1.0
        m_mod.inputs["To Min"].default_value = 0.94
        m_mod.inputs["To Max"].default_value = 1.06
        nt.links.new(m_sin.outputs["Value"], m_mod.inputs["Value"])

        heat0 = nt.nodes.new("ShaderNodeMath")
        heat0.operation = "MULTIPLY"
        nt.links.new(fire_rad.outputs["Result"], heat0.inputs[0])
        nt.links.new(z_fade.outputs["Color"], heat0.inputs[1])
        heat1 = nt.nodes.new("ShaderNodeMath")
        heat1.operation = "MULTIPLY"
        nt.links.new(heat0.outputs["Value"], heat1.inputs[0])
        nt.links.new(z_fire.outputs["Result"], heat1.inputs[1])
        heat2 = nt.nodes.new("ShaderNodeMath")
        heat2.operation = "MULTIPLY"
        nt.links.new(heat1.outputs["Value"], heat2.inputs[0])
        nt.links.new(m_mod.outputs["Result"], heat2.inputs[1])

        # Cinema golden-amber kerosene-LOX fire ColorRamp (NO red-white pink cast: pure golden-orange -> incandescent white-yellow!)
        fire_ramp = nt.nodes.new("ShaderNodeValToRGB")
        fire_ramp.color_ramp.elements[0].position = 0.06
        fire_ramp.color_ramp.elements[0].color = (1.0, 0.34, 0.01, 1.0)
        fire_ramp.color_ramp.elements[1].position = 0.92
        fire_ramp.color_ramp.elements[1].color = (1.0, 0.98, 0.82, 1.0)
        fe1 = fire_ramp.color_ramp.elements.new(0.36)
        fe1.color = (1.0, 0.64, 0.05, 1.0)
        fe2 = fire_ramp.color_ramp.elements.new(0.68)
        fe2.color = (1.0, 0.88, 0.32, 1.0)
        nt.links.new(heat2.outputs["Value"], fire_ramp.inputs["Fac"])
        nt.links.new(fire_ramp.outputs["Color"], pv.inputs["Emission Color"])

        em_pow = nt.nodes.new("ShaderNodeMath")
        em_pow.operation = "POWER"
        em_pow.inputs[1].default_value = 1.8
        nt.links.new(heat2.outputs["Value"], em_pow.inputs[0])
        em_mul = nt.nodes.new("ShaderNodeMath")
        em_mul.operation = "MULTIPLY"
        em_mul.inputs[1].default_value = fire_strength
        nt.links.new(em_pow.outputs["Value"], em_mul.inputs[0])
        nt.links.new(em_mul.outputs["Value"], pv.inputs["Emission Strength"])

    nt.links.new(pv.outputs["Volume"], out.inputs["Volume"])
    return mat


def set_gradient_world(
    scene: Any,
    zenith: tuple[float, float, float],
    mid: tuple[float, float, float],
    horizon: tuple[float, float, float],
    strength: float = 1.0,
    horizon_z: float = 0.02,
    mid_z: float = 0.18,
    zenith_z: float = 0.65,
) -> None:
    world = bpy.data.worlds.new("S05_World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["From Min"].default_value = horizon_z
    mr.inputs["From Max"].default_value = zenith_z
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*horizon, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (*zenith, 1.0)
    e_mid = ramp.color_ramp.elements.new((mid_z - horizon_z) / max(zenith_z - horizon_z, 1e-4))
    e_mid.color = (*mid, 1.0)
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])


def _make_aerospace_panel_mat(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.44,
    metallic: float = 0.24,
    panel_scale: float = 1.4,
    soot_strength: float = 0.20,
) -> bpy.types.Material:
    """Subtle weathered NASA aerospace aluminum hull with fine panel seams & realistic shading (ZERO plastic or toy stripes!)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = metallic

    tc = nt.nodes.new("ShaderNodeTexCoord")
    brk = nt.nodes.new("ShaderNodeTexBrick")
    brk.offset = 0.5
    brk.inputs["Scale"].default_value = panel_scale
    brk.inputs["Mortar Size"].default_value = 0.008
    brk.inputs["Mortar Smooth"].default_value = 0.25
    brk.inputs["Color1"].default_value = (*color, 1.0)
    brk.inputs["Color2"].default_value = (color[0] * 0.93, color[1] * 0.93, color[2] * 0.94, 1.0)
    brk.inputs["Mortar"].default_value = (color[0] * 0.58, color[1] * 0.58, color[2] * 0.60, 1.0)
    nt.links.new(tc.outputs["Object"], brk.inputs["Vector"])

    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.38
    n.inputs["Detail"].default_value = 10.0
    n.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n.inputs["Vector"])

    mix_w = nt.nodes.new("ShaderNodeMix")
    mix_w.data_type = "RGBA"
    mix_w.blend_type = "MULTIPLY"
    mix_w.inputs[0].default_value = soot_strength
    nt.links.new(brk.outputs["Color"], mix_w.inputs[6])
    nramp = nt.nodes.new("ShaderNodeValToRGB")
    nramp.color_ramp.elements[0].position = 0.26
    nramp.color_ramp.elements[0].color = (0.58, 0.56, 0.54, 1.0)
    nramp.color_ramp.elements[1].position = 0.74
    nramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n.outputs["Fac"], nramp.inputs["Fac"])
    nt.links.new(nramp.outputs["Color"], mix_w.inputs[7])
    nt.links.new(mix_w.outputs[2], bsdf.inputs["Base Color"])

    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.clamp = True
    rmap.inputs["From Min"].default_value = 0.30
    rmap.inputs["From Max"].default_value = 0.70
    rmap.inputs["To Min"].default_value = max(0.16, roughness - 0.14)
    rmap.inputs["To Max"].default_value = min(0.90, roughness + 0.20)
    nt.links.new(n.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    b_mix = nt.nodes.new("ShaderNodeMath")
    b_mix.operation = "MULTIPLY"
    b_mix.inputs[1].default_value = 0.25
    nt.links.new(n.outputs["Fac"], b_mix.inputs[0])
    b_sub = nt.nodes.new("ShaderNodeMath")
    b_sub.operation = "SUBTRACT"
    nt.links.new(b_mix.outputs["Value"], b_sub.inputs[0])
    nt.links.new(brk.outputs["Fac"], b_sub.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.05
    nt.links.new(b_sub.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_cinema_ignition_plume(
    name: str,
    loc: tuple[float, float, float],
    radius_bottom: float,
    radius_top: float,
    depth: float,
    parent: Any = None,
    rot_quat: Any = None,
    core_strength: float = 52.0,
    outer_strength: float = 16.0,
    noise_scale: float = 0.85,
    spark_count: int = 24,
    spark_radius: float = 1.0,
) -> list[Any]:
    """3-Layer Hollywood Cinema Rocket Ignition Plume:
    1) Incandescent white-gold Mach-diamond inner plasma core (razor-sharp shock nodes)
    2) Turbulent fiery orange-amber outer flame tongues (Voronoi/fBm jagged licks)
    3) Glowing incandescent spark/ember streaks erupting outward
    """
    objs: list[Any] = []

    # Layer 1: Inner Incandescent White-Gold Mach-Diamond Core
    mat_core = make_continuous_plume_mat(
        f"{name}_MachCore",
        density=0.32,
        color=(1.0, 0.96, 0.84),
        noise_scale=noise_scale * 1.4,
        anisotropy=0.58,
        fire_length_z=0.96,
        fire_strength=core_strength,
        is_fire_only=True,
        shadow_density_mult=0.08,
        taper_ratio=(radius_top * 0.65) / max(radius_bottom * 0.55, 0.05),
    )
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=radius_bottom * 0.55, radius2=radius_top * 0.65, depth=depth * 0.92, location=loc)
    core = bpy.context.active_object
    core.name = f"{name}_Core"
    if rot_quat is not None:
        core.rotation_mode = "QUATERNION"
        core.rotation_quaternion = rot_quat
    if parent is not None:
        core.parent = parent
    core.visible_shadow = False
    core.data.materials.append(mat_core)
    objs.append(core)

    # Layer 2: Turbulent Fiery Orange-Amber Outer Flame Envelope
    mat_outer = make_continuous_plume_mat(
        f"{name}_OuterFlame",
        density=0.95,
        color=(1.0, 0.72, 0.40),
        noise_scale=noise_scale * 1.9,
        anisotropy=0.55,
        fire_length_z=0.92,
        fire_strength=outer_strength,
        is_fire_only=True,
        shadow_density_mult=0.12,
        taper_ratio=radius_top / max(radius_bottom, 0.05),
    )
    bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=radius_bottom, radius2=radius_top, depth=depth, location=loc)
    outer = bpy.context.active_object
    outer.name = f"{name}_Outer"
    if rot_quat is not None:
        outer.rotation_mode = "QUATERNION"
        outer.rotation_quaternion = rot_quat
    if parent is not None:
        outer.parent = parent
    outer.visible_shadow = False
    outer.data.materials.append(mat_outer)
    objs.append(outer)

    # Layer 3: Incandescent Spark / Ember Streaks
    if spark_count > 0:
        mat_spark = make_emissive_mat(f"{name}_Spark", (1.0, 0.68, 0.16), 36.0)
        rng = random.Random(hash(name) & 0xFFFF)
        for i in range(spark_count):
            ang = rng.uniform(0.0, 2.0 * math.pi)
            rr = rng.uniform(0.35, 1.35) * spark_radius
            zz = rng.uniform(-depth * 0.45, depth * 0.35)
            sloc = Vector(loc) + Vector((math.cos(ang) * rr, math.sin(ang) * rr, zz))
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=sloc)
            sp = bpy.context.active_object
            sw = max(0.02, spark_radius * rng.uniform(0.012, 0.032))
            sp.scale = (sw, sw, sw * rng.uniform(3.5, 9.0))
            sp.rotation_euler = (rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), ang)
            if parent is not None:
                sp.parent = parent
            sp.visible_shadow = False
            sp.data.materials.append(mat_spark)
            objs.append(sp)
    return objs


def place_saturn_v_hero(
    lib: AssetLibrary,
    name: str = "SaturnV_Tripo8KHero",
    total_height: float = 110.54,
    loc: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mode: str = "full",
    f1_scale: float = 1.0,
) -> dict[str, Any]:
    """Loads our verified 4-stage-reviewed Tripo Max HD v3.5 8K PBR FBX (`s05_saturn_v_full_8k.fbx`)!

    Normalized cleanly to `total_height` (z=0 at bottom of 5x F-1 bells, z=total_height at LES nose tip).
    For Cut 6 (`stage1` / `upper`), cleanly bisects the actual 8K Tripo mesh at z = 0.38 * total_height
    (S-IC/S-II interstage) and caps with a solid machined titanium separation ring + dome / 5x J-2 bells!
    """
    import bmesh  # type: ignore[import-not-found]

    fbx_path = lib.tripo_dir / "s05_saturn_v_full_8k.fbx"
    lib.verify("s05_saturn_v_full_8k.fbx")

    root = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(root)
    root.location = loc
    root.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(fbx_path))
    imported = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in imported if o.type == "MESH"]
    bpy.context.view_layer.update()

    # Normalize imported Tripo 8K FBX cleanly so bottom-center is (0,0,0) and top LES tip is (0,0,total_height)
    corners = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
    low = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    high = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    span_z = max(high.z - low.z, 1e-4)
    sc = total_height / span_z
    pivot = Vector(((low.x + high.x) * 0.5, (low.y + high.y) * 0.5, low.z))

    inner_root = bpy.data.objects.new(f"{name}_Inner", None)
    bpy.context.scene.collection.objects.link(inner_root)
    inner_root.parent = root
    for o in imported:
        if o.parent is None:
            o.parent = inner_root
    inner_root.scale = (sc, sc, sc)
    inner_root.location = -pivot * sc
    bpy.context.view_layer.update()

    # Smooth shading & clean aerospace clearcoat sheen on imported 8K PBR materials
    for mobj in meshes:
        set_smooth_shading(mobj, True)
        for mat in mobj.data.materials:
            if mat and mat.use_nodes:
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf:
                    if "Coat Weight" in bsdf.inputs:
                        bsdf.inputs["Coat Weight"].default_value = 0.16
                    if "Coat Roughness" in bsdf.inputs:
                        bsdf.inputs["Coat Roughness"].default_value = 0.28

    split_z = total_height * 0.385
    if mode in ("stage1", "upper"):
        # Bake inner_root transform into mesh vertices in root-local coordinates for exact planar bisection
        root_inv = root.matrix_world.inverted()
        for mobj in meshes:
            local_xf = root_inv @ mobj.matrix_world
            bm = bmesh.new()
            bm.from_mesh(mobj.data)
            bmesh.ops.transform(bm, matrix=local_xf, verts=bm.verts)
            if mode == "stage1":
                bmesh.ops.bisect_plane(
                    bm,
                    geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                    plane_co=Vector((0.0, 0.0, split_z)),
                    plane_no=Vector((0.0, 0.0, 1.0)),
                    clear_inner=False,
                    clear_outer=True,
                )
            else:
                bmesh.ops.bisect_plane(
                    bm,
                    geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                    plane_co=Vector((0.0, 0.0, split_z)),
                    plane_no=Vector((0.0, 0.0, 1.0)),
                    clear_inner=True,
                    clear_outer=False,
                )
                for v in bm.verts:
                    v.co.z -= split_z
            bm.to_mesh(mobj.data)
            bm.free()
            mobj.data.update()
            mobj.parent = root
            mobj.matrix_basis = Matrix.Identity(4)

        mats = _make_saturn_aerospace_materials()
        # Estimate actual hull radius at split plane from bounding width
        r_hull = ((high.x - low.x) * 0.5 * sc) * 0.52
        if mode == "stage1":
            bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=r_hull, minor_radius=r_hull * 0.055, location=(0.0, 0.0, split_z))
            rim = bpy.context.active_object
            set_smooth_shading(rim, True)
            rim.data.materials.append(mats["engine"])
            rim.parent = root
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r_hull * 0.96, depth=r_hull * 0.22, location=(0.0, 0.0, split_z - r_hull * 0.12))
            blk = bpy.context.active_object
            set_smooth_shading(blk, True)
            blk.data.materials.append(mats["black"])
            blk.parent = root
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=20, radius=r_hull * 0.84, location=(0.0, 0.0, split_z - r_hull * 0.08))
            dome = bpy.context.active_object
            dome.scale = (1.0, 1.0, 0.28)
            set_smooth_shading(dome, True)
            dome.data.materials.append(mats["metal"])
            dome.parent = root
        else:
            bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=16, major_radius=r_hull, minor_radius=r_hull * 0.05, location=(0.0, 0.0, 0.05))
            rim = bpy.context.active_object
            set_smooth_shading(rim, True)
            rim.data.materials.append(mats["engine"])
            rim.parent = root
            bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r_hull * 0.96, depth=r_hull * 0.18, location=(0.0, 0.0, r_hull * 0.10))
            blk = bpy.context.active_object
            set_smooth_shading(blk, True)
            blk.data.materials.append(mats["black"])
            blk.parent = root
            off = r_hull * 0.44
            for jx, jy in ((0.0, 0.0), (off, off), (-off, off), (off, -off), (-off, -off)):
                bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r_hull * 0.21, radius2=r_hull * 0.08, depth=r_hull * 0.50, location=(jx, jy, -r_hull * 0.22))
                j2 = bpy.context.active_object
                set_smooth_shading(j2, True)
                j2.data.materials.append(mats["engine"])
                j2.parent = root

    bpy.context.view_layer.update()
    local_h = split_z if mode == "stage1" else (total_height - split_z if mode == "upper" else total_height)
    return {
        "root": root,
        "nose_local": Vector((0.0, 0.0, local_h)),
        "bells_local": Vector((0.0, 0.0, total_height * 0.02)),
    }


# ---------------------------------------------------------------------------
# CUT 01: CABIN (f045, 22mm) — Anchored Hatch & Bolted Stick/Console + Foreground Grip + Fiery Window
# ---------------------------------------------------------------------------
def build_cut01_cabin(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    scene.view_settings.look = "AgX - Medium High Contrast"
    set_gradient_world(scene, (0.015, 0.022, 0.036), (0.018, 0.020, 0.024), (0.020, 0.014, 0.010), strength=0.12)
    setup_cinematic_compositor(
        scene,
        glare_threshold=2.4,
        glare_mix=-0.42,
        glare_size=7,
        add_streaks=False,
        vignette_strength=0.0,
        lens_dispersion=0.003,
        lens_distort=-0.025,
        lift=(0.92, 0.94, 0.97),
        gamma=(0.96, 0.94, 0.90),
        gain=(1.08, 0.98, 0.86),
    )

    # Cool machined gunmetal-titanium aerospace bulkhead & window frame (cool blue-grey specular tint so firelight NEVER makes it look like brown wood!)
    mat_hull = make_pbr_mat("Cabin_Hull", (0.14, 0.17, 0.22), roughness=0.34, metallic=0.88, noise_scale=12.0, noise_amp=0.20, bump_strength=0.10, ao_darken=0.62)
    mat_rib = make_pbr_mat("Cabin_Rib", (0.10, 0.13, 0.17), roughness=0.26, metallic=0.94, noise_scale=14.0, noise_amp=0.12, bump_strength=0.04, ao_darken=0.66)
    mat_win_alu = make_pbr_mat("Cabin_WindowAlu", (0.18, 0.22, 0.28), roughness=0.22, metallic=0.95, noise_scale=20.0, noise_amp=0.06, bump_strength=0.02, ao_darken=0.58)

    # Tight curved ribbed Apollo CM hull (radius=1.36 so overhead console & window frame bolt seamlessly into ceiling — ZERO floating panels!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.36, depth=3.6, location=(0.0, 0.25, 1.18))
    shell = bpy.context.active_object
    shell.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    shell.scale = (1.04, 0.92, 1.0)
    shell.data.materials.append(mat_hull)
    for ry in (-0.55, -0.20, 0.15, 0.50, 0.85, 1.15):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.31, minor_radius=0.042, location=(0.0, ry, 1.18))
        rib = bpy.context.active_object
        rib.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        rib.scale = (1.04, 0.92, 1.0)
        rib.data.materials.append(mat_rib)
    for ang_deg in (-65.0, -42.0, -20.0, 0.0, 20.0, 42.0, 65.0):
        ang = math.radians(ang_deg)
        sx = math.sin(ang) * 1.29 * 1.04
        sz = 1.18 + math.cos(ang) * 1.29 * 0.92
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.25, sz))
        strg = bpy.context.active_object
        strg.scale = (0.055, 3.4, 0.055)
        strg.rotation_euler = (0.0, ang, 0.0)
        strg.data.materials.append(mat_rib)

    # Tight enclosed Apollo cockpit bulkhead directly behind overhead consoles & astronauts (ZERO floating console in dark room!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.02, 1.06, 1.28))
    rear = bpy.context.active_object
    rear.scale = (3.2, 0.18, 2.5)
    rear.data.materials.append(mat_hull)

    # Sculpted dark-charcoal quilted Apollo launch couch with tubular steel frame, contoured backrest & padded seat pan snugly supporting 2nd astronaut!
    mat_couch = make_pbr_mat("Cabin_LaunchCouch", (0.048, 0.052, 0.062), roughness=0.76, metallic=0.14, noise_scale=18.0, noise_amp=0.22, bump_strength=0.26)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.14, 0.72, 1.14))
    m_back = bpy.context.active_object
    m_back.scale = (0.12, 0.38, 0.54)
    m_back.rotation_euler = (math.radians(8.0), math.radians(-12.0), math.radians(-88.0))
    m_back.modifiers.new("Bevel", "BEVEL").width = 0.045
    m_back.data.materials.append(mat_couch)
    # Quilted horizontal support cushions & side shoulder bolsters on 2nd astronaut's couch
    for cz_q in (0.98, 1.12, 1.26):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.055, depth=0.38, location=(0.17, 0.69, cz_q))
        cq = bpy.context.active_object
        cq.rotation_euler = (math.radians(90.0), 0.0, math.radians(-88.0))
        set_smooth_shading(cq, True)
        cq.data.materials.append(mat_couch)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.30, 0.56, 0.74))
    m_pan = bpy.context.active_object
    m_pan.scale = (0.48, 0.46, 0.16)
    m_pan.rotation_euler = (math.radians(-6.0), 0.0, math.radians(-70.0))
    m_pan.modifiers.new("Bevel", "BEVEL").width = 0.035
    m_pan.data.materials.append(mat_couch)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.20, 0.42, 0.86))
    m_arm = bpy.context.active_object
    m_arm.scale = (0.34, 0.09, 0.10)
    m_arm.rotation_euler = (0.0, 0.0, math.radians(-70.0))
    m_arm.modifiers.new("Bevel", "BEVEL").width = 0.02
    m_arm.data.materials.append(mat_rib)
    # Dense Apollo aft-bulkhead switchgear & pipes (kept strictly left of x=0.58 so ALL 4 sides of the thick aluminum window frame show cleanly!)
    lib.place("panel_breaker", 0.56, (-0.02, 0.94, 1.34), (0.0, 4.0, -90.0))
    lib.place("panel_breaker", 0.50, (0.42, 0.92, 1.40), (0.0, 6.0, -96.0))
    lib.place("wall_pipes", 0.76, (-0.18, 0.90, 1.24), (0.0, 0.0, -88.0))
    lib.place("wall_pipes", 0.72, (0.24, 0.90, 1.22), (0.0, 0.0, -92.0))
    # Dense Apollo left-side curved bulkhead hardware + warm rim-lit pipes filling left void cleanly (ZERO dark empty wall!)
    lib.place("panel_breaker", 0.60, (-0.88, -0.64, 1.18), (0.0, 10.0, 12.0))
    lib.place("panel_breaker", 0.60, (-0.96, -0.26, 1.22), (0.0, 12.0, -2.0))
    lib.place("panel_breaker", 0.58, (-1.02, 0.14, 1.16), (0.0, 10.0, -8.0))
    lib.place("panel_breaker", 0.56, (-1.00, 0.52, 1.28), (0.0, 14.0, -18.0))
    lib.place("wall_pipes", 0.80, (-0.92, -0.35, 1.50), (0.0, 14.0, 4.0))
    lib.place("wall_pipes", 0.78, (-0.98, 0.10, 1.52), (0.0, 14.0, -8.0))
    lib.place("storage_locker", 0.82, (-1.04, -0.15, 0.35), (0.0, 0.0, -8.0))
    lib.place("oxygen_tanks", 0.72, (-0.98, 0.64, 0.45), (0.0, 0.0, -25.0))
    lib.place("checklist", 0.028, (0.56, -0.26, 0.80), (18.0, 0.0, 35.0))

    # Dense Apollo overhead ceiling switchboard panels bolted via heavy titanium brackets directly into ceiling ribs (ZERO floating panels!)
    for bx, by, bz, ryaw, rpit in [
        (-0.84, 0.96, 1.72, -35.0, 22.0),
        (-0.32, 1.10, 1.84, -82.0, 24.0),
        (0.20, 1.08, 1.86, -95.0, 24.0),
        (0.56, 0.90, 1.84, -128.0, 22.0),
        (-0.46, 0.48, 2.04, -75.0, 56.0),
        (0.04, 0.56, 2.06, -90.0, 58.0),
        (0.42, 0.42, 2.02, -108.0, 54.0),
        (-0.22, 0.08, 2.08, -85.0, 68.0),
        (0.22, 0.06, 2.06, -98.0, 68.0),
    ]:
        lib.place("panel_breaker", 0.36, (bx, by, bz), (0.0, rpit, ryaw))
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, bz + 0.18))
        brkt = bpy.context.active_object
        brkt.scale = (0.34, 0.28, 0.32)
        brkt.data.materials.append(mat_rib)
    # Overhead metallic Apollo coolant/O2 conduits neatly tucked ALONG curved upper ceiling ABOVE panels (ZERO overlap!)
    for cx_p, cz_p, rad_p in ((-0.74, 1.92, 0.020), (-0.54, 2.18, 0.018), (0.0, 2.24, 0.018), (0.48, 2.16, 0.018)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=rad_p, depth=2.5, location=(cx_p, 0.25, cz_p))
        cc = bpy.context.active_object
        cc.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        cc.data.materials.append(mat_win_alu)

    # Compact under-console pedestal hidden completely beneath illuminated Apollo switchboards (ZERO giant empty black table!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.96, -0.20, 0.24))
    ped = bpy.context.active_object
    ped.scale = (0.42, 0.90, 0.56)
    ped.rotation_euler = (0.0, math.radians(-14.0), math.radians(24.0))
    ped.data.materials.append(mat_rib)
    # Dark titanium vertical bulkhead seal blocking any grazing light-leak seam at left edge of window!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.82, 0.74, 1.28))
    cheek_r = bpy.context.active_object
    cheek_r.scale = (0.28, 0.48, 1.55)
    cheek_r.rotation_euler = (0.0, 0.0, math.radians(18.0))
    cheek_r.data.materials.append(mat_rib)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.78, 0.76, 1.18))
    cheek_l = bpy.context.active_object
    cheek_l.scale = (0.16, 0.72, 1.45)
    cheek_l.rotation_euler = (0.0, 0.0, math.radians(-14.0))
    cheek_l.data.materials.append(mat_hull)
    # Ultra-matte dark lower cockpit instrument divider cleanly hiding rear crew legs (Roughness=0.90, Specular=0.04 -> ZERO glowing highlight slab!)
    mat_mid_div = make_pbr_mat("Cabin_MatteDivider", (0.04, 0.045, 0.052), roughness=0.90, metallic=0.10, noise_scale=16.0, noise_amp=0.22, bump_strength=0.18)
    if mat_mid_div.use_nodes:
        mdb = mat_mid_div.node_tree.nodes.get("Principled BSDF")
        if mdb and "Specular IOR Level" in mdb.inputs:
            mdb.inputs["Specular IOR Level"].default_value = 0.04
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.44, 0.14, 0.52))
    mid_div = bpy.context.active_object
    mid_div.scale = (0.44, 0.86, 0.50)
    mid_div.rotation_euler = (math.radians(-8.0), math.radians(-10.0), math.radians(16.0))
    mid_div.modifiers.new("Bevel", "BEVEL").width = 0.025
    mid_div.data.materials.append(mat_mid_div)
    # Foreground commander right armrest housing supporting the rotational hand controller cleanly at camera-right (ZERO overlap with rear crew!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.50, -0.86, 0.70))
    cmd_armrest = bpy.context.active_object
    cmd_armrest.scale = (0.28, 0.36, 0.24)
    cmd_armrest.rotation_euler = (0.0, math.radians(-12.0), math.radians(18.0))
    cmd_armrest.modifiers.new("Bevel", "BEVEL").width = 0.02
    cmd_armrest.data.materials.append(mat_rib)
    # Clean front-facing illuminated Apollo consoles shifted right (x=0.88 -> ZERO leg penetration with 2nd astronaut!)
    lib.place("console_main", 0.54, (0.88, -0.46, 0.64), (0.0, -24.0, 148.0))
    lib.place("console_main", 0.50, (0.98, 0.34, 0.80), (0.0, -18.0, 134.0))
    lib.place("panel_breaker", 0.46, (0.94, -0.34, 0.88), (0.0, -18.0, -155.0))
    lib.place("panel_breaker", 0.44, (0.92, 0.14, 0.90), (0.0, -16.0, -165.0))
    lib.place("panel_breaker", 0.40, (0.92, 0.54, 0.92), (0.0, -16.0, -165.0))
    lib.place("wall_pipes", 0.62, (0.94, -0.05, 0.56), (0.0, 0.0, -165.0))

    # Deep recessed thick chamfered-aluminum Apollo viewport window (ALL 4 beveled metallic frame sides clearly visible + 0.34m deep tunnel + reflective glass + 3D smoke/fire depth!)
    win_center = Vector((0.88, 0.04, 1.54))
    for wloc, wscale in [
        ((0.98, 0.12, 0.84), (0.16, 2.6, 0.92)),    # solid lower right bulkhead wall flush under window sill
        ((0.98, -0.82, 1.58), (0.24, 0.92, 1.25)),  # forward right bulkhead wall framing window cleanly
        ((0.98, 1.04, 1.58), (0.24, 0.95, 1.25)),   # aft right bulkhead wall flush behind window
        ((0.92, 0.12, 2.16), (0.38, 2.6, 0.36)),    # upper right header bulkhead above window
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=wloc)
        wblk = bpy.context.active_object
        wblk.scale = wscale
        wblk.rotation_euler = (0.0, math.radians(-18.0), math.radians(18.0))
        wblk.data.materials.append(mat_win_alu)
    # Ultra-matte anodized dark charcoal-titanium Apollo multi-pane viewport frame (Roughness=0.78, Specular=0.08 -> ZERO glowing highlight stripe on mullion!)
    mat_win_bezel = make_pbr_mat("Cabin_WindowBezel", (0.045, 0.052, 0.065), roughness=0.78, metallic=0.28, noise_scale=20.0, noise_amp=0.0, bump_strength=0.0)
    if mat_win_bezel.use_nodes:
        wb_b = mat_win_bezel.node_tree.nodes.get("Principled BSDF")
        if wb_b and "Specular IOR Level" in wb_b.inputs:
            wb_b.inputs["Specular IOR Level"].default_value = 0.08
    mat_win_rivet = make_pbr_mat("Cabin_WindowRivet", (0.28, 0.30, 0.34), roughness=0.22, metallic=0.96, noise_scale=16.0, noise_amp=0.0, bump_strength=0.0)
    for f_loc, f_sc, f_rot in [
        ((0.94, 0.04, 1.24), (0.36, 1.06, 0.11), (0.0, math.radians(-18.0), math.radians(18.0))),
        ((0.94, 0.04, 1.85), (0.36, 1.06, 0.11), (0.0, math.radians(-18.0), math.radians(18.0))),
        ((0.94, -0.44, 1.55), (0.36, 0.13, 0.72), (0.0, math.radians(-18.0), math.radians(18.0))),
        ((0.94, 0.52, 1.55), (0.36, 0.13, 0.72), (0.0, math.radians(-18.0), math.radians(18.0))),
        # Prominent angled central Apollo spacecraft porthole divider mullion splitting the viewport into 2 authentic recessed panes!
        ((0.92, 0.06, 1.55), (0.34, 0.085, 0.68), (math.radians(-14.0), math.radians(-18.0), math.radians(18.0))),
        # Inner recessed secondary sill ledge framing the bottom of both panes
        ((0.91, 0.04, 1.31), (0.14, 0.96, 0.055), (0.0, math.radians(-18.0), math.radians(18.0))),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=f_loc)
        wf = bpy.context.active_object
        wf.scale = f_sc
        wf.rotation_euler = f_rot
        bev = wf.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.020
        bev.segments = 4
        wf.data.materials.append(mat_win_bezel)
    # Machined titanium corner gusset bolts around the Apollo viewport bezel
    for rv_y, rv_z in ((-0.36, 1.28), (0.06, 1.28), (0.44, 1.28), (-0.36, 1.81), (0.06, 1.81), (0.44, 1.81)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.014, depth=0.04, location=(0.79, rv_y, rv_z))
        rv = bpy.context.active_object
        rv.rotation_euler = (0.0, math.radians(72.0), math.radians(18.0))
        rv.data.materials.append(mat_win_rivet)
    # Prominent Apollo cockpit wall switchgear right beside window framing
    lib.place("panel_breaker", 0.44, (0.86, -0.78, 1.48), (0.0, -18.0, -162.0))
    # Subtle reflective spacecraft thermal glass pane catching orange firelight & crisp glass specular sheen!
    mat_wglass = bpy.data.materials.new("Cabin_WindowGlass")
    mat_wglass.use_nodes = True
    wgnt = mat_wglass.node_tree
    wgnt.nodes.clear()
    wgout = wgnt.nodes.new("ShaderNodeOutputMaterial")
    wgm = wgnt.nodes.new("ShaderNodeMixShader")
    wgm.inputs["Fac"].default_value = 0.06
    wgtr = wgnt.nodes.new("ShaderNodeBsdfTransparent")
    wggl = wgnt.nodes.new("ShaderNodeBsdfGlossy")
    wggl.inputs["Color"].default_value = (0.86, 0.90, 0.96, 1.0)
    wggl.inputs["Roughness"].default_value = 0.04
    wgnt.links.new(wgtr.outputs["BSDF"], wgm.inputs[1])
    wgnt.links.new(wggl.outputs["BSDF"], wgm.inputs[2])
    wgnt.links.new(wgm.outputs["Shader"], wgout.inputs["Surface"])
    bpy.ops.mesh.primitive_plane_add(size=1.05, location=(win_center.x + 0.04, win_center.y, win_center.z))
    wglass = bpy.context.active_object
    wglass.rotation_euler = (math.radians(-78.0), math.radians(-18.0), math.radians(108.0))
    wglass.visible_shadow = False
    wglass.data.materials.append(mat_wglass)
    # Sleek aerospace metallic conduit bundles bolted along lower right bulkhead wall below window sill
    for cz in (1.10, 1.02, 0.94):
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.018, depth=1.35, location=(0.88, 0.12, cz))
        cpipe = bpy.context.active_object
        cpipe.rotation_euler = (math.radians(90.0), 0.0, math.radians(18.0))
        cpipe.data.materials.append(mat_rib)

    # Solid ribbed overhead bulkhead backing + 4 prominent steel mounting struts visibly bolting overhead console to ceiling ribs & side bulkheads!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.05, 1.02, 1.66))
    obulk = bpy.context.active_object
    obulk.scale = (2.8, 0.26, 1.38)
    obulk.rotation_euler = (math.radians(-18.0), 0.0, 0.0)
    obulk.data.materials.append(mat_hull)
    for b_loc, b_sc in [
        ((0.05, 0.96, 2.04), (2.5, 0.18, 0.12)),
        ((-0.90, 0.96, 1.66), (0.14, 0.26, 1.05)),
        ((0.80, 0.92, 1.66), (0.14, 0.26, 1.05)),
        ((-0.42, 0.86, 2.12), (0.10, 0.45, 0.55)),
        ((0.08, 0.86, 2.14), (0.10, 0.45, 0.55)),
        ((0.46, 0.82, 2.10), (0.10, 0.45, 0.55)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=b_loc)
        bf = bpy.context.active_object
        bf.scale = b_sc
        bf.rotation_euler = (math.radians(-18.0), 0.0, 0.0)
        bf.data.materials.append(mat_rib)

    # LAYERED 3D VOLUMETRIC FIRE + LARGER BLAZING PHOTOREALISTIC BACKDROP FILLING BOTH RECESSED APOLLO VIEWPORT PANES!
    bpy.ops.mesh.primitive_plane_add(size=1.28, location=(win_center.x + 0.36, win_center.y + 0.04, win_center.z + 0.06))
    wback = bpy.context.active_object
    wback.rotation_euler = (math.radians(82.0), math.radians(0.0), math.radians(-52.0))
    win_fire_path = sat_dir / "cabin_window_fire.jpg"
    if win_fire_path.is_file():
        mat_wb = bpy.data.materials.new("Cabin_PhotoFirePlate")
        mat_wb.use_nodes = True
        wbnt = mat_wb.node_tree
        wbnt.nodes.clear()
        wbout = wbnt.nodes.new("ShaderNodeOutputMaterial")
        wbem = wbnt.nodes.new("ShaderNodeEmission")
        wbem.inputs["Strength"].default_value = 3.0
        wbtc = wbnt.nodes.new("ShaderNodeTexCoord")
        wbtex = wbnt.nodes.new("ShaderNodeTexImage")
        wbtex.image = bpy.data.images.load(str(win_fire_path), check_existing=True)
        wbnt.links.new(wbtc.outputs["UV"], wbtex.inputs["Vector"])
        wbnt.links.new(wbtex.outputs["Color"], wbem.inputs["Color"])
        wbnt.links.new(wbem.outputs["Emission"], wbout.inputs["Surface"])
    else:
        mat_wb = make_emissive_mat("Cabin_DarkFireSky", (0.85, 0.34, 0.06), 3.0)
    wback.data.materials.append(mat_wb)
    # Real 3D volumetric fire plumes layered in front of the backdrop plate for genuine depth behind both panes!
    build_cinema_ignition_plume(
        "Cabin_VolFireDepth",
        loc=(win_center.x + 0.22, win_center.y + 0.04, win_center.z - 0.02),
        radius_bottom=0.46,
        radius_top=0.18,
        depth=0.78,
        core_strength=12.0,
        outer_strength=16.0,
        noise_scale=5.4,
        spark_count=0,
        spark_radius=0.0,
    )

    # Load verified 4K rigged Apollo astronauts
    lib.verify("char_astronaut_apollo_female_4k.glb")
    lib.verify("char_astronaut_apollo_male_4k.glb")
    astro_f = load_tripo_asset("s05_astro_female_4k", name="StepA_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f, include_dark_visor=True)
    astro_m = load_tripo_asset("s05_astro_male_4k", name="StepA_AstroMale", target_height=1.82, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m, include_dark_visor=True)

    visor_centers: list[Vector] = []
    # Foreground commander right armrest rotational hand controller (closer & right -> larger commanding foreground gloved grip, 100% clear of rear crew!)
    stick_base = Vector((0.52, -0.86, 0.78))
    grip_pos = Vector((0.52, -0.86, 1.04))

    for k, actor in enumerate((astro_f, astro_m)):
        root = actor["root"]
        arm = actor["armature"]
        if arm:
            if k == 0:
                pose_tripo_biped(arm, {
                    "L_Thigh": (0.0, -76.0, 0.0), "R_Thigh": (0.0, -76.0, 0.0),
                    "L_Calf": (0.0, 72.0, 0.0), "R_Calf": (0.0, 72.0, 0.0),
                    "L_Upperarm": (-48.0, 0.0, -34.0), "R_Upperarm": (48.0, 0.0, 34.0),
                    "L_Forearm": (0.0, -42.0, -14.0), "R_Forearm": (0.0, -42.0, 14.0),
                })
            else:
                # 2nd astronaut naturally seated with knees tucked neatly behind lower console (ZERO protruding shapeless thigh blobs!)
                pose_tripo_biped(arm, {
                    "L_Thigh": (0.0, -84.0, 6.0), "R_Thigh": (0.0, -84.0, -6.0),
                    "L_Calf": (0.0, 92.0, 0.0), "R_Calf": (0.0, 92.0, 0.0),
                    "L_Upperarm": (-48.0, 0.0, -34.0), "R_Upperarm": (48.0, 0.0, 34.0),
                    "L_Forearm": (0.0, -42.0, -14.0), "R_Forearm": (0.0, -42.0, 14.0),
                })
        root.scale = (2.02 if k == 0 else 1.94,) * 3
        # BOTH astronauts cleanly RECLINED & SEATED in 3/4 profile facing the right cockpit window (matching storyboard!)
        root.rotation_euler = (math.radians(-10.0), math.radians(-10.0), math.radians(-82.0 if k == 0 else -88.0))
        bpy.context.view_layer.update()
        hip_target = Vector((-0.38, -0.34, 0.78) if k == 0 else (0.18, 0.68, 0.88))
        if arm and "Hip" in arm.pose.bones:
            root.location += hip_target - (arm.matrix_world @ arm.pose.bones["Hip"].head)
            bpy.context.view_layer.update()

        if arm and "Head" in arm.pose.bones:
            # Neutralize olive-green wrist cuff on female suit & keep BOTH spacesuits crisp NASA white/silver-grey (while preserving 100% mirror-gold visors via visor mask!)
            for mesh in actor["meshes"]:
                for mat in mesh.data.materials:
                    if not mat or not mat.use_nodes:
                        continue
                    nt_m = mat.node_tree
                    bsdf_m = nt_m.nodes.get("Principled BSDF")
                    if bsdf_m and bsdf_m.inputs["Base Color"].is_linked:
                        src_sock = bsdf_m.inputs["Base Color"].links[0].from_socket
                        hsv_m = nt_m.nodes.new("ShaderNodeHueSaturation")
                        hsv_m.inputs["Saturation"].default_value = 0.14
                        hsv_m.inputs["Value"].default_value = 1.12 if k == 0 else 1.08
                        nt_m.links.new(src_sock, hsv_m.inputs["Color"])
                        if bsdf_m.inputs["Coat Weight"].is_linked:
                            vmask = bsdf_m.inputs["Coat Weight"].links[0].from_socket
                            mix_suit = nt_m.nodes.new("ShaderNodeMix")
                            mix_suit.data_type = "RGBA"
                            nt_m.links.new(vmask, mix_suit.inputs[0])
                            nt_m.links.new(hsv_m.outputs["Color"], mix_suit.inputs[6])
                            nt_m.links.new(src_sock, mix_suit.inputs[7])
                            nt_m.links.new(mix_suit.outputs[2], bsdf_m.inputs["Base Color"])
                        else:
                            nt_m.links.new(hsv_m.outputs["Color"], bsdf_m.inputs["Base Color"])
                            bsdf_m.inputs["Roughness"].default_value = 0.82
            head_w = arm.matrix_world @ arm.pose.bones["Head"].head
            vcenter = head_w + root.matrix_world.to_3x3() @ Vector((0.025, 0.0, 0.055))
            visor_centers.append(vcenter)
            origin = bpy.data.objects.new(f"VisorOrigin_{k}", None)
            scene.collection.objects.link(origin)
            origin.parent = root
            origin.location = root.matrix_world.inverted() @ vcenter
            for mesh in actor["meshes"]:
                for mat in mesh.data.materials:
                    if not mat or not mat.use_nodes:
                        continue
                    nt = mat.node_tree
                    bsdf = nt.nodes.get("Principled BSDF")
                    if not bsdf or not bsdf.inputs["Coat Weight"].is_linked:
                        continue
                    mask = bsdf.inputs["Coat Weight"].links[0].from_socket
                    coords = nt.nodes.new("ShaderNodeTexCoord")
                    coords.object = origin
                    rot_n = nt.nodes.new("ShaderNodeVectorRotate")
                    rot_n.rotation_type = "EULER_XYZ"
                    rot_n.inputs["Rotation"].default_value = root.rotation_euler
                    nt.links.new(coords.outputs["Object"], rot_n.inputs["Vector"])
                    norm_n = nt.nodes.new("ShaderNodeVectorMath")
                    norm_n.operation = "NORMALIZE"
                    nt.links.new(rot_n.outputs[0], norm_n.inputs[0])
                    mix_n = nt.nodes.new("ShaderNodeMixRGB")
                    nt.links.new(mask, mix_n.inputs[0])
                    orig_n = bsdf.inputs["Normal"]
                    suit_n = orig_n.links[0].from_socket if orig_n.is_linked else nt.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
                    nt.links.new(suit_n, mix_n.inputs[1])
                    nt.links.new(norm_n.outputs[0], mix_n.inputs[2])
                    nt.links.new(mix_n.outputs[0], orig_n)
                    nt.links.new(mix_n.outputs[0], bsdf.inputs["Coat Normal"])
                    bsdf.inputs["Roughness"].default_value = 0.02
                    bsdf.inputs["Emission Color"].default_value = (0.06, 0.024, 0.002, 1.0)
                    nt.links.new(mask, bsdf.inputs["Emission Strength"])

        # Exact world-space arm aim onto bolted control_stick grip_pos: R_arm is the FOREGROUND arm closer to camera (ZERO arm-from-chest!)
        if arm:
            inv_rot = arm.matrix_world.inverted().to_3x3()
            for side in ("L", "R"):
                is_grip = (k == 0 and side == "R")
                if is_grip:
                    # Storyboard natural right-hand grip: upper arm drops down-forward, forearm reaches cleanly into stick from the left!
                    sh_w = arm.matrix_world @ arm.pose.bones[f"{side}_Upperarm"].head
                    to_grip = (grip_pos - sh_w).normalized()
                    u_dir = (to_grip + Vector((-0.10, -0.18, -0.58))).normalized()
                    for bone, w_goal in (("Upperarm", u_dir), ("Forearm", to_grip)):
                        b = arm.pose.bones[f"{side}_{bone}"]
                        m = b.matrix.copy()
                        child = arm.pose.bones[f"{side}_{'Forearm' if bone == 'Upperarm' else 'Hand'}"]
                        if bone == "Forearm":
                            elb_w = arm.matrix_world @ b.head
                            w_goal = (grip_pos - elb_w).normalized()
                        local_goal = (inv_rot @ w_goal).normalized()
                        rot = (child.head - b.head).rotation_difference(local_goal)
                        fixed = rot.to_matrix().to_4x4() @ m
                        fixed.translation = m.translation
                        b.matrix = fixed
                        bpy.context.view_layer.update()
                    # Enlarged commanding foreground gloved grip (scale=1.18 matching storyboard prominence!) wrapping cleanly around armrest hand controller!
                    hb_sc = arm.pose.bones[f"{side}_Hand"]
                    hb_sc.scale = (1.18, 1.18, 1.18)
                    hm = hb_sc.matrix.copy()
                    hrot = hm @ Matrix.Rotation(math.radians(78.0), 4, "Y")
                    hrot.translation = hm.translation
                    hb_sc.matrix = hrot
                    bpy.context.view_layer.update()
                    for digit in ("Thumb", "Index", "Mid", "Ring", "Pinky"):
                        angs = (48.0, 56.0, 44.0) if digit == "Thumb" else (82.0, 92.0, 74.0)
                        for seg, ang in enumerate(angs, 1):
                            bname = f"{side}_{digit}{seg}"
                            if bname in arm.pose.bones:
                                fb = arm.pose.bones[bname]
                                fm = fb.matrix.copy()
                                bent = fm @ Matrix.Rotation(math.radians(ang), 4, "Z")
                                bent.translation = fm.translation
                                fb.matrix = bent
                                bpy.context.view_layer.update()
                    hand_head = arm.matrix_world @ arm.pose.bones[f"{side}_Hand"].head
                    hand_tail = arm.matrix_world @ arm.pose.bones[f"{side}_Hand"].tail
                    # Clean weathered NASA white corrugated wrist sleeve + slim metallic lock ring covering the Tripo model's flat black cuff block!
                    w_dir = (hand_tail - hand_head).normalized()
                    mat_glove_wht = make_pbr_mat("Cabin_GloveFingerWhite", (0.82, 0.82, 0.80), roughness=0.68, metallic=0.06, noise_scale=36.0, noise_amp=0.22, bump_strength=0.28)
                    mat_glove_pad = make_pbr_mat("Cabin_GloveRibPad", (0.32, 0.34, 0.36), roughness=0.62, metallic=0.20, noise_scale=42.0, noise_amp=0.24, bump_strength=0.30)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.048, depth=0.075, location=hand_head - w_dir * 0.025)
                    wcuff = bpy.context.active_object
                    wcuff.rotation_mode = "QUATERNION"
                    wcuff.rotation_quaternion = w_dir.to_track_quat("Z", "Y")
                    set_smooth_shading(wcuff, True)
                    wcuff.data.materials.append(mat_glove_wht)
                    bpy.ops.mesh.primitive_torus_add(major_segments=28, minor_segments=10, major_radius=0.049, minor_radius=0.008, location=hand_head + w_dir * 0.012)
                    wlock = bpy.context.active_object
                    wlock.rotation_mode = "QUATERNION"
                    wlock.rotation_quaternion = w_dir.to_track_quat("Z", "Y")
                    set_smooth_shading(wlock, True)
                    wlock.data.materials.append(mat_win_rivet)
                    palm_w = hand_tail + Vector((0.012, 0.016, -0.008))
                    mat_grip_knurl = make_pbr_mat("Cabin_StickGrip", (0.06, 0.065, 0.075), roughness=0.38, metallic=0.78, noise_scale=38.0, noise_amp=0.22, bump_strength=0.28)
                    mat_grip_red = make_pbr_mat("Cabin_StickTrigger", (0.68, 0.06, 0.04), roughness=0.32, metallic=0.25)
                    # Contoured slim Apollo rotational hand controller seated naturally inside the REAL 4K Tripo rigged glove palm (ZERO fake sausage tube fingers!)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.019, depth=0.14, location=(palm_w.x, palm_w.y, palm_w.z - 0.004))
                    st_grip = bpy.context.active_object
                    st_grip.rotation_euler = (math.radians(-6.0), math.radians(8.0), 0.0)
                    set_smooth_shading(st_grip, True)
                    st_grip.data.materials.append(mat_grip_knurl)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.022, depth=0.020, location=(palm_w.x + 0.008, palm_w.y + 0.006, palm_w.z + 0.066))
                    st_head = bpy.context.active_object
                    st_head.rotation_euler = (math.radians(-6.0), math.radians(8.0), 0.0)
                    set_smooth_shading(st_head, True)
                    st_head.data.materials.append(mat_win_rivet)
                    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.009, depth=0.012, location=(palm_w.x + 0.010, palm_w.y + 0.007, palm_w.z + 0.079))
                    st_btn = bpy.context.active_object
                    st_btn.data.materials.append(mat_grip_red)
                    # Lower articulated shaft + accordion rubber gimbal boot bolted solidly into right console!
                    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.015, depth=0.20, location=(palm_w.x - 0.008, palm_w.y - 0.006, palm_w.z - 0.13))
                    st_shaft = bpy.context.active_object
                    st_shaft.data.materials.append(mat_rib)
                    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.072, radius2=0.028, depth=0.10, location=(palm_w.x - 0.008, palm_w.y - 0.006, palm_w.z - 0.22))
                    st_boot = bpy.context.active_object
                    st_boot.data.materials.append(mat_grip_knurl)
                    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(palm_w.x - 0.008, palm_w.y - 0.006, palm_w.z - 0.30))
                    st_box = bpy.context.active_object
                    st_box.scale = (0.18, 0.18, 0.12)
                    st_box.data.materials.append(mat_win_alu)
                    grip_pos = palm_w
                else:
                    # Female left arm resting cleanly down; male right hand reaching forward to actively grip his bolted side-console stick (ZERO floating hand above thigh!)
                    if k == 0:
                        w_goals = (("Upperarm", Vector((-0.30, -0.10, -0.95))), ("Forearm", Vector((-0.10, -0.25, -0.95))))
                    elif side == "R":
                        w_goals = (("Upperarm", Vector((0.46, -0.26, -0.78))), ("Forearm", Vector((0.88, -0.22, -0.28))))
                    else:
                        w_goals = (("Upperarm", Vector((0.28, 0.14, -0.90))), ("Forearm", Vector((0.76, 0.10, -0.34))))
                    for bone, w_goal in w_goals:
                        b = arm.pose.bones[f"{side}_{bone}"]
                        m = b.matrix.copy()
                        child = arm.pose.bones[f"{side}_{'Forearm' if bone == 'Upperarm' else 'Hand'}"]
                        local_goal = (inv_rot @ w_goal).normalized()
                        rot = (child.head - b.head).rotation_difference(local_goal)
                        fixed = rot.to_matrix().to_4x4() @ m
                        fixed.translation = m.translation
                        b.matrix = fixed
                        bpy.context.view_layer.update()
                    if k == 1 and side == "R":
                        # Curl male astronaut's right fingers naturally around his bolted side-console controller!
                        for digit in ("Thumb", "Index", "Mid", "Ring", "Pinky"):
                            angs = (38.0, 44.0, 32.0) if digit == "Thumb" else (68.0, 76.0, 62.0)
                            for seg, ang in enumerate(angs, 1):
                                bname = f"R_{digit}{seg}"
                                if bname in arm.pose.bones:
                                    fb = arm.pose.bones[bname]
                                    fm = fb.matrix.copy()
                                    bent = fm @ Matrix.Rotation(math.radians(ang), 4, "Z")
                                    bent.translation = fm.translation
                                    fb.matrix = bent
                                    bpy.context.view_layer.update()
                        m_hand_w = arm.matrix_world @ arm.pose.bones["R_Hand"].tail
                        bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=0.022, depth=0.22, location=(m_hand_w.x + 0.015, m_hand_w.y + 0.015, m_hand_w.z - 0.06))
                        m_stick = bpy.context.active_object
                        m_stick.data.materials.append(mat_rib)
                        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(m_hand_w.x + 0.015, m_hand_w.y + 0.015, m_hand_w.z - 0.19))
                        m_sbox = bpy.context.active_object
                        m_sbox.scale = (0.14, 0.14, 0.10)
                        m_sbox.data.materials.append(mat_win_alu)

    # Storyboard dramatic warm firelight flooding cockpit from window (160W warm amber) + subtle cool shadow fill!
    make_aimed_light("Cabin_WindowKey", "AREA", (0.68, -0.06, 1.50), (-0.28, 0.05, 1.24), 160.0, (1.0, 0.38, 0.05), size=0.38)
    make_aimed_light("Cabin_WindowRim", "SPOT", (0.66, -0.08, 1.56), (-0.30, 0.02, 1.38), 105.0, (1.0, 0.50, 0.10), spot_deg=48.0, size=0.14)
    make_light("Cabin_RightConsoleBounce", "POINT", (0.64, -0.22, 1.04), (0, 0, 0), 9.0, (1.0, 0.48, 0.12), size=0.45)
    l_amb = make_light("Cabin_OverheadAmbient", "AREA", (-0.15, -0.05, 1.76), (160.0, 0.0, 0.0), 30.0, (0.40, 0.68, 1.0), size=1.45)
    l_amb.visible_glossy = False
    l_fill = make_light("Cabin_KeyFill", "AREA", (-0.86, -0.96, 1.32), (-68.0, 0.0, 145.0), 42.0, (0.42, 0.68, 1.0), size=1.10)
    l_fill.visible_glossy = False
    # Soft cool steel-blue bulkhead fill illuminating switchgear & pipes right between the two astronauts (ZERO central black void!)
    l_mid = make_aimed_light("Cabin_MidBulkheadFill", "AREA", (0.02, -0.10, 1.48), (0.08, 0.94, 1.36), 22.0, (0.42, 0.68, 1.0), size=0.85)
    l_mid.visible_glossy = False

    marks = {
        "female_visor": (visor_centers[0] - Vector((0.0, 0.0, 0.08))) if len(visor_centers) > 0 else Vector((-0.28, -0.04, 1.30)),
        "male_visor": visor_centers[1] if len(visor_centers) > 1 else Vector((0.20, 0.48, 1.38)),
        "grip": grip_pos,
        "flash": win_center,
    }
    # Low over-the-shoulder 22mm storyboard camera (commanding foreground gloved grip + seated 2nd astronaut + blazing cockpit window!)
    eye = Vector((-0.34, -1.20, 1.14))
    return eye, marks, 4.0


# ---------------------------------------------------------------------------
# CUT 02: TRENCH (f100, 20mm) — Vivid Kerosene-LOX 5x F-1 Fire + Red Clamp + Engulfing Deluge Steam
# ---------------------------------------------------------------------------
def build_cut02_trench(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # Crisp daylight cobalt-blue upper-left sky contrasting blazing golden-orange launch fire (matching storyboard color split!)
    set_gradient_world(
        scene,
        zenith=(0.12, 0.32, 0.72),
        mid=(0.38, 0.48, 0.62),
        horizon=(0.86, 0.46, 0.18),
        strength=0.90,
        horizon_z=-0.02,
        mid_z=0.18,
        zenith_z=0.52,
    )
    # High-contrast cinema exposure (-0.68) for blazing orange-core fire vs dark gunmetal F-1 bells & blue sky!
    scene.view_settings.exposure = -0.68
    setup_cinematic_compositor(scene, glare_threshold=3.6, glare_mix=-0.50, glare_size=6, add_streaks=False, vignette_strength=0.0, lens_distort=-0.06, lens_dispersion=0.003)

    # Cut 2 close-up: hyper-detailed Tripo 4K 5x F-1 engine cluster (dark weathered metallic gunmetal!) + crisp S-IC thrust structure!
    lib.place("rocket_engines_f1", 7.6, (0.0, 0.0, 0.0), tint_rgb=(0.14, 0.13, 0.12), tint_strength=0.62)
    mat_heatshield = make_pbr_mat("Trench_Heatshield", (0.14, 0.13, 0.12), roughness=0.44, metallic=0.82, noise_scale=2.2, noise_amp=0.38, bump_strength=0.42)
    mat_pipe_ti = make_pbr_mat("Trench_ThrustPipes", (0.26, 0.24, 0.22), roughness=0.34, metallic=0.90, noise_scale=3.0, noise_amp=0.22, bump_strength=0.24)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=6.8, depth=1.8, location=(0.0, 0.0, 5.1))
    bpy.context.active_object.data.materials.append(mat_heatshield)
    # Machined circumferential S-IC thrust-ring flange + bolted hold-down lug pad contacting red clamp!
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=14, major_radius=6.6, minor_radius=0.28, location=(0.0, 0.0, 4.15))
    bpy.context.active_object.data.materials.append(mat_pipe_ti)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-5.4, -2.2, 3.65))
    lug_pad = bpy.context.active_object
    lug_pad.scale = (2.4, 1.8, 1.4)
    lug_pad.rotation_euler = (0.0, 0.0, math.radians(24.0))
    lug_pad.data.materials.append(mat_pipe_ti)
    # Detailed weathered metallic thermal baffle plate with radial I-beam ribs, concentric stiffener rings & propellant manifold pipes (ZERO smooth bulbous cones!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.6, depth=0.35, location=(0.0, 0.0, 3.85))
    bpy.context.active_object.data.materials.append(mat_heatshield)
    for rib_i in range(8):
        ra = rib_i * (math.pi / 4.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(math.cos(ra) * 2.8, math.sin(ra) * 2.8, 3.65))
        hrib = bpy.context.active_object
        hrib.scale = (5.4, 0.28, 0.34)
        hrib.rotation_euler = (0.0, 0.0, ra)
        hrib.data.materials.append(mat_pipe_ti)
    for ring_r in (2.4, 4.4):
        bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, major_radius=ring_r, minor_radius=0.16, location=(0.0, 0.0, 3.62))
        bpy.context.active_object.data.materials.append(mat_pipe_ti)
    for p_i in range(8):
        pa = math.radians(p_i * 45.0 + 22.5)
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.16, depth=3.8, location=(math.cos(pa) * 3.8, math.sin(pa) * 3.8, 3.45))
        fpipe = bpy.context.active_object
        fpipe.rotation_euler = (0.0, math.radians(78.0), pa)
        fpipe.data.materials.append(mat_pipe_ti)

    # HIGH-DETAIL WET SCORCHED CONCRETE FLAME TRENCH FLOOR (clearly visible in lower frame with expansion joints, wet puddles & blast rails!)
    mat_trench_floor = bpy.data.materials.new("Trench_WetConcreteFloor")
    mat_trench_floor.use_nodes = True
    tfnt = mat_trench_floor.node_tree
    tfbsdf = tfnt.nodes["Principled BSDF"]
    tfbsdf.inputs["Metallic"].default_value = 0.10
    tfg = tfnt.nodes.new("ShaderNodeNewGeometry")
    tfbrk = tfnt.nodes.new("ShaderNodeTexBrick")
    tfbrk.offset = 0.0
    tfbrk.inputs["Scale"].default_value = 0.42
    tfbrk.inputs["Mortar Size"].default_value = 0.025
    tfbrk.inputs["Color1"].default_value = (0.09, 0.085, 0.08, 1.0)
    tfbrk.inputs["Color2"].default_value = (0.055, 0.052, 0.048, 1.0)
    tfbrk.inputs["Mortar"].default_value = (0.018, 0.016, 0.015, 1.0)
    tfnt.links.new(tfg.outputs["Position"], tfbrk.inputs["Vector"])
    tfn = tfnt.nodes.new("ShaderNodeTexNoise")
    tfn.inputs["Scale"].default_value = 0.65
    tfn.inputs["Detail"].default_value = 12.0
    tfn.inputs["Roughness"].default_value = 0.68
    tfnt.links.new(tfg.outputs["Position"], tfn.inputs["Vector"])
    tfmix = tfnt.nodes.new("ShaderNodeMix")
    tfmix.data_type = "RGBA"
    tfmix.blend_type = "MULTIPLY"
    tfmix.inputs[0].default_value = 0.55
    tfnt.links.new(tfbrk.outputs["Color"], tfmix.inputs[6])
    tfnt.links.new(tfn.outputs["Color"], tfmix.inputs[7])
    tfnt.links.new(tfmix.outputs[2], tfbsdf.inputs["Base Color"])
    # Wet water-deluge puddles catching blazing orange specular firelight reflections (Roughness 0.06..0.72!)
    tfrmap = tfnt.nodes.new("ShaderNodeMapRange")
    tfrmap.clamp = True
    tfrmap.inputs["From Min"].default_value = 0.36
    tfrmap.inputs["From Max"].default_value = 0.62
    tfrmap.inputs["To Min"].default_value = 0.06
    tfrmap.inputs["To Max"].default_value = 0.72
    tfnt.links.new(tfn.outputs["Fac"], tfrmap.inputs["Value"])
    tfnt.links.new(tfrmap.outputs["Result"], tfbsdf.inputs["Roughness"])
    tfbmp = tfnt.nodes.new("ShaderNodeBump")
    tfbmp.inputs["Strength"].default_value = 0.55
    tfbmp.inputs["Distance"].default_value = 0.14
    tfnt.links.new(tfn.outputs["Fac"], tfbmp.inputs["Height"])
    tfnt.links.new(tfbmp.outputs["Normal"], tfbsdf.inputs["Normal"])

    mat_soot = make_pbr_mat("Trench_Soot", (0.055, 0.050, 0.048), roughness=0.52, metallic=0.14, noise_scale=0.85, noise_amp=0.45, bump_strength=0.65, use_world_pos=True)
    mat_steel = make_pbr_mat("Trench_Steel", (0.14, 0.13, 0.12), roughness=0.46, metallic=0.82, noise_scale=1.2, noise_amp=0.35, bump_strength=0.38, use_world_pos=True)

    # Wet scorched concrete flame trench floor (z=-6.2) with blast rails (NO flat straight curb bar across bottom edge — engulfed in churning smoke/dust!)
    bpy.ops.mesh.primitive_plane_add(size=100.0, location=(0.0, 0.0, -6.2))
    trench_floor = bpy.context.active_object
    trench_floor.name = "Trench_ConcreteFloor"
    trench_floor.data.materials.append(mat_trench_floor)
    for rx_rail in (-4.8, -1.6, 1.6, 4.8):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx_rail, -2.5, -6.08))
        rail = bpy.context.active_object
        rail.scale = (0.36, 18.0, 0.24)
        rail.data.materials.append(mat_steel)

    # Grounded concrete+steel trench piers & blast walls
    for sx in (-1.0, 1.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 14.5, 0.5, -5.2))
        pier = bpy.context.active_object
        pier.scale = (10.0, 22.0, 6.2)
        pier.data.materials.append(mat_soot)
        for pz in (-2.8, -4.6, -6.4):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.28, depth=20.0, location=(sx * 9.3, 0.0, pz))
            pipe = bpy.context.active_object
            pipe.rotation_euler = (math.radians(90.0), 0.0, 0.0)
            pipe.data.materials.append(mat_steel)

    # DEAD-LEVEL grounded NASA rusty-red hold-down clamp solidly bolted onto concrete+steel anchor pier + explicit red steel upper jaw contacting S-IC lug (ZERO floating base!)
    lib.place("hold_down_clamp", 8.8, (-7.2, -3.0, -3.5), (0.0, 0.0, 22.0), tint_rgb=(0.86, 0.10, 0.04), tint_strength=0.90)
    mat_clamp_red = make_pbr_mat("Trench_ClampJawRed", (0.58, 0.09, 0.04), roughness=0.48, metallic=0.68, noise_scale=2.0, noise_amp=0.28, bump_strength=0.25)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-6.0, -2.5, 3.55))
    clamp_jaw = bpy.context.active_object
    clamp_jaw.scale = (2.6, 1.3, 1.1)
    clamp_jaw.rotation_euler = (0.0, math.radians(-18.0), math.radians(22.0))
    clamp_jaw.data.materials.append(mat_clamp_red)
    # Solid beveled dark-soot reinforced-concrete launch pier under red hold-down clamp (ZERO floating white L-bars!)
    mat_pier_dark = make_pbr_mat("Trench_DarkScorchedPier", (0.036, 0.034, 0.032), roughness=0.86, metallic=0.14, noise_scale=0.85, noise_amp=0.58, bump_strength=0.88, use_world_pos=True)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-7.8, -3.2, -5.2))
    clamp_base = bpy.context.active_object
    clamp_base.scale = (6.8, 6.2, 4.0)
    bev_cb = clamp_base.modifiers.new("Bevel", "BEVEL")
    bev_cb.width = 0.20
    bev_cb.segments = 3
    clamp_base.data.materials.append(mat_pier_dark)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-7.5, -3.1, -3.2))
    clamp_plate = bpy.context.active_object
    clamp_plate.scale = (5.6, 5.2, 0.65)
    clamp_plate.data.materials.append(mat_pier_dark)

    lib.place("tail_service_mast", 12.6, (7.4, -3.6, -5.0), (0.0, 0.0, -162.0), tint_rgb=(0.18, 0.17, 0.16), tint_strength=0.65)
    lib.place("water_deluge_manifold", 2.8, (-6.6, 1.5, -6.8), (0.0, 0.0, -15.0))
    lib.place("water_deluge_manifold", 2.8, (6.6, 1.5, -6.8), (0.0, 0.0, -165.0))

    # REAL BLENDER 4.5 MANTAFLOW PHYSICAL FLUID FIRE + SMOKE SIMULATION (5 F-1 emitters slamming into wet concrete floor!)
    import tempfile
    manta_cache = tempfile.mkdtemp(prefix="s05_manta_trench_")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, -3.6))
    dom = bpy.context.active_object
    dom.name = "Trench_MantaflowDomain"
    dom.scale = (18.0, 14.0, 9.2)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m_dom = dom.modifiers.new("FluidDomain", "FLUID")
    m_dom.fluid_type = "DOMAIN"
    ds = m_dom.domain_settings
    ds.domain_type = "GAS"
    ds.resolution_max = 112
    ds.use_adaptive_domain = False
    ds.use_noise = True
    ds.noise_scale = 2
    ds.noise_strength = 2.0
    ds.vorticity = 1.8
    ds.burning_rate = 0.42
    ds.flame_smoke = 1.85
    ds.flame_vorticity = 1.6
    ds.flame_max_temp = 4.0
    ds.flame_smoke_color = (0.52, 0.46, 0.40)
    ds.cache_directory = manta_cache
    ds.cache_type = "MODULAR"
    ds.cache_data_format = "OPENVDB"
    # Step B は点火からカット末までを連続してベイクする。
    ds.cache_frame_start, ds.cache_frame_end = shot.get("fluid_range", (78, 101))
    ds.cache_frame_offset = 0

    # Wet concrete trench floor collider so Mantaflow fire & steam physically splash OUTWARD across the floor!
    m_col = trench_floor.modifiers.new("FluidFloorCollider", "FLUID")
    m_col.fluid_type = "EFFECTOR"
    m_col.effector_settings.effector_type = "COLLISION"
    m_col.effector_settings.surface_distance = 0.15

    # 5 F-1 Nozzle-Anchored Kerosene-LOX Flame Plumes + Deep Recessed Interior Bell Glow (NO flat white LED discs!)
    bell_offsets = [(0.0, 0.0), (2.25, 2.25), (-2.25, 2.25), (2.25, -2.25), (-2.25, -2.25)]
    for i, (bx, by) in enumerate(bell_offsets):
        # Deep recessed subtle amber glow INSIDE hollow F-1 bell (preserves dark interior nozzle wall shading!)
        make_light(f"F1_BellChamberGlow_{i}", "POINT", (bx, by, 1.75), (0, 0, 0), 750.0, (1.0, 0.26, 0.02), size=0.24, visible_volume=False)

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.96, depth=0.65, location=(bx, by, 0.45))
        em_obj = bpy.context.active_object
        em_obj.name = f"F1_MantaflowFlow_{i}"
        em_obj.hide_render = True
        m_fl = em_obj.modifiers.new("FluidFlow", "FLUID")
        m_fl.fluid_type = "FLOW"
        fs = m_fl.flow_settings
        fs.flow_type = "BOTH"
        fs.flow_behavior = "INFLOW"
        fs.fuel_amount = 4.2
        fs.smoke_color = (0.48, 0.42, 0.38)
        fs.temperature = 3.2
        fs.use_initial_velocity = True
        fs.velocity_coord = (0.0, 0.0, -26.0)

        # Authentic F-1 fuel-rich dark boundary collar immediately under nozzle exit (dark smoky crimson-amber -> golden-orange core!)
        mat_f1_rich = make_continuous_plume_mat(
            f"F1_FuelRichLayer_{i}",
            density=3.8,
            color=(0.14, 0.05, 0.02),
            noise_scale=2.4,
            anisotropy=0.45,
            fire_length_z=0.55,
            fire_strength=3.2,
            is_fire_only=False,
            shadow_density_mult=0.45,
            taper_ratio=0.88,
        )
        bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=1.18, radius2=0.92, depth=1.35, location=(bx, by, -0.35))
        rich_c = bpy.context.active_object
        rich_c.data.materials.append(mat_f1_rich)

        # Controlled rich golden-orange kerosene-LOX flame columns (ZERO white blowout -> preserves flame turbulence & foreground concrete trench floor!)
        n_var = (2.85, 3.35, 3.85, 3.05, 3.55)[i]
        r_var = (1.06, 1.02, 1.12, 1.04, 1.08)[i]
        build_cinema_ignition_plume(
            f"F1_CoreHot_{i}",
            loc=(bx, by, -1.25 - (i % 2) * 0.10),
            radius_bottom=r_var,
            radius_top=0.66,
            depth=3.4 + (i % 3) * 0.22,
            core_strength=24.0 if i == 2 else (18.0 + (i % 2) * 3.0),
            outer_strength=24.0 if i == 2 else 20.0,
            noise_scale=n_var,
            spark_count=0,
            spark_radius=0.0,
        )
        build_cinema_ignition_plume(
            f"F1_Plume_{i}",
            loc=(bx, by, -3.55),
            radius_bottom=1.95 + (i % 2) * 0.16,
            radius_top=0.80,
            depth=5.8,
            core_strength=14.0 if i == 2 else 11.0,
            outer_strength=18.0,
            noise_scale=n_var * 1.35,
            spark_count=0,
            spark_radius=0.0,
        )

    # Controlled vivid orange-gold floor-deflector impact fireball (reveals wet scorched concrete trench floor & blast rails!)
    build_cinema_ignition_plume(
        "Trench_FloorImpactSplash",
        loc=(0.0, 0.2, -5.35),
        radius_bottom=6.4,
        radius_top=2.6,
        depth=2.4,
        core_strength=16.0,
        outer_strength=14.0,
        noise_scale=1.95,
        spark_count=0,
        spark_radius=0.0,
    )

    # CRISP BRIGHT ORANGE EMBER STREAKS & SPARKS SPRAYING VIOLENTLY OUTWARD FROM FLAME DEFLECTOR (280 fine glowing streaks!)
    mat_trench_spark = make_emissive_mat("Trench_TinyEmber", (1.0, 0.38, 0.02), 45.0)
    mat_trench_spark_hot = make_emissive_mat("Trench_HotEmber", (1.0, 0.68, 0.12), 62.0)
    rng_sp = random.Random(2026)
    for si in range(360):
        ang = rng_sp.uniform(0.0, 2.0 * math.pi)
        rad = rng_sp.uniform(0.7, 7.2)
        sx = math.cos(ang) * rad
        sy = math.sin(ang) * rad * 0.65 - 0.5
        sz = rng_sp.uniform(-5.95, -1.2)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(sx, sy, sz))
        sp = bpy.context.active_object
        sr = rng_sp.uniform(0.010, 0.026)
        sp.scale = (sr, sr, sr * rng_sp.uniform(6.0, 13.0))
        out_vec = Vector((sx * 1.15, sy + 0.5, (sz + 6.2) * 0.85 + rng_sp.uniform(-0.3, 0.5))).normalized()
        sp.rotation_mode = "QUATERNION"
        sp.rotation_quaternion = out_vec.to_track_quat("Z", "Y")
        sp.visible_shadow = False
        sp.data.materials.append(mat_trench_spark_hot if si % 3 == 0 else mat_trench_spark)

    # High-contrast granular churning cumulus steam/dust billows (lower foreground density -> wet concrete trench floor & blast rails clearly readable!)
    mat_trench_dust = make_continuous_cloud_deck_mat(
        "Trench_SandDustCloud",
        density=3.8,
        color=(0.76, 0.66, 0.56),
        noise_scale=1.85,
        coverage_min=0.49,
        coverage_max=0.56,
        anisotropy=0.52,
        shadow_density_mult=0.58,
    )
    # Foreground & midground sculpted billowing dust/steam clouds for dramatic multi-layer depth!
    for d_loc, d_sc in [
        ((-4.6, -5.8, -4.6), (5.8, 4.2, 3.6)),
        ((4.6, -5.8, -4.6), (5.8, 4.2, 3.6)),
        ((-5.2, -1.8, -4.4), (7.2, 6.2, 4.4)),
        ((5.2, -1.8, -4.4), (7.2, 6.2, 4.4)),
        ((0.0, -4.6, -5.2), (12.5, 4.4, 2.8)),
        ((-6.6, 2.2, -1.8), (8.4, 7.2, 6.2)),
        ((6.6, 2.2, -1.8), (8.4, 7.2, 6.2)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=d_loc)
        dst = bpy.context.active_object
        dst.scale = d_sc
        dst.data.materials.append(mat_trench_dust)

    mat_trench_billow = make_continuous_cloud_deck_mat(
        "Trench_FloorBillowSteam",
        density=3.4,
        color=(0.58, 0.50, 0.44),
        noise_scale=0.36,
        coverage_min=0.40,
        coverage_max=0.56,
        anisotropy=0.62,
        shadow_density_mult=0.34,
    )
    for b_loc, b_sc in [
        ((-7.5, 4.5, -1.0), (14.0, 10.0, 12.0)),
        ((7.5, 4.5, -1.0), (14.0, 10.0, 12.0)),
        ((0.0, 10.0, 0.5), (26.0, 10.0, 14.0)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=b_loc)
        blw = bpy.context.active_object
        blw.scale = b_sc
        blw.data.materials.append(mat_trench_billow)

    # Bake frames 78..101 directly so frame 100 IS frame 100 (zero cache_frame_offset sign ambiguity!)
    saved_frame = scene.frame_current
    scene.frame_start, scene.frame_end = ds.cache_frame_start, ds.cache_frame_end
    bpy.context.view_layer.objects.active = dom
    dom.select_set(True)
    bpy.ops.fluid.bake_data()
    bpy.ops.fluid.bake_noise()
    scene.frame_set(saved_frame)

    # REALFIRE MANTAFLOW SHADER: Physical Principled Volume reading 'density', 'temperature' (Blackbody) + 'flame' (kerosene-LOX ramp)
    mat_manta = bpy.data.materials.new("Mat_TrenchRealFire")
    mat_manta.use_nodes = True
    mnt = mat_manta.node_tree
    mnt.nodes.clear()
    mout = mnt.nodes.new("ShaderNodeOutputMaterial")
    mpv = mnt.nodes.new("ShaderNodeVolumePrincipled")
    mpv.inputs["Color"].default_value = (0.68, 0.62, 0.56, 1.0)
    mpv.inputs["Anisotropy"].default_value = 0.65
    mpv.inputs["Blackbody Intensity"].default_value = 2.8
    mpv.inputs["Blackbody Tint"].default_value = (1.0, 0.80, 0.50, 1.0)
    mpv.inputs["Temperature"].default_value = 2200.0
    mpv.inputs["Temperature Attribute"].default_value = "temperature"
    attr_d = mnt.nodes.new("ShaderNodeAttribute")
    attr_d.attribute_name = "density"
    d_mul = mnt.nodes.new("ShaderNodeMath")
    d_mul.operation = "MULTIPLY"
    d_mul.inputs[1].default_value = 4.6
    mnt.links.new(attr_d.outputs["Fac"], d_mul.inputs[0])
    mnt.links.new(d_mul.outputs["Value"], mpv.inputs["Density"])
    attr_f = mnt.nodes.new("ShaderNodeAttribute")
    attr_f.attribute_name = "flame"
    f_ramp = mnt.nodes.new("ShaderNodeValToRGB")
    f_ramp.color_ramp.elements[0].position = 0.06
    f_ramp.color_ramp.elements[0].color = (0.85, 0.14, 0.005, 1.0)
    f_ramp.color_ramp.elements[1].position = 0.88
    f_ramp.color_ramp.elements[1].color = (1.0, 0.94, 0.72, 1.0)
    fe_m = f_ramp.color_ramp.elements.new(0.42)
    fe_m.color = (1.0, 0.46, 0.03, 1.0)
    mnt.links.new(attr_f.outputs["Fac"], f_ramp.inputs["Fac"])
    mnt.links.new(f_ramp.outputs["Color"], mpv.inputs["Emission Color"])
    f_pow = mnt.nodes.new("ShaderNodeMath")
    f_pow.operation = "POWER"
    f_pow.inputs[1].default_value = 1.4
    mnt.links.new(attr_f.outputs["Fac"], f_pow.inputs[0])
    f_mul = mnt.nodes.new("ShaderNodeMath")
    f_mul.operation = "MULTIPLY"
    f_mul.inputs[1].default_value = 14.0
    mnt.links.new(f_pow.outputs["Value"], f_mul.inputs[0])
    mnt.links.new(f_mul.outputs["Value"], mpv.inputs["Emission Strength"])
    mnt.links.new(mpv.outputs["Volume"], mout.inputs["Volume"])
    dom.data.materials.append(mat_manta)

    # Very light background steam haze (density=0.08 -> crisp turbulent smoke billows stand out clearly, NO flat uniform orange fog!)
    mat_steam_bg = make_continuous_cloud_deck_mat(
        "Trench_BgSteam",
        density=0.08,
        color=(0.88, 0.76, 0.64),
        noise_scale=0.42,
        coverage_min=0.48,
        coverage_max=0.60,
        anisotropy=0.65,
        shadow_density_mult=0.14,
    )
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-5.0, 14.0, -1.0))
    bg_steam = bpy.context.active_object
    bg_steam.scale = (34.0, 14.0, 16.0)
    bg_steam.data.materials.append(mat_steam_bg)

    # Physical firelight (illuminating wet concrete floor, F-1 bells & overhead metallic S-IC thrust structure with crisp detail!)
    make_light("Trench_BellBounce", "AREA", (0.0, 0.0, -3.5), (180.0, 0.0, 0.0), 11500.0, (1.0, 0.48, 0.10), size=5.5, visible_volume=False)
    make_aimed_light("Trench_ThrustStructBounce", "AREA", (0.0, -4.5, -1.0), (0.0, 0.0, 4.2), 9500.0, (1.0, 0.52, 0.14), size=4.5, visible_volume=False)
    make_light("Trench_FireCore", "POINT", (0.0, 0.2, -4.6), (0, 0, 0), 12000.0, (1.0, 0.44, 0.06), size=0.6, visible_volume=True)
    make_light("Trench_FireFloor", "AREA", (0.0, -1.2, -5.6), (180.0, 0.0, 0.0), 3200.0, (1.0, 0.42, 0.06), size=7.5, visible_volume=False)
    make_light("Trench_Sun", "SUN", (25.0, -30.0, 40.0), (58.0, 0.0, 35.0), 0.75, (1.0, 0.84, 0.66), angle_deg=2.0)

    marks = {
        "bell_center": Vector((0.0, 0.0, 0.8)),
        "clamp": Vector((-6.5, -3.4, 0.8)),
        "mast": Vector((6.6, -3.4, -1.0)),
    }
    eye = Vector((0.0, -12.4, -3.4))
    return eye, marks, 0.0


# ---------------------------------------------------------------------------
# CUT 03: TOWER (f157, 24mm) — Precision Saturn V + Umbilical Arms + Grounded Pad + Billowing Steam + Coastal Horizon
# ---------------------------------------------------------------------------
def build_cut03_tower(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # Delicate low-saturation multi-stop painterly dawn sky gradient matching storyboard (NO harsh primary blue/orange!)
    world = bpy.data.worlds.new("S05_TowerDawnWorld")
    scene.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.92
    wtc = wnt.nodes.new("ShaderNodeTexCoord")
    wsep = wnt.nodes.new("ShaderNodeSeparateXYZ")
    wnt.links.new(wtc.outputs["Generated"], wsep.inputs["Vector"])
    wmr = wnt.nodes.new("ShaderNodeMapRange")
    wmr.clamp = True
    wmr.inputs["From Min"].default_value = -0.04
    wmr.inputs["From Max"].default_value = 0.42
    wnt.links.new(wsep.outputs["Z"], wmr.inputs["Value"])
    wramp = wnt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.interpolation = "B_SPLINE"
    wramp.color_ramp.elements[0].position = 0.0
    wramp.color_ramp.elements[0].color = (0.92, 0.48, 0.20, 1.0)     # Rich warm golden-peach dawn horizon band
    wramp.color_ramp.elements[1].position = 1.0
    wramp.color_ramp.elements[1].color = (0.018, 0.035, 0.080, 1.0)  # Deep twilight indigo zenith
    we1 = wramp.color_ramp.elements.new(0.16)
    we1.color = (0.44, 0.28, 0.24, 1.0)                              # Warm rose-apricot dawn mist transition
    we2 = wramp.color_ramp.elements.new(0.42)
    we2.color = (0.075, 0.11, 0.19, 1.0)                             # Soft steel periwinkle upper sky
    wnt.links.new(wmr.outputs["Result"], wramp.inputs["Fac"])
    # Split Camera Sky (0.92) vs Diffuse Ambient (0.14) via LightPath.IsCameraRay -> rocket is DARK in shadow, lit ONLY by spotlights & fire!
    wlp = wnt.nodes.new("ShaderNodeLightPath")
    wbg_diff = wnt.nodes.new("ShaderNodeBackground")
    wbg_diff.inputs["Strength"].default_value = 0.14
    wmix_s = wnt.nodes.new("ShaderNodeMixShader")
    wnt.links.new(wlp.outputs["Is Camera Ray"], wmix_s.inputs["Fac"])
    wnt.links.new(wramp.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wramp.outputs["Color"], wbg_diff.inputs["Color"])
    wnt.links.new(wbg_diff.outputs["Background"], wmix_s.inputs[1])
    wnt.links.new(wbg.outputs["Background"], wmix_s.inputs[2])
    wnt.links.new(wmix_s.outputs["Shader"], wout.inputs["Surface"])

    setup_cinematic_compositor(scene, glare_threshold=1.9, glare_mix=-0.38, glare_size=8, add_streaks=False, vignette_strength=0.0)

    rocket = place_saturn_v_hero(lib, name="Tower_SaturnV_Precision", total_height=110.6, loc=(0.0, 0.0, 14.0), mode="full")
    # Beefier storyboard Saturn V diameter (1.16x X/Y) so S-IC stage, fins & engine fairings read with commanding monumental scale!
    rocket["root"].scale = (1.16, 1.16, 1.0)

    # VISIBLE GROUND: textured concrete apron + detailed steel Mobile Launcher truss base + umbilical swing arms!
    mat_pad = make_pbr_mat("Pad_Concrete", (0.14, 0.13, 0.12), roughness=0.80, metallic=0.08, noise_scale=0.14, noise_amp=0.45, bump_strength=0.42, use_world_pos=True)
    mat_asphalt = make_pbr_mat("Pad_Asphalt", (0.065, 0.065, 0.070), roughness=0.86, metallic=0.05, noise_scale=0.22, noise_amp=0.42, bump_strength=0.38, use_world_pos=True)
    mat_ground = make_pbr_mat("Coastal_Ground", (0.07, 0.075, 0.06), roughness=0.90, metallic=0.04, noise_scale=0.05, noise_amp=0.42, bump_strength=0.35, use_world_pos=True)
    mat_sea = make_pbr_mat("Dawn_Sea", (0.025, 0.055, 0.095), roughness=0.10, metallic=0.14, noise_scale=0.12, noise_amp=0.14, bump_strength=0.16, use_world_pos=True)
    mat_steel = make_pbr_mat("Pad_Steel", (0.045, 0.048, 0.052), roughness=0.42, metallic=0.86, noise_scale=0.5, noise_amp=0.32, bump_strength=0.28, use_world_pos=True)
    mat_steel_truss = make_pbr_mat("Pad_SteelTruss", (0.10, 0.105, 0.115), roughness=0.40, metallic=0.86, noise_scale=0.6, noise_amp=0.28, bump_strength=0.24, use_world_pos=True)
    mat_arm_red = make_pbr_mat("Tower_ArmRed", (0.22, 0.048, 0.035), roughness=0.64, metallic=0.55, noise_scale=0.6, noise_amp=0.25)

    # PHOTOREALISTIC 4K DUAL-TEXTURE PBR LAUNCHPAD APRON (launchpad_concrete_apron_4k.jpg + launchpad_gravel_shoulder_4k.jpg blended organically!)
    mat_pad_apron = bpy.data.materials.new("Tower_Photo4KLaunchpadGround")
    mat_pad_apron.use_nodes = True
    pant = mat_pad_apron.node_tree
    pabsdf = pant.nodes["Principled BSDF"]
    pabsdf.inputs["Metallic"].default_value = 0.04
    if "Specular IOR Level" in pabsdf.inputs:
        pabsdf.inputs["Specular IOR Level"].default_value = 0.22
    pag = pant.nodes.new("ShaderNodeNewGeometry")

    conc_path = sat_dir / "launchpad_concrete_apron_4k.jpg"
    grav_path = sat_dir / "launchpad_gravel_shoulder_4k.jpg"

    # Macro organic blend mask: concrete apron in center-mid (|X|<34, Y>-132), crushed limestone gravel & coastal grass along foreground & flanks!
    pad_sep = pant.nodes.new("ShaderNodeSeparateXYZ")
    pant.links.new(pag.outputs["Position"], pad_sep.inputs["Vector"])
    pan_macro = pant.nodes.new("ShaderNodeTexNoise")
    pan_macro.inputs["Scale"].default_value = 0.025
    pan_macro.inputs["Detail"].default_value = 8.0
    pan_macro.inputs["Roughness"].default_value = 0.65
    pant.links.new(pag.outputs["Position"], pan_macro.inputs["Vector"])

    if conc_path.is_file() and grav_path.is_file():
        lib.verify("launchpad_concrete_apron_4k.jpg", base_dir=sat_dir)
        lib.verify("launchpad_gravel_shoulder_4k.jpg", base_dir=sat_dir)
        # Sharp 4K concrete slabs (Scale=0.14 + Cubic interpolation -> crisp expansion joints, hairline cracks & scorch streaks clearly readable at grazing angle!)
        map_c = pant.nodes.new("ShaderNodeMapping")
        map_c.inputs["Scale"].default_value = (0.14, 0.14, 1.0)
        pant.links.new(pag.outputs["Position"], map_c.inputs["Vector"])
        tex_c = pant.nodes.new("ShaderNodeTexImage")
        tex_c.image = bpy.data.images.load(str(conc_path), check_existing=True)
        tex_c.interpolation = "Cubic"
        tex_c.extension = "REPEAT"
        pant.links.new(map_c.outputs["Vector"], tex_c.inputs["Vector"])

        # Crisp crushed limestone gravel & coastal scrub shoulders (Scale=0.22 + Cubic)
        map_g = pant.nodes.new("ShaderNodeMapping")
        map_g.inputs["Scale"].default_value = (0.22, 0.22, 1.0)
        pant.links.new(pag.outputs["Position"], map_g.inputs["Vector"])
        tex_g = pant.nodes.new("ShaderNodeTexImage")
        tex_g.image = bpy.data.images.load(str(grav_path), check_existing=True)
        tex_g.interpolation = "Cubic"
        tex_g.extension = "REPEAT"
        pant.links.new(map_g.outputs["Vector"], tex_g.inputs["Vector"])

        # Organic mask blending concrete apron -> foreground & side gravel shoulders
        x_abs = pant.nodes.new("ShaderNodeMath")
        x_abs.operation = "ABSOLUTE"
        pant.links.new(pad_sep.outputs["X"], x_abs.inputs[0])
        x_mr = pant.nodes.new("ShaderNodeMapRange")
        x_mr.clamp = True
        x_mr.inputs["From Min"].default_value = 14.0
        x_mr.inputs["From Max"].default_value = 42.0
        pant.links.new(x_abs.outputs["Value"], x_mr.inputs["Value"])
        y_mr = pant.nodes.new("ShaderNodeMapRange")
        y_mr.clamp = True
        y_mr.inputs["From Min"].default_value = -126.0
        y_mr.inputs["From Max"].default_value = -164.0
        pant.links.new(pad_sep.outputs["Y"], y_mr.inputs["Value"])
        m_xy = pant.nodes.new("ShaderNodeMath")
        m_xy.operation = "MAXIMUM"
        pant.links.new(x_mr.outputs["Result"], m_xy.inputs[0])
        pant.links.new(y_mr.outputs["Result"], m_xy.inputs[1])
        m_pert = pant.nodes.new("ShaderNodeMath")
        m_pert.operation = "ADD"
        pant.links.new(m_xy.outputs["Value"], m_pert.inputs[0])
        m_n_sub = pant.nodes.new("ShaderNodeMath")
        m_n_sub.operation = "SUBTRACT"
        m_n_sub.inputs[1].default_value = 0.5
        pant.links.new(pan_macro.outputs["Fac"], m_n_sub.inputs[0])
        m_n_sc = pant.nodes.new("ShaderNodeMath")
        m_n_sc.operation = "MULTIPLY"
        m_n_sc.inputs[1].default_value = 0.65
        pant.links.new(m_n_sub.outputs["Value"], m_n_sc.inputs[0])
        pant.links.new(m_n_sc.outputs["Value"], m_pert.inputs[1])
        m_clamp = pant.nodes.new("ShaderNodeClamp")
        pant.links.new(m_pert.outputs["Value"], m_clamp.inputs["Value"])

        mix_cg = pant.nodes.new("ShaderNodeMix")
        mix_cg.data_type = "RGBA"
        pant.links.new(m_clamp.outputs["Result"], mix_cg.inputs[0])
        pant.links.new(tex_c.outputs["Color"], mix_cg.inputs[6])
        pant.links.new(tex_g.outputs["Color"], mix_cg.inputs[7])

        # Scorched blast darkening + oil/soot stains + Contact AO (rich weathered contrast, ZERO evenly lit flat tan!)
        scorch_n = pant.nodes.new("ShaderNodeTexNoise")
        scorch_n.inputs["Scale"].default_value = 0.075
        scorch_n.inputs["Detail"].default_value = 12.0
        scorch_n.inputs["Roughness"].default_value = 0.68
        pant.links.new(pag.outputs["Position"], scorch_n.inputs["Vector"])
        scorch_ramp = pant.nodes.new("ShaderNodeValToRGB")
        scorch_ramp.color_ramp.elements[0].position = 0.34
        scorch_ramp.color_ramp.elements[0].color = (0.18, 0.17, 0.18, 1.0)
        scorch_ramp.color_ramp.elements[1].position = 0.64
        scorch_ramp.color_ramp.elements[1].color = (1.0, 0.98, 0.95, 1.0)
        pant.links.new(scorch_n.outputs["Fac"], scorch_ramp.inputs["Fac"])
        mix_scorch = pant.nodes.new("ShaderNodeMix")
        mix_scorch.data_type = "RGBA"
        mix_scorch.blend_type = "MULTIPLY"
        mix_scorch.inputs[0].default_value = 0.88
        pant.links.new(mix_cg.outputs[2], mix_scorch.inputs[6])
        pant.links.new(scorch_ramp.outputs["Color"], mix_scorch.inputs[7])

        # Ground contact Ambient Occlusion so every rock, gravel bank, pipe, barrier & searchlight base is darkly anchored!
        ao_g = pant.nodes.new("ShaderNodeAmbientOcclusion")
        ao_g.samples = 8
        ao_g.inputs["Distance"].default_value = 3.6
        pant.links.new(mix_scorch.outputs[2], ao_g.inputs["Color"])
        mix_ao = pant.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs[0].default_value = 0.85
        pant.links.new(mix_scorch.outputs[2], mix_ao.inputs[6])
        pant.links.new(ao_g.outputs["AO"], mix_ao.inputs[7])

        hsv_g = pant.nodes.new("ShaderNodeHueSaturation")
        hsv_g.inputs["Saturation"].default_value = 0.92
        hsv_g.inputs["Value"].default_value = 0.62
        pant.links.new(mix_ao.outputs[2], hsv_g.inputs["Color"])

        # Crisp mirror-wet deluge puddles (Roughness 0.05) vs rough cracked concrete & dry gravel (Roughness 0.94) + strong crack bump relief!
        rgb2bw = pant.nodes.new("ShaderNodeRGBToBW")
        pant.links.new(mix_cg.outputs[2], rgb2bw.inputs["Color"])
        pud_n = pant.nodes.new("ShaderNodeTexNoise")
        pud_n.inputs["Scale"].default_value = 0.055
        pud_n.inputs["Detail"].default_value = 8.0
        pud_n.inputs["Roughness"].default_value = 0.58
        pant.links.new(pag.outputs["Position"], pud_n.inputs["Vector"])
        pud_mr = pant.nodes.new("ShaderNodeMapRange")
        pud_mr.clamp = True
        pud_mr.inputs["From Min"].default_value = 0.45
        pud_mr.inputs["From Max"].default_value = 0.54
        pud_mr.inputs["To Min"].default_value = 0.05
        pud_mr.inputs["To Max"].default_value = 0.94
        pant.links.new(pud_n.outputs["Fac"], pud_mr.inputs["Value"])
        pant.links.new(pud_mr.outputs["Result"], pabsdf.inputs["Roughness"])
        pabmp = pant.nodes.new("ShaderNodeBump")
        pabmp.inputs["Strength"].default_value = 1.0
        pabmp.inputs["Distance"].default_value = 0.44
        pant.links.new(rgb2bw.outputs["Val"], pabmp.inputs["Height"])
        pant.links.new(pabmp.outputs["Normal"], pabsdf.inputs["Normal"])
        ground_albedo_sock = hsv_g.outputs["Color"]
    else:
        pabsdf.inputs["Roughness"].default_value = 0.94
        ground_albedo_sock = pan_macro.outputs["Color"]

    # Exact seamless horizon blend matching S05_TowerDawnWorld ((0.92, 0.48, 0.20) * 0.92 from Y=65..360 -> ZERO dark horizon trough!)
    pad_fade = pant.nodes.new("ShaderNodeMapRange")
    pad_fade.clamp = True
    pad_fade.inputs["From Min"].default_value = 65.0
    pad_fade.inputs["From Max"].default_value = 360.0
    pad_fade.inputs["To Min"].default_value = 0.0
    pad_fade.inputs["To Max"].default_value = 1.0
    pant.links.new(pad_sep.outputs["Y"], pad_fade.inputs["Value"])
    pad_haze = pant.nodes.new("ShaderNodeMix")
    pad_haze.data_type = "RGBA"
    pad_haze.inputs[7].default_value = (0.92, 0.48, 0.20, 1.0)
    pant.links.new(pad_fade.outputs["Result"], pad_haze.inputs[0])
    pant.links.new(ground_albedo_sock, pad_haze.inputs[6])
    pant.links.new(pad_haze.outputs[2], pabsdf.inputs["Base Color"])
    pabsdf.inputs["Emission Color"].default_value = (0.92, 0.48, 0.20, 1.0)
    pad_em = pant.nodes.new("ShaderNodeMath")
    pad_em.operation = "MULTIPLY"
    pad_em.inputs[1].default_value = 0.92
    pant.links.new(pad_fade.outputs["Result"], pad_em.inputs[0])
    pant.links.new(pad_em.outputs["Value"], pabsdf.inputs["Emission Strength"])

    # Base distant apron + 3D SUBDIVIDED & DISPLACED FOREGROUND TERRAIN APRON (real 3D gravel berms & undulating concrete relief, NOT a flat plane!)
    bpy.ops.mesh.primitive_plane_add(size=40000.0, location=(0.0, 220.0, 0.0))
    apron = bpy.context.active_object
    apron.data.materials.append(mat_pad_apron)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=110, y_subdivisions=110, size=1.0, location=(0.0, -78.0, 0.05))
    fg_ground = bpy.context.active_object
    fg_ground.name = "Tower_DisplacedForegroundApron"
    fg_ground.scale = (210.0, 145.0, 1.0)
    disp_tex = bpy.data.textures.new("Tower_GroundDispTex", type="CLOUDS")
    disp_tex.noise_scale = 0.16
    disp_tex.noise_depth = 6
    disp_mod = fg_ground.modifiers.new("GroundDisplace", "DISPLACE")
    disp_mod.texture = disp_tex
    disp_mod.strength = 0.26
    disp_mod.mid_level = 0.5
    set_smooth_shading(fg_ground, True)
    fg_ground.data.materials.append(mat_pad_apron)

    # TRIPO MAX 300K HD v3.5 + 8K PBR 3D GROUND PROPS (all placed INSIDE visible camera ground y in [-126, 40], dense asymmetric NASA LC-39A layout!)
    # 1) 30 asymmetric varied-scale warm gravel/rubble banks across left, center-midground, right-midground & LOX apron
    for r_loc, r_h, r_yaw, r_sx, r_sz in [
        # Left foreground & searchlight shoulder
        ((-54.0, -118.0, -0.18), 3.0, 18.0, 1.5, 0.80),
        ((-42.0, -124.0, -0.16), 2.3, 112.0, 1.4, 0.72),
        ((-30.0, -116.0, -0.15), 1.9, 240.0, 1.5, 0.62),
        ((-58.0, -96.0, -0.20), 3.2, 78.0, 1.5, 0.84),
        ((-44.0, -86.0, -0.18), 2.5, 205.0, 1.3, 0.74),
        ((-26.0, -98.0, -0.16), 2.0, 134.0, 1.3, 0.60),
        ((-34.0, -68.0, -0.16), 2.4, 295.0, 1.4, 0.68),
        # Center & center-midground scattered low gravel/debris banks (breaks up empty center plane!)
        ((-14.0, -122.0, -0.14), 1.5, 48.0, 1.6, 0.46),
        ((-4.0, -108.0, -0.14), 1.3, 172.0, 1.5, 0.42),
        ((10.0, -118.0, -0.14), 1.6, 214.0, 1.6, 0.48),
        ((-16.0, -84.0, -0.14), 1.7, 94.0, 1.5, 0.50),
        ((6.0, -92.0, -0.14), 1.4, 310.0, 1.6, 0.44),
        ((19.0, -102.0, -0.15), 1.8, 22.0, 1.4, 0.54),
        ((-10.0, -58.0, -0.15), 1.8, 145.0, 1.5, 0.52),
        ((12.0, -64.0, -0.15), 1.9, 260.0, 1.5, 0.56),
        # Right foreground, searchlight shoulder & right mid-ground (between sl_right and LOX sphere!)
        ((28.0, -120.0, -0.16), 2.2, 190.0, 1.5, 0.66),
        ((46.0, -116.0, -0.18), 2.8, 88.0, 1.4, 0.78),
        ((56.0, -104.0, -0.18), 3.1, 330.0, 1.6, 0.82),
        ((44.0, -88.0, -0.18), 2.6, 268.0, 1.4, 0.72),
        ((26.0, -76.0, -0.16), 2.1, 95.0, 1.3, 0.62),
        ((58.0, -78.0, -0.18), 2.9, 145.0, 1.5, 0.78),
        ((42.0, -54.0, -0.16), 2.4, 32.0, 1.5, 0.66),
        ((66.0, -56.0, -0.18), 3.0, 215.0, 1.6, 0.78),
        ((78.0, -34.0, -0.18), 3.2, 275.0, 1.6, 0.80),
        ((54.0, -30.0, -0.16), 2.5, 118.0, 1.5, 0.68),
        ((92.0, -14.0, -0.18), 3.1, 44.0, 1.6, 0.78),
        ((76.0, 8.0, -0.18), 3.0, 184.0, 1.5, 0.74),
        ((106.0, 10.0, -0.18), 2.8, 302.0, 1.5, 0.72),
        ((134.0, 16.0, -0.18), 3.1, 64.0, 1.6, 0.76),
        ((152.0, 28.0, -0.20), 3.4, 232.0, 1.7, 0.82),
    ]:
        inst_r = lib.place("pad_rubble_gravel", r_h, (r_loc[0], r_loc[1], r_loc[2] - 0.14), (0.0, 0.0, r_yaw), filename="s05_pad_rubble_gravel_8k.fbx", tint_rgb=(0.48, 0.38, 0.28), tint_strength=0.72)
        inst_r.scale = (inst_r.scale.x * r_sx * 1.15, inst_r.scale.y * r_sx * 1.15, inst_r.scale.z * r_sz * 0.78)

    # 1b) 72 scattered 3D rocky cobbles/pebbles across visible center & right mid-ground apron (breaks up bare concrete with real 3D micro-silhouette!)
    mat_cobble = make_pbr_mat("Tower_CobbleRock", (0.19, 0.16, 0.13), roughness=0.88, metallic=0.04, noise_scale=2.4, noise_amp=0.35)
    rng_rock = random.Random(3099)
    for rk_i in range(72):
        rx = rng_rock.uniform(-46.0, 88.0)
        ry = rng_rock.uniform(-124.0, -28.0)
        # Keep clear of searchlight pedestals
        if (abs(rx + 46.0) < 6.5 and abs(ry + 100.0) < 6.5) or (abs(rx - 36.0) < 6.5 and abs(ry + 102.0) < 6.5):
            continue
        rrad = rng_rock.uniform(0.24, 0.78)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rrad, location=(rx, ry, rrad * 0.36))
        rk = bpy.context.active_object
        rk.scale = (rng_rock.uniform(0.8, 1.55), rng_rock.uniform(0.75, 1.45), rng_rock.uniform(0.38, 0.72))
        rk.rotation_euler = (rng_rock.uniform(0, 6.28), rng_rock.uniform(0, 6.28), rng_rock.uniform(0, 6.28))
        rk.data.materials.append(mat_cobble)

    # 2) Asymmetric weathered NASA concrete blast barriers with coiled high-voltage cables (ALL cleanly inside visible frame, ZERO bottom-edge clipping!)
    for b_loc, b_h, b_yaw in [
        ((-55.0, -110.0, 0.0), 3.6, 44.0),
        ((-24.0, -108.0, 0.0), 3.0, 22.0),
        ((18.0, -112.0, 0.0), 2.9, -24.0),
        ((52.0, -102.0, 0.0), 3.7, -46.0),
        ((46.0, -64.0, 0.0), 3.4, -18.0),
        ((76.0, -18.0, 0.0), 3.8, -32.0),
    ]:
        lib.place("pad_barrier_cables", b_h, b_loc, (0.0, 0.0, b_yaw), filename="s05_pad_barrier_cables_8k.fbx")

    # 3) Asymmetric NASA cryogenic pressure vessel & pipe manifold skids (left mid-ground, right mid-ground & tank farm flanking LOX sphere!)
    for e_loc, e_h, e_yaw in [
        ((-32.0, -76.0, 0.0), 5.0, 104.0),
        ((58.0, -68.0, 0.0), 5.0, -78.0),
        ((82.0, -34.0, 0.0), 4.8, -62.0),
        ((96.0, 24.0, 0.0), 5.6, -86.0),
        ((142.0, 24.0, 0.0), 5.8, -94.0),
    ]:
        lib.place("pad_equipment_pipes", e_h, e_loc, (0.0, 0.0, e_yaw), filename="s05_pad_equipment_pipes_8k.fbx")

    # Continuous industrial steel cryogenic ground pipe runs & flush dark cast-iron drainage trench (ZERO floating plank strips!)
    for py_pipe, pz_pipe, prad in ((-114.0, 0.18, 0.16), (-112.8, 0.14, 0.12), (-86.0, 0.28, 0.22), (-84.6, 0.22, 0.18)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=prad, depth=150.0, location=(10.0, py_pipe, pz_pipe))
        gp = bpy.context.active_object
        gp.rotation_euler = (0.0, math.radians(90.0), 0.0)
        gp.data.materials.append(mat_steel if prad < 0.18 else mat_steel_truss)
    # Flush dark recessed steel drainage trench sunk into the concrete apron (NO raised bright plank bars!)
    mat_trench_iron = make_pbr_mat("Tower_TrenchIron", (0.06, 0.06, 0.065), roughness=0.78, metallic=0.45, noise_scale=3.0, noise_amp=0.25)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(10.0, -98.0, 0.015))
    trench_bar = bpy.context.active_object
    trench_bar.scale = (145.0, 1.35, 0.04)
    trench_bar.data.materials.append(mat_trench_iron)
    for sx_slp in range(-52, 84, 12):
        for sy_slp in (-113.4, -85.3):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(float(sx_slp), sy_slp, 0.05))
            slp = bpy.context.active_object
            slp.scale = (0.55, 2.2, 0.16)
            slp.data.materials.append(mat_pad)
    # Diagonal cryogenic transfer pipe bridge linking right midground skids to the LOX sphere
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.38, depth=95.0, location=(82.0, -24.0, 1.4))
    p_diag = bpy.context.active_object
    p_diag.rotation_euler = (math.radians(90.0), 0.0, math.radians(-32.0))
    p_diag.data.materials.append(mat_steel)

    # COASTAL SCRUB BERM & DISTANT CAPE CANAVERAL HORIZON SILHOUETTE (completely eliminates flat beige horizon band behind LOX sphere!)
    mat_scrub = make_pbr_mat("Tower_CoastalScrub", (0.042, 0.048, 0.032), roughness=0.96, metallic=0.0, noise_scale=0.06, noise_amp=0.38)
    mat_dist_bldg = make_pbr_mat("Tower_DistantFacility", (0.085, 0.082, 0.080), roughness=0.84, metallic=0.15, noise_scale=0.25, noise_amp=0.22)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=96, y_subdivisions=18, size=1.0, location=(30.0, 225.0, 3.6))
    berm = bpy.context.active_object
    berm.name = "Tower_HorizonCoastalBerm"
    berm.scale = (680.0, 130.0, 1.0)
    bdisp_tex = bpy.data.textures.new("Tower_BermDispTex", type="CLOUDS")
    bdisp_tex.noise_scale = 0.08
    bdisp_tex.noise_depth = 5
    bdisp_mod = berm.modifiers.new("BermDisplace", "DISPLACE")
    bdisp_mod.texture = bdisp_tex
    bdisp_mod.strength = 9.5
    bdisp_mod.mid_level = 0.35
    set_smooth_shading(berm, True)
    berm.data.materials.append(mat_scrub)
    # Distant industrial silhouettes along right & far-left horizon (water tower, lightning masts, storage tanks, perimeter fence posts)
    for hx_b, hy_b, hsc_b in [
        (164.0, 145.0, (24.0, 14.0, 11.0)),
        (198.0, 175.0, (32.0, 18.0, 16.0)),
        (240.0, 195.0, (22.0, 16.0, 12.0)),
        (86.0, 165.0, (18.0, 12.0, 9.5)),
        (-168.0, 160.0, (28.0, 16.0, 14.0)),
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx_b, hy_b, hsc_b[2] * 0.5))
        hb = bpy.context.active_object
        hb.scale = hsc_b
        hb.data.materials.append(mat_dist_bldg)
    for mx_t, my_t, mh_t in [(150.0, 125.0, 28.0), (186.0, 155.0, 36.0), (222.0, 170.0, 30.0), (98.0, 150.0, 24.0), (-148.0, 150.0, 32.0)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.42, depth=mh_t, location=(mx_t, my_t, mh_t * 0.5))
        bpy.context.active_object.data.materials.append(mat_steel_truss)
    # Perimeter fence posts running across right mid-far ground behind LOX sphere
    for fx_p in range(72, 236, 12):
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.18, depth=4.6, location=(float(fx_p), 96.0, 2.3))
        bpy.context.active_object.data.materials.append(mat_steel)
    # Subtle distant warm Cape Canaveral perimeter beacon & mast obstruction lights along far horizon
    em_beacon = make_emissive_mat("Tower_DistantBeacon", (1.0, 0.52, 0.22), 18.0)
    for bx_h, by_h, bz_h in [(-148.0, 150.0, 32.5), (98.0, 150.0, 24.5), (150.0, 125.0, 28.5), (186.0, 155.0, 36.5), (222.0, 170.0, 30.5)]:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.58, location=(bx_h, by_h, bz_h))
        bpy.context.active_object.data.materials.append(em_beacon)

    # MASSIVE HEAVY STEEL & CONCRETE MOBILE LAUNCHER (MLP) BUNKER PLATFORM (removed hard grey side wedges!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-10.0, 0.0, 11.4))
    deck = bpy.context.active_object
    deck.scale = (72.0, 32.0, 5.2)
    deck.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-28.0, 0.0, 4.5))
    tower_ped = bpy.context.active_object
    tower_ped.scale = (36.0, 30.0, 9.0)
    tower_ped.data.materials.append(mat_pad)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(18.5, 0.0, 4.5))
    right_ped = bpy.context.active_object
    right_ped.scale = (16.0, 30.0, 9.0)
    right_ped.data.materials.append(mat_pad)
    # Heavy bolted open steel lattice X-bracing trusses, catwalk girders, safety railings & umbilical junction boxes prominently exposed at y=-16.6!
    for col_x in (-44.0, -34.0, -24.0, -14.0, -10.2, 10.2, 18.0, 25.5):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(col_x, -16.6, 6.8))
        col = bpy.context.active_object
        col.scale = (1.6, 1.5, 13.8)
        col.data.materials.append(mat_steel_truss)
    for bx_tr in (-39.0, -29.0, -19.0, 14.0, 21.8):
        for rot_x in (40.0, -40.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx_tr, -16.8, 6.6))
            br = bpy.context.active_object
            br.scale = (0.85, 0.85, 14.0)
            br.rotation_euler = (0.0, math.radians(rot_x), 0.0)
            br.data.materials.append(mat_steel_truss)
    for gz in (2.2, 6.2, 9.8, 12.2, 14.0, 15.2, 16.2):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-9.5, -16.8, gz))
        grd = bpy.context.active_object
        grd.scale = (73.0, 1.2, 0.85 if gz < 14.5 else 0.28)
        grd.data.materials.append(mat_steel_truss)
    # Compact industrial umbilical conduit cabinets along upper MLP deck rim (ZERO giant untextured cubes!)
    for jx_m in (-40.0, -31.0, -16.0, 15.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(jx_m, -14.8, 14.8))
        jbox = bpy.context.active_object
        jbox.scale = (1.6, 1.4, 1.4)
        jbox.data.materials.append(mat_steel)
    # 4 Hold-down support pedestals & tail service masts visibly anchoring Saturn V onto the Mobile Launcher deck
    for hx, hy in ((-6.8, -5.2), (6.8, -5.2), (-6.8, 5.2), (6.8, 5.2)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, hy, 15.2))
        hd = bpy.context.active_object
        hd.scale = (2.4, 2.4, 4.2)
        hd.data.materials.append(mat_steel)

    # (Removed redundant Dawn_SeaBlended plane so apron blends seamlessly into S05_TowerDawnWorld dawn horizon!)

    # EXACT Scene 4 Red Open-Lattice LUT desaturated to weathered matte NASA painted steel (ZERO neon red emission!)
    tower_x = -29.5
    lut_parent = bpy.data.objects.new("Tower_LUT_Parent", None)
    scene.collection.objects.link(lut_parent)
    _build_tripo_lut_tower(lut_parent, 0.0, 0.0, 12.0, 4.5, tripo_dir)
    for obj_lut in bpy.data.objects:
        if obj_lut.type == "MESH" and obj_lut.parent == lut_parent:
            for m in obj_lut.data.materials:
                if m and m.use_nodes:
                    mnt = m.node_tree
                    bsdf = mnt.nodes.get("Principled BSDF")
                    if bsdf:
                        if "Emission Strength" in bsdf.inputs:
                            bsdf.inputs["Emission Strength"].default_value = 0.0
                        if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                            bsdf.inputs["Roughness"].default_value = 0.64
                        if bsdf.inputs["Base Color"].is_linked:
                            src = bsdf.inputs["Base Color"].links[0].from_socket
                            hsv = mnt.nodes.new("ShaderNodeHueSaturation")
                            hsv.inputs["Saturation"].default_value = 0.34
                            hsv.inputs["Value"].default_value = 0.16
                            mnt.links.new(src, hsv.inputs["Color"])
                            mnt.links.new(hsv.outputs["Color"], bsdf.inputs["Base Color"])
                        else:
                            bsdf.inputs["Base Color"].default_value = (0.10, 0.024, 0.018, 1.0)
    tower_top_z = 109.5
    # Heavy wide 4-legged red steel LUT lattice base section with diagonal X-bracing bolted SOLIDLY down onto Mobile Launcher deck (ZERO thin single leg!)
    for lx_off in (-36.0, -23.0):
        for ly_off in (-6.0, 6.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(lx_off, ly_off, 28.0))
            tleg = bpy.context.active_object
            tleg.scale = (1.8, 1.8, 32.0)
            tleg.data.materials.append(mat_arm_red)
    for tz_b in (16.0, 24.0, 32.0, 40.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-29.5, -6.0, tz_b))
        tbar = bpy.context.active_object
        tbar.scale = (14.5, 1.4, 1.2)
        tbar.data.materials.append(mat_arm_red)
        for rx_b in (34.0, -34.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-29.5, -6.0, tz_b + 4.0))
            tx = bpy.context.active_object
            tx.scale = (1.0, 1.0, 15.0)
            tx.rotation_euler = (0.0, math.radians(rx_b), 0.0)
            tx.data.materials.append(mat_arm_red)
    for arm_z, arm_x_end in [(34.0, -5.2), (50.0, -5.2), (66.0, -4.8), (82.0, -3.8), (96.0, -2.6)]:
        arm_x0 = -24.5
        arm_len = abs(arm_x_end - arm_x0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=((arm_x0 + arm_x_end) * 0.5, 0.0, arm_z))
        arm_b = bpy.context.active_object
        arm_b.scale = (arm_len, 1.4, 1.2)
        arm_b.data.materials.append(mat_arm_red)

    # Tall grounded 6-lamp searchlight arrays angled inward toward Saturn V so beams blast straight out of the fixtures (matching storyboard!)
    sl_left = Vector((-46.0, -100.0, 0.0))
    sl_right = Vector((36.0, -102.0, 0.0))
    lib.place("searchlight_array", 13.4, tuple(sl_left), (0.0, 0.0, 144.0))
    lib.place("searchlight_array", 13.4, tuple(sl_right), (0.0, 0.0, -144.0))

    em_lamp = make_emissive_mat("SL_LampGlow", (0.95, 0.98, 1.0), 62.0)
    # Soft feathered volumetric xenon searchlight beam (long cone extending past frame, smooth r_norm fade -> ZERO oval seam!)
    mat_beam = bpy.data.materials.new("Mat_SearchlightBeam")
    mat_beam.use_nodes = True
    bnt = mat_beam.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bvol = bnt.nodes.new("ShaderNodeVolumePrincipled")
    bvol.inputs["Color"].default_value = (0.76, 0.88, 1.0, 1.0)
    bvol.inputs["Density"].default_value = 0.0001
    bvol.inputs["Emission Color"].default_value = (0.74, 0.88, 1.0, 1.0)
    bvol.inputs["Anisotropy"].default_value = 0.75
    btc = bnt.nodes.new("ShaderNodeTexCoord")
    bsep = bnt.nodes.new("ShaderNodeSeparateXYZ")
    bnt.links.new(btc.outputs["Generated"], bsep.inputs["Vector"])
    bdx = bnt.nodes.new("ShaderNodeMath")
    bdx.operation = "SUBTRACT"
    bdx.inputs[1].default_value = 0.5
    bnt.links.new(bsep.outputs["X"], bdx.inputs[0])
    bdy = bnt.nodes.new("ShaderNodeMath")
    bdy.operation = "SUBTRACT"
    bdy.inputs[1].default_value = 0.5
    bnt.links.new(bsep.outputs["Y"], bdy.inputs[0])
    bdx2 = bnt.nodes.new("ShaderNodeMath")
    bdx2.operation = "MULTIPLY"
    bnt.links.new(bdx.outputs["Value"], bdx2.inputs[0])
    bnt.links.new(bdx.outputs["Value"], bdx2.inputs[1])
    bdy2 = bnt.nodes.new("ShaderNodeMath")
    bdy2.operation = "MULTIPLY"
    bnt.links.new(bdy.outputs["Value"], bdy2.inputs[0])
    bnt.links.new(bdy.outputs["Value"], bdy2.inputs[1])
    br2 = bnt.nodes.new("ShaderNodeMath")
    br2.operation = "ADD"
    bnt.links.new(bdx2.outputs["Value"], br2.inputs[0])
    bnt.links.new(bdy2.outputs["Value"], br2.inputs[1])
    br = bnt.nodes.new("ShaderNodeMath")
    br.operation = "SQRT"
    bnt.links.new(br2.outputs["Value"], br.inputs[0])
    br_wall = bnt.nodes.new("ShaderNodeMapRange")
    br_wall.clamp = True
    br_wall.inputs["From Min"].default_value = 0.0
    br_wall.inputs["From Max"].default_value = 1.0
    br_wall.inputs["To Min"].default_value = 0.5
    br_wall.inputs["To Max"].default_value = 0.5 * (2.2 / 5.4)
    bnt.links.new(bsep.outputs["Z"], br_wall.inputs["Value"])
    br_norm = bnt.nodes.new("ShaderNodeMath")
    br_norm.operation = "DIVIDE"
    bnt.links.new(br.outputs["Value"], br_norm.inputs[0])
    bnt.links.new(br_wall.outputs["Result"], br_norm.inputs[1])
    brad_fade = bnt.nodes.new("ShaderNodeMapRange")
    brad_fade.clamp = True
    brad_fade.inputs["From Min"].default_value = 0.0
    brad_fade.inputs["From Max"].default_value = 0.85
    brad_fade.inputs["To Min"].default_value = 1.0
    brad_fade.inputs["To Max"].default_value = 0.0
    bnt.links.new(br_norm.outputs["Value"], brad_fade.inputs["Value"])
    brad_pow = bnt.nodes.new("ShaderNodeMath")
    brad_pow.operation = "POWER"
    brad_pow.inputs[1].default_value = 2.8
    bnt.links.new(brad_fade.outputs["Result"], brad_pow.inputs[0])
    # Perspective-true searchlight fan: blazingly bright RIGHT at Z=1.0 (lamps) fanning cleanly upward onto Saturn V (Z=0.0)!
    bz_fade = bnt.nodes.new("ShaderNodeValToRGB")
    bz_fade.color_ramp.elements[0].position = 0.0
    bz_fade.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    bz_fade.color_ramp.elements[1].position = 1.0
    bz_fade.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    bze1 = bz_fade.color_ramp.elements.new(0.32)
    bze1.color = (0.20, 0.20, 0.20, 1.0)
    bze2 = bz_fade.color_ramp.elements.new(0.78)
    bze2.color = (0.82, 0.82, 0.82, 1.0)
    bnt.links.new(bsep.outputs["Z"], bz_fade.inputs["Fac"])
    bprod = bnt.nodes.new("ShaderNodeMath")
    bprod.operation = "MULTIPLY"
    bnt.links.new(brad_pow.outputs["Value"], bprod.inputs[0])
    bnt.links.new(bz_fade.outputs["Color"], bprod.inputs[1])
    bmul = bnt.nodes.new("ShaderNodeMath")
    bmul.operation = "MULTIPLY"
    bmul.inputs[1].default_value = 0.095
    bnt.links.new(bprod.outputs["Value"], bmul.inputs[0])
    bnt.links.new(bmul.outputs["Value"], bvol.inputs["Emission Strength"])
    bnt.links.new(bvol.outputs["Volume"], bout.inputs["Volume"])

    for side_idx, (sl_pos, face_yaw_deg, aim_pt) in enumerate([
        (sl_left + Vector((0.85, 0.45, 8.2)), 54.0, Vector((-2.0, 0.0, 66.0))),
        (sl_right + Vector((-0.85, 0.45, 8.2)), -54.0, Vector((2.0, 0.0, 64.0))),
    ]):
        # 6 DISTINCT BLAZING XENON LAMPS & SHAFTS aligned to the inward-aimed 3x2 reflector face, starting RIGHT at the lamps!
        cf, sf = math.cos(math.radians(face_yaw_deg)), math.sin(math.radians(face_yaw_deg))
        for r_i in range(2):
            for c_i in range(3):
                lx = (c_i - 1) * 2.15
                lz = (r_i - 0.5) * 2.15
                lamp_loc = Vector((sl_pos.x + lx * cf, sl_pos.y + lx * sf, sl_pos.z + lz))
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.72, location=lamp_loc)
                bpy.context.active_object.data.materials.append(em_lamp)
                fan_aim = aim_pt + Vector(((c_i - 1) * 4.6, 0.0, (r_i - 0.5) * 8.2))
                bvec = fan_aim - lamp_loc
                bdir = bvec.normalized()
                bstart = lamp_loc
                blen = bvec.length
                bmid = bstart + bdir * (blen * 0.5)
                bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=5.4, radius2=2.2, depth=blen, location=bmid)
                bcone = bpy.context.active_object
                bcone.rotation_mode = "QUATERNION"
                bcone.rotation_quaternion = bvec.to_track_quat("-Z", "Y")
                bcone.data.materials.append(mat_beam)
        # Focused tight xenon SPOT lighting ONLY the illuminated mid-body of Saturn V (real chiaroscuro contrast!)
        make_aimed_light(f"SL_Spot_{side_idx}", "SPOT", tuple(sl_pos), tuple(aim_pt), 1450000.0, (0.86, 0.92, 1.0), spot_deg=17.0, spot_blend=0.45, size=2.0, visible_volume=False)

    # Grounded spherical industrial NASA LOX tank (x=120, y=30, radius=9.2 -> 100% UNOBSTRUCTED to the RIGHT of sl_right with all 8 braced steel legs & plinth visible!)
    lox_pos = Vector((120.0, 30.0, 0.0))
    mat_lox_white = make_pbr_mat("Tower_LOXSphereWhite", (0.56, 0.58, 0.62), roughness=0.76, metallic=0.12, noise_scale=0.18, noise_amp=0.22)
    make_aimed_light("Tower_LOXFlood", "AREA", (92.0, -18.0, 24.0), (lox_pos.x, lox_pos.y, 13.0), 68000.0, (0.98, 0.88, 0.76), size=14.0, visible_volume=False)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=12.0, depth=2.8, location=(lox_pos.x, lox_pos.y, 1.4))
    bpy.context.active_object.data.materials.append(mat_pad)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=9.2, location=(lox_pos.x, lox_pos.y, 13.0))
    lox_sph = bpy.context.active_object
    lox_sph.name = "Tower_DistantLOXSphere"
    # Measured rectilinear compensation (r99 w/h=0.916 -> scale 1.06/0.935 hits exact 1.00:1.00 circle in 24mm view!)
    lox_sph.scale = (1.06, 1.06, 0.935)
    set_smooth_shading(lox_sph, True)
    lox_sph.data.materials.append(mat_lox_white)
    bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=12, major_radius=9.85, minor_radius=0.38, location=(lox_pos.x, lox_pos.y, 13.0))
    bpy.context.active_object.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.52, depth=13.5, location=(lox_pos.x - 10.6, lox_pos.y, 7.6))
    bpy.context.active_object.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.48, depth=24.0, location=(lox_pos.x - 21.5, lox_pos.y, 2.2))
    p_horiz = bpy.context.active_object
    p_horiz.rotation_euler = (0.0, math.radians(90.0), 0.0)
    p_horiz.data.materials.append(mat_steel)
    for leg_i in range(8):
        la = leg_i * (2.0 * math.pi / 8.0)
        la_next = (leg_i + 1) * (2.0 * math.pi / 8.0)
        p1 = Vector((lox_pos.x + math.cos(la) * 7.8, lox_pos.y + math.sin(la) * 7.8, 7.4))
        p2 = Vector((lox_pos.x + math.cos(la_next) * 7.8, lox_pos.y + math.sin(la_next) * 7.8, 7.4))
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.55, depth=12.0, location=p1)
        bpy.context.active_object.data.materials.append(mat_steel)
        mid_b = (p1 + p2) * 0.5
        bvec = p2 - p1
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.25, depth=bvec.length, location=(mid_b.x, mid_b.y, 6.0))
        strut = bpy.context.active_object
        strut.rotation_mode = "QUATERNION"
        strut.rotation_quaternion = bvec.to_track_quat("Z", "Y")
        strut.data.materials.append(mat_steel)
    # CONTROLLED FIERY YELLOW-ORANGE IGNITION FIREBALL (core=52, outer=48 -> rich flame turbulence, ZERO overexposure whiteout!)
    build_cinema_ignition_plume(
        "Tower_CinemaExhaust",
        loc=(0.0, -10.5, 11.2),
        radius_bottom=30.0,
        radius_top=7.0,
        depth=24.0,
        core_strength=52.0,
        outer_strength=48.0,
        noise_scale=0.38,
        spark_count=0,
        spark_radius=0.0,
    )

    # TRUE SPHERICAL RADIAL VOLUMETRIC WIND-SWEPT LAUNCH SMOKE BILLOWS (spherical distance + 3D turbulent noise -> ZERO cube/cylinder walls!)
    def _make_spherical_smoke_mat(mname: str, dens: float, nsc: float, em_s: float) -> Any:
        sm = bpy.data.materials.new(mname)
        sm.use_nodes = True
        nt = sm.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        vp = nt.nodes.new("ShaderNodeVolumePrincipled")
        vp.inputs["Color"].default_value = (0.98, 0.94, 0.88, 1.0)
        vp.inputs["Anisotropy"].default_value = 0.68
        vp.inputs["Emission Color"].default_value = (1.0, 0.72, 0.40, 1.0)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sub = nt.nodes.new("ShaderNodeVectorMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = (0.5, 0.5, 0.5)
        nt.links.new(tc.outputs["Generated"], sub.inputs[0])
        rlen = nt.nodes.new("ShaderNodeVectorMath")
        rlen.operation = "LENGTH"
        nt.links.new(sub.outputs["Vector"], rlen.inputs[0])
        ns = nt.nodes.new("ShaderNodeTexNoise")
        ns.inputs["Scale"].default_value = nsc
        ns.inputs["Detail"].default_value = 15.0
        ns.inputs["Roughness"].default_value = 0.76
        ns.inputs["Distortion"].default_value = 1.48
        nt.links.new(geom.outputs["Position"], ns.inputs["Vector"])
        nsub = nt.nodes.new("ShaderNodeMath")
        nsub.operation = "SUBTRACT"
        nsub.inputs[1].default_value = 0.5
        nt.links.new(ns.outputs["Fac"], nsub.inputs[0])
        nmul = nt.nodes.new("ShaderNodeMath")
        nmul.operation = "MULTIPLY"
        nmul.inputs[1].default_value = 0.58
        nt.links.new(nsub.outputs["Value"], nmul.inputs[0])
        rpert = nt.nodes.new("ShaderNodeMath")
        rpert.operation = "ADD"
        nt.links.new(rlen.outputs["Value"], rpert.inputs[0])
        nt.links.new(nmul.outputs["Value"], rpert.inputs[1])
        dmr = nt.nodes.new("ShaderNodeMapRange")
        dmr.clamp = True
        dmr.inputs["From Min"].default_value = 0.16
        dmr.inputs["From Max"].default_value = 0.45
        dmr.inputs["To Min"].default_value = dens
        dmr.inputs["To Max"].default_value = 0.0
        nt.links.new(rpert.outputs["Value"], dmr.inputs["Value"])
        nt.links.new(dmr.outputs["Result"], vp.inputs["Density"])
        emul = nt.nodes.new("ShaderNodeMath")
        emul.operation = "MULTIPLY"
        emul.inputs[1].default_value = em_s
        nt.links.new(dmr.outputs["Result"], emul.inputs[0])
        nt.links.new(emul.outputs["Value"], vp.inputs["Emission Strength"])
        nt.links.new(vp.outputs["Volume"], out.inputs["Volume"])
        return sm

    # Dramatic broken-top billowing cauliflower exhaust plumes flanking the MLP (tall rising asymmetric crests & valleys — ZERO flat-topped uniform wall!)
    for idx_s, (ploc, psc, nsc, dens, em_s) in enumerate([
        # Far-left wind-swept surging low-to-high cauliflower billows
        ((-118.0, 14.0, 14.0), (42.0, 30.0, 22.0), 0.11, 2.0, 0.008),
        ((-94.0, 12.0, 24.0), (34.0, 28.0, 30.0), 0.13, 2.5, 0.011),
        ((-78.0, 14.0, 38.0), (26.0, 24.0, 26.0), 0.16, 2.2, 0.010),
        ((-60.0, 10.0, 22.0), (34.0, 28.0, 28.0), 0.14, 2.7, 0.016),
        ((-48.0, 12.0, 44.0), (24.0, 22.0, 28.0), 0.17, 2.1, 0.014),
        ((-32.0, 14.0, 32.0), (28.0, 24.0, 30.0), 0.16, 2.6, 0.020),
        ((-18.0, 18.0, 48.0), (22.0, 20.0, 24.0), 0.18, 1.9, 0.016),
        # Lower front exhaust roll-out around MLP (keeps steel lattice truss crisp & visible)
        ((-48.0, -14.0, 7.0), (34.0, 22.0, 14.0), 0.15, 2.3, 0.014),
        ((0.0, -20.0, 5.5), (28.0, 18.0, 12.0), 0.17, 2.6, 0.036),
        ((32.0, -14.0, 7.5), (26.0, 20.0, 14.0), 0.15, 2.3, 0.018),
        # Right surging cauliflower plumes tapering cleanly before LOX sphere
        ((24.0, 14.0, 26.0), (28.0, 24.0, 26.0), 0.15, 2.6, 0.018),
        ((36.0, 16.0, 40.0), (22.0, 20.0, 24.0), 0.18, 2.0, 0.012),
        ((50.0, 16.0, 18.0), (26.0, 22.0, 20.0), 0.14, 2.3, 0.012),
        ((62.0, 18.0, 11.0), (20.0, 18.0, 14.0), 0.15, 1.8, 0.008),
        # High wispy upper steam tufts breaking the silhouette against dawn sky
        ((-66.0, 22.0, 50.0), (20.0, 18.0, 20.0), 0.19, 1.5, 0.008),
        ((14.0, 24.0, 42.0), (24.0, 20.0, 22.0), 0.17, 1.8, 0.014),
        # Low wispy ground-hugging deluge smoke rolling out from MLP across the mid-ground apron!
        ((-36.0, -44.0, 3.2), (32.0, 22.0, 6.2), 0.18, 0.85, 0.014),
        ((-8.0, -48.0, 2.8), (28.0, 20.0, 5.4), 0.20, 0.72, 0.022),
        ((20.0, -44.0, 3.0), (28.0, 20.0, 5.8), 0.19, 0.78, 0.018),
        ((46.0, -34.0, 3.2), (26.0, 18.0, 6.0), 0.18, 0.65, 0.012),
    ]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.85, location=ploc)
        sd = bpy.context.active_object
        sd.name = f"Tower_WindSmoke_{idx_s}"
        sd.scale = psc
        sd.data.materials.append(_make_spherical_smoke_mat(f"Tower_WindSteamMat_{idx_s}", dens, nsc, em_s))

    # Intense fiery orange underside glow inside billowing smoke clouds + dark industrial silhouette on MLP!
    make_light("Tower_FireGlow", "POINT", (0.0, -5.0, 9.0), (0, 0, 0), 580000.0, (1.0, 0.44, 0.06), size=3.5, visible_volume=False)
    make_light("Tower_MLPFrontGlow", "AREA", (-10.0, -28.0, 7.5), (84.0, 0.0, 0.0), 22000.0, (1.0, 0.52, 0.16), size=22.0, visible_volume=False)
    make_aimed_light("Tower_RocketFireBounce", "AREA", (0.0, -16.0, 11.0), (2.0, 0.0, 32.0), 360000.0, (1.0, 0.46, 0.08), size=10.0, visible_volume=False)
    make_light("Tower_SmokeBounceL", "POINT", (-48.0, -12.0, 12.0), (0, 0, 0), 900000.0, (1.0, 0.48, 0.12), size=5.0, visible_volume=True)
    make_light("Tower_SmokeBounceR", "POINT", (44.0, 4.0, 10.0), (0, 0, 0), 850000.0, (1.0, 0.46, 0.10), size=5.0, visible_volume=True)
    make_light("Tower_DawnSun", "SUN", (100.0, 40.0, 18.0), (82.0, 0.0, 68.0), 0.52, (1.0, 0.72, 0.46), angle_deg=3.0)
    make_light("Tower_PadSkyFill", "SUN", (-80.0, -120.0, 120.0), (42.0, 0.0, 20.0), 0.56, (0.64, 0.74, 0.94), angle_deg=18.0)
    # Subtle low-glare warm grazing bounce across foreground 3D gravel, wet concrete puddles, barriers & pipe skids (28kW -> ZERO white hot spot!)
    make_aimed_light("Tower_ForegroundFireRake", "AREA", (0.0, -52.0, 22.0), (0.0, -148.0, 1.0), 28000.0, (1.0, 0.58, 0.24), size=48.0, visible_volume=False)

    marks = {
        "nose": Vector((0.0, 0.0, 14.0 + rocket["nose_local"].z)),
        "bells": Vector((0.0, 0.0, 15.0)),
        "tower_top": Vector((tower_x, 0.5, tower_top_z)),
        "lox": lox_pos + Vector((0.0, 0.0, 13.0)),
    }
    # Balanced 24mm camera framing BOTH full grounded searchlight stands + entire LOX sphere + Saturn V + red LUT!
    eye = Vector((0.0, -196.0, 14.0))
    return eye, marks, 0.0


# ---------------------------------------------------------------------------
# CUT 04: ASCENT (f229, 105mm) — Continuous Tapered Smoke Column + 3 Continuous Cloud Decks + Golden Sea
# ---------------------------------------------------------------------------
def build_cut04_ascent(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # PHOTOREALISTIC DAYTIME AZURE SKY + SUNLIT WHITE CUMULUS + GOLDEN OCEAN BACKDROP (tuned from aerial plate to match storyboard's crisp daytime sky!)
    ascent_bg_path = sat_dir / "ascent_sunset_clouds_bg.jpg"
    if ascent_bg_path.is_file():
        world = bpy.data.worlds.new("S05_AscentAerialWorld")
        scene.world = world
        world.use_nodes = True
        wnt = world.node_tree
        wnt.nodes.clear()
        wout = wnt.nodes.new("ShaderNodeOutputWorld")
        wlp = wnt.nodes.new("ShaderNodeLightPath")
        wbg_cam = wnt.nodes.new("ShaderNodeBackground")
        wbg_cam.inputs["Strength"].default_value = 1.48
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        wtex = wnt.nodes.new("ShaderNodeTexImage")
        wtex.image = bpy.data.images.load(str(ascent_bg_path), check_existing=True)
        wtex.extension = "EXTEND"
        wnt.links.new(wtc.outputs["Window"], wtex.inputs["Vector"])
        # Warm golden-hour sunlit cumulus & shimmering golden ocean below + crisp cerulean sky above (matches storyboard's golden backlighting!)
        whsv = wnt.nodes.new("ShaderNodeHueSaturation")
        whsv.inputs["Hue"].default_value = 0.502
        whsv.inputs["Saturation"].default_value = 0.88
        whsv.inputs["Value"].default_value = 1.32
        wnt.links.new(wtex.outputs["Color"], whsv.inputs["Color"])
        wsep = wnt.nodes.new("ShaderNodeSeparateXYZ")
        wnt.links.new(wtc.outputs["Window"], wsep.inputs["Vector"])
        # Keep warm golden ocean & sunlit cloud rims in lower half, crisp azure sky above Y > 0.48!
        wsky_mr = wnt.nodes.new("ShaderNodeMapRange")
        wsky_mr.clamp = True
        wsky_mr.inputs["From Min"].default_value = 0.46
        wsky_mr.inputs["From Max"].default_value = 0.94
        wsky_mr.inputs["To Min"].default_value = 0.0
        wsky_mr.inputs["To Max"].default_value = 0.46
        wnt.links.new(wsep.outputs["Y"], wsky_mr.inputs["Value"])
        wsky_mix = wnt.nodes.new("ShaderNodeMix")
        wsky_mix.data_type = "RGBA"
        wsky_mix.blend_type = "SCREEN"
        wsky_mix.inputs[7].default_value = (0.12, 0.42, 0.92, 1.0)
        wnt.links.new(wsky_mr.outputs["Result"], wsky_mix.inputs[0])
        wnt.links.new(whsv.outputs["Color"], wsky_mix.inputs[6])
        wnt.links.new(wsky_mix.outputs[2], wbg_cam.inputs["Color"])
        wbg_amb = wnt.nodes.new("ShaderNodeBackground")
        wbg_amb.inputs["Color"].default_value = (0.42, 0.58, 0.88, 1.0)
        wbg_amb.inputs["Strength"].default_value = 0.34
        wmix = wnt.nodes.new("ShaderNodeMixShader")
        wnt.links.new(wlp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
        wnt.links.new(wbg_amb.outputs["Background"], wmix.inputs[1])
        wnt.links.new(wbg_cam.outputs["Background"], wmix.inputs[2])
        wnt.links.new(wmix.outputs["Shader"], wout.inputs["Surface"])
    else:
        set_gradient_world(
            scene,
            zenith=(0.015, 0.085, 0.36),
            mid=(0.20, 0.42, 0.72),
            horizon=(0.98, 0.60, 0.22),
            strength=1.18,
            horizon_z=-0.045,
            mid_z=0.045,
            zenith_z=0.145,
        )
    setup_cinematic_compositor(scene, glare_threshold=1.9, glare_mix=-0.38, glare_size=7, vignette_strength=0.12)

    climb_angle_deg = 40.0
    pitch_y = 90.0 - climb_angle_deg
    rocket = place_saturn_v_hero(lib, name="Ascent_SaturnV_Precision", total_height=110.6, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, pitch_y, 0.0), mode="full")
    # Full-height flush weathered NASA S-IC & S-II hull sleeves (covers ALL garbled FBX decals & S-II smeared patches!)
    mat_asc_wht = make_pbr_mat("Ascent_CleanWhite", (0.86, 0.86, 0.85), roughness=0.52, metallic=0.20, noise_scale=1.6, noise_amp=0.22, bump_strength=0.18)
    mat_asc_blk = make_pbr_mat("Ascent_CleanBlack", (0.04, 0.042, 0.046), roughness=0.52, metallic=0.22, noise_scale=2.0, noise_amp=0.18, bump_strength=0.14)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.88, depth=62.0, location=(0.0, 0.0, 35.5))
    slv_a = bpy.context.active_object
    set_smooth_shading(slv_a, True)
    slv_a.data.materials.append(mat_asc_wht)
    slv_a.parent = rocket["root"]
    # Crisp authentic Saturn V black S-IC & S-II interstage bands
    for b_z, b_d in ((6.4, 3.4), (21.6, 4.2), (43.5, 5.2), (65.0, 3.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.92, depth=b_d, location=(0.0, 0.0, b_z))
        slv_ab = bpy.context.active_object
        set_smooth_shading(slv_ab, True)
        slv_ab.data.materials.append(mat_asc_blk)
        slv_ab.parent = rocket["root"]

    # 3-LAYER CINEMA IGNITION PLUME THICKENED FLUSH INSIDE 5 F-1 NOZZLE EXITS (radius_top=7.8, loc_z=-152 -> seamless billowing plume attachment!)
    scene.cycles.volume_bounces = 16
    build_cinema_ignition_plume(
        "Ascent_CinemaIgnition",
        loc=(0.0, 0.0, -152.0),
        radius_bottom=38.0,
        radius_top=7.8,
        depth=316.0,
        parent=rocket["root"],
        core_strength=48.0,
        outer_strength=68.0,
        noise_scale=0.11,
        spark_count=0,
        spark_radius=0.0,
    )

    # TIGHT MUSCULAR DIAGONAL SMOKE COLUMN transitioning smoothly from golden-orange flame into thick billowing sunlit exhaust smoke!
    mat_trail = make_continuous_plume_mat(
        "Ascent_ContinuousPlume",
        density=8.2,
        color=(1.0, 0.90, 0.74),
        noise_scale=0.050,
        anisotropy=0.66,
        fire_length_z=0.18,
        fire_strength=14.0,
        is_fire_only=False,
        shadow_density_mult=0.22,
        taper_ratio=19.0 / 135.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=135.0, radius2=19.0, depth=600.0, location=(0.0, 0.0, -346.0))
    plume = bpy.context.active_object
    plume.name = "Ascent_ContinuousPlume"
    plume.parent = rocket["root"]
    plume.data.materials.append(mat_trail)

    mat_trail_outer = make_continuous_plume_mat(
        "Ascent_OuterBillowSmoke",
        density=1.8,
        color=(0.98, 0.88, 0.76),
        noise_scale=0.032,
        anisotropy=0.62,
        fire_length_z=0.0,
        fire_strength=0.0,
        is_fire_only=False,
        shadow_density_mult=0.14,
        taper_ratio=22.0 / 140.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=140.0, radius2=22.0, depth=560.0, location=(0.0, 0.0, -395.0))
    plume_o = bpy.context.active_object
    plume_o.name = "Ascent_OuterBillowSmoke"
    plume_o.parent = rocket["root"]
    plume_o.data.materials.append(mat_trail_outer)

    # TRANSLUCENT FEATHERY SYMMETRIC COAXIAL PRANDTL-GLAUERT VAPOR CONE WRAPPING S-IC/S-II INTERSTAGE (soft smooth Gaussian bell, ZERO hard triangle & ZERO lopsided blob!)
    mat_boom = bpy.data.materials.new("Ascent_SonicBoomUmbrella")
    mat_boom.use_nodes = True
    bnt = mat_boom.node_tree
    bnt.nodes.clear()
    bout = bnt.nodes.new("ShaderNodeOutputMaterial")
    bpv = bnt.nodes.new("ShaderNodeVolumePrincipled")
    bpv.inputs["Color"].default_value = (1.0, 0.99, 0.98, 1.0)
    bpv.inputs["Anisotropy"].default_value = 0.82
    btc = bnt.nodes.new("ShaderNodeTexCoord")
    bsep = bnt.nodes.new("ShaderNodeSeparateXYZ")
    bnt.links.new(btc.outputs["Generated"], bsep.inputs["Vector"])
    bdx = bnt.nodes.new("ShaderNodeMath")
    bdx.operation = "SUBTRACT"
    bdx.inputs[1].default_value = 0.5
    bnt.links.new(bsep.outputs["X"], bdx.inputs[0])
    bdy = bnt.nodes.new("ShaderNodeMath")
    bdy.operation = "SUBTRACT"
    bdy.inputs[1].default_value = 0.5
    bnt.links.new(bsep.outputs["Y"], bdy.inputs[0])
    bdx2 = bnt.nodes.new("ShaderNodeMath")
    bdx2.operation = "MULTIPLY"
    bnt.links.new(bdx.outputs["Value"], bdx2.inputs[0])
    bnt.links.new(bdx.outputs["Value"], bdx2.inputs[1])
    bdy2 = bnt.nodes.new("ShaderNodeMath")
    bdy2.operation = "MULTIPLY"
    bnt.links.new(bdy.outputs["Value"], bdy2.inputs[0])
    bnt.links.new(bdy.outputs["Value"], bdy2.inputs[1])
    br2 = bnt.nodes.new("ShaderNodeMath")
    br2.operation = "ADD"
    bnt.links.new(bdx2.outputs["Value"], br2.inputs[0])
    bnt.links.new(bdy2.outputs["Value"], br2.inputs[1])
    br = bnt.nodes.new("ShaderNodeMath")
    br.operation = "SQRT"
    bnt.links.new(br2.outputs["Value"], br.inputs[0])
    # Stretched longitudinal supersonic vapor streaks (swept Prandtl-Glauert shock cone, NOT a blurred oval disc!)
    bg_pos = bnt.nodes.new("ShaderNodeNewGeometry")
    bmap_s = bnt.nodes.new("ShaderNodeMapping")
    bmap_s.inputs["Scale"].default_value = (1.6, 1.6, 0.35)
    bnt.links.new(bg_pos.outputs["Position"], bmap_s.inputs["Vector"])
    bn_wisp = bnt.nodes.new("ShaderNodeTexNoise")
    bn_wisp.inputs["Scale"].default_value = 0.11
    bn_wisp.inputs["Detail"].default_value = 8.0
    bn_wisp.inputs["Roughness"].default_value = 0.65
    bnt.links.new(bmap_s.outputs["Vector"], bn_wisp.inputs["Vector"])
    # HOLLOW THIN-WALLED CONICAL PRANDTL-GLAUERT SHOCK SHELL (center is hollow so 100% of black/white Saturn V & S-IC/S-II joint show crisply THROUGH the translucent vapor cone!)
    br_wall = bnt.nodes.new("ShaderNodeMapRange")
    br_wall.clamp = True
    br_wall.inputs["From Min"].default_value = 0.0
    br_wall.inputs["From Max"].default_value = 1.0
    br_wall.inputs["To Min"].default_value = 0.50
    br_wall.inputs["To Max"].default_value = 0.50 * (6.0 / 26.0)
    bnt.links.new(bsep.outputs["Z"], br_wall.inputs["Value"])
    br_norm = bnt.nodes.new("ShaderNodeMath")
    br_norm.operation = "DIVIDE"
    bnt.links.new(br.outputs["Value"], br_norm.inputs[0])
    bnt.links.new(br_wall.outputs["Result"], br_norm.inputs[1])
    br_ring = bnt.nodes.new("ShaderNodeValToRGB")
    br_ring.color_ramp.elements[0].position = 0.52
    br_ring.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    br_ring.color_ramp.elements[1].position = 0.98
    br_ring.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    br_pk = br_ring.color_ramp.elements.new(0.78)
    br_pk.color = (1.0, 1.0, 1.0, 1.0)
    bnt.links.new(br_norm.outputs["Value"], br_ring.inputs["Fac"])
    bz_r = bnt.nodes.new("ShaderNodeValToRGB")
    bz_r.color_ramp.elements[0].position = 0.04
    bz_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    bz_r.color_ramp.elements[1].position = 0.98
    bz_r.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    bze = bz_r.color_ramp.elements.new(0.76)
    bze.color = (1.0, 1.0, 1.0, 1.0)
    bnt.links.new(bsep.outputs["Z"], bz_r.inputs["Fac"])
    bmul1 = bnt.nodes.new("ShaderNodeMath")
    bmul1.operation = "MULTIPLY"
    bnt.links.new(br_ring.outputs["Color"], bmul1.inputs[0])
    bnt.links.new(bz_r.outputs["Color"], bmul1.inputs[1])
    # Delicate translucent wispy condensation shell (both upper & lower conical wings clearly visible, rocket hull 100% readable inside!)
    bn_crisp = bnt.nodes.new("ShaderNodeMapRange")
    bn_crisp.clamp = True
    bn_crisp.inputs["From Min"].default_value = 0.28
    bn_crisp.inputs["From Max"].default_value = 0.70
    bn_crisp.inputs["To Min"].default_value = 0.0
    bn_crisp.inputs["To Max"].default_value = 1.0
    bnt.links.new(bn_wisp.outputs["Fac"], bn_crisp.inputs["Value"])
    bmul_n = bnt.nodes.new("ShaderNodeMath")
    bmul_n.operation = "MULTIPLY"
    bnt.links.new(bmul1.outputs["Value"], bmul_n.inputs[0])
    bnt.links.new(bn_crisp.outputs["Result"], bmul_n.inputs[1])
    bmul2 = bnt.nodes.new("ShaderNodeMath")
    bmul2.operation = "MULTIPLY"
    bmul2.inputs[1].default_value = 0.85
    bnt.links.new(bmul_n.outputs["Value"], bmul2.inputs[0])
    bnt.links.new(bmul2.outputs["Value"], bpv.inputs["Density"])
    bpv.inputs["Emission Color"].default_value = (1.0, 0.99, 0.96, 1.0)
    bem_m = bnt.nodes.new("ShaderNodeMath")
    bem_m.operation = "MULTIPLY"
    bem_m.inputs[1].default_value = 0.58
    bnt.links.new(bmul_n.outputs["Value"], bem_m.inputs[0])
    bnt.links.new(bem_m.outputs["Value"], bpv.inputs["Emission Strength"])
    bnt.links.new(bpv.outputs["Volume"], bout.inputs["Volume"])

    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=22.0, radius2=6.0, depth=28.0, location=(0.0, 0.0, 48.0))
    vapor = bpy.context.active_object
    vapor.name = "Ascent_SonicBoomUmbrella"
    vapor.parent = rocket["root"]
    vapor.visible_shadow = False
    vapor.data.materials.append(mat_boom)

    # Crisp daytime high-altitude sunlight aligned with lower-right sunlit ocean + cool blue sky fill!
    make_light("Ascent_Sunrise", "SUN", (1600.0, -800.0, 900.0), (54.0, 0.0, -52.0), 11.5, (1.0, 0.93, 0.82), angle_deg=1.4)
    make_light("Ascent_SkyFill", "SUN", (-200.0, -200.0, 300.0), (35.0, 0.0, -135.0), 0.28, (0.42, 0.64, 1.0), angle_deg=20.0)
    make_light("Ascent_ExhaustGlow", "POINT", tuple(rocket["root"].matrix_world @ Vector((0, 0, -24.0))), (0, 0, 0), 2800000.0, (1.0, 0.44, 0.08), size=12.0, visible_volume=False)

    marks = {
        "nose": rocket["root"].matrix_world @ rocket["nose_local"],
        "bells": rocket["root"].matrix_world @ rocket["bells_local"],
    }
    # Closer heroic 105mm framing (~1.15x larger Saturn V so stage rings & vapor cone command frame!)
    eye = Vector((0.0, -720.0, 28.0))
    return eye, marks, 0.0


# ---------------------------------------------------------------------------
# CUT 05: ONBOARD (f307, 18mm) — Precision Saturn V + Crisp Cape Canaveral Coast + Fine Cumulus + Smoke to Pad
# ---------------------------------------------------------------------------
def build_cut05_onboard(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # PHOTOREALISTIC HIGH-ALTITUDE CAPE CANAVERAL + CURVED HORIZON + SHADOW-CASTING 3D CUMULUS BACKDROP (Window-mapped IsCameraRay!)
    onboard_bg_path = sat_dir / "onboard_cape_earth_bg.jpg"
    if onboard_bg_path.is_file():
        world = bpy.data.worlds.new("S05_OnboardCapeWorld")
        scene.world = world
        world.use_nodes = True
        wnt = world.node_tree
        wnt.nodes.clear()
        wout = wnt.nodes.new("ShaderNodeOutputWorld")
        wlp = wnt.nodes.new("ShaderNodeLightPath")
        wbg_cam = wnt.nodes.new("ShaderNodeBackground")
        wbg_cam.inputs["Strength"].default_value = 1.08
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        wtex = wnt.nodes.new("ShaderNodeTexImage")
        wtex.image = bpy.data.images.load(str(onboard_bg_path), check_existing=True)
        wtex.extension = "EXTEND"
        wnt.links.new(wtc.outputs["Window"], wtex.inputs["Vector"])
        wnt.links.new(wtex.outputs["Color"], wbg_cam.inputs["Color"])
        wbg_amb = wnt.nodes.new("ShaderNodeBackground")
        wbg_amb.inputs["Color"].default_value = (0.34, 0.56, 0.88, 1.0)
        wbg_amb.inputs["Strength"].default_value = 0.28
        wmix = wnt.nodes.new("ShaderNodeMixShader")
        wnt.links.new(wlp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
        wnt.links.new(wbg_amb.outputs["Background"], wmix.inputs[1])
        wnt.links.new(wbg_cam.outputs["Background"], wmix.inputs[2])
        wnt.links.new(wmix.outputs["Shader"], wout.inputs["Surface"])
    else:
        set_gradient_world(
            scene,
            zenith=(0.002, 0.006, 0.022),
            mid=(0.018, 0.09, 0.28),
            horizon=(0.56, 0.78, 0.98),
            strength=0.95,
            horizon_z=-0.20,
            mid_z=-0.06,
            zenith_z=0.06,
        )
    # Crisp onboard IMAX perspective (mild -0.06 distortion so photo horizon & 3D rocket match seamlessly!)
    setup_cinematic_compositor(scene, glare_threshold=2.0, glare_mix=-0.36, glare_size=7, vignette_strength=0.0, lens_distort=-0.06, lens_dispersion=0.004)

    # VERIFIED Tripo Max HD v3.5 8K PBR Saturn V rolled to 135 deg + bold 1.12x X/Y scale (staggers ALL 5 F-1 bells cleanly in view!)
    rocket = place_saturn_v_hero(lib, name="Onboard_SaturnV_Tripo8K", total_height=110.6, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 135.0), mode="full")
    rocket["root"].scale = (1.12, 1.12, 1.0)
    bpy.context.view_layer.update()
    import bmesh
    r_inv = rocket["root"].matrix_world.inverted()
    for obj_r in list(bpy.data.objects):
        if obj_r.type == "MESH":
            p = obj_r.parent
            while p is not None and p != rocket["root"]:
                p = p.parent
            if p == rocket["root"]:
                local_xf = r_inv @ obj_r.matrix_world
                bm_cut = bmesh.new()
                bm_cut.from_mesh(obj_r.data)
                bmesh.ops.transform(bm_cut, matrix=local_xf, verts=bm_cut.verts)
                bmesh.ops.bisect_plane(
                    bm_cut,
                    geom=bm_cut.verts[:] + bm_cut.edges[:] + bm_cut.faces[:],
                    plane_co=Vector((0.0, 0.0, 24.0)),
                    plane_no=Vector((0.0, 0.0, 1.0)),
                    clear_inner=True,
                    clear_outer=False,
                )
                bm_cut.to_mesh(obj_r.data)
                bm_cut.free()
                obj_r.data.update()
                obj_r.parent = rocket["root"]
                obj_r.matrix_basis = Matrix.Identity(4)

    # Authentic Saturn V S-IC corrugated white & MATTE-BLACK QUADRANT ROLL-PATTERN shader (exact Object-space cylindrical math -> ZERO UV stretch or skewed cubes!)
    mat_corrug_wht = bpy.data.materials.new("Onboard_CorrugRollPattern")
    mat_corrug_wht.use_nodes = True
    cwnt = mat_corrug_wht.node_tree
    cwbsdf = cwnt.nodes["Principled BSDF"]
    cwbsdf.inputs["Metallic"].default_value = 0.20
    cwtc = cwnt.nodes.new("ShaderNodeTexCoord")
    cwg = cwnt.nodes.new("ShaderNodeNewGeometry")
    cwsep = cwnt.nodes.new("ShaderNodeSeparateXYZ")
    cwnt.links.new(cwtc.outputs["Object"], cwsep.inputs["Vector"])
    # Cylindrical angle theta = atan2(Y, X) for razor-sharp 90-deg NASA roll-pattern quadrants & vertical corrugation ribs!
    cwat = cwnt.nodes.new("ShaderNodeMath")
    cwat.operation = "ARCTAN2"
    cwnt.links.new(cwsep.outputs["Y"], cwat.inputs[0])
    cwnt.links.new(cwsep.outputs["X"], cwat.inputs[1])
    cw2t = cwnt.nodes.new("ShaderNodeMath")
    cw2t.operation = "MULTIPLY"
    cw2t.inputs[1].default_value = 2.0
    cwnt.links.new(cwat.outputs["Value"], cw2t.inputs[0])
    cwcos = cwnt.nodes.new("ShaderNodeMath")
    cwcos.operation = "COSINE"
    cwnt.links.new(cw2t.outputs["Value"], cwcos.inputs[0])
    cwq = cwnt.nodes.new("ShaderNodeMath")
    cwq.operation = "GREATER_THAN"
    cwq.inputs[1].default_value = 0.0
    cwnt.links.new(cwcos.outputs["Value"], cwq.inputs[0])
    # Z band for S-IC roll-pattern quadrants (local Z in [-14.0, -3.5] -> world Z in [8.8, 19.3])
    cwz1 = cwnt.nodes.new("ShaderNodeMath")
    cwz1.operation = "GREATER_THAN"
    cwz1.inputs[1].default_value = -14.0
    cwnt.links.new(cwsep.outputs["Z"], cwz1.inputs[0])
    cwz2 = cwnt.nodes.new("ShaderNodeMath")
    cwz2.operation = "LESS_THAN"
    cwz2.inputs[1].default_value = -3.5
    cwnt.links.new(cwsep.outputs["Z"], cwz2.inputs[0])
    cwzband = cwnt.nodes.new("ShaderNodeMath")
    cwzband.operation = "MULTIPLY"
    cwnt.links.new(cwz1.outputs["Value"], cwzband.inputs[0])
    cwnt.links.new(cwz2.outputs["Value"], cwzband.inputs[1])
    cwblk_mask = cwnt.nodes.new("ShaderNodeMath")
    cwblk_mask.operation = "MULTIPLY"
    cwnt.links.new(cwq.outputs["Value"], cwblk_mask.inputs[0])
    cwnt.links.new(cwzband.outputs["Value"], cwblk_mask.inputs[1])

    cwn = cwnt.nodes.new("ShaderNodeTexNoise")
    cwn.inputs["Scale"].default_value = 0.55
    cwn.inputs["Detail"].default_value = 10.0
    cwnt.links.new(cwg.outputs["Position"], cwn.inputs["Vector"])
    cwmix_w = cwnt.nodes.new("ShaderNodeMix")
    cwmix_w.data_type = "RGBA"
    cwmix_w.inputs[6].default_value = (0.50, 0.49, 0.47, 1.0)
    cwmix_w.inputs[7].default_value = (0.90, 0.90, 0.88, 1.0)
    cwnt.links.new(cwn.outputs["Fac"], cwmix_w.inputs[0])
    cwmix_roll = cwnt.nodes.new("ShaderNodeMix")
    cwmix_roll.data_type = "RGBA"
    cwmix_roll.inputs[7].default_value = (0.032, 0.034, 0.038, 1.0)
    cwnt.links.new(cwblk_mask.outputs["Value"], cwmix_roll.inputs[0])
    cwnt.links.new(cwmix_w.outputs[2], cwmix_roll.inputs[6])
    cwnt.links.new(cwmix_roll.outputs[2], cwbsdf.inputs["Base Color"])
    cwrm = cwnt.nodes.new("ShaderNodeMapRange")
    cwrm.clamp = True
    cwrm.inputs["From Min"].default_value = 0.28
    cwrm.inputs["From Max"].default_value = 0.72
    cwrm.inputs["To Min"].default_value = 0.34
    cwrm.inputs["To Max"].default_value = 0.66
    cwnt.links.new(cwn.outputs["Fac"], cwrm.inputs["Value"])
    cwnt.links.new(cwrm.outputs["Result"], cwbsdf.inputs["Roughness"])
    # Vertical cylindrical corrugation bump driven cleanly by theta (ZERO UV stretch!)
    cw_freq = cwnt.nodes.new("ShaderNodeMath")
    cw_freq.operation = "MULTIPLY"
    cw_freq.inputs[1].default_value = 72.0
    cwnt.links.new(cwat.outputs["Value"], cw_freq.inputs[0])
    cw_rib = cwnt.nodes.new("ShaderNodeMath")
    cw_rib.operation = "SINE"
    cwnt.links.new(cw_freq.outputs["Value"], cw_rib.inputs[0])
    cwbmp = cwnt.nodes.new("ShaderNodeBump")
    cwbmp.inputs["Strength"].default_value = 0.65
    cwbmp.inputs["Distance"].default_value = 0.045
    cwnt.links.new(cw_rib.outputs["Value"], cwbmp.inputs["Height"])
    cwnt.links.new(cwbmp.outputs["Normal"], cwbsdf.inputs["Normal"])

    # MATTE aerospace black & white materials + WEATHERED TITANIUM AFT FIN SHADER (ZERO grey Brick grid lines!)
    mat_fairing_blk = make_pbr_mat("Onboard_FairingBlack", (0.036, 0.038, 0.042), roughness=0.62, metallic=0.18, noise_scale=2.2, noise_amp=0.20, bump_strength=0.16, use_world_pos=True)
    mat_fairing_wht = make_pbr_mat("Onboard_FairingWhite", (0.84, 0.84, 0.83), roughness=0.54, metallic=0.16, noise_scale=2.4, noise_amp=0.20, bump_strength=0.18, use_world_pos=True)
    mat_fin_alu = make_pbr_mat("Onboard_FinTitaniumWeathered", (0.24, 0.26, 0.30), roughness=0.36, metallic=0.78, noise_scale=1.6, noise_amp=0.34, bump_strength=0.26, use_world_pos=True)

    # DARK MATTE CHARCOAL-STEEL F-1 NOZZLE WITH OBJECT-SPACE COOLING-TUBE FLUTES + METALLIC GRIME (works with ZERO UV dependency!)
    mat_f1_bell = bpy.data.materials.new("Onboard_F1BellMetal")
    mat_f1_bell.use_nodes = True
    f1nt = mat_f1_bell.node_tree
    f1bsdf = f1nt.nodes["Principled BSDF"]
    f1bsdf.inputs["Base Color"].default_value = (0.075, 0.078, 0.085, 1.0)
    f1bsdf.inputs["Roughness"].default_value = 0.42
    f1bsdf.inputs["Metallic"].default_value = 0.86
    f1tc = f1nt.nodes.new("ShaderNodeTexCoord")
    f1sep = f1nt.nodes.new("ShaderNodeSeparateXYZ")
    f1nt.links.new(f1tc.outputs["Object"], f1sep.inputs["Vector"])
    f1at = f1nt.nodes.new("ShaderNodeMath")
    f1at.operation = "ARCTAN2"
    f1nt.links.new(f1sep.outputs["Y"], f1at.inputs[0])
    f1nt.links.new(f1sep.outputs["X"], f1at.inputs[1])
    f1mul = f1nt.nodes.new("ShaderNodeMath")
    f1mul.operation = "MULTIPLY"
    f1mul.inputs[1].default_value = 64.0
    f1nt.links.new(f1at.outputs["Value"], f1mul.inputs[0])
    f1sin = f1nt.nodes.new("ShaderNodeMath")
    f1sin.operation = "SINE"
    f1nt.links.new(f1mul.outputs["Value"], f1sin.inputs[0])
    f1bmp = f1nt.nodes.new("ShaderNodeBump")
    f1bmp.inputs["Strength"].default_value = 0.65
    f1bmp.inputs["Distance"].default_value = 0.04
    f1nt.links.new(f1sin.outputs["Value"], f1bmp.inputs["Height"])
    f1nt.links.new(f1bmp.outputs["Normal"], f1bsdf.inputs["Normal"])

    # Flush constant-diameter HIGH-POLY (128-vert) S-IC corrugated white & MATTE black roll-pattern aft hull (ZERO low-poly faceting!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=5.86, depth=38.0, location=(0.0, 0.0, 22.8))
    aft_hull = bpy.context.active_object
    set_smooth_shading(aft_hull, True)
    aft_hull.data.materials.append(mat_corrug_wht)
    aft_hull.parent = rocket["root"]
    for hr_z in (7.4, 13.8, 19.6, 26.5, 33.5):
        bpy.ops.mesh.primitive_torus_add(major_segments=96, minor_segments=14, major_radius=5.90, minor_radius=0.11, location=(0.0, 0.0, hr_z))
        hring = bpy.context.active_object
        set_smooth_shading(hring, True)
        hring.data.materials.append(mat_fairing_blk)
        hring.parent = rocket["root"]
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=5.90, depth=3.4, location=(0.0, 0.0, 5.5))
    aft_band = bpy.context.active_object
    set_smooth_shading(aft_band, True)
    aft_band.data.materials.append(mat_fairing_blk)
    aft_band.parent = rocket["root"]
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=5.90, depth=4.4, location=(0.0, 0.0, 21.8))
    mid_band = bpy.context.active_object
    set_smooth_shading(mid_band, True)
    mid_band.data.materials.append(mat_fairing_blk)
    mid_band.parent = rocket["root"]
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.56, depth=0.6, location=(0.0, 0.0, 3.9))
    aft_cap = bpy.context.active_object
    aft_cap.data.materials.append(mat_fairing_blk)
    aft_cap.parent = rocket["root"]

    # FLUSH-FITTING 4K TRIPO 5x F-1 ENGINE CLUSTER EXPOSED CLEANLY BELOW SKIRT (scale=11.2, z=-5.0 -> 4-5 ribbed F-1 bells 100% visible below thrust_skirt!)
    f1_positions = [(0.0, 0.0, -5.2), (3.25, 3.25, -4.8), (-3.25, 3.25, -4.8), (3.25, -3.25, -4.8), (-3.25, -3.25, -4.8)]
    lib.place("rocket_engines_f1", 11.2, (0.0, 0.0, -5.0), (0.0, 0.0, 155.0), tint_rgb=(0.14, 0.13, 0.12), tint_strength=0.62)
    # Flush matte-black S-IC thrust skirt collar stopping cleanly above the exposed F-1 bells (z=2.8 -> ZERO hiding of F-1 bells!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=5.92, depth=3.2, location=(0.0, 0.0, 2.8))
    thrust_skirt = bpy.context.active_object
    set_smooth_shading(thrust_skirt, True)
    thrust_skirt.data.materials.append(mat_fairing_blk)
    thrust_skirt.parent = rocket["root"]

    for fi in range(4):
        ang = math.radians(fi * 90.0 + 45.0)
        ca, sa = math.cos(ang), math.sin(ang)
        # Detailed Saturn V engine fairing with vertical aerodynamic rib strakes, bolted thermal collar & black/white heatshield striping (stops cleanly at z=0.8 above the 5 exposed F-1 bells!)
        bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=2.65, radius2=0.58, depth=12.0, location=(ca * 4.95, sa * 4.95, 6.8))
        pod = bpy.context.active_object
        pod.scale = (1.0, 0.90, 1.0)
        pod.rotation_euler = (0.0, 0.0, ang)
        set_smooth_shading(pod, True)
        pod.data.materials.append(mat_fairing_wht)
        pod.parent = rocket["root"]
        # Bolted thermal shroud collars on each engine fairing
        for pz_c, pr_c in ((3.2, 2.42), (6.2, 1.92), (9.0, 1.42)):
            bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=10, major_radius=pr_c, minor_radius=0.09, location=(ca * 4.95, sa * 4.95, pz_c))
            pc = bpy.context.active_object
            pc.scale = (1.0, 0.90, 1.0)
            pc.rotation_euler = (0.0, 0.0, ang)
            set_smooth_shading(pc, True)
            pc.data.materials.append(mat_fairing_blk)
            pc.parent = rocket["root"]
        # Matte-black thermal base collar stopping cleanly at z=0.8 above exposed 5x F-1 bells
        bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=2.68, radius2=2.25, depth=2.2, location=(ca * 4.95, sa * 4.95, 1.9))
        pod_b = bpy.context.active_object
        pod_b.scale = (1.0, 0.90, 1.0)
        pod_b.rotation_euler = (0.0, 0.0, ang)
        set_smooth_shading(pod_b, True)
        pod_b.data.materials.append(mat_fairing_blk)
        pod_b.parent = rocket["root"]

        # THICK BEVELED TITANIUM SATURN V FIN SEATED CLEANLY OUTSIDE WHITE ENGINE FAIRING (r=5.25 -> ZERO fairing clipping!)
        bm_fin = bmesh.new()
        t_root, t_tip = 0.68, 0.22
        v_r_lead = bm_fin.verts.new((0.0, 0.0, 7.2))
        v_r_mid_a = bm_fin.verts.new((0.0, -t_root, 3.8))
        v_r_mid_b = bm_fin.verts.new((0.0,  t_root, 3.8))
        v_r_trl = bm_fin.verts.new((0.0, 0.0, 1.0))
        v_t_lead = bm_fin.verts.new((5.2, 0.0, 4.4))
        v_t_mid_a = bm_fin.verts.new((5.2, -t_tip, 2.6))
        v_t_mid_b = bm_fin.verts.new((5.2,  t_tip, 2.6))
        v_t_trl = bm_fin.verts.new((5.2, 0.0, 0.9))
        bm_fin.faces.new((v_r_lead, v_r_mid_a, v_t_mid_a, v_t_lead))
        bm_fin.faces.new((v_r_mid_a, v_r_trl, v_t_trl, v_t_mid_a))
        bm_fin.faces.new((v_r_lead, v_t_lead, v_t_mid_b, v_r_mid_b))
        bm_fin.faces.new((v_r_mid_b, v_t_mid_b, v_t_trl, v_r_trl))
        bm_fin.faces.new((v_t_lead, v_t_mid_a, v_t_trl, v_t_mid_b))
        bm_fin.faces.new((v_r_lead, v_r_mid_b, v_r_trl, v_r_mid_a))
        bmesh.ops.bevel(bm_fin, geom=bm_fin.edges[:], offset=0.10, segments=3, affect="EDGES")
        m_fin = bpy.data.meshes.new(f"Onboard_SaturnFin_{fi}")
        bm_fin.to_mesh(m_fin)
        bm_fin.free()
        o_fin = bpy.data.objects.new(f"Onboard_SaturnFin_{fi}", m_fin)
        scene.collection.objects.link(o_fin)
        o_fin.location = (ca * 5.25, sa * 5.25, 0.0)
        o_fin.rotation_euler = (0.0, 0.0, ang)
        set_smooth_shading(o_fin, True)
        o_fin.data.materials.append(mat_fin_alu)
        o_fin.parent = rocket["root"]
        lead_a = Vector((0.3, 0.0, 7.0))
        lead_b = Vector((5.2, 0.0, 4.4))
        lvec = lead_b - lead_a
        lmid = (lead_a + lead_b) * 0.5
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.14, depth=lvec.length, location=(ca * (5.25 + lmid.x), sa * (5.25 + lmid.x), lmid.z))
        f_lead = bpy.context.active_object
        f_lead.rotation_mode = "QUATERNION"
        f_lead.rotation_quaternion = (Matrix.Rotation(ang, 3, "Z") @ lvec).to_track_quat("Z", "Y")
        f_lead.data.materials.append(mat_fairing_blk)
        f_lead.parent = rocket["root"]

    # LC-39A launchpad positioned cleanly at lower-center frame!
    pad_world = Vector((225.0, 1620.0, -2400.0))

    # LONG SLENDER HIGH-ALTITUDE EXHAUST COLUMN AIMED STRAIGHT DOWN THE ROCKET THRUST AXIS (-Z) ALL THE WAY OFF THE BOTTOM OF THE FRAME (ZERO foreshortened round ball!)
    trail_dir = Vector((-0.06, -0.10, -1.0)).normalized()
    trail_len = 1600.0
    trail_mid = Vector((0.0, 0.0, -4.5)) + trail_dir * (trail_len * 0.5)

    for ji, (bx, by, bz) in enumerate(f1_positions):
        # Controlled golden-orange Mach-diamond jet attached FLUSH right at each F-1 nozzle exit (ZERO gap between nozzles & exhaust!)
        j_start = rocket["root"].matrix_world @ Vector((bx, by, bz + 0.4))
        build_cinema_ignition_plume(
            f"Onboard_F1Jet_{ji}",
            loc=j_start + trail_dir * 29.0,
            radius_bottom=3.6,
            radius_top=1.55,
            depth=58.0,
            rot_quat=(-trail_dir).to_track_quat("Z", "Y"),
            core_strength=22.0,
            outer_strength=14.0,
            noise_scale=0.36,
            spark_count=0,
            spark_radius=0.0,
        )
    build_cinema_ignition_plume(
        "Onboard_CinemaIgnition",
        loc=Vector((0.0, 0.0, -32.0)) + trail_dir * 210.0,
        radius_bottom=54.0,
        radius_top=8.0,
        depth=420.0,
        rot_quat=(-trail_dir).to_track_quat("Z", "Y"),
        core_strength=16.0,
        outer_strength=11.0,
        noise_scale=0.10,
        spark_count=0,
        spark_radius=0.0,
    )

    mat_trail = make_continuous_plume_mat(
        "Onboard_ContinuousPlume",
        density=9.8,
        color=(0.94, 0.92, 0.88),
        noise_scale=0.032,
        anisotropy=0.72,
        fire_length_z=0.0,
        fire_strength=0.0,
        is_fire_only=False,
        shadow_density_mult=0.20,
        taper_ratio=12.0 / 195.0,
    )
    tnt = mat_trail.node_tree
    tpv = next((n for n in tnt.nodes if n.type == "VOLUME_PRINCIPLED"), None)
    if tpv and tpv.inputs["Density"].is_linked:
        td_sock = tpv.inputs["Density"].links[0].from_socket
        tpv.inputs["Emission Color"].default_value = (1.0, 0.90, 0.78, 1.0)
        tem = tnt.nodes.new("ShaderNodeMath")
        tem.operation = "MULTIPLY"
        tem.inputs[1].default_value = 0.14
        tnt.links.new(td_sock, tem.inputs[0])
        tnt.links.new(tem.outputs["Value"], tpv.inputs["Emission Strength"])
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=195.0, radius2=12.0, depth=trail_len, location=trail_mid)
    plume = bpy.context.active_object
    plume.name = "Onboard_ContinuousPlume"
    plume.rotation_mode = "QUATERNION"
    plume.rotation_quaternion = (-trail_dir).to_track_quat("Z", "Y")
    plume.visible_shadow = False
    plume.data.materials.append(mat_trail)

    make_light("Onboard_Sun", "SUN", (-600.0, -400.0, 600.0), (48.0, 0.0, -48.0), 7.2, (1.0, 0.96, 0.90), angle_deg=0.6)
    make_light("Onboard_EarthBounce", "AREA", (-40.0, 20.0, -40.0), (145.0, 0.0, 25.0), 22000.0, (0.48, 0.74, 1.0), size=45.0, visible_volume=False)
    make_light("Onboard_Exhaust", "POINT", (0.0, 0.0, -14.0), (0, 0, 0), 110000.0, (1.0, 0.44, 0.08), size=5.5, visible_volume=False)

    horizon_world = Vector((-7200.0, 28000.0, -8200.0))
    marks = {
        "bells": Vector((0.0, 0.0, 0.6)),
        "pad": pad_world,
        "horizon": horizon_world,
    }
    # Pulled-back 18mm onboard camera showing 4-5 exposed F-1 bells & plume plunging toward lower center over Cape Canaveral coastline!
    eye = Vector((-12.5, -31.5, 29.0))
    return eye, marks, 18.0


# ---------------------------------------------------------------------------
# CUT 06: SEPARATION (f385, 65mm) — Precision Machined Stage 1 + Upper Stage/LES + HD Orbital Earth
# ---------------------------------------------------------------------------
def build_cut06_separation(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # PHOTOREALISTIC NASA ORBITAL EARTH LIMB + SWIRLING 3D CYCLONIC CLOUDS + ELECTRIC-BLUE RAYLEIGH RIM + PITCH-BLACK SPACE (Window-mapped IsCameraRay!)
    sep_bg_path = sat_dir / "separation_earth_limb_bg.jpg"
    if sep_bg_path.is_file():
        world = bpy.data.worlds.new("S05_SepOrbitalEarthWorld")
        scene.world = world
        world.use_nodes = True
        wnt = world.node_tree
        wnt.nodes.clear()
        wout = wnt.nodes.new("ShaderNodeOutputWorld")
        wlp = wnt.nodes.new("ShaderNodeLightPath")
        wbg_cam = wnt.nodes.new("ShaderNodeBackground")
        wbg_cam.inputs["Strength"].default_value = 1.05
        wtc = wnt.nodes.new("ShaderNodeTexCoord")
        # Shift Window Y UP by +0.26 so Earth limb sits cleanly in the lower 1/3, silhouetting the entire separating Saturn V against PITCH-BLACK SPACE (matching storyboard!)
        wmap = wnt.nodes.new("ShaderNodeMapping")
        wmap.inputs["Location"].default_value = (0.0, 0.26, 0.0)
        wtex = wnt.nodes.new("ShaderNodeTexImage")
        wtex.image = bpy.data.images.load(str(sep_bg_path), check_existing=True)
        wtex.extension = "EXTEND"
        wnt.links.new(wtc.outputs["Window"], wmap.inputs["Vector"])
        wnt.links.new(wmap.outputs["Vector"], wtex.inputs["Vector"])
        wnt.links.new(wtex.outputs["Color"], wbg_cam.inputs["Color"])
        wbg_amb = wnt.nodes.new("ShaderNodeBackground")
        wbg_amb.inputs["Color"].default_value = (0.01, 0.02, 0.04, 1.0)
        wbg_amb.inputs["Strength"].default_value = 0.02
        wmix = wnt.nodes.new("ShaderNodeMixShader")
        wnt.links.new(wlp.outputs["Is Camera Ray"], wmix.inputs["Fac"])
        wnt.links.new(wbg_amb.outputs["Background"], wmix.inputs[1])
        wnt.links.new(wbg_cam.outputs["Background"], wmix.inputs[2])
        wnt.links.new(wmix.outputs["Shader"], wout.inputs["Surface"])
    else:
        set_gradient_world(scene, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), strength=0.0)

    # Crisp orbital Hasselblad optics (subtle -0.05 distortion so Earth limb & separating Saturn V stages lock cleanly!)
    setup_cinematic_compositor(scene, glare_threshold=1.8, glare_mix=-0.34, glare_size=7, vignette_strength=0.0, lens_distort=-0.05, lens_dispersion=0.004)

    axis_deg = 27.0
    pitch_y = 90.0 - axis_deg
    axis_root = bpy.data.objects.new("Sep_Axis", None)
    scene.collection.objects.link(axis_root)
    axis_root.rotation_euler = (0.0, math.radians(pitch_y), 0.0)
    bpy.context.view_layer.update()

    # 1. VERIFIED Tripo 8K Saturn V bisected at S-IC/S-II interstage — WIDENED dark-space separation gap + WEATHERED PANEL-CORRUGATED S-IC HULL, FULL-LENGTH 3D-FLUTED F-1 BELLS & SMOOTH FLUSH FINS!
    import bmesh
    sep_scale = 0.44
    spent = place_saturn_v_hero(lib, name="Sep_SpentStage", total_height=110.54 * sep_scale, loc=(0.0, 0.0, -23.5), rot_deg=(0.0, 0.0, 185.0), mode="stage1")
    spent["root"].scale = (1.10, 1.10, 1.0)
    spent["root"].parent = axis_root
    # Bisect Tripo FBX aft end cleanly below z=6.2 so ZERO original FBX fins/bells overlap our crisp precision aft fairings, titanium fins & 5x F-1 bells!
    bpy.context.view_layer.update()
    sp_inv = spent["root"].matrix_world.inverted()
    for obj_sp in list(bpy.data.objects):
        if obj_sp.type == "MESH":
            p_sp = obj_sp.parent
            while p_sp is not None and p_sp != spent["root"]:
                p_sp = p_sp.parent
            if p_sp == spent["root"]:
                lxf = sp_inv @ obj_sp.matrix_world
                bm_sp = bmesh.new()
                bm_sp.from_mesh(obj_sp.data)
                bmesh.ops.transform(bm_sp, matrix=lxf, verts=bm_sp.verts)
                bmesh.ops.bisect_plane(
                    bm_sp,
                    geom=bm_sp.verts[:] + bm_sp.edges[:] + bm_sp.faces[:],
                    plane_co=Vector((0.0, 0.0, 6.2)),
                    plane_no=Vector((0.0, 0.0, 1.0)),
                    clear_inner=True,
                    clear_outer=False,
                )
                bm_sp.to_mesh(obj_sp.data)
                bm_sp.free()
                obj_sp.data.update()
                obj_sp.parent = spent["root"]
                obj_sp.matrix_basis = Matrix.Identity(4)
    # Detailed weathered corrugated Saturn V S-IC hull shader with quadrant black roll pattern, stringer flutes, panel seams & soot grime (ZERO flat white cylinder!)
    mat_sep_wht = bpy.data.materials.new("Sep_CorrugWeatheredS1")
    mat_sep_wht.use_nodes = True
    swnt = mat_sep_wht.node_tree
    swbsdf = swnt.nodes["Principled BSDF"]
    swbsdf.inputs["Metallic"].default_value = 0.24
    swtc = swnt.nodes.new("ShaderNodeTexCoord")
    swsep = swnt.nodes.new("ShaderNodeSeparateXYZ")
    swnt.links.new(swtc.outputs["Object"], swsep.inputs["Vector"])
    swat = swnt.nodes.new("ShaderNodeMath")
    swat.operation = "ARCTAN2"
    swnt.links.new(swsep.outputs["Y"], swat.inputs[0])
    swnt.links.new(swsep.outputs["X"], swat.inputs[1])
    sw2t = swnt.nodes.new("ShaderNodeMath")
    sw2t.operation = "MULTIPLY"
    sw2t.inputs[1].default_value = 2.0
    swnt.links.new(swat.outputs["Value"], sw2t.inputs[0])
    swcos = swnt.nodes.new("ShaderNodeMath")
    swcos.operation = "COSINE"
    swnt.links.new(sw2t.outputs["Value"], swcos.inputs[0])
    swq = swnt.nodes.new("ShaderNodeMath")
    swq.operation = "GREATER_THAN"
    swq.inputs[1].default_value = 0.0
    swnt.links.new(swcos.outputs["Value"], swq.inputs[0])
    swz1 = swnt.nodes.new("ShaderNodeMath")
    swz1.operation = "GREATER_THAN"
    swz1.inputs[1].default_value = -6.0
    swnt.links.new(swsep.outputs["Z"], swz1.inputs[0])
    swz2 = swnt.nodes.new("ShaderNodeMath")
    swz2.operation = "LESS_THAN"
    swz2.inputs[1].default_value = 1.5
    swnt.links.new(swsep.outputs["Z"], swz2.inputs[0])
    swzb = swnt.nodes.new("ShaderNodeMath")
    swzb.operation = "MULTIPLY"
    swnt.links.new(swz1.outputs["Value"], swzb.inputs[0])
    swnt.links.new(swz2.outputs["Value"], swzb.inputs[1])
    swbmask = swnt.nodes.new("ShaderNodeMath")
    swbmask.operation = "MULTIPLY"
    swnt.links.new(swq.outputs["Value"], swbmask.inputs[0])
    swnt.links.new(swzb.outputs["Value"], swbmask.inputs[1])
    swn = swnt.nodes.new("ShaderNodeTexNoise")
    swn.inputs["Scale"].default_value = 1.6
    swn.inputs["Detail"].default_value = 10.0
    swnt.links.new(swtc.outputs["Object"], swn.inputs["Vector"])
    swmix_w = swnt.nodes.new("ShaderNodeMix")
    swmix_w.data_type = "RGBA"
    swmix_w.inputs[6].default_value = (0.54, 0.55, 0.56, 1.0)
    swmix_w.inputs[7].default_value = (0.88, 0.88, 0.86, 1.0)
    swnt.links.new(swn.outputs["Fac"], swmix_w.inputs[0])
    swmix_r = swnt.nodes.new("ShaderNodeMix")
    swmix_r.data_type = "RGBA"
    swmix_r.inputs[7].default_value = (0.035, 0.038, 0.042, 1.0)
    swnt.links.new(swbmask.outputs["Value"], swmix_r.inputs[0])
    swnt.links.new(swmix_w.outputs[2], swmix_r.inputs[6])
    swnt.links.new(swmix_r.outputs[2], swbsdf.inputs["Base Color"])
    swrm = swnt.nodes.new("ShaderNodeMapRange")
    swrm.clamp = True
    swrm.inputs["From Min"].default_value = 0.28
    swrm.inputs["From Max"].default_value = 0.72
    swrm.inputs["To Min"].default_value = 0.28
    swrm.inputs["To Max"].default_value = 0.62
    swnt.links.new(swn.outputs["Fac"], swrm.inputs["Value"])
    swnt.links.new(swrm.outputs["Result"], swbsdf.inputs["Roughness"])
    swfreq = swnt.nodes.new("ShaderNodeMath")
    swfreq.operation = "MULTIPLY"
    swfreq.inputs[1].default_value = 64.0
    swnt.links.new(swat.outputs["Value"], swfreq.inputs[0])
    swrib = swnt.nodes.new("ShaderNodeMath")
    swrib.operation = "SINE"
    swnt.links.new(swfreq.outputs["Value"], swrib.inputs[0])
    swbmp = swnt.nodes.new("ShaderNodeBump")
    swbmp.inputs["Strength"].default_value = 0.55
    swbmp.inputs["Distance"].default_value = 0.04
    swnt.links.new(swrib.outputs["Value"], swbmp.inputs["Height"])
    swnt.links.new(swbmp.outputs["Normal"], swbsdf.inputs["Normal"])

    mat_sep_blk = make_pbr_mat("Sep_InterstageBlack", (0.035, 0.038, 0.042), roughness=0.48, metallic=0.28, noise_scale=2.8, noise_amp=0.18, bump_strength=0.14)
    mat_sep_cav = make_pbr_mat("Sep_OpenCavityDark", (0.02, 0.022, 0.026), roughness=0.60, metallic=0.80, noise_scale=4.0, noise_amp=0.20, bump_strength=0.18)
    mat_sep_f1 = make_pbr_mat("Sep_F1NozzleMetal", (0.14, 0.145, 0.16), roughness=0.34, metallic=0.90, noise_scale=6.0, noise_amp=0.18, bump_strength=0.20)
    mat_sep_band = make_pbr_mat("Sep_F1BandMetal", (0.28, 0.29, 0.32), roughness=0.28, metallic=0.94, noise_scale=8.0, noise_amp=0.16, bump_strength=0.14)
    mat_sep_fin = make_pbr_mat("Sep_AftFinTitanium", (0.48, 0.50, 0.52), roughness=0.68, metallic=0.18, noise_scale=3.0, noise_amp=0.22, bump_strength=0.18)
    # CLEAN CAGE-FREE HIGH-DETAIL 3D-FLUTED CONCAVE 5x F-1 BELLS ON SPENT S-IC STAGE (ZERO skeletal cage tangling with fins/fairings!)
    for fi_s, (fx_s, fy_s) in enumerate([(0.0, 0.0), (1.35, 1.35), (-1.35, 1.35), (1.35, -1.35), (-1.35, -1.35)]):
        bm_sf1 = bmesh.new()
        s_rings, s_segs = 14, 48
        s_rv = []
        for ri in range(s_rings + 1):
            t = ri / float(s_rings)
            z_r = t * 3.6
            r_base = 0.96 - 0.56 * (t ** 0.68)
            row = []
            for si in range(s_segs):
                a_s = si * (2.0 * math.pi / s_segs)
                flute = 0.028 if (si % 2 == 0) else -0.014
                rr = r_base + flute * (1.0 - 0.3 * t)
                row.append(bm_sf1.verts.new((math.cos(a_s) * rr, math.sin(a_s) * rr, z_r)))
            s_rv.append(row)
        for ri in range(s_rings):
            for si in range(s_segs):
                si_n = (si + 1) % s_segs
                bm_sf1.faces.new((s_rv[ri][si], s_rv[ri][si_n], s_rv[ri + 1][si_n], s_rv[ri + 1][si]))
        msf1 = bpy.data.meshes.new(f"Sep_F1Bell_{fi_s}")
        bm_sf1.to_mesh(msf1)
        bm_sf1.free()
        osf1 = bpy.data.objects.new(f"Sep_F1Bell_{fi_s}", msf1)
        scene.collection.objects.link(osf1)
        osf1.location = (fx_s, fy_s, -1.35)
        set_smooth_shading(osf1, True)
        osf1.data.materials.append(mat_sep_f1)
        osf1.parent = spent["root"]
        for tb_s, mrb_s in ((0.02, 0.072), (0.28, 0.060), (0.56, 0.082), (0.80, 0.088)):
            rb_s = 0.96 - 0.56 * (tb_s ** 0.68) + 0.035
            bpy.ops.mesh.primitive_torus_add(major_segments=36, minor_segments=10, major_radius=rb_s, minor_radius=mrb_s, location=(fx_s, fy_s, -1.35 + tb_s * 3.6))
            sbr = bpy.context.active_object
            set_smooth_shading(sbr, True)
            sbr.data.materials.append(mat_sep_band)
            sbr.parent = spent["root"]
    # 4 Conical S-IC engine fairings & smooth flush beveled titanium aft fins (anchored deep into skirt r=1.55 -> ZERO shard-like triangles!)
    for fi_a in range(4):
        ang_a = math.radians(fi_a * 90.0 + 45.0)
        ca_a, sa_a = math.cos(ang_a), math.sin(ang_a)
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=1.22, radius2=0.30, depth=5.6, location=(ca_a * 2.15, sa_a * 2.15, 2.8))
        spod = bpy.context.active_object
        spod.rotation_euler = (0.0, 0.0, ang_a)
        set_smooth_shading(spod, True)
        spod.data.materials.append(mat_sep_wht)
        spod.parent = spent["root"]
        bm_sf = bmesh.new()
        tr_s, tt_s = 0.34, 0.12
        v0 = bm_sf.verts.new((0.0, 0.0, 4.6))
        v1 = bm_sf.verts.new((0.0, -tr_s, 2.3))
        v2 = bm_sf.verts.new((0.0,  tr_s, 2.3))
        v3 = bm_sf.verts.new((0.0, 0.0, 0.3))
        v4 = bm_sf.verts.new((2.15, 0.0, 2.4))
        v5 = bm_sf.verts.new((2.15, -tt_s, 1.3))
        v6 = bm_sf.verts.new((2.15,  tt_s, 1.3))
        v7 = bm_sf.verts.new((2.15, 0.0, 0.3))
        bm_sf.faces.new((v0, v1, v5, v4))
        bm_sf.faces.new((v1, v3, v7, v5))
        bm_sf.faces.new((v0, v4, v6, v2))
        bm_sf.faces.new((v2, v6, v7, v3))
        bm_sf.faces.new((v4, v5, v7, v6))
        bm_sf.faces.new((v0, v2, v3, v1))
        bmesh.ops.bevel(bm_sf, geom=bm_sf.edges[:], offset=0.05, segments=3, affect="EDGES")
        msf = bpy.data.meshes.new(f"Sep_AftFin_{fi_a}")
        bm_sf.to_mesh(msf)
        bm_sf.free()
        osf = bpy.data.objects.new(f"Sep_AftFin_{fi_a}", msf)
        scene.collection.objects.link(osf)
        osf.location = (ca_a * 1.55, sa_a * 1.55, 0.0)
        osf.rotation_euler = (0.0, 0.0, ang_a)
        set_smooth_shading(osf, True)
        osf.data.materials.append(mat_sep_fin)
        osf.parent = spent["root"]
    # Detailed corrugated S-IC hull sleeve stopping cleanly at z=18.1 (z=-5.4 in axis_root -> ZERO white solid cap blocking open interstage cavity!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=2.54, depth=13.2, location=(0.0, 0.0, 11.4))
    sp_slv = bpy.context.active_object
    set_smooth_shading(sp_slv, True)
    sp_slv.data.materials.append(mat_sep_wht)
    sp_slv.parent = spent["root"]
    for sp_rz in (8.4, 11.4, 14.4, 16.8):
        bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=10, major_radius=2.57, minor_radius=0.06, location=(0.0, 0.0, sp_rz))
        spr = bpy.context.active_object
        set_smooth_shading(spr, True)
        spr.data.materials.append(mat_sep_blk)
        spr.parent = spent["root"]
    for sp_bz, sp_bd in ((6.2, 1.8), (17.2, 2.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.58, depth=sp_bd, location=(0.0, 0.0, sp_bz))
        sp_b = bpy.context.active_object
        set_smooth_shading(sp_b, True)
        sp_b.data.materials.append(mat_sep_blk)
        sp_b.parent = spent["root"]
    # TRUE OPEN HOLLOW S-IC/S-II INTERSTAGE COLLAR (end_fill_type='NOTHING' -> dark open interior cavity with exposed dome, ribs & pipes 100% VISIBLE!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=2.80, depth=2.6, end_fill_type="NOTHING", location=(0.0, 0.0, -4.4))
    sp_col = bpy.context.active_object
    set_smooth_shading(sp_col, True)
    sp_col.data.materials.append(mat_sep_blk)
    sp_col.parent = axis_root
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=14, major_radius=2.80, minor_radius=0.22, location=(0.0, 0.0, -3.1))
    sp_rim = bpy.context.active_object
    set_smooth_shading(sp_rim, True)
    sp_rim.data.materials.append(mat_sep_cav)
    sp_rim.parent = axis_root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.95, location=(0.0, 0.0, -4.3))
    sp_dome = bpy.context.active_object
    sp_dome.scale = (1.0, 1.0, 0.62)
    set_smooth_shading(sp_dome, True)
    sp_dome.data.materials.append(make_pbr_mat("Sep_TankDome", (0.58, 0.60, 0.64), roughness=0.26, metallic=0.90))
    sp_dome.parent = axis_root
    for rib_s in range(8):
        rsa = rib_s * (math.pi / 4.0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(math.cos(rsa) * 2.25, math.sin(rsa) * 2.25, -3.9))
        srb = bpy.context.active_object
        srb.scale = (0.42, 0.16, 1.2)
        srb.rotation_euler = (0.0, 0.0, rsa)
        srb.data.materials.append(mat_sep_cav)
        srb.parent = axis_root
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=1.6, location=(math.cos(rsa) * 1.45, math.sin(rsa) * 1.45, -3.7))
        sp_p = bpy.context.active_object
        sp_p.rotation_euler = (0.0, math.radians(38.0), rsa)
        sp_p.data.materials.append(make_pbr_mat("Sep_ManifoldPipe", (0.62, 0.60, 0.56), roughness=0.28, metallic=0.92))
        sp_p.parent = axis_root
    # Subtle directional interior light revealing dark-metallic exposed cryogenic tank dome, ribs & pipes inside open Stage 1
    cav_l = make_light("Sep_CavityFlash", "POINT", (0.0, 0.0, -5.0), (0, 0, 0), 220.0, (1.0, 0.84, 0.62), size=0.8, visible_volume=False)
    cav_l.parent = axis_root

    upper = place_saturn_v_hero(lib, name="Sep_UpperStage", total_height=110.54 * sep_scale, loc=(0.0, 0.0, 9.8), rot_deg=(0.0, 0.0, 185.0), mode="upper")
    # Fuller commanding S-II / S-IVB / Apollo CSM upper stack proportions matching storyboard!
    upper["root"].scale = (1.12, 1.12, 1.18)
    upper["root"].parent = axis_root
    nose_local = Vector((0.0, 0.0, upper["nose_local"].z * 1.18))

    # Explicit LIT WEATHERED GUNMETAL 5x J-2 engine cluster & machined interstage ring bolted FLUSH onto S-II black aft skirt (NOT bright chrome!)
    mat_j2_metal = make_pbr_mat("Sep_J2Metal", (0.24, 0.25, 0.28), roughness=0.40, metallic=0.84, noise_scale=3.5, noise_amp=0.22, bump_strength=0.22)
    mat_j2_throat = make_emissive_mat("Sep_J2ThroatGlow", (0.58, 0.82, 1.0), 16.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.62, depth=0.75, location=(0.0, 0.0, 9.55))
    ir = bpy.context.active_object
    set_smooth_shading(ir, True)
    ir.data.materials.append(mat_j2_metal)
    ir.parent = axis_root
    for jx, jy in [(0.0, 0.0), (1.28, 1.28), (-1.28, 1.28), (1.28, -1.28), (-1.28, -1.28)]:
        bpy.ops.mesh.primitive_cone_add(vertices=36, radius1=0.78, radius2=0.34, depth=2.6, location=(jx, jy, 7.95))
        jb = bpy.context.active_object
        set_smooth_shading(jb, True)
        jb.data.materials.append(mat_j2_metal)
        jb.parent = axis_root
        bpy.ops.mesh.primitive_torus_add(major_segments=36, minor_segments=10, major_radius=0.79, minor_radius=0.06, location=(jx, jy, 6.72))
        jr = bpy.context.active_object
        set_smooth_shading(jr, True)
        jr.data.materials.append(mat_sep_band)
        jr.parent = axis_root
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.58, depth=0.15, location=(jx, jy, 6.85))
        jt = bpy.context.active_object
        jt.data.materials.append(mat_j2_throat)
        jt.parent = axis_root
    # Dedicated J-2 pre-ignition illumination lighting all 5 J-2 bells & S-II aft skirt dramatically across the widened gap!
    j2_lit = make_light("Sep_J2ClusterLight", "POINT", (0.0, -2.5, 5.8), (0, 0, 0), 1800.0, (0.76, 0.88, 1.0), size=1.4, visible_volume=False)
    j2_lit.parent = axis_root

    # Enhance aerospace metallic hull panel seams, subtle thermal weathering & specular roughness contrast on Saturn V (ZERO plastic look!)
    for obj_s in bpy.data.objects:
        if obj_s.type == "MESH" and (obj_s.name.startswith("Sep_") or (obj_s.parent and obj_s.parent.name.startswith("Sep_"))):
            for m in obj_s.data.materials:
                if not m or not m.use_nodes:
                    continue
                mnt = m.node_tree
                bsdf = mnt.nodes.get("Principled BSDF")
                if not bsdf:
                    continue
                if "Metallic" in bsdf.inputs and not bsdf.inputs["Metallic"].is_linked:
                    bsdf.inputs["Metallic"].default_value = max(bsdf.inputs["Metallic"].default_value, 0.24)
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    g_n = mnt.nodes.new("ShaderNodeNewGeometry")
                    n_pan = mnt.nodes.new("ShaderNodeTexNoise")
                    n_pan.inputs["Scale"].default_value = 3.2
                    n_pan.inputs["Detail"].default_value = 8.0
                    mnt.links.new(g_n.outputs["Position"], n_pan.inputs["Vector"])
                    rm_p = mnt.nodes.new("ShaderNodeMapRange")
                    rm_p.clamp = True
                    rm_p.inputs["From Min"].default_value = 0.28
                    rm_p.inputs["From Max"].default_value = 0.72
                    rm_p.inputs["To Min"].default_value = 0.20
                    rm_p.inputs["To Max"].default_value = 0.56
                    mnt.links.new(n_pan.outputs["Fac"], rm_p.inputs["Value"])
                    mnt.links.new(rm_p.outputs["Result"], bsdf.inputs["Roughness"])
                    if not bsdf.inputs["Normal"].is_linked:
                        brk_p = mnt.nodes.new("ShaderNodeTexBrick")
                        brk_p.offset = 0.0
                        brk_p.inputs["Scale"].default_value = 1.4
                        brk_p.inputs["Mortar Size"].default_value = 0.015
                        mnt.links.new(g_n.outputs["Position"], brk_p.inputs["Vector"])
                        bmp_p = mnt.nodes.new("ShaderNodeBump")
                        bmp_p.inputs["Strength"].default_value = 0.14
                        bmp_p.inputs["Distance"].default_value = 0.02
                        mnt.links.new(brk_p.outputs["Fac"], bmp_p.inputs["Height"])
                        mnt.links.new(bmp_p.outputs["Normal"], bsdf.inputs["Normal"])

    # 2. Controlled storyboard ullage & retrorocket braking streaks + subtle cool cryogenic separation mist (NOT over-hot fireball!)
    for rx in (-2.7, 2.7):
        build_cinema_ignition_plume(
            f"Sep_Ullage_{rx:+.1f}",
            loc=(rx, 0.0, 3.8),
            radius_bottom=0.85,
            radius_top=0.20,
            depth=8.2,
            parent=axis_root,
            core_strength=26.0,
            outer_strength=14.0,
            noise_scale=1.4,
            spark_count=0,
            spark_radius=0.0,
        )
        # Controlled S-IC retrorocket braking sparks firing forward-outward from spent Stage 1!
        for ry in (-1.3, 1.3):
            build_cinema_ignition_plume(
                f"Sep_Retro_{rx:+.1f}_{ry:+.1f}",
                loc=(rx * 1.12, ry, -4.6),
                radius_bottom=0.78,
                radius_top=0.18,
                depth=7.8,
                parent=axis_root,
                rot_quat=Vector((rx * 0.45, ry * 0.28, 1.0)).normalized().to_track_quat("-Z", "Y"),
                core_strength=28.0,
                outer_strength=14.0,
                noise_scale=1.5,
                spark_count=0,
                spark_radius=0.0,
            )
    mat_j2_glow = make_continuous_plume_mat(
        "Sep_J2BlueIgnition",
        density=0.68,
        color=(0.56, 0.84, 1.0),
        noise_scale=0.65,
        anisotropy=0.76,
        fire_length_z=0.92,
        fire_strength=26.0,
        is_fire_only=True,
        shadow_density_mult=0.04,
        taper_ratio=1.2 / 4.2,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=4.2, radius2=1.2, depth=7.4, location=(0.0, 0.0, 3.6))
    j2_gl = bpy.context.active_object
    j2_gl.parent = axis_root
    j2_gl.visible_shadow = False
    j2_gl.data.materials.append(mat_j2_glow)

    # 3. Delicate translucent 5-layered cryogenic vapor mist (density=0.28..0.36 -> NEVER hides open interstage cavity or gleaming J-2 bells!)
    for gi, (gloc, gsc, gdens, gnsc) in enumerate([
        ((0.0, 0.0, 1.8), (10.2, 10.2, 11.0), 0.34, 0.60),
        ((-2.8, 1.0, -2.4), (8.4, 8.4, 8.6), 0.30, 0.70),
        ((2.8, -1.0, 4.6), (8.6, 8.6, 9.0), 0.28, 0.66),
        ((-1.2, -1.6, 0.2), (7.4, 7.4, 7.8), 0.32, 0.74),
        ((1.6, 1.8, -1.2), (7.2, 7.2, 7.6), 0.28, 0.72),
    ]):
        gmat = make_continuous_cloud_deck_mat(
            f"Sep_VaporPuff_{gi}",
            density=gdens,
            color=(0.90, 0.95, 1.0),
            noise_scale=gnsc,
            coverage_min=0.40,
            coverage_max=0.60,
            anisotropy=0.72,
            shadow_density_mult=0.22,
        )
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.68, location=gloc)
        gpuff = bpy.context.active_object
        gpuff.scale = gsc
        gpuff.parent = axis_root
        gpuff.visible_shadow = False
        gpuff.data.materials.append(gmat)

    # Thick 3D machined metallic & charred aerospace fragments tumbling across the widened separation gap!
    mat_foil_alu = make_pbr_mat("Sep_FoilAlu", (0.58, 0.60, 0.64), roughness=0.28, metallic=0.90)
    mat_foil_dark = make_pbr_mat("Sep_CharredDebris", (0.16, 0.16, 0.18), roughness=0.52, metallic=0.76)
    rng = random.Random(606)
    for i in range(180):
        ang_d = rng.uniform(0.0, 2.0 * math.pi)
        rad_d = rng.uniform(1.8, 6.4)
        ix = math.cos(ang_d) * rad_d
        iy = math.sin(ang_d) * rad_d * 0.75
        iz = rng.uniform(-5.4, 6.8)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(ix, iy, iz))
        shard = bpy.context.active_object
        shard.scale = (rng.uniform(0.08, 0.22), rng.uniform(0.06, 0.16), rng.uniform(0.04, 0.12))
        shard.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        shard.data.materials.append(mat_foil_dark if i % 2 == 0 else mat_foil_alu)
        shard.parent = axis_root

    # 4. Earth limb reference point for camera marks (Earth visuals rendered cleanly via photorealistic orbital backdrop plate!)
    earth_r = 1200.0
    earth_center = Vector((16.0, 180.0, -earth_r - 34.0))

    # Crisp balanced orbital sunlight (5.2 -> rich metallic shading on S-IC without blowing out white!) + blue Earthshine bounce!
    make_light("Sep_SpaceSun", "SUN", (-300.0, -200.0, 400.0), (36.0, 0.0, 42.0), 5.2, (1.0, 0.97, 0.92), angle_deg=0.53)
    make_light("Sep_Earthshine", "AREA", (0.0, -40.0, -65.0), (165.0, 0.0, 0.0), 240000.0, (0.24, 0.68, 1.0), size=110.0, visible_volume=False)

    bpy.context.view_layer.update()
    marks = {
        "nose": upper["root"].matrix_world @ (nose_local * 0.56),
        "spent_rim": spent["root"].matrix_world @ Vector((0.0, 0.0, 18.0)),
        "earth_limb": earth_center + Vector((0.0, 0.0, earth_r * 1.008)),
    }
    # Balanced 65mm storyboard framing: ENTIRE S-IC + 5x F-1 bells AND upper stack comfortably inside frame above curved Earth limb!
    eye = Vector((-12.0, -130.0, 8.5))
    return eye, marks, 0.0


BUILDERS = {
    "cabin": build_cut01_cabin,
    "trench": build_cut02_trench,
    "tower": build_cut03_tower,
    "ascent": build_cut04_ascent,
    "onboard": build_cut05_onboard,
    "separation": build_cut06_separation,
}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--cut", type=int, required=True, choices=range(1, 7))
    parser.add_argument("--profile", choices=DURATIONS, default="standard")
    parser.add_argument("--tripo-dir", type=Path, required=True)
    parser.add_argument("--sat-dir", type=Path, default=Path("/content/s05_earth_sat"))
    parser.add_argument("--sha-file", type=Path, default=REPO_ROOT / "docs/opening-previs/tripo_blender.sha256")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    shots = list(plan(args.profile))
    shot = shots[args.cut - 1]
    scene = reset_scene(shot["frame"])
    sha_table = load_sha_table(args.sha_file)
    lib = AssetLibrary(args.tripo_dir, sha_table)

    eye, marks, roll = BUILDERS[shot["name"]](scene, shot, lib, args.tripo_dir, args.sat_dir)
    primary_key = next(iter(shot["marks"]))
    configure_camera(scene, shot, eye, marks[primary_key], roll_deg=roll)
    render_still(shot, marks, args.out)

    meta_path = args.out / f"cut{shot['cut']:02d}_f{shot['frame']:03d}.json"
    meta = json.loads(meta_path.read_text())
    meta["verified_assets"] = lib.verified
    meta["blender_version"] = bpy.app.version_string
    meta_path.write_text(json.dumps(meta, indent=2))
    print(f"[STEP_A_DONE] cut={shot['cut']} name={shot['name']} frame={shot['frame']} delta_px={meta['delta_px']}")


if __name__ == "__main__":
    main()
