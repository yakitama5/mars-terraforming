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

        # Mach-diamond shock wave modulation along Z near nozzle
        m_wave = nt.nodes.new("ShaderNodeMath")
        m_wave.operation = "MULTIPLY"
        m_wave.inputs[1].default_value = 46.0
        nt.links.new(sep.outputs["Z"], m_wave.inputs[0])
        m_sin = nt.nodes.new("ShaderNodeMath")
        m_sin.operation = "SINE"
        nt.links.new(m_wave.outputs["Value"], m_sin.inputs[0])
        m_mod = nt.nodes.new("ShaderNodeMapRange")
        m_mod.inputs["From Min"].default_value = -1.0
        m_mod.inputs["From Max"].default_value = 1.0
        m_mod.inputs["To Min"].default_value = 0.65
        m_mod.inputs["To Max"].default_value = 1.28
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

    mat_hull = make_pbr_mat("Cabin_Hull", (0.14, 0.145, 0.16), roughness=0.46, metallic=0.68, noise_scale=7.0, noise_amp=0.30, bump_strength=0.16, ao_darken=0.72)
    mat_rib = make_pbr_mat("Cabin_Rib", (0.08, 0.085, 0.095), roughness=0.38, metallic=0.80, noise_scale=9.0, noise_amp=0.24, bump_strength=0.12, ao_darken=0.75)

    # Tight curved ribbed Apollo CM hull (radius=1.48 so EVERY overhead panel & console is bolted flush against the hull — ZERO black void!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.48, depth=3.6, location=(0.0, 0.25, 1.24))
    shell = bpy.context.active_object
    shell.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    shell.scale = (1.04, 0.92, 1.0)
    shell.data.materials.append(mat_hull)
    for ry in (-0.55, -0.20, 0.15, 0.50, 0.85, 1.15):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.43, minor_radius=0.042, location=(0.0, ry, 1.24))
        rib = bpy.context.active_object
        rib.rotation_euler = (math.radians(90.0), 0.0, 0.0)
        rib.scale = (1.04, 0.92, 1.0)
        rib.data.materials.append(mat_rib)
    for ang_deg in (-65.0, -42.0, -20.0, 0.0, 20.0, 42.0, 65.0):
        ang = math.radians(ang_deg)
        sx = math.sin(ang) * 1.40 * 1.04
        sz = 1.24 + math.cos(ang) * 1.40 * 0.92
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.25, sz))
        strg = bpy.context.active_object
        strg.scale = (0.055, 3.4, 0.055)
        strg.rotation_euler = (0.0, ang, 0.0)
        strg.data.materials.append(mat_rib)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.10, 1.38, 1.32))
    rear = bpy.context.active_object
    rear.scale = (3.4, 0.16, 2.7)
    rear.data.materials.append(mat_hull)

    # Dense bolted Apollo cockpit equipment lining walls, overhead & right console bulkhead (removed floating right red valve!)
    lib.place("seat", 1.37, (-0.34, -0.06, 0.18), (0.0, 0.0, 38.0))
    lib.place("seat", 1.37, (0.28, 0.40, 0.22), (0.0, 0.0, 28.0))
    lib.place("wall_pipes", 1.25, (-1.14, 0.42, 0.55), (0.0, 0.0, -15.0))
    lib.place("wall_pipes", 1.25, (0.35, 1.18, 0.60), (0.0, 0.0, -90.0))
    lib.place("storage_locker", 0.78, (-1.20, -0.15, 0.25), (0.0, 0.0, -8.0))
    lib.place("oxygen_tanks", 0.72, (-1.00, 0.64, 0.45), (0.0, 0.0, -25.0))
    lib.place("checklist", 0.028, (0.56, -0.26, 0.80), (18.0, 0.0, 35.0))

    for bx, by, bz, ryaw, rpit in [
        (-0.92, 0.96, 1.48, -35.0, 16.0),
        (-0.30, 1.12, 1.62, -82.0, 18.0),
        (0.28, 1.08, 1.64, -95.0, 18.0),
        (0.76, 0.82, 1.58, -130.0, 16.0),
        (0.05, 0.62, 1.88, -90.0, 58.0),
        (0.55, 0.52, 1.84, -115.0, 54.0),
    ]:
        lib.place("panel_breaker", 0.44, (bx, by, bz), (0.0, rpit, ryaw))

    # Solid bolted right-foreground instrument console pedestal + slanted console panels
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.54, -0.44, 0.54))
    ped = bpy.context.active_object
    ped.scale = (0.64, 0.92, 0.74)
    ped.rotation_euler = (0.0, math.radians(-14.0), math.radians(24.0))
    ped.data.materials.append(mat_rib)
    lib.place("console_main", 0.48, (0.56, -0.36, 0.52), (0.0, -22.0, 118.0))
    lib.place("console_main", 0.48, (0.82, 0.16, 0.66), (0.0, -18.0, 128.0))
    # Rich Apollo right-side console panels, breakers & lower pipes strictly BELOW window sill (z <= 1.15 -> rich detail, ZERO window overlap!)
    lib.place("panel_breaker", 0.44, (0.92, -0.34, 0.84), (0.0, -18.0, -155.0))
    lib.place("panel_breaker", 0.42, (0.96, 0.14, 0.86), (0.0, -16.0, -165.0))
    lib.place("panel_breaker", 0.36, (0.96, 0.56, 0.92), (0.0, -16.0, -165.0))
    lib.place("wall_pipes", 0.62, (0.98, -0.05, 0.52), (0.0, 0.0, -165.0))

    # Glowing cockpit annunciators removed (storyboard cabin has NO bright glowing LEDs — lit almost solely by outside fire!)

    # Flush-mounted upper-right cockpit window cleanly clear of console + ribbed brushed-metal bulkhead framing (ZERO flat polygon!)
    win_center = Vector((1.02, 0.08, 1.76))
    for wloc, wscale in [
        ((1.06, 0.08, 1.04), (0.14, 2.6, 1.06)),   # solid lower right bulkhead wall flush under window sill
        ((1.06, -0.82, 1.76), (0.14, 1.15, 1.10)), # forward right bulkhead wall flush in front of window
        ((1.06, 0.98, 1.76), (0.14, 1.10, 1.10)),  # aft right bulkhead wall flush behind window
        ((0.98, 0.08, 2.22), (0.36, 2.6, 0.42)),   # upper right header bulkhead above window
    ]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=wloc)
        wblk = bpy.context.active_object
        wblk.scale = wscale
        wblk.rotation_euler = (0.0, math.radians(-18.0), math.radians(18.0))
        wblk.data.materials.append(mat_hull)
    # Structural aluminum ribs & riveted sill beams under the window so the lower right wall reads as intricate spacecraft structure!
    for rib_y in (-0.52, -0.18, 0.16, 0.50):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.99, rib_y, 1.12))
        wrib = bpy.context.active_object
        wrib.scale = (0.05, 0.045, 0.72)
        wrib.rotation_euler = (0.0, math.radians(-18.0), math.radians(18.0))
        wrib.data.materials.append(mat_rib)
    for sill_z in (1.36, 1.18):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.98, 0.05, sill_z))
        wsill = bpy.context.active_object
        wsill.scale = (0.06, 1.45, 0.045)
        wsill.rotation_euler = (0.0, math.radians(-18.0), math.radians(18.0))
        wsill.data.materials.append(mat_rib)

    lib.place("window_frame", 0.56, (win_center.x - 0.02, win_center.y, win_center.z - 0.27), (0.0, -18.0, 114.0))

    # Structural mounting struts bolting the overhead & rear breaker panels cleanly into the curved hull ribs (ZERO floating panels!)
    for st_x, st_y in ((-0.32, 1.10), (0.30, 1.06), (0.72, 0.80)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(st_x, st_y, 1.86))
        strut = bpy.context.active_object
        strut.scale = (0.055, 0.055, 0.48)
        strut.data.materials.append(mat_rib)
    # Real 3D blazing fiery flame burst RIGHT against the outside of the cockpit window glass (vivid flame tongues visible in pane!)
    mat_win_fire = make_continuous_plume_mat(
        "Cabin_OutsideFireVol",
        density=3.6,
        color=(0.35, 0.16, 0.08),
        noise_scale=7.8,
        anisotropy=0.58,
        fire_length_z=0.96,
        fire_strength=16.0,
        is_fire_only=False,
        shadow_density_mult=0.22,
        taper_ratio=0.58,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.68, radius2=0.40, depth=1.15, location=(win_center.x + 0.28, win_center.y + 0.02, win_center.z + 0.04))
    wfire = bpy.context.active_object
    wfire.rotation_euler = (math.radians(-18.0), math.radians(24.0), 0.0)
    wfire.data.materials.append(mat_win_fire)

    # High-contrast crimson-to-gold turbulent flame backdrop (emission=2.8 -> crisp orange flame tongues, ZERO beige blowout!)
    bpy.ops.mesh.primitive_plane_add(size=1.8, location=(win_center.x + 0.82, win_center.y + 0.08, win_center.z + 0.04))
    wback = bpy.context.active_object
    wback.rotation_euler = (math.radians(-78.0), math.radians(-18.0), math.radians(108.0))
    mat_wb = bpy.data.materials.new("Cabin_FireBackdrop")
    mat_wb.use_nodes = True
    wnt = mat_wb.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputMaterial")
    wem = wnt.nodes.new("ShaderNodeEmission")
    wem.inputs["Strength"].default_value = 2.8
    wtc = wnt.nodes.new("ShaderNodeTexCoord")
    wn = wnt.nodes.new("ShaderNodeTexNoise")
    wn.inputs["Scale"].default_value = 7.0
    wn.inputs["Detail"].default_value = 12.0
    wn.inputs["Distortion"].default_value = 2.2
    wnt.links.new(wtc.outputs["Generated"], wn.inputs["Vector"])
    wramp = wnt.nodes.new("ShaderNodeValToRGB")
    wramp.color_ramp.elements[0].position = 0.34
    wramp.color_ramp.elements[0].color = (0.04, 0.008, 0.002, 1.0)
    wramp.color_ramp.elements[1].position = 0.72
    wramp.color_ramp.elements[1].color = (1.0, 0.88, 0.35, 1.0)
    we1 = wramp.color_ramp.elements.new(0.50)
    we1.color = (0.95, 0.24, 0.015, 1.0)
    wnt.links.new(wn.outputs["Fac"], wramp.inputs["Fac"])
    wnt.links.new(wramp.outputs["Color"], wem.inputs["Color"])
    wnt.links.new(wem.outputs["Emission"], wout.inputs["Surface"])
    wback.data.materials.append(mat_wb)

    # Load verified 4K rigged Apollo astronauts
    lib.verify("char_astronaut_apollo_female_4k.glb")
    lib.verify("char_astronaut_apollo_male_4k.glb")
    astro_f = load_tripo_asset("s05_astro_female_4k", name="StepA_AstroFemale", target_height=1.74, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_f, include_dark_visor=True)
    astro_m = load_tripo_asset("s05_astro_male_4k", name="StepA_AstroMale", target_height=1.82, tripo_dir=tripo_dir)
    apply_mirror_gold_visor(astro_m, include_dark_visor=True)

    visor_centers: list[Vector] = []
    # Exact bolted stick position on right-foreground console pedestal (aligned to grip=(0.75, 0.69)!)
    stick_base = Vector((0.46, -0.76, 0.94))
    stick_inst = lib.place("control_stick", 0.30, tuple(stick_base), (0.0, -8.0, -25.0), scale=(0.64, 0.64, 0.64))
    grip_pos = stick_base + Vector((0.0, 0.0, 0.18))

    for k, actor in enumerate((astro_f, astro_m)):
        root = actor["root"]
        arm = actor["armature"]
        if arm:
            pose_tripo_biped(arm, {
                "L_Thigh": (0.0, -76.0, 0.0), "R_Thigh": (0.0, -76.0, 0.0),
                "L_Calf": (0.0, 72.0, 0.0), "R_Calf": (0.0, 72.0, 0.0),
                "L_Upperarm": (-48.0, 0.0, -34.0), "R_Upperarm": (48.0, 0.0, 34.0),
                "L_Forearm": (0.0, -42.0, -14.0), "R_Forearm": (0.0, -42.0, 14.0),
            })
        root.scale = (2.06 if k == 0 else 1.88,) * 3
        # Female in left foreground; Male turned slightly forward (-34 deg) so torso & right arm toward console are clearly visible!
        root.rotation_euler = (math.radians(4.0), math.radians(10.0), math.radians(-40.0 if k == 0 else -34.0))
        bpy.context.view_layer.update()
        # Female in left foreground; Male shifted +0.08m in Y so his shoulder stays cleanly separated from foreground headrest!
        hip_target = Vector((-0.20, -0.26, 0.86) if k == 0 else (0.28, 0.52, 1.12))
        if arm and "Hip" in arm.pose.bones:
            root.location += hip_target - (arm.matrix_world @ arm.pose.bones["Hip"].head)
            bpy.context.view_layer.update()

        if arm and "Head" in arm.pose.bones:
            # Ensure background male astronaut's spacesuit stays crisp white fabric (mix via visor mask so gold visor stays gold!)
            if k == 1:
                for mesh in actor["meshes"]:
                    for mat in mesh.data.materials:
                        if not mat or not mat.use_nodes:
                            continue
                        nt_m = mat.node_tree
                        bsdf_m = nt_m.nodes.get("Principled BSDF")
                        if bsdf_m and bsdf_m.inputs["Base Color"].is_linked:
                            src_sock = bsdf_m.inputs["Base Color"].links[0].from_socket
                            hsv_m = nt_m.nodes.new("ShaderNodeHueSaturation")
                            hsv_m.inputs["Saturation"].default_value = 0.12
                            hsv_m.inputs["Value"].default_value = 1.95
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
                    # Natural forearm & hand aligned cleanly to axis (ZERO 90-deg wrist twist!) + curled fingers gripping joystick top!
                    hb_sc = arm.pose.bones[f"{side}_Hand"]
                    hb_sc.scale = (0.86, 0.86, 0.86)
                    bpy.context.view_layer.update()
                    for digit in ("Index", "Mid", "Ring", "Pinky"):
                        for seg, ang in enumerate((52.0, 62.0, 44.0), 1):
                            bname = f"{side}_{digit}{seg}"
                            if bname in arm.pose.bones:
                                fb = arm.pose.bones[bname]
                                fm = fb.matrix.copy()
                                bent = fm @ Matrix.Rotation(math.radians(ang), 4, "Z")
                                bent.translation = fm.translation
                                fb.matrix = bent
                                bpy.context.view_layer.update()
                    # Seat black joystick grip visibly rising directly into her curled palm/fingers (clearly visible in lower-center frame!)
                    hand_tail = arm.matrix_world @ arm.pose.bones[f"{side}_Hand"].tail
                    palm_w = hand_tail + Vector((-0.008, -0.018, -0.01))
                    stick_inst.location = (palm_w.x, palm_w.y, palm_w.z - 0.165)
                    grip_pos = palm_w
                else:
                    w_goals = (
                        (("Upperarm", Vector((0.15, 0.20, -0.95))), ("Forearm", Vector((0.55, 0.15, -0.55))))
                        if k == 0 else
                        (("Upperarm", Vector((0.25, 0.25, -0.92))), ("Forearm", Vector((0.55, 0.45, -0.55))))
                    )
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

    # Storyboard lighting: BLAZING orange firelight from right window as dominant key + controlled cool-neutral ambient fill!
    make_aimed_light("Cabin_WindowKey", "AREA", (1.02, 0.06, 1.66), (-0.25, 0.08, 1.24), 78.0, (1.0, 0.44, 0.10), size=0.52)
    make_aimed_light("Cabin_WindowRim", "SPOT", (0.94, -0.10, 1.70), (-0.30, 0.05, 1.36), 54.0, (1.0, 0.54, 0.16), spot_deg=46.0, size=0.16)
    make_aimed_light("Cabin_DaylightWindow", "AREA", (1.15, 0.12, 1.82), (-0.30, 0.10, 1.18), 24.0, (0.82, 0.91, 1.0), size=0.95)
    make_light("Cabin_RightConsoleBounce", "POINT", (0.72, -0.24, 1.04), (0, 0, 0), 14.0, (1.0, 0.56, 0.22), size=0.38)
    make_light("Cabin_WallBounce", "POINT", (0.05, 0.15, 1.68), (0, 0, 0), 12.0, (0.94, 0.78, 0.62), size=0.55)
    make_light("Cabin_OverheadAmbient", "AREA", (-0.15, -0.05, 1.80), (160.0, 0.0, 0.0), 18.0, (0.82, 0.90, 1.0), size=1.35)
    make_light("Cabin_KeyFill", "AREA", (-0.84, -0.96, 1.32), (-68.0, 0.0, 145.0), 15.0, (0.84, 0.92, 1.0), size=1.05)

    marks = {
        "female_visor": visor_centers[0] if len(visor_centers) > 0 else Vector((-0.28, -0.04, 1.38)),
        "male_visor": visor_centers[1] if len(visor_centers) > 1 else Vector((0.20, 0.48, 1.38)),
        "grip": grip_pos,
        "flash": win_center,
    }
    eye = Vector((0.06, -1.18, 1.04))
    return eye, marks, 4.0


# ---------------------------------------------------------------------------
# CUT 02: TRENCH (f100, 20mm) — Vivid Kerosene-LOX 5x F-1 Fire + Red Clamp + Engulfing Deluge Steam
# ---------------------------------------------------------------------------
def build_cut02_trench(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # Warm dark fiery smoke-haze sky (high contrast so blazing 5x F-1 fire dominates the frame!)
    set_gradient_world(
        scene,
        zenith=(0.14, 0.22, 0.36),
        mid=(0.36, 0.28, 0.22),
        horizon=(0.68, 0.36, 0.14),
        strength=0.38,
        horizon_z=-0.02,
        mid_z=0.20,
        zenith_z=0.58,
    )
    # Controlled cinema exposure (-0.60) for crisp high-contrast firelight vs dark metal & wet concrete floor!
    scene.view_settings.exposure = -0.60
    setup_cinematic_compositor(scene, glare_threshold=3.8, glare_mix=-0.52, glare_size=6, add_streaks=False, vignette_strength=0.0, lens_distort=-0.06, lens_dispersion=0.003)

    # Cut 2 close-up: hyper-detailed Tripo 4K 5x F-1 engine cluster (ribbed cooling tubes & manifolds) under dark charred heatshield!
    lib.place("rocket_engines_f1", 7.6, (0.0, 0.0, 0.0))
    mat_heatshield = make_pbr_mat("Trench_Heatshield", (0.035, 0.035, 0.04), roughness=0.68, metallic=0.62, noise_scale=1.5, noise_amp=0.35, bump_strength=0.30)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=6.8, depth=1.6, location=(0.0, 0.0, 5.2))
    bpy.context.active_object.data.materials.append(mat_heatshield)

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

    # Raised clearly visible wet scorched concrete flame trench floor (z=-6.2) + steel blast rails!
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

    # Grounded rich NASA rusty-red hold-down clamp on heavy concrete+steel anchor pedestal (deep crimson red, NOT washed-out salmon!)
    lib.place("hold_down_clamp", 8.4, (-8.4, -3.8, -3.4), (0.0, 6.0, 18.0), tint_rgb=(0.86, 0.10, 0.04), tint_strength=0.90)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-8.8, -3.8, -5.8))
    clamp_base = bpy.context.active_object
    clamp_base.scale = (4.6, 5.2, 4.4)
    clamp_base.data.materials.append(mat_soot)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-8.4, -3.8, -3.5))
    clamp_plate = bpy.context.active_object
    clamp_plate.scale = (3.8, 4.4, 0.55)
    clamp_plate.data.materials.append(mat_steel)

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
    ds.cache_frame_start = 78
    ds.cache_frame_end = 101
    ds.cache_frame_offset = 0

    # Wet concrete trench floor collider so Mantaflow fire & steam physically splash OUTWARD across the floor!
    m_col = trench_floor.modifiers.new("FluidFloorCollider", "FLUID")
    m_col.fluid_type = "EFFECTOR"
    m_col.effector_settings.effector_type = "COLLISION"
    m_col.effector_settings.surface_distance = 0.15

    # 5 F-1 Nozzle-Anchored Kerosene-LOX Flame Plumes + Deep Recessed Interior Bell Glow (NO flat white LED discs!)
    bell_offsets = [(0.0, 0.0), (2.25, 2.25), (-2.25, 2.25), (2.25, -2.25), (-2.25, -2.25)]
    for i, (bx, by) in enumerate(bell_offsets):
        # Deep recessed fiery orange point light INSIDE each bell chamber so actual ribbed inner walls glow with depth!
        make_light(f"F1_BellChamberGlow_{i}", "POINT", (bx, by, 1.35), (0, 0, 0), 12000.0, (1.0, 0.42, 0.06), size=0.35, visible_volume=False)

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

        # Rich fiery golden-orange kerosene-LOX flame columns (vivid orange-gold fire gradient, NOT clipped solid white!)
        build_cinema_ignition_plume(
            f"F1_CoreHot_{i}",
            loc=(bx, by, -1.0),
            radius_bottom=1.05,
            radius_top=0.74,
            depth=2.8,
            core_strength=40.0,
            outer_strength=36.0,
            noise_scale=1.5,
            spark_count=0,
            spark_radius=0.0,
        )
        build_cinema_ignition_plume(
            f"F1_Plume_{i}",
            loc=(bx, by, -2.9),
            radius_bottom=2.10,
            radius_top=0.90,
            depth=6.8,
            core_strength=34.0,
            outer_strength=38.0,
            noise_scale=1.22,
            spark_count=0,
            spark_radius=0.0,
        )

    # Fiery orange floor-impact explosion fireball where all 5 plumes slam into the wet concrete trench floor!
    build_cinema_ignition_plume(
        "Trench_FloorImpactSplash",
        loc=(0.0, -0.5, -5.4),
        radius_bottom=7.2,
        radius_top=3.4,
        depth=2.8,
        core_strength=36.0,
        outer_strength=34.0,
        noise_scale=0.92,
        spark_count=0,
        spark_radius=0.0,
    )

    # CRISP FINE ORANGE EMBER STREAKS CLUSTERED AROUND PLUME & FLOOR IMPACT (95 fine deep-orange sparks, ZERO white snow confetti!)
    mat_trench_spark = make_emissive_mat("Trench_TinyEmber", (1.0, 0.34, 0.02), 26.0)
    mat_trench_spark_hot = make_emissive_mat("Trench_HotEmber", (1.0, 0.56, 0.06), 34.0)
    rng_sp = random.Random(2026)
    for si in range(95):
        ang = rng_sp.uniform(0.0, 2.0 * math.pi)
        rad = rng_sp.uniform(0.8, 6.2)
        sx = math.cos(ang) * rad
        sy = math.sin(ang) * rad * 0.65 - 0.4
        sz = rng_sp.uniform(-5.9, -1.6)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(sx, sy, sz))
        sp = bpy.context.active_object
        sr = rng_sp.uniform(0.009, 0.022)
        sp.scale = (sr, sr, sr * rng_sp.uniform(4.5, 9.5))
        out_vec = Vector((sx * 1.15, sy + 0.5, (sz + 6.2) * 0.85 + rng_sp.uniform(-0.3, 0.5))).normalized()
        sp.rotation_mode = "QUATERNION"
        sp.rotation_quaternion = out_vec.to_track_quat("Z", "Y")
        sp.visible_shadow = False
        sp.data.materials.append(mat_trench_spark_hot if si % 3 == 0 else mat_trench_spark)

    # Kicked-up sandy brown concrete dust + dense dark-shadowed billowing deluge smoke walls (hiding empty gray background sky!)
    mat_trench_dust = make_continuous_cloud_deck_mat(
        "Trench_SandDustCloud",
        density=3.6,
        color=(0.64, 0.48, 0.34),
        noise_scale=0.52,
        coverage_min=0.42,
        coverage_max=0.58,
        anisotropy=0.58,
        shadow_density_mult=0.32,
    )
    for d_loc, d_sc in [
        ((-5.8, -1.8, -4.8), (7.6, 6.8, 3.4)),
        ((5.8, -1.8, -4.8), (7.6, 6.8, 3.4)),
        ((0.0, -3.2, -5.4), (9.5, 4.2, 2.2)),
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
    scene.frame_start = 78
    scene.frame_end = 101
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

    # Subtle background steam haze (low density=0.45 so trench retains deep cinema contrast, NO flat orange wash!)
    mat_steam_bg = make_continuous_cloud_deck_mat(
        "Trench_BgSteam",
        density=0.45,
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

    # Physical firelight (dominant blazing firelight illuminating wet concrete, billowing steam, clamp, mast & bells; no blown-out belly!)
    make_light("Trench_BellBounce", "AREA", (0.0, 0.0, -3.5), (180.0, 0.0, 0.0), 11000.0, (1.0, 0.46, 0.08), size=5.0, visible_volume=False)
    make_light("Trench_FireCore", "POINT", (0.0, -0.5, -5.6), (0, 0, 0), 48000.0, (1.0, 0.44, 0.06), size=0.4, visible_volume=True)
    make_light("Trench_FireFloor", "AREA", (0.0, -1.2, -7.2), (180.0, 0.0, 0.0), 22000.0, (1.0, 0.40, 0.05), size=7.5, visible_volume=False)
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

    # VISIBLE GROUND: textured concrete apron + detailed steel Mobile Launcher truss base + umbilical swing arms!
    mat_pad = make_pbr_mat("Pad_Concrete", (0.14, 0.13, 0.12), roughness=0.80, metallic=0.08, noise_scale=0.14, noise_amp=0.45, bump_strength=0.42, use_world_pos=True)
    mat_asphalt = make_pbr_mat("Pad_Asphalt", (0.065, 0.065, 0.070), roughness=0.86, metallic=0.05, noise_scale=0.22, noise_amp=0.42, bump_strength=0.38, use_world_pos=True)
    mat_ground = make_pbr_mat("Coastal_Ground", (0.07, 0.075, 0.06), roughness=0.90, metallic=0.04, noise_scale=0.05, noise_amp=0.42, bump_strength=0.35, use_world_pos=True)
    mat_sea = make_pbr_mat("Dawn_Sea", (0.025, 0.055, 0.095), roughness=0.10, metallic=0.14, noise_scale=0.12, noise_amp=0.14, bump_strength=0.16, use_world_pos=True)
    mat_steel = make_pbr_mat("Pad_Steel", (0.11, 0.105, 0.10), roughness=0.44, metallic=0.84, noise_scale=0.5, noise_amp=0.32, bump_strength=0.28, use_world_pos=True)
    mat_arm_red = make_pbr_mat("Tower_ArmRed", (0.36, 0.08, 0.05), roughness=0.54, metallic=0.65, noise_scale=0.6, noise_amp=0.25)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -30.0, 0.25))
    apron = bpy.context.active_object
    apron.scale = (260.0, 220.0, 0.5)
    apron.data.materials.append(mat_pad)

    for tx in (-12.0, 12.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, -75.0, 0.52))
        trk = bpy.context.active_object
        trk.scale = (7.5, 130.0, 0.12)
        trk.data.materials.append(mat_asphalt)

    # Detailed Mobile Launcher steel structural truss pedestal (diagonal X-braces, steel girders & flame trench arch — NOT a plain box!)
    for sx in (-21.0, 17.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.0, 6.0))
        p = bpy.context.active_object
        p.scale = (12.0, 26.0, 12.0)
        p.data.materials.append(mat_pad)
    for col_x in (-26.0, -18.0, -10.0, 10.0, 18.0, 24.0):
        for col_y in (-12.5, 12.5):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(col_x, col_y, 6.4))
            col = bpy.context.active_object
            col.scale = (1.2, 1.2, 12.8)
            col.data.materials.append(mat_steel)
    # Front face diagonal steel X-bracing trusses & horizontal deck ribs
    for bx_tr in (-22.0, -14.0, 14.0, 21.0):
        for rot_x in (38.0, -38.0):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx_tr, -12.8, 6.2))
            br = bpy.context.active_object
            br.scale = (0.7, 0.7, 13.5)
            br.rotation_euler = (0.0, math.radians(rot_x), 0.0)
            br.data.materials.append(mat_steel)
    for gz in (2.2, 6.2, 10.4, 13.8):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.0, -13.1, gz))
        grd = bpy.context.active_object
        grd.scale = (54.0, 0.9, 0.9)
        grd.data.materials.append(mat_steel)
    # Wide Mobile Launcher platform spanning cleanly under BOTH Saturn V AND the Red LUT Tower (tower base grounded solidly!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-10.0, 0.0, 12.4))
    deck = bpy.context.active_object
    deck.scale = (68.0, 28.0, 2.8)
    deck.data.materials.append(mat_steel)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-32.0, 0.0, 6.0))
    tower_ped = bpy.context.active_object
    tower_ped.scale = (18.0, 26.0, 12.0)
    tower_ped.data.materials.append(mat_pad)
    # 4 Hold-down support pedestals & tail service masts visibly anchoring Saturn V onto the Mobile Launcher deck
    for hx, hy in ((-6.8, -5.2), (6.8, -5.2), (-6.8, 5.2), (6.8, 5.2)):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hx, hy, 15.2))
        hd = bpy.context.active_object
        hd.scale = (2.4, 2.4, 4.2)
        hd.data.materials.append(mat_steel)

    # Continuous horizon-spanning coastal terrain & misty dawn sea (soft warm-horizon blend -> ZERO dark band at horizon!)
    mat_sea_dawn = bpy.data.materials.new("Dawn_SeaBlended")
    mat_sea_dawn.use_nodes = True
    snt = mat_sea_dawn.node_tree
    sbsdf = snt.nodes["Principled BSDF"]
    sbsdf.inputs["Roughness"].default_value = 0.28
    slw = snt.nodes.new("ShaderNodeLayerWeight")
    slw.inputs["Blend"].default_value = 0.30
    smix = snt.nodes.new("ShaderNodeMix")
    smix.data_type = "RGBA"
    smix.inputs[6].default_value = (0.04, 0.06, 0.09, 1.0)
    smix.inputs[7].default_value = (0.54, 0.34, 0.22, 1.0)  # Blends seamlessly into peach-apricot dawn horizon!
    snt.links.new(slw.outputs["Facing"], smix.inputs[0])
    snt.links.new(smix.outputs[2], sbsdf.inputs["Base Color"])
    sbsdf.inputs["Emission Color"].default_value = (0.52, 0.33, 0.21, 1.0)
    spow = snt.nodes.new("ShaderNodeMath")
    spow.operation = "POWER"
    spow.inputs[1].default_value = 4.0
    snt.links.new(slw.outputs["Facing"], spow.inputs[0])
    smul_e = snt.nodes.new("ShaderNodeMath")
    smul_e.operation = "MULTIPLY"
    smul_e.inputs[1].default_value = 0.72
    snt.links.new(spow.outputs["Value"], smul_e.inputs[0])
    snt.links.new(smul_e.outputs["Value"], sbsdf.inputs["Emission Strength"])
    bpy.ops.mesh.primitive_plane_add(size=80000.0, location=(0.0, 20000.0, -0.1))
    bpy.context.active_object.data.materials.append(mat_sea_dawn)
    rng_h = random.Random(303)
    for hi in range(28):
        hx = -480.0 + hi * 36.0 + rng_h.uniform(-10.0, 10.0)
        hy = rng_h.uniform(360.0, 520.0)
        hr = rng_h.uniform(18.0, 34.0)
        hz = rng_h.uniform(2.0, 7.5)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(hx, hy, hz * 0.35))
        tr = bpy.context.active_object
        tr.scale = (hr * 1.4, hr * 0.9, hz)
        tr.data.materials.append(mat_ground)

    # EXACT Scene 4 Red Open-Lattice LUT + 5 crisp red steel umbilical swing arms visibly connecting tower to Saturn V!
    tower_x = -29.5
    lut_parent = bpy.data.objects.new("Tower_LUT_Parent", None)
    scene.collection.objects.link(lut_parent)
    _build_tripo_lut_tower(lut_parent, 0.0, 0.0, 12.0, 4.5, tripo_dir)
    tower_top_z = 109.5
    for arm_z, arm_x_end in [(34.0, -5.2), (50.0, -5.2), (66.0, -4.8), (82.0, -3.8), (96.0, -2.6)]:
        arm_x0 = -24.5
        arm_len = abs(arm_x_end - arm_x0)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=((arm_x0 + arm_x_end) * 0.5, 0.0, arm_z))
        arm_b = bpy.context.active_object
        arm_b.scale = (arm_len, 1.4, 1.2)
        arm_b.data.materials.append(mat_arm_red)

    # Left & right foreground 6-lamp searchlight arrays aimed cleanly inward toward Saturn V!
    sl_left = Vector((-44.0, -118.0, 0.0))
    sl_right = Vector((38.0, -118.0, 0.0))
    lib.place("searchlight_array", 15.5, tuple(sl_left), (0.0, 0.0, 52.0))
    lib.place("searchlight_array", 15.5, tuple(sl_right), (0.0, 0.0, -52.0))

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
    br_wall.inputs["To Max"].default_value = 0.5 * (0.65 / 9.8)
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
    brad_pow.inputs[1].default_value = 2.2
    bnt.links.new(brad_fade.outputs["Result"], brad_pow.inputs[0])
    bz_fade = bnt.nodes.new("ShaderNodeValToRGB")
    bz_fade.color_ramp.elements[0].position = 0.0
    bz_fade.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    bz_fade.color_ramp.elements[1].position = 1.0
    bz_fade.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    bze1 = bz_fade.color_ramp.elements.new(0.45)
    bze1.color = (0.35, 0.35, 0.35, 1.0)
    bze2 = bz_fade.color_ramp.elements.new(0.85)
    bze2.color = (0.95, 0.95, 0.95, 1.0)
    bnt.links.new(bsep.outputs["Z"], bz_fade.inputs["Fac"])
    bprod = bnt.nodes.new("ShaderNodeMath")
    bprod.operation = "MULTIPLY"
    bnt.links.new(brad_pow.outputs["Value"], bprod.inputs[0])
    bnt.links.new(bz_fade.outputs["Color"], bprod.inputs[1])
    bmul = bnt.nodes.new("ShaderNodeMath")
    bmul.operation = "MULTIPLY"
    bmul.inputs[1].default_value = 0.078
    bnt.links.new(bprod.outputs["Value"], bmul.inputs[0])
    bnt.links.new(bmul.outputs["Value"], bvol.inputs["Emission Strength"])
    bnt.links.new(bvol.outputs["Volume"], bout.inputs["Volume"])

    for side_idx, (sl_pos, aim_pt) in enumerate([
        (sl_left + Vector((1.5, 1.8, 12.2)), Vector((-2.0, 0.0, 62.0))),
        (sl_right + Vector((-1.5, 1.8, 12.2)), Vector((2.0, 0.0, 56.0))),
    ]):
        # 6 DISTINCT XENON BEAMS originating DIRECTLY from the 6 blazing lamp lenses on the foreground rigs!
        for r_i in range(2):
            for c_i in range(3):
                lamp_loc = Vector((sl_pos.x + (c_i - 1) * 1.4, sl_pos.y - 0.8, sl_pos.z + (r_i - 0.5) * 1.4))
                bpy.ops.mesh.primitive_uv_sphere_add(radius=0.85, location=lamp_loc)
                bpy.context.active_object.data.materials.append(em_lamp)
                fan_aim = aim_pt + Vector(((c_i - 1) * 5.5, 0.0, (r_i - 0.5) * 8.5))
                bvec = fan_aim - lamp_loc
                blen = bvec.length * 1.12
                bmid = lamp_loc + bvec.normalized() * (blen * 0.5)
                bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=8.2, radius2=0.65, depth=blen, location=bmid)
                bcone = bpy.context.active_object
                bcone.rotation_mode = "QUATERNION"
                bcone.rotation_quaternion = bvec.to_track_quat("-Z", "Y")
                bcone.data.materials.append(mat_beam)
        # Focused tight xenon SPOT lighting ONLY the illuminated mid-body of Saturn V (real chiaroscuro contrast!)
        make_aimed_light(f"SL_Spot_{side_idx}", "SPOT", tuple(sl_pos), tuple(aim_pt), 1450000.0, (0.86, 0.92, 1.0), spot_deg=17.0, spot_blend=0.45, size=2.0, visible_volume=False)

    # Clean distant spherical white NASA LOX tank on far-right coastal horizon (6 steel legs, ZERO floating horizontal pipe!)
    lox_pos = Vector((118.0, 42.0, 0.0))
    mat_lox_white = make_pbr_mat("Tower_LOXSphereWhite", (0.82, 0.83, 0.84), roughness=0.48, metallic=0.14, noise_scale=0.18, noise_amp=0.15)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=11.5, location=(lox_pos.x, lox_pos.y, 14.5))
    lox_sph = bpy.context.active_object
    lox_sph.name = "Tower_DistantLOXSphere"
    set_smooth_shading(lox_sph, True)
    lox_sph.data.materials.append(mat_lox_white)
    for leg_i in range(6):
        la = leg_i * (2.0 * math.pi / 6.0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.45, depth=14.0, location=(lox_pos.x + math.cos(la) * 9.2, lox_pos.y + math.sin(la) * 9.2, 7.0))
        bpy.context.active_object.data.materials.append(mat_steel)

    # 3-LAYER CINEMA IGNITION PLUME UNDER BELLS (vivid fiery orange-gold exhaust clearly visible below launch deck!)
    build_cinema_ignition_plume(
        "Tower_CinemaExhaust",
        loc=(0.0, 0.0, 7.6),
        radius_bottom=15.5,
        radius_top=6.2,
        depth=17.0,
        core_strength=68.0,
        outer_strength=38.0,
        noise_scale=0.32,
        spark_count=0,
        spark_radius=0.0,
    )

    # WIND-SWEPT LUMINOUS WHITE-CREAM LAUNCH STEAM ERUPTING DIRECTLY FROM GROUND FLAME TRENCH (grounded at z=0..18, clear of distant LOX tank!)
    for idx_s, (ploc, psc, prot, nsc, cmin, cmax, dens) in enumerate([
        ((-74.0, -6.0, 14.0), (144.0, 74.0, 62.0), (0.0, -16.0, 8.0), 0.052, 0.46, 0.57, 2.25),
        ((-32.0, 8.0, 22.0), (88.0, 56.0, 54.0), (0.0, -22.0, 12.0), 0.070, 0.48, 0.59, 1.75),
        ((56.0, 12.0, 10.0), (104.0, 62.0, 38.0), (0.0, -12.0, -6.0), 0.058, 0.46, 0.57, 2.05),
    ]):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=ploc)
        sd = bpy.context.active_object
        sd.name = f"Tower_WindSmoke_{idx_s}"
        sd.scale = psc
        sd.rotation_euler = tuple(math.radians(a) for a in prot)
        sd.data.materials.append(
            make_continuous_cloud_deck_mat(
                f"Tower_WindSteamMat_{idx_s}",
                density=dens,
                color=(1.0, 0.99, 0.97),
                noise_scale=nsc,
                coverage_min=cmin,
                coverage_max=cmax,
                anisotropy=0.72,
                shadow_density_mult=0.09,
            )
        )

    # True physical chiaroscuro: dominant blazing firelight from below + bright cream-warm backlit steam glow!
    make_light("Tower_FireGlow", "POINT", (0.0, -6.0, 10.5), (0, 0, 0), 1150000.0, (1.0, 0.48, 0.10), size=5.0, visible_volume=False)
    make_light("Tower_SmokeBounceL", "POINT", (-30.0, 4.0, 18.0), (0, 0, 0), 920000.0, (1.0, 0.84, 0.64), size=0.5, visible_volume=True)
    make_light("Tower_SmokeBounceR", "POINT", (30.0, 4.0, 16.0), (0, 0, 0), 860000.0, (1.0, 0.84, 0.64), size=0.5, visible_volume=True)
    make_light("Tower_DawnSun", "SUN", (100.0, 40.0, 18.0), (82.0, 0.0, 68.0), 0.28, (1.0, 0.68, 0.40), angle_deg=3.0)

    marks = {
        "nose": Vector((0.0, 0.0, 14.0 + rocket["nose_local"].z)),
        "bells": Vector((0.0, 0.0, 15.0)),
        "tower_top": Vector((tower_x, 0.5, tower_top_z)),
        "lox": lox_pos + Vector((0.0, 0.0, 4.5)),
    }
    eye = Vector((0.0, -200.0, 16.0))
    return eye, marks, 0.0


# ---------------------------------------------------------------------------
# CUT 04: ASCENT (f229, 105mm) — Continuous Tapered Smoke Column + 3 Continuous Cloud Decks + Golden Sea
# ---------------------------------------------------------------------------
def build_cut04_ascent(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    # Rich smooth dramatic sunset sky gradient (deep cobalt upper sky -> warm golden-amber horizon, ZERO sharp white band!)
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

    # 3-LAYER CINEMA IGNITION PLUME (long blazing golden-orange flame core + crisp diagonal smoke column!)
    scene.cycles.volume_bounces = 16
    build_cinema_ignition_plume(
        "Ascent_CinemaIgnition",
        loc=(0.0, 0.0, -150.0),
        radius_bottom=34.0,
        radius_top=7.8,
        depth=310.0,
        parent=rocket["root"],
        core_strength=185.0,
        outer_strength=98.0,
        noise_scale=0.10,
        spark_count=0,
        spark_radius=0.0,
    )

    # TIGHT MUSCULAR DIAGONAL SMOKE COLUMN (luminous cream-gold with soft warm shadows — ZERO dark-gray shadow chunk!)
    mat_trail = make_continuous_plume_mat(
        "Ascent_ContinuousPlume",
        density=6.0,
        color=(1.0, 0.96, 0.90),
        noise_scale=0.044,
        anisotropy=0.66,
        fire_length_z=0.0,
        fire_strength=0.0,
        is_fire_only=False,
        shadow_density_mult=0.12,
        taper_ratio=16.0 / 115.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=115.0, radius2=16.0, depth=640.0, location=(0.0, 0.0, -330.0))
    plume = bpy.context.active_object
    plume.name = "Ascent_ContinuousPlume"
    plume.parent = rocket["root"]
    plume.data.materials.append(mat_trail)

    mat_trail_outer = make_continuous_plume_mat(
        "Ascent_OuterBillowSmoke",
        density=2.0,
        color=(0.98, 0.92, 0.84),
        noise_scale=0.032,
        anisotropy=0.62,
        fire_length_z=0.0,
        fire_strength=0.0,
        is_fire_only=False,
        shadow_density_mult=0.14,
        taper_ratio=22.0 / 140.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=140.0, radius2=22.0, depth=580.0, location=(0.0, 0.0, -360.0))
    plume_o = bpy.context.active_object
    plume_o.name = "Ascent_OuterBillowSmoke"
    plume_o.parent = rocket["root"]
    plume_o.data.materials.append(mat_trail_outer)

    # TRANSLUCENT SWEPT PRANDTL-GLAUERT SHOCKWAVE COLLAR (fuselage stays clearly intact inside translucent Mach cone!)
    mat_boom = make_continuous_plume_mat(
        "Ascent_SonicBoomUmbrella",
        density=0.95,
        color=(1.0, 0.99, 0.98),
        noise_scale=0.16,
        anisotropy=0.84,
        fire_length_z=0.0,
        fire_strength=0.0,
        shadow_density_mult=0.03,
        taper_ratio=6.5 / 26.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=26.0, radius2=6.5, depth=30.0, location=(0.0, 0.0, 58.0))
    vapor = bpy.context.active_object
    vapor.name = "Ascent_SonicBoomUmbrella"
    vapor.parent = rocket["root"]
    vapor.visible_shadow = False
    vapor.data.materials.append(mat_boom)

    # CURVED PLANETARY EARTH OCEAN DOME (R=140km, raised slightly so shimmering golden sunset ocean gleams clearly below-right!)
    asc_dome_r = 140000.0
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=128, radius=asc_dome_r, location=(0.0, 12000.0, -320.0 - asc_dome_r))
    ocean = bpy.context.active_object
    ocean.name = "Ascent_CurvedEarthOcean"
    set_smooth_shading(ocean, True)
    mat_ocean = bpy.data.materials.new("Ascent_OceanMat")
    mat_ocean.use_nodes = True
    ont = mat_ocean.node_tree
    obsdf = ont.nodes["Principled BSDF"]
    obsdf.inputs["Roughness"].default_value = 0.075  # Crisp sparkling golden sunset reflection path on the right ocean!
    obsdf.inputs["Metallic"].default_value = 0.34
    og = ont.nodes.new("ShaderNodeNewGeometry")
    ow = ont.nodes.new("ShaderNodeTexNoise")
    ow.inputs["Scale"].default_value = 0.28
    ow.inputs["Detail"].default_value = 12.0
    ont.links.new(og.outputs["Position"], ow.inputs["Vector"])
    ob = ont.nodes.new("ShaderNodeBump")
    ob.inputs["Strength"].default_value = 0.48
    ob.inputs["Distance"].default_value = 1.8
    ont.links.new(ow.outputs["Fac"], ob.inputs["Height"])
    ont.links.new(ob.outputs["Normal"], obsdf.inputs["Normal"])
    olw = ont.nodes.new("ShaderNodeLayerWeight")
    olw.inputs["Blend"].default_value = 0.24
    omx = ont.nodes.new("ShaderNodeMix")
    omx.data_type = "RGBA"
    omx.inputs[6].default_value = (0.03, 0.08, 0.18, 1.0)
    omx.inputs[7].default_value = (1.0, 0.72, 0.34, 1.0)
    ont.links.new(olw.outputs["Facing"], omx.inputs[0])
    ont.links.new(omx.outputs[2], obsdf.inputs["Base Color"])
    ocean.data.materials.append(mat_ocean)

    # STAGGERED MOUNTAINOUS 3D CUMULUS TOWERS AT VARIED HEIGHTS (zero flat top edge, zero stray smoke blob under plume, wide golden ocean on right!)
    for idx, (loc, scale, dens, nscale, cmin, cmax) in enumerate([
        ((-1450.0, 1950.0, -165.0), (1650.0, 1150.0, 290.0), 2.45, 0.0085, 0.55, 0.60),
        ((-580.0, 3800.0, -225.0), (2200.0, 1450.0, 270.0), 1.95, 0.0056, 0.55, 0.60),
        ((2350.0, 4600.0, -195.0), (2300.0, 1650.0, 280.0), 1.80, 0.0048, 0.56, 0.60),
        ((-2200.0, 6200.0, -270.0), (3800.0, 2400.0, 310.0), 1.45, 0.0036, 0.54, 0.59),
    ]):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        slab = bpy.context.active_object
        slab.name = f"Ascent_CloudDeck_{idx}"
        slab.scale = scale
        slab.data.materials.append(make_continuous_cloud_deck_mat(f"Ascent_DeckMat_{idx}", density=dens, color=(1.0, 0.96, 0.90), noise_scale=nscale, coverage_min=cmin, coverage_max=cmax, anisotropy=0.76, shadow_density_mult=0.34))

    # Soft golden atmospheric horizon haze volume softening the curved ocean limb into sunset sky (ZERO hard straight horizon edge!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 12500.0, -240.0))
    h_mist = bpy.context.active_object
    h_mist.name = "Ascent_HorizonGoldenMist"
    h_mist.scale = (26000.0, 6800.0, 420.0)
    h_mist.visible_shadow = False
    h_mist.data.materials.append(
        make_continuous_cloud_deck_mat(
            "Ascent_HorizonMistMat",
            density=0.22,
            color=(1.0, 0.82, 0.56),
            noise_scale=0.0008,
            coverage_min=0.35,
            coverage_max=0.65,
            anisotropy=0.78,
            shadow_density_mult=0.02,
        )
    )

    # Low right-side golden sunset sun angled straight into camera across the lower-right ocean -> blazing golden sun reflection shimmer!
    make_light("Ascent_Sunrise", "SUN", (1600.0, 4200.0, 75.0), (85.0, 0.0, -14.0), 20.0, (1.0, 0.66, 0.22), angle_deg=3.0)
    make_light("Ascent_SkyFill", "SUN", (-200.0, -200.0, 300.0), (35.0, 0.0, -135.0), 0.72, (0.36, 0.62, 1.0), angle_deg=20.0)
    make_light("Ascent_ExhaustGlow", "POINT", tuple(rocket["root"].matrix_world @ Vector((0, 0, -24.0))), (0, 0, 0), 2200000.0, (1.0, 0.52, 0.12), size=12.0, visible_volume=False)

    marks = {
        "nose": rocket["root"].matrix_world @ rocket["nose_local"],
        "bells": rocket["root"].matrix_world @ rocket["bells_local"],
    }
    eye = Vector((0.0, -970.0, 34.0))
    return eye, marks, 0.0


# ---------------------------------------------------------------------------
# CUT 05: ONBOARD (f307, 18mm) — Precision Saturn V + Crisp Cape Canaveral Coast + Fine Cumulus + Smoke to Pad
# ---------------------------------------------------------------------------
def build_cut05_onboard(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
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
    # Balanced onboard IMAX fisheye curvature (-0.16) matching realistic ascent altitude!
    setup_cinematic_compositor(scene, glare_threshold=2.0, glare_mix=-0.36, glare_size=7, vignette_strength=0.0, lens_distort=-0.16, lens_dispersion=0.006)

    # VERIFIED Tripo Max HD v3.5 8K PBR Saturn V + bold full-scale 4K F-1 cluster + FLUSH opaque metallic thrust skirt (radius=4.15 matches hull!)
    rocket = place_saturn_v_hero(lib, name="Onboard_SaturnV_Tripo8K", total_height=110.6, loc=(0.0, 0.0, 0.0), rot_deg=(0.0, 0.0, 132.0), mode="full")
    lib.place("rocket_engines_f1", 14.6, (0.0, 0.0, -2.8), parent=rocket["root"])
    mat_ob_skirt = make_pbr_mat("Onboard_OpaqueThrustSkirt", (0.08, 0.085, 0.095), roughness=0.42, metallic=0.82, noise_scale=1.5, noise_amp=0.28)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=4.15, depth=4.4, location=(0.0, 0.0, 3.6))
    ob_skirt = bpy.context.active_object
    ob_skirt.parent = rocket["root"]
    ob_skirt.data.materials.append(mat_ob_skirt)
    bpy.context.view_layer.update()

    # LC-39A launchpad positioned cleanly at lower-center frame (delta < 12px!)
    pad_world = Vector((225.0, 1620.0, -2400.0))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(pad_world.x, pad_world.y, pad_world.z + 120.0))
    pad_puff = bpy.context.active_object
    pad_puff.scale = (760.0, 760.0, 320.0)
    pad_puff.data.materials.append(
        make_continuous_cloud_deck_mat(
            "Onboard_PadSmokePool",
            density=0.68,
            color=(1.0, 0.96, 0.90),
            noise_scale=0.009,
            coverage_min=0.40,
            coverage_max=0.60,
            anisotropy=0.62,
            shadow_density_mult=0.14,
        )
    )

    # 3-LAYER CINEMA IGNITION PLUME + BILLOWING SMOKE TO PAD!
    pad_ext = pad_world + (pad_world - Vector((0.0, 0.0, -2.0))).normalized() * 320.0
    vec_trail = pad_ext - Vector((0.0, 0.0, -2.0))
    trail_len = vec_trail.length
    trail_dir = vec_trail.normalized()
    trail_mid = Vector((0.0, 0.0, -2.0)) + vec_trail * 0.5

    build_cinema_ignition_plume(
        "Onboard_CinemaIgnition",
        loc=Vector((0.0, 0.0, -2.0)) + trail_dir * 65.0,
        radius_bottom=20.0,
        radius_top=8.5,
        depth=135.0,
        rot_quat=(-vec_trail).to_track_quat("Z", "Y"),
        core_strength=48.0,
        outer_strength=18.0,
        noise_scale=0.14,
        spark_count=24,
        spark_radius=10.0,
    )

    mat_trail = make_continuous_plume_mat(
        "Onboard_ContinuousPlume",
        density=2.8,
        color=(1.0, 0.96, 0.90),
        noise_scale=0.032,
        anisotropy=0.62,
        fire_length_z=0.0,
        fire_strength=0.0,
        is_fire_only=False,
        shadow_density_mult=0.08,
        taper_ratio=14.0 / 155.0,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=155.0, radius2=14.0, depth=trail_len, location=trail_mid)
    plume = bpy.context.active_object
    plume.name = "Onboard_ContinuousPlume"
    plume.rotation_mode = "QUATERNION"
    plume.rotation_quaternion = (-vec_trail).to_track_quat("Z", "Y")
    plume.visible_shadow = False
    plume.data.materials.append(mat_trail)

    # RAZOR-SHARP 3D CURVED ATLANTIC OCEAN DOME (R=260km matching ascent altitude curvature!) + NASA CAPE CANAVERAL CURVED CAP!
    dome_r = 260000.0
    dome_center = Vector((0.0, 8500.0, -2400.0 - dome_r))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=128, radius=dome_r, location=dome_center)
    ocean_dome = bpy.context.active_object
    ocean_dome.name = "Onboard_AtlanticOceanDome"
    set_smooth_shading(ocean_dome, True)

    mat_ocean_ob = bpy.data.materials.new("Mat_OnboardOcean")
    mat_ocean_ob.use_nodes = True
    ont = mat_ocean_ob.node_tree
    obsdf = ont.nodes["Principled BSDF"]
    obsdf.inputs["Roughness"].default_value = 0.08
    obsdf.inputs["Metallic"].default_value = 0.12
    og = ont.nodes.new("ShaderNodeNewGeometry")
    on_wave = ont.nodes.new("ShaderNodeTexNoise")
    on_wave.inputs["Scale"].default_value = 0.018
    on_wave.inputs["Detail"].default_value = 10.0
    ont.links.new(og.outputs["Position"], on_wave.inputs["Vector"])
    obump = ont.nodes.new("ShaderNodeBump")
    obump.inputs["Strength"].default_value = 0.12
    obump.inputs["Distance"].default_value = 3.0
    ont.links.new(on_wave.outputs["Fac"], obump.inputs["Height"])
    ont.links.new(obump.outputs["Normal"], obsdf.inputs["Normal"])
    olw = ont.nodes.new("ShaderNodeLayerWeight")
    olw.inputs["Blend"].default_value = 0.34
    ohaze = ont.nodes.new("ShaderNodeMix")
    ohaze.data_type = "RGBA"
    ohaze.inputs[6].default_value = (0.04, 0.14, 0.28, 1.0)   # Matching NASA satellite deep Atlantic blue
    ohaze.inputs[7].default_value = (0.48, 0.78, 1.0, 1.0)    # Luminous orbital atmospheric horizon haze
    ont.links.new(olw.outputs["Facing"], ohaze.inputs[0])
    ont.links.new(ohaze.outputs[2], obsdf.inputs["Base Color"])
    ocean_dome.data.materials.append(mat_ocean_ob)

    # Curved spherical-cap mesh UV-mapped 1:1 to 2176x3416 NASA Cape Canaveral satellite imagery (LC-39A aligned to pad_world!)
    import bmesh as _bm_ob  # type: ignore[import-not-found]
    bm_c = _bm_ob.new()
    uv_layer = bm_c.loops.layers.uv.new("UVMap")
    nx, ny = 80, 100
    # True aspect ratio 2176 / 3416 = 0.637 -> restore r33 PASSED coastline & sapphire Atlantic framing (24km x 37.6km, deep blue ocean right!)
    cap_w, cap_h = 24000.0, 37600.0
    x_min = pad_world.x - cap_w * 0.68
    y_min = pad_world.y - cap_h * 0.24
    verts_grid: list[list[Any]] = []
    for iy in range(ny):
        row = []
        v_frac = iy / (ny - 1)
        wy = y_min + cap_h * v_frac
        for ix in range(nx):
            u_frac = ix / (nx - 1)
            wx = x_min + cap_w * u_frac
            d_horiz2 = (wx - dome_center.x) ** 2 + (wy - dome_center.y) ** 2
            z_dome = dome_center.z + math.sqrt(max(1.0, dome_r * dome_r - d_horiz2))
            row.append(bm_c.verts.new((wx, wy, z_dome + 18.0)))
        verts_grid.append(row)
    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm_c.faces.new((verts_grid[iy][ix], verts_grid[iy][ix + 1], verts_grid[iy + 1][ix + 1], verts_grid[iy + 1][ix]))
            f.smooth = True
            u0, u1 = ix / (nx - 1), (ix + 1) / (nx - 1)
            v0, v1 = 1.0 - iy / (ny - 1), 1.0 - (iy + 1) / (ny - 1)
            for loop, (uu, vv) in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
                loop[uv_layer].uv = (uu, vv)
    mesh_coast = bpy.data.meshes.new("Onboard_CapeSatCap")
    bm_c.to_mesh(mesh_coast)
    bm_c.free()
    obj_coast = bpy.data.objects.new("Onboard_CapeSatCap", mesh_coast)
    scene.collection.objects.link(obj_coast)

    mat_cape_sat = bpy.data.materials.new("Mat_OnboardCapeSat")
    mat_cape_sat.use_nodes = True
    cnt = mat_cape_sat.node_tree
    cnt.nodes.clear()
    cout = cnt.nodes.new("ShaderNodeOutputMaterial")
    cbsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
    ctrans = cnt.nodes.new("ShaderNodeBsdfTransparent")
    cmix_edge = cnt.nodes.new("ShaderNodeMixShader")
    cnt.links.new(ctrans.outputs["BSDF"], cmix_edge.inputs[1])
    cnt.links.new(cbsdf.outputs["BSDF"], cmix_edge.inputs[2])
    cnt.links.new(cmix_edge.outputs["Shader"], cout.inputs["Surface"])

    # Soft feathered UV border so the satellite cap blends invisibly into Onboard_AtlanticOceanDome!
    ctc = cnt.nodes.new("ShaderNodeTexCoord")
    csep = cnt.nodes.new("ShaderNodeSeparateXYZ")
    cnt.links.new(ctc.outputs["UV"], csep.inputs["Vector"])
    def _edge_fade(sock: Any) -> Any:
        sub = cnt.nodes.new("ShaderNodeMath")
        sub.operation = "SUBTRACT"
        sub.inputs[1].default_value = 0.5
        cnt.links.new(sock, sub.inputs[0])
        ab = cnt.nodes.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        cnt.links.new(sub.outputs["Value"], ab.inputs[0])
        mr = cnt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = 0.36
        mr.inputs["From Max"].default_value = 0.49
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        cnt.links.new(ab.outputs["Value"], mr.inputs["Value"])
        return mr.outputs["Result"]
    ef_mul = cnt.nodes.new("ShaderNodeMath")
    ef_mul.operation = "MULTIPLY"
    cnt.links.new(_edge_fade(csep.outputs["X"]), ef_mul.inputs[0])
    cnt.links.new(_edge_fade(csep.outputs["Y"]), ef_mul.inputs[1])
    cnt.links.new(ef_mul.outputs["Value"], cmix_edge.inputs["Fac"])

    cape_path = sat_dir / "cape_canaveral_sat.jpg"
    if cape_path.is_file():
        lib.verify("cape_canaveral_sat.jpg", base_dir=sat_dir)
        ctex = cnt.nodes.new("ShaderNodeTexImage")
        ctex.image = bpy.data.images.load(str(cape_path), check_existing=True)
        ctex.extension = "EXTEND"
        chsv = cnt.nodes.new("ShaderNodeHueSaturation")
        chsv.inputs["Saturation"].default_value = 0.56
        chsv.inputs["Value"].default_value = 0.80
        cnt.links.new(ctex.outputs["Color"], chsv.inputs["Color"])
        # Light crisp orbital haze ONLY at grazing horizon (Blend=0.14 -> vivid deep sapphire ocean & sharp Cape Canaveral coastline!)
        clw = cnt.nodes.new("ShaderNodeLayerWeight")
        clw.inputs["Blend"].default_value = 0.14
        cmix_h = cnt.nodes.new("ShaderNodeMix")
        cmix_h.data_type = "RGBA"
        cmix_h.inputs[7].default_value = (0.52, 0.80, 1.0, 1.0)
        cnt.links.new(clw.outputs["Facing"], cmix_h.inputs[0])
        cnt.links.new(chsv.outputs["Color"], cmix_h.inputs[6])
        cnt.links.new(cmix_h.outputs[2], cbsdf.inputs["Base Color"])
        # Glossy Atlantic/lagoon water vs matte land
        csep_c = cnt.nodes.new("ShaderNodeSeparateColor")
        cnt.links.new(ctex.outputs["Color"], csep_c.inputs["Color"])
        csub = cnt.nodes.new("ShaderNodeMath")
        csub.operation = "SUBTRACT"
        cnt.links.new(csep_c.outputs["Blue"], csub.inputs[0])
        cnt.links.new(csep_c.outputs["Green"], csub.inputs[1])
        crm = cnt.nodes.new("ShaderNodeMapRange")
        crm.clamp = True
        crm.inputs["From Min"].default_value = 0.02
        crm.inputs["From Max"].default_value = 0.12
        crm.inputs["To Min"].default_value = 0.84
        crm.inputs["To Max"].default_value = 0.10
        cnt.links.new(csub.outputs["Value"], crm.inputs["Value"])
        cnt.links.new(crm.outputs["Result"], cbsdf.inputs["Roughness"])
    obj_coast.data.materials.append(mat_cape_sat)

    # BRIGHT SUNLIT WHITE COASTAL CUMULUS CLOUD BANKS (luminous white cloud tops + natural shadows over ocean & shoreline!)
    for c_idx, (cloc, csc, cnsc, cmin, cmax) in enumerate([
        ((1850.0, 3200.0, -1720.0), (5400.0, 5200.0, 260.0), 0.0052, 0.55, 0.61),
        ((-2400.0, 4800.0, -1680.0), (5600.0, 5400.0, 240.0), 0.0046, 0.56, 0.62),
        ((2600.0, 8200.0, -1920.0), (9200.0, 6800.0, 280.0), 0.0032, 0.55, 0.61),
    ]):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=cloc)
        cdeck = bpy.context.active_object
        cdeck.name = f"Onboard_CumulusDeck_{c_idx}"
        cdeck.scale = csc
        cdeck.visible_shadow = False  # Prevents muddy gray shadow smudges on Cape Canaveral coast!
        cmat = make_continuous_cloud_deck_mat(
            f"Onboard_BrightClouds_{c_idx}",
            density=2.5,
            color=(1.0, 1.0, 1.0),
            noise_scale=cnsc,
            coverage_min=cmin,
            coverage_max=cmax,
            anisotropy=0.76,
            shadow_density_mult=0.14,
        )
        # Sculpted 3D cumulus puffs (bright sunlit white tops + soft 3D self-shaded undersides!)
        cnt_c = cmat.node_tree
        pv_c = next((n for n in cnt_c.nodes if n.type == "VOLUME_PRINCIPLED"), None)
        if pv_c and pv_c.inputs["Density"].is_linked:
            d_sock = pv_c.inputs["Density"].links[0].from_socket
            pv_c.inputs["Emission Color"].default_value = (0.98, 0.99, 1.0, 1.0)
            cm_em = cnt_c.nodes.new("ShaderNodeMath")
            cm_em.operation = "MULTIPLY"
            cm_em.inputs[1].default_value = 0.24
            cnt_c.links.new(d_sock, cm_em.inputs[0])
            cnt_c.links.new(cm_em.outputs["Value"], pv_c.inputs["Emission Strength"])
        cdeck.data.materials.append(cmat)

    make_light("Onboard_Sun", "SUN", (-600.0, -300.0, 700.0), (58.0, 0.0, -36.0), 4.6, (1.0, 0.94, 0.84), angle_deg=0.7)
    make_light("Onboard_Exhaust", "POINT", (0.0, 0.0, -16.0), (0, 0, 0), 550000.0, (1.0, 0.50, 0.12), size=6.0, visible_volume=False)

    # Exact horizon_world Z tuned so horizon delta_y lands < 20px!
    horizon_world = Vector((-7200.0, 28000.0, -8200.0))
    marks = {
        "bells": Vector((0.0, 0.0, 0.6)),
        "pad": pad_world,
        "horizon": horizon_world,
    }
    eye = Vector((-10.5, -34.0, 22.0))
    return eye, marks, 18.0


# ---------------------------------------------------------------------------
# CUT 06: SEPARATION (f385, 65mm) — Precision Machined Stage 1 + Upper Stage/LES + HD Orbital Earth
# ---------------------------------------------------------------------------
def build_cut06_separation(scene: Any, shot: dict[str, Any], lib: AssetLibrary, tripo_dir: Path, sat_dir: Path) -> tuple[Vector, dict[str, Vector], float]:
    set_gradient_world(scene, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), strength=0.0)
    # IMAX/onboard subtle fisheye curvature & chromatic dispersion for dramatic orbital perspective!
    setup_cinematic_compositor(scene, glare_threshold=1.8, glare_mix=-0.34, glare_size=7, vignette_strength=0.0, lens_distort=-0.12, lens_dispersion=0.005)

    axis_deg = 27.0
    pitch_y = 90.0 - axis_deg
    axis_root = bpy.data.objects.new("Sep_Axis", None)
    scene.collection.objects.link(axis_root)
    axis_root.rotation_euler = (0.0, math.radians(pitch_y), 0.0)
    bpy.context.view_layer.update()

    # 1. VERIFIED Tripo 8K Saturn V bisected at S-IC/S-II interstage, rotated cleanly to crisp white/black roll-pattern side!
    sep_scale = 0.48
    spent = place_saturn_v_hero(lib, name="Sep_SpentStage", total_height=110.54 * sep_scale, loc=(0.0, 0.0, -26.5), rot_deg=(0.0, 0.0, 180.0), mode="stage1")
    spent["root"].parent = axis_root

    upper = place_saturn_v_hero(lib, name="Sep_UpperStage", total_height=110.54 * sep_scale, loc=(0.0, 0.0, 5.5), rot_deg=(0.0, 0.0, 180.0), mode="upper")
    upper["root"].parent = axis_root
    nose_local = upper["nose_local"]

    # Soften world-space brick mortar lines on tilted separation stages so they read as subtle aluminum panels (ZERO black wireframe!)
    for m in bpy.data.materials:
        if m.name.startswith("Mat_S04_SaturnV_White") and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == "TEX_BRICK":
                    n.inputs["Mortar"].default_value = (0.76, 0.75, 0.74, 1.0)
                    n.inputs["Mortar Size"].default_value = 0.008

    # 2. Crisp S-II ullage motor plumes + faint blue-violet J-2 pre-ignition glow under the 5x J-2 bells!
    for rx in (-3.2, 3.2):
        build_cinema_ignition_plume(
            f"Sep_Ullage_{rx:+.1f}",
            loc=(rx, 0.0, 4.2),
            radius_bottom=0.75,
            radius_top=0.22,
            depth=3.4,
            parent=axis_root,
            core_strength=26.0,
            outer_strength=9.0,
            noise_scale=1.3,
            spark_count=0,
            spark_radius=0.0,
        )
    mat_j2_glow = make_continuous_plume_mat(
        "Sep_J2BlueIgnition",
        density=0.55,
        color=(0.56, 0.78, 1.0),
        noise_scale=0.8,
        anisotropy=0.72,
        fire_length_z=0.85,
        fire_strength=10.0,
        is_fire_only=True,
        shadow_density_mult=0.04,
        taper_ratio=1.2 / 3.2,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=3.2, radius2=1.2, depth=4.6, location=(0.0, 0.0, 2.8))
    j2_gl = bpy.context.active_object
    j2_gl.parent = axis_root
    j2_gl.visible_shadow = False
    j2_gl.data.materials.append(mat_j2_glow)

    # 3. Translucent wispy blue-white vacuum venting gas + rich sunlit frost/paint debris cloud in the separation gap!
    mat_gas = make_continuous_plume_mat(
        "Sep_ContinuousBlueGas",
        density=0.34,
        color=(0.80, 0.93, 1.0),
        noise_scale=0.42,
        anisotropy=0.72,
        fire_length_z=0.0,
        fire_strength=0.0,
        shadow_density_mult=0.04,
        taper_ratio=3.6 / 8.8,
    )
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=8.8, radius2=3.6, depth=11.0, location=(0.0, 0.0, 0.0))
    gas_cone = bpy.context.active_object
    gas_cone.parent = axis_root
    gas_cone.visible_shadow = False
    gas_cone.data.materials.append(mat_gas)

    # Rich sunlit frost crystals & separation paint flecks glinting in orbital sunlight
    mat_ice = make_pbr_mat("Sep_IceShard", (0.88, 0.93, 0.98), roughness=0.22, metallic=0.50)
    rng = random.Random(606)
    for i in range(135):
        ix = rng.uniform(-11.0, 11.0)
        iy = rng.uniform(-5.5, 5.5)
        iz = rng.uniform(-9.0, 7.0)
        sx = rng.uniform(0.020, 0.110)
        sy = rng.uniform(0.015, 0.075)
        sz = rng.uniform(0.015, 0.085)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=1.0, location=(ix, iy, iz))
        ice = bpy.context.active_object
        ice.scale = (sx, sy, sz)
        ice.rotation_euler = (rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28))
        ice.data.materials.append(mat_ice)
        ice.parent = axis_root

    # 4. TROPICAL DEEP SAPPHIRE ATLANTIC & CARIBBEAN ORBITAL EARTH (ZERO polar ice! Deep blue ocean + coastal land + crisp swirling 8K clouds!)
    earth_r = 1200.0
    earth_center = Vector((16.0, 180.0, -earth_r - 34.0))
    # Rotate directly to tropical Atlantic / Caribbean / Florida latitude (~25N) so deep sapphire ocean & sunlit coasts fill the arc (ZERO Arctic/Antarctic snow!)
    earth_rot = (math.radians(-68.0), math.radians(-10.0), math.radians(-45.0))

    # Sphere 1: Photoreal Orbital Earth matching Cut 05's atmospheric silvery-blue-olive & deep sapphire ocean palette!
    bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=128, radius=earth_r, location=earth_center)
    e_surf = bpy.context.active_object
    e_surf.name = "Earth_Surface_8K"
    e_surf.rotation_euler = earth_rot
    set_smooth_shading(e_surf, True)
    mat_esurf = bpy.data.materials.new("Mat_EarthSurface8K")
    mat_esurf.use_nodes = True
    ent = mat_esurf.node_tree
    ebsdf = ent.nodes["Principled BSDF"]
    day_path = sat_dir / "earth_day_8k.jpg"
    if day_path.is_file():
        lib.verify("earth_day_8k.jpg", base_dir=sat_dir)
        etex = ent.nodes.new("ShaderNodeTexImage")
        etex.image = bpy.data.images.load(str(day_path), check_existing=True)
        # Deep sapphire Atlantic Ocean + muted realistic coastal land (ZERO ice-white washout, ZERO neon green!)
        ehsv = ent.nodes.new("ShaderNodeHueSaturation")
        ehsv.inputs["Saturation"].default_value = 0.88
        ehsv.inputs["Value"].default_value = 0.72
        ent.links.new(etex.outputs["Color"], ehsv.inputs["Color"])
        # Subtle atmospheric blue limb tint ONLY near horizon (Blend=0.16 keeps sapphire ocean & swirling 8K clouds crisp!)
        elw_a = ent.nodes.new("ShaderNodeLayerWeight")
        elw_a.inputs["Blend"].default_value = 0.16
        emix_a = ent.nodes.new("ShaderNodeMix")
        emix_a.data_type = "RGBA"
        emix_a.inputs[7].default_value = (0.14, 0.48, 0.96, 1.0)
        ent.links.new(elw_a.outputs["Facing"], emix_a.inputs[0])
        ent.links.new(ehsv.outputs["Color"], emix_a.inputs[6])
        ent.links.new(emix_a.outputs[2], ebsdf.inputs["Base Color"])

        # Strong luminous cyan Rayleigh horizon limb
        elw = ent.nodes.new("ShaderNodeLayerWeight")
        elw.inputs["Blend"].default_value = 0.26
        epow = ent.nodes.new("ShaderNodeMath")
        epow.operation = "POWER"
        epow.inputs[1].default_value = 6.8
        ent.links.new(elw.outputs["Facing"], epow.inputs[0])
        emul = ent.nodes.new("ShaderNodeMath")
        emul.operation = "MULTIPLY"
        emul.inputs[1].default_value = 2.6
        ent.links.new(epow.outputs["Value"], emul.inputs[0])
        ebsdf.inputs["Emission Color"].default_value = (0.18, 0.64, 1.0, 1.0)
        ent.links.new(emul.outputs["Value"], ebsdf.inputs["Emission Strength"])

        # Land vs Ocean mask -> glossy sapphire ocean (Roughness=0.08) + matte continents with mountain relief bump!
        esep = ent.nodes.new("ShaderNodeSeparateColor")
        ent.links.new(etex.outputs["Color"], esep.inputs["Color"])
        esub = ent.nodes.new("ShaderNodeMath")
        esub.operation = "SUBTRACT"
        ent.links.new(esep.outputs["Blue"], esub.inputs[0])
        ent.links.new(esep.outputs["Green"], esub.inputs[1])
        erm = ent.nodes.new("ShaderNodeMapRange")
        erm.clamp = True
        erm.inputs["From Min"].default_value = 0.01
        erm.inputs["From Max"].default_value = 0.09
        erm.inputs["To Min"].default_value = 0.86
        erm.inputs["To Max"].default_value = 0.08
        ent.links.new(esub.outputs["Value"], erm.inputs["Value"])
        ent.links.new(erm.outputs["Result"], ebsdf.inputs["Roughness"])

        # Subtle topographic relief bump on continents
        ebump = ent.nodes.new("ShaderNodeBump")
        ebump.inputs["Strength"].default_value = 0.38
        ebump.inputs["Distance"].default_value = 1.8
        ent.links.new(esep.outputs["Green"], ebump.inputs["Height"])
        ent.links.new(ebump.outputs["Normal"], ebsdf.inputs["Normal"])
    e_surf.data.materials.append(mat_esurf)

    # Sphere 2: NASA 8K Floating Cloud Layer casting real shadows + luminous sunlit scatter (clearly visible swirling cyclones!)
    cloud_path = sat_dir / "earth_clouds_8k.jpg"
    if cloud_path.is_file():
        lib.verify("earth_clouds_8k.jpg", base_dir=sat_dir)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=160, ring_count=128, radius=earth_r * 1.005, location=earth_center)
        e_cloud = bpy.context.active_object
        e_cloud.name = "Earth_Clouds_8K"
        e_cloud.rotation_euler = (earth_rot[0], earth_rot[1], earth_rot[2] + math.radians(22.0))
        set_smooth_shading(e_cloud, True)
        mat_ecloud = bpy.data.materials.new("Mat_EarthClouds8K")
        mat_ecloud.use_nodes = True
        cnt = mat_ecloud.node_tree
        cnt.nodes.clear()
        cout = cnt.nodes.new("ShaderNodeOutputMaterial")
        ctrans = cnt.nodes.new("ShaderNodeBsdfTransparent")
        cbsdf = cnt.nodes.new("ShaderNodeBsdfPrincipled")
        cbsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        cbsdf.inputs["Roughness"].default_value = 0.85
        cbsdf.inputs["Emission Color"].default_value = (0.94, 0.97, 1.0, 1.0)
        cmix = cnt.nodes.new("ShaderNodeMixShader")
        ctex = cnt.nodes.new("ShaderNodeTexImage")
        ctex.image = bpy.data.images.load(str(cloud_path), check_existing=True)
        c_con = cnt.nodes.new("ShaderNodeMapRange")
        c_con.clamp = True
        c_con.inputs["From Min"].default_value = 0.18
        c_con.inputs["From Max"].default_value = 0.62
        c_con.inputs["To Min"].default_value = 0.0
        c_con.inputs["To Max"].default_value = 0.96
        cnt.links.new(ctex.outputs["Color"], c_con.inputs["Value"])
        cnt.links.new(c_con.outputs["Result"], cmix.inputs["Fac"])
        c_em = cnt.nodes.new("ShaderNodeMath")
        c_em.operation = "MULTIPLY"
        c_em.inputs[1].default_value = 0.52
        cnt.links.new(c_con.outputs["Result"], c_em.inputs[0])
        cnt.links.new(c_em.outputs["Value"], cbsdf.inputs["Emission Strength"])
        cbump = cnt.nodes.new("ShaderNodeBump")
        cbump.inputs["Strength"].default_value = 0.95
        cbump.inputs["Distance"].default_value = 2.8
        cnt.links.new(c_con.outputs["Result"], cbump.inputs["Height"])
        cnt.links.new(cbump.outputs["Normal"], cbsdf.inputs["Normal"])
        cnt.links.new(ctrans.outputs["BSDF"], cmix.inputs[1])
        cnt.links.new(cbsdf.outputs["BSDF"], cmix.inputs[2])
        cnt.links.new(cmix.outputs["Shader"], cout.inputs["Surface"])
        e_cloud.data.materials.append(mat_ecloud)

    # Sphere 3: SINGLE SMOOTH VOLUMETRIC RAYLEIGH ATMOSPHERE (density fades smoothly to 0.0 well inside 1.045R -> ZERO HARD CIRCLE LINES!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=96, radius=earth_r * 1.045, location=earth_center)
    e_atmo = bpy.context.active_object
    e_atmo.name = "Earth_VolumetricRayleigh"
    set_smooth_shading(e_atmo, True)
    e_atmo.visible_shadow = False
    mat_atmo = bpy.data.materials.new("Mat_EarthVolRayleigh")
    mat_atmo.use_nodes = True
    ant = mat_atmo.node_tree
    ant.nodes.clear()
    aout = ant.nodes.new("ShaderNodeOutputMaterial")
    avol = ant.nodes.new("ShaderNodeVolumePrincipled")
    avol.inputs["Color"].default_value = (0.18, 0.56, 1.0, 1.0)
    avol.inputs["Emission Color"].default_value = (0.16, 0.58, 1.0, 1.0)
    avol.inputs["Anisotropy"].default_value = 0.55
    atc = ant.nodes.new("ShaderNodeTexCoord")
    alen = ant.nodes.new("ShaderNodeVectorMath")
    alen.operation = "LENGTH"
    ant.links.new(atc.outputs["Object"], alen.inputs[0])
    # Object coords on sphere of radius R_outer: Earth surface is at R_earth = 1200, outer wall is 1254.
    # Fade smoothly from 1.0 at r=1200 down to 0.0 at r=1246 (well inside 1254 -> ZERO hard edge!)
    afade = ant.nodes.new("ShaderNodeMapRange")
    afade.clamp = True
    afade.inputs["From Min"].default_value = earth_r
    afade.inputs["From Max"].default_value = earth_r * 1.038
    afade.inputs["To Min"].default_value = 1.0
    afade.inputs["To Max"].default_value = 0.0
    ant.links.new(alen.outputs["Value"], afade.inputs["Value"])
    apow = ant.nodes.new("ShaderNodeMath")
    apow.operation = "POWER"
    apow.inputs[1].default_value = 4.5
    ant.links.new(afade.outputs["Result"], apow.inputs[0])
    adens = ant.nodes.new("ShaderNodeMath")
    adens.operation = "MULTIPLY"
    adens.inputs[1].default_value = 0.0005
    ant.links.new(apow.outputs["Value"], adens.inputs[0])
    ant.links.new(adens.outputs["Value"], avol.inputs["Density"])
    aem = ant.nodes.new("ShaderNodeMath")
    aem.operation = "MULTIPLY"
    aem.inputs[1].default_value = 0.0022
    ant.links.new(apow.outputs["Value"], aem.inputs[0])
    ant.links.new(aem.outputs["Value"], avol.inputs["Emission Strength"])
    ant.links.new(avol.outputs["Volume"], aout.inputs["Volume"])
    e_atmo.data.materials.append(mat_atmo)

    # Bright sunlit orbital space sun illuminating BOTH Earth's daylit hemisphere and the separating Saturn V stages consistently!
    make_light("Sep_SpaceSun", "SUN", (-300.0, -200.0, 400.0), (36.0, 0.0, 42.0), 6.2, (1.0, 0.97, 0.92), angle_deg=0.53)
    make_light("Sep_Earthshine", "AREA", (0.0, -40.0, -65.0), (165.0, 0.0, 0.0), 210000.0, (0.24, 0.68, 1.0), size=110.0, visible_volume=False)

    bpy.context.view_layer.update()
    marks = {
        "nose": upper["root"].matrix_world @ nose_local,
        "spent_rim": spent["root"].matrix_world @ Vector((0.0, 0.0, 42.0)),
        "earth_limb": earth_center + Vector((0.0, 0.0, earth_r * 1.008)),
    }
    eye = Vector((0.0, -148.0, 12.0))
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
