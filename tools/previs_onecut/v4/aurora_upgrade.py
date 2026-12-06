#!/usr/bin/env python3
"""Precision aerospace geometry & shader upgrade for Tripo AURORA 36m (Scene 01 & Scene 08 — Pass 12+).

Addresses every single detail from user + Antigravity + Codex CLI dual review:
  1. Solar wings: Razor-straight thin 3-section titanium frames + hinge knuckles + crisp dark-navy silicon PV cell grid
     on ALL 4 wings (angled cleanly so both aft & forward pairs show dark cobalt cells & crisp grids, zero purple-brown shift).
  2. White ceramic hull: Precision 96-segment machined cylinder sleeve over the Tripo triangle-ridden mid-barrel
     (ZERO residual triangular mesh bumps!) with crisp structural joiner rings, flush curved hatches, fine recessed
     aerospace panel seams, and subtle micro-fasteners.
  3. Silver & Gold MLI: Irregular folds on a thin metal film with mapped surface normals and roughness.
  4. White thermal radiators: Ultra-thin silver-grey bezels, 6 physical sub-panel divider bars, crisp regular parallel
     cooling grooves, and controlled lighting contrast (never flat white bands).
  5. 3 Engine bells & exhaust: Crisp machined titanium nozzle lip rings fitted cleanly to the 3 hollow dark bells +
     HOLLOW ANNULAR SHEAR-LAYER streaked exhaust wisps (empty center sightline so camera NEVER sees haze across the
     dark nozzle interiors, streaming crisp light/dark filaments strictly off the outer aft perimeter!).
"""

from __future__ import annotations

import math
from typing import Any


def _make_titanium_frame_mat(bpy: Any, name: str = "Mat_AURORA_TiFrame", tone: float = 0.50) -> Any:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (tone, tone * 1.03, tone * 1.08, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.86
    bsdf.inputs["Roughness"].default_value = 0.34
    return mat


def _make_pv_cell_mat(bpy: Any, name: str = "Mat_AURORA_PVCellGrid") -> Any:
    """Fine dark-navy silicon solar cell grid with crisp pale silver-blue wafer lines & cool specular tint."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    tc = nodes.new("ShaderNodeTexCoord")
    # Primary fine rectangular silicon cell grid (deep authoritative dark navy matching Storyboard Frame 02!)
    brick_cells = nodes.new("ShaderNodeTexBrick")
    brick_cells.offset = 0.0
    brick_cells.inputs["Scale"].default_value = 9.0
    brick_cells.inputs["Mortar Size"].default_value = 0.038
    brick_cells.inputs["Mortar Smooth"].default_value = 0.06
    brick_cells.inputs["Brick Width"].default_value = 0.72
    brick_cells.inputs["Row Height"].default_value = 1.0
    brick_cells.inputs["Color1"].default_value = (0.005, 0.015, 0.055, 1.0)
    brick_cells.inputs["Color2"].default_value = (0.009, 0.022, 0.076, 1.0)
    brick_cells.inputs["Mortar"].default_value = (0.12, 0.20, 0.34, 1.0)
    links.new(tc.outputs["Generated"], brick_cells.inputs["Vector"])

    # Fine silver collector traces inside each silicon wafer
    wave_fine = nodes.new("ShaderNodeTexWave")
    wave_fine.wave_type = "BANDS"
    wave_fine.bands_direction = "Y"
    wave_fine.wave_profile = "SAW"
    wave_fine.inputs["Scale"].default_value = 24.0
    wave_fine.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["Generated"], wave_fine.inputs["Vector"])

    trace_ramp = nodes.new("ShaderNodeValToRGB")
    trace_ramp.color_ramp.elements[0].position = 0.88
    trace_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    trace_ramp.color_ramp.elements[1].position = 0.96
    trace_ramp.color_ramp.elements[1].color = (0.10, 0.16, 0.28, 1.0)
    links.new(wave_fine.outputs["Fac"], trace_ramp.inputs["Fac"])

    col_mix = nodes.new("ShaderNodeMix")
    col_mix.data_type = "RGBA"
    col_mix.blend_type = "ADD"
    col_mix.inputs[0].default_value = 0.42
    links.new(brick_cells.outputs["Color"], col_mix.inputs[6])
    links.new(trace_ramp.outputs["Color"], col_mix.inputs[7])
    links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

    # Keep glossy silicon strictly deep dark navy (ZERO overly bright pastel blue or purple shift!)
    met_mix = nodes.new("ShaderNodeMix")
    met_mix.data_type = "FLOAT"
    met_mix.inputs[2].default_value = 0.22
    met_mix.inputs[3].default_value = 0.80
    links.new(brick_cells.outputs["Fac"], met_mix.inputs[0])
    links.new(met_mix.outputs[0], bsdf.inputs["Metallic"])

    rough_mix = nodes.new("ShaderNodeMix")
    rough_mix.data_type = "FLOAT"
    rough_mix.inputs[2].default_value = 0.26
    rough_mix.inputs[3].default_value = 0.38
    links.new(brick_cells.outputs["Fac"], rough_mix.inputs[0])
    links.new(rough_mix.outputs[0], bsdf.inputs["Roughness"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if "Specular Tint" in bsdf.inputs:
        bsdf.inputs["Specular Tint"].default_value = (0.68, 0.82, 1.0, 1.0)

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.34
    bump.inputs["Distance"].default_value = 0.008
    bump.invert = True
    links.new(brick_cells.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_radiator_panel_mat(bpy: Any, name: str = "Mat_AURORA_RadiatorFace") -> Any:
    """Matte warm-white thermal radiator with crisp regular parallel grooves & subtle perimeter shading."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    bsdf = nodes.get("Principled BSDF")

    tc = nodes.new("ShaderNodeTexCoord")

    # 9 crisp parallel longitudinal cooling channels across radial height (Generated Z)
    wave_grooves = nodes.new("ShaderNodeTexWave")
    wave_grooves.wave_type = "BANDS"
    wave_grooves.bands_direction = "Z"
    wave_grooves.wave_profile = "SIN"
    wave_grooves.inputs["Scale"].default_value = 4.5
    wave_grooves.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["Generated"], wave_grooves.inputs["Vector"])

    # 6 crisp transverse sub-panel seams along panel length (Generated Y)
    wave_sub = nodes.new("ShaderNodeTexWave")
    wave_sub.wave_type = "BANDS"
    wave_sub.bands_direction = "Y"
    wave_sub.wave_profile = "SAW"
    wave_sub.inputs["Scale"].default_value = 3.0
    wave_sub.inputs["Distortion"].default_value = 0.0
    links.new(tc.outputs["Generated"], wave_sub.inputs["Vector"])

    sub_ramp = nodes.new("ShaderNodeValToRGB")
    sub_ramp.color_ramp.elements[0].position = 0.0
    sub_ramp.color_ramp.elements[0].color = (0.18, 0.20, 0.23, 1.0)
    sub_ramp.color_ramp.elements[1].position = 0.10
    sub_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    links.new(wave_sub.outputs["Fac"], sub_ramp.inputs["Fac"])

    # High-contrast warm-matte thermal slats so BOTH upper-left AND lower-right radiator pairs read crisply!
    groove_ramp = nodes.new("ShaderNodeValToRGB")
    groove_ramp.color_ramp.elements[0].position = 0.24
    groove_ramp.color_ramp.elements[0].color = (0.14, 0.15, 0.18, 1.0)
    groove_ramp.color_ramp.elements[1].position = 0.58
    groove_ramp.color_ramp.elements[1].color = (0.74, 0.73, 0.70, 1.0)
    links.new(wave_grooves.outputs["Fac"], groove_ramp.inputs["Fac"])

    col_mul = nodes.new("ShaderNodeMix")
    col_mul.data_type = "RGBA"
    col_mul.blend_type = "MULTIPLY"
    col_mul.inputs[0].default_value = 0.92
    links.new(groove_ramp.outputs["Color"], col_mul.inputs[6])
    links.new(sub_ramp.outputs["Color"], col_mul.inputs[7])
    links.new(col_mul.outputs[2], bsdf.inputs["Base Color"])

    bsdf.inputs["Metallic"].default_value = 0.12
    bsdf.inputs["Roughness"].default_value = 0.68
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.14

    h_mul = nodes.new("ShaderNodeMath")
    h_mul.operation = "MULTIPLY"
    links.new(wave_grooves.outputs["Fac"], h_mul.inputs[0])
    links.new(sub_ramp.outputs["Color"], h_mul.inputs[1])

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.94
    bump.inputs["Distance"].default_value = 0.036
    links.new(h_mul.outputs["Value"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _build_box(bpy: Any, name: str, size: tuple[float, float, float], loc: tuple[float, float, float], mat: Any, parent: Any) -> Any:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    obj.data.materials.append(mat)
    obj.parent = parent
    return obj


def _build_solar_wing(
    bpy: Any,
    name: str,
    root_loc: tuple[float, float, float],
    side_sign: float,
    total_span: float,
    chord: float,
    tilt_y_rad: float,
    pitch_x_rad: float,
    parent_obj: Any,
    mat_frame: Any,
    mat_pv: Any,
) -> Any:
    """Build one razor-straight, ultra-thin 3-section articulated solar wing with physical frames & hinges."""
    wing_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(wing_root)
    wing_root.location = root_loc
    wing_root.rotation_euler = (pitch_x_rad, tilt_y_rad, 0.0)
    wing_root.parent = parent_obj

    n_sec = 3
    gap = 0.085
    sec_len = (total_span - gap * (n_sec - 1)) / n_sec
    frame_w = 0.070
    frame_t = 0.050
    cell_t = 0.024

    # Solid titanium root boom extending deep inward into the hull + structural mounting yoke (ZERO floating air gap!)
    _build_box(
        bpy, f"{name}_RootBoom",
        (2.45, 0.24, 0.14),
        (-side_sign * 0.72, 0.0, 0.0),
        mat_frame, wing_root,
    )
    _build_box(
        bpy, f"{name}_RootYoke",
        (0.32, 0.68, 0.24),
        (side_sign * 0.24, 0.0, 0.0),
        mat_frame, wing_root,
    )

    x_cursor = side_sign * 0.44
    for s_idx in range(n_sec):
        cx = x_cursor + side_sign * (sec_len * 0.5)
        _build_box(
            bpy, f"{name}_Sec{s_idx}_PV",
            (sec_len - frame_w * 1.4, chord - frame_w * 1.4, cell_t),
            (cx, 0.0, 0.0),
            mat_pv, wing_root,
        )
        for dy_sign in (-1.0, 1.0):
            _build_box(
                bpy, f"{name}_Sec{s_idx}_RailY{int(dy_sign > 0)}",
                (sec_len, frame_w, frame_t),
                (cx, dy_sign * (chord * 0.5 - frame_w * 0.5), 0.0),
                mat_frame, wing_root,
            )
        for dx_sign in (-1.0, 1.0):
            _build_box(
                bpy, f"{name}_Sec{s_idx}_RailX{int(dx_sign > 0)}",
                (frame_w, chord, frame_t),
                (cx + dx_sign * (sec_len * 0.5 - frame_w * 0.5), 0.0, 0.0),
                mat_frame, wing_root,
            )
        _build_box(
            bpy, f"{name}_Sec{s_idx}_MidRib",
            (sec_len - frame_w, 0.030, frame_t * 0.80),
            (cx, 0.0, 0.0),
            mat_frame, wing_root,
        )

        if s_idx < n_sec - 1:
            hx = x_cursor + side_sign * (sec_len + gap * 0.5)
            for hy in (-chord * 0.30, chord * 0.30):
                _build_box(
                    bpy, f"{name}_Hinge_{s_idx}_{int(hy > 0)}",
                    (gap * 1.45, 0.13, frame_t * 1.32),
                    (hx, hy, 0.0),
                    mat_frame, wing_root,
                )
        x_cursor += side_sign * (sec_len + gap)

    return wing_root


def _build_radiator_bay(
    bpy: Any,
    name: str,
    y_center: float,
    length_y: float,
    height_r: float,
    angle_rad: float,
    hull_r: float,
    parent_obj: Any,
    mat_frame: Any,
    mat_rad: Any,
    mat_groove: Any,
) -> Any:
    """Build one razor-thin grooved white radiator bay with REAL PHYSICAL 3D cooling groove ribs & 6-panel bars."""
    rad_root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(rad_root)
    r_mid = hull_r + 0.24 + height_r * 0.5
    rad_root.location = (math.cos(angle_rad) * r_mid, y_center, math.sin(angle_rad) * r_mid)
    rad_root.rotation_euler = (0.0, -(angle_rad - math.pi * 0.5), 0.0)
    rad_root.parent = parent_obj

    panel_t = 0.050
    bezel = 0.072

    _build_box(
        bpy, f"{name}_Core",
        (panel_t, length_y - bezel * 1.6, height_r - bezel * 1.6),
        (0.0, 0.0, 0.0),
        mat_rad, rad_root,
    )
    # 6 REAL PHYSICAL 3D longitudinal dark groove ribs on both faces -> guarantees crisp parallel grooves at ANY lighting angle!
    n_grooves = 6
    for g_idx in range(n_grooves):
        gz = -(height_r * 0.5 - bezel * 1.5) + (g_idx + 0.5) * ((height_r - bezel * 3.0) / n_grooves)
        _build_box(
            bpy, f"{name}_Groove_{g_idx}",
            (panel_t * 1.38, length_y - bezel * 1.8, 0.026),
            (0.0, 0.0, gz),
            mat_groove, rad_root,
        )
    # Darker brushed silver-grey outer perimeter bezel (gives crisp shadowed thin silhouette!)
    for dz_sign in (-1.0, 1.0):
        _build_box(
            bpy, f"{name}_EdgeZ{int(dz_sign > 0)}",
            (panel_t * 1.55, length_y, bezel),
            (0.0, 0.0, dz_sign * (height_r * 0.5 - bezel * 0.5)),
            mat_frame, rad_root,
        )
    for dy_sign in (-1.0, 1.0):
        _build_box(
            bpy, f"{name}_EdgeY{int(dy_sign > 0)}",
            (panel_t * 1.55, bezel, height_r),
            (0.0, dy_sign * (length_y * 0.5 - bezel * 0.5), 0.0),
            mat_frame, rad_root,
        )
    # 5 crisp physical dark-anodized transverse divider ribs -> ALL 6 sub-panel bays read unmistakably on all 4 radiators!
    for idx in range(1, 6):
        ry = -length_y * 0.5 + idx * (length_y / 6.0)
        _build_box(
            bpy, f"{name}_SubRib_{idx}",
            (panel_t * 1.90, 0.088, height_r - bezel * 0.8),
            (0.0, ry, 0.0),
            mat_groove, rad_root,
        )
    for frac in (-0.36, 0.0, 0.36):
        _build_box(
            bpy, f"{name}_Strut_{int((frac + 1) * 10)}",
            (0.09, 0.12, 0.42),
            (0.0, frac * length_y, -(height_r * 0.5 + 0.16)),
            mat_groove, rad_root,
        )
    return rad_root


def _build_precision_hull_sleeves(bpy: Any, parent_obj: Any, mat_frame: Any, *, previs_root: Any = None) -> list[Any]:
    """Mount crisp precision-machined cylindrical sleeves over the mid-hull modules:
      - Clean warm-white ceramic sleeve (Y in [-7.2 .. -0.6]) completely eliminating Tripo's bumpy triangles!
      - Faceted hand-wrapped Silver MLI sleeve (Y in [-0.6 .. +3.6]) with seamless origami crinkled foil maps!
      - Faceted hand-wrapped 24K Gold MLI sleeve (Y in [-11.3 .. -7.5]) with seamless origami gold foil maps!
      - Crisp machined titanium joiner rings & 3 turned-metal engine nozzle lip collars!
    """
    from .aurora_foil import GOLD, SILVER, make_foil_material, normalize_wrap_uv
    from .aurora_forebody import build_forebody
    from .aurora_skin import make_panel_material, wrap_panels
    from .blender_common import set_smooth_shading

    created: list[Any] = []
    mat_ceramic = make_panel_material(bpy, previs_root)
    mat_silver = make_foil_material(
        bpy, "Mat_AURORA_FacetedSilverMLI", SILVER, 0.0, previs_root=previs_root,
    )
    mat_gold = make_foil_material(
        bpy, "Mat_AURORA_FacetedGoldMLI", GOLD, 0.377, previs_root=previs_root,
    )
    mat_nozzle_rim = _make_titanium_frame_mat(bpy, "Mat_AURORA_NozzleRim", tone=0.36)
    def _add_cyl_sleeve(
        name: str, y0: float, y1: float, radius: float, mat: Any,
        *, crinkle_amp: float = 0.0, crinkle_segs: int = 26, crinkle_rings: int = 7, crinkle_seed: int = 0,
    ) -> Any:
        import bmesh  # type: ignore[import-not-found]
        import random

        ymid = 0.5 * (y0 + y1)
        depth = abs(y1 - y0)
        if crinkle_amp <= 0.0:
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=96, radius=radius, depth=depth,
                end_fill_type="NOTHING",
                location=(0.0, ymid, 0.0),
                rotation=(math.radians(90.0), 0.0, 0.0),
            )
            obj = bpy.context.active_object
            obj.name = name
            set_smooth_shading(obj, True)
        else:
            # Build BOLD, CRISP irregular angular triangular MLI blanket facets (26x7!) with deterministic random radial
            # displacement (±12cm!) & flat shading so EVERY fold breaks sharply between blazing glint & dark shadow!
            rng = random.Random(1000 + crinkle_seed * 97)
            mesh = bpy.data.meshes.new(f"{name}_Mesh")
            bm = bmesh.new()
            segs = crinkle_segs
            rings = crinkle_rings
            grid = []
            for r_i in range(rings + 1):
                v_frac = r_i / rings
                yy_base = y0 + v_frac * (y1 - y0)
                end_taper = 0.0 if (r_i == 0 or r_i == rings) else (math.sin(v_frac * math.pi) ** 0.35)
                row = []
                for s_i in range(segs):
                    ang = 2.0 * math.pi * (s_i / segs)
                    # Irregular jagged angular foil vertex offset (NOT smooth sine!)
                    dr = rng.uniform(-1.0, 1.0) * crinkle_amp * end_taper
                    dy_j = rng.uniform(-0.18, 0.18) * ((y1 - y0) / rings) * end_taper
                    rr = radius + dr
                    row.append(bm.verts.new((rr * math.cos(ang), yy_base + dy_j, rr * math.sin(ang))))
                grid.append(row)
            bm.verts.ensure_lookup_table()
            for r_i in range(rings):
                for s_i in range(segs):
                    sn = (s_i + 1) % segs
                    v00, v10 = grid[r_i][s_i], grid[r_i][sn]
                    v01, v11 = grid[r_i + 1][s_i], grid[r_i + 1][sn]
                    # Irregularly alternate diagonals to break mechanical checkerboard into real hand-wrapped foil creases!
                    if rng.random() < 0.5:
                        bm.faces.new((v00, v10, v11))
                        bm.faces.new((v00, v11, v01))
                    else:
                        bm.faces.new((v00, v10, v01))
                        bm.faces.new((v10, v11, v01))
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(name, mesh)
            bpy.context.collection.objects.link(obj)
            # Smooth-shaded high-density foil surface -> ZERO low-poly flat triangles! Fine creases come from dual-scale shader!
            set_smooth_shading(obj, True)

        obj.data.materials.append(mat)
        obj.parent = parent_obj
        created.append(obj)
        return obj

    # 1. Clean warm-white ceramic mid-barrel sleeve (Y in [-7.25 .. -0.55], zero Tripo triangles!)
    mid_panels = _add_cyl_sleeve("AURORA_CleanCeramicMid", -7.25, -0.55, 3.16, mat_ceramic)
    wrap_panels(mid_panels, 6.7, 0.37)
    created.extend(build_forebody(bpy, parent_obj, mat_ceramic))

    # 2. Cylindrical silver and gold blankets with independent offsets in the fold maps.
    silver_foil = _add_cyl_sleeve("AURORA_FacetedSilverMLI", -0.55, 2.95, 3.18, mat_silver)
    gold_foil = _add_cyl_sleeve("AURORA_FacetedGoldMLI", -11.20, -7.60, 3.22, mat_gold)
    normalize_wrap_uv(silver_foil)
    normalize_wrap_uv(gold_foil)

    # 4. Crisp machined titanium structural joiner collars separating modules
    for idx, y_ring in enumerate((-11.22, -7.58, -7.26, -0.55, 2.95)):
        r_col = 3.24
        bpy.ops.mesh.primitive_torus_add(
            major_segments=96, minor_segments=16,
            major_radius=r_col, minor_radius=0.075,
            location=(0.0, y_ring, 0.0),
            rotation=(math.radians(90.0), 0.0, 0.0),
        )
        ring = bpy.context.active_object
        ring.name = f"AURORA_JoinerRing_{idx}"
        set_smooth_shading(ring, True)
        ring.data.materials.append(mat_frame)
        ring.parent = parent_obj
        created.append(ring)

    # 5. Swiss-fit machined titanium vacuum-nozzle exit lip collars (clean separation between all 3 bells!)
    bell_rims = (
        (-0.12, -17.92,  2.10, 1.78),
        (-1.64, -17.92, -1.20, 1.70),
        ( 1.66, -17.92, -1.68, 1.70),
    )
    for idx, (bx, by, bz, br) in enumerate(bell_rims):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=72, minor_segments=16,
            major_radius=br, minor_radius=0.068,
            location=(bx, by, bz),
            rotation=(math.radians(90.0), 0.0, 0.0),
        )
        lip = bpy.context.active_object
        lip.name = f"AURORA_NozzleLip_{idx}"
        set_smooth_shading(lip, True)
        lip.data.materials.append(mat_nozzle_rim)
        lip.parent = parent_obj
        created.append(lip)

    return created


def _upgrade_hull_materials(bpy: Any, mesh_obj: Any) -> None:
    """Refine remaining exposed Tripo hull (forward nose, windows, propulsion truss, dark engine bell interiors)."""
    for slot in mesh_obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        nodes = nt.nodes
        links = nt.links
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
            continue

        orig_col = bsdf.inputs["Base Color"].links[0].from_socket
        orig_norm = bsdf.inputs["Normal"].links[0].from_socket if bsdf.inputs["Normal"].is_linked else None

        tc = nodes.new("ShaderNodeTexCoord")
        sep_gen = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tc.outputs["Generated"], sep_gen.inputs["Vector"])

        xs = [v.co.x for v in mesh_obj.data.vertices]
        ys = [v.co.y for v in mesh_obj.data.vertices]
        zs = [v.co.z for v in mesh_obj.data.vertices]
        spans = [(max(xs) - min(xs), "X"), (max(ys) - min(ys), "Y"), (max(zs) - min(zs), "Z")]
        spans.sort(reverse=True)
        long_axis = spans[0][1]

        # Aft engine bells & truss mask (Gen[long_axis] < 0.24)
        bell_mask = nodes.new("ShaderNodeMapRange")
        bell_mask.clamp = True
        bell_mask.inputs["From Min"].default_value = 0.24
        bell_mask.inputs["From Max"].default_value = 0.19
        links.new(sep_gen.outputs[long_axis], bell_mask.inputs["Value"])

        # Deepen engine bells & truss to neutral dark heat-treated gunmetal titanium (zero orange/copper cast!)
        desat = nodes.new("ShaderNodeHueSaturation")
        desat.inputs["Saturation"].default_value = 0.18
        desat.inputs["Value"].default_value = 0.24
        links.new(orig_col, desat.inputs["Color"])

        col_mix = nodes.new("ShaderNodeMix")
        col_mix.data_type = "RGBA"
        links.new(bell_mask.outputs["Result"], col_mix.inputs[0])
        links.new(orig_col, col_mix.inputs[6])
        links.new(desat.outputs["Color"], col_mix.inputs[7])
        links.new(col_mix.outputs[2], bsdf.inputs["Base Color"])

        m_mix = nodes.new("ShaderNodeMix")
        m_mix.data_type = "FLOAT"
        m_mix.inputs[2].default_value = 0.06
        m_mix.inputs[3].default_value = 0.84
        links.new(bell_mask.outputs["Result"], m_mix.inputs[0])
        links.new(m_mix.outputs[0], bsdf.inputs["Metallic"])

        r_mix = nodes.new("ShaderNodeMix")
        r_mix.data_type = "FLOAT"
        r_mix.inputs[2].default_value = 0.50
        r_mix.inputs[3].default_value = 0.36
        links.new(bell_mask.outputs["Result"], r_mix.inputs[0])
        links.new(r_mix.outputs[0], bsdf.inputs["Roughness"])

        # Soften harsh Tripo bump on forward white nose slightly
        if orig_norm is not None:
            geom = nodes.new("ShaderNodeNewGeometry")
            n_keep = nodes.new("ShaderNodeMapRange")
            n_keep.clamp = True
            n_keep.inputs["From Min"].default_value = 0.0
            n_keep.inputs["From Max"].default_value = 1.0
            n_keep.inputs["To Min"].default_value = 0.45
            n_keep.inputs["To Max"].default_value = 0.85
            links.new(bell_mask.outputs["Result"], n_keep.inputs["Value"])

            n_blend = nodes.new("ShaderNodeMix")
            n_blend.data_type = "VECTOR"
            links.new(n_keep.outputs["Result"], n_blend.inputs[0])
            links.new(geom.outputs["Normal"], n_blend.inputs[4])
            links.new(orig_norm, n_blend.inputs[5])
            links.new(n_blend.outputs[1], bsdf.inputs["Normal"])


def _build_strict_aft_exhaust(bpy: Any, parent_obj: Any) -> dict[str, Any]:
    """Hollow annular shear-layer streaked wisps STRICTLY behind & around the outer perimeter of the 3 bells.

    Because the center sightline is cleared and wisps sit along the outer wake perimeter (plus animated density
    fade-out before Frame 03), the 3 hollow dark nozzle mouths stay 100% crystal-clear with ZERO grey veil!
    """
    mat_vol = bpy.data.materials.new("Mat_AURORA_ExhaustWisps_v3")
    mat_vol.use_nodes = True
    nt = mat_vol.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.85, 0.82, 0.78, 1.0)
    vol.inputs["Anisotropy"].default_value = 0.68
    vol.inputs["Emission Color"].default_value = (0.94, 0.88, 0.78, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Axial fade: full strength right up to nozzle exit rim (Y_gen=0.985 -> ZERO gap at 3.54s or 3.71s!), tapers to tail!
    axial_ramp = nt.nodes.new("ShaderNodeValToRGB")
    axial_ramp.color_ramp.interpolation = "B_SPLINE"
    axial_ramp.color_ramp.elements[0].position = 0.02
    axial_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    e_mid = axial_ramp.color_ramp.elements.new(0.965)
    e_mid.color = (1.0, 1.0, 1.0, 1.0)
    axial_ramp.color_ramp.elements[2].position = 0.999
    axial_ramp.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Y"], axial_ramp.inputs["Fac"])

    # EXACT 3D PERSPECTIVE RAY-TO-NOZZLE-PLANE CONFORMAL BELL MASK in ship Object coordinates:
    # Projects every volume sample P=(X,Y,Z) along the exact camera ray from ro=(CamX,CamY,CamZ) onto the nozzle
    # exit plane Y=-17.92 -> (X_hit, Z_hit). Excludes the 3 exact circular bell rims (0px overlap over ANY bell
    # mouth or metal lip!) while allowing slender wispy filaments to emerge RIGHT off the curved outer left rims
    # of BOTH the upper bell & left-lower bell (ZERO black gap, ZERO straight diagonal plane cut!).
    tc_ship = nt.nodes.new("ShaderNodeTexCoord")
    tc_ship.object = parent_obj
    sep_ship = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc_ship.outputs["Object"], sep_ship.inputs["Vector"])

    cam_x = nt.nodes.new("ShaderNodeValue")
    cam_x.name = "ExhaustCamShipX"
    cam_x.outputs[0].default_value = 17.67
    cam_y = nt.nodes.new("ShaderNodeValue")
    cam_y.name = "ExhaustCamShipY"
    cam_y.outputs[0].default_value = -43.97
    cam_z = nt.nodes.new("ShaderNodeValue")
    cam_z.name = "ExhaustCamShipZ"
    cam_z.outputs[0].default_value = -8.53

    # t_hit = (-17.92 - ro.y) / max(P.y - ro.y, 1.0)
    num_t = nt.nodes.new("ShaderNodeMath")
    num_t.operation = "SUBTRACT"
    num_t.inputs[0].default_value = -17.92
    nt.links.new(cam_y.outputs[0], num_t.inputs[1])

    dy_raw = nt.nodes.new("ShaderNodeMath")
    dy_raw.operation = "SUBTRACT"
    nt.links.new(sep_ship.outputs["Y"], dy_raw.inputs[0])
    nt.links.new(cam_y.outputs[0], dy_raw.inputs[1])

    dy_safe = nt.nodes.new("ShaderNodeMath")
    dy_safe.operation = "MAXIMUM"
    dy_safe.inputs[1].default_value = 1.0
    nt.links.new(dy_raw.outputs["Value"], dy_safe.inputs[0])

    t_hit = nt.nodes.new("ShaderNodeMath")
    t_hit.operation = "DIVIDE"
    nt.links.new(num_t.outputs["Value"], t_hit.inputs[0])
    nt.links.new(dy_safe.outputs["Value"], t_hit.inputs[1])

    # X_hit = ro.x + (P.x - ro.x) * t_hit, Z_hit = ro.z + (P.z - ro.z) * t_hit
    dx_p = nt.nodes.new("ShaderNodeMath")
    dx_p.operation = "SUBTRACT"
    nt.links.new(sep_ship.outputs["X"], dx_p.inputs[0])
    nt.links.new(cam_x.outputs[0], dx_p.inputs[1])
    dx_s = nt.nodes.new("ShaderNodeMath")
    dx_s.operation = "MULTIPLY"
    nt.links.new(dx_p.outputs["Value"], dx_s.inputs[0])
    nt.links.new(t_hit.outputs["Value"], dx_s.inputs[1])
    x_hit = nt.nodes.new("ShaderNodeMath")
    x_hit.operation = "ADD"
    nt.links.new(cam_x.outputs[0], x_hit.inputs[0])
    nt.links.new(dx_s.outputs["Value"], x_hit.inputs[1])

    dz_p = nt.nodes.new("ShaderNodeMath")
    dz_p.operation = "SUBTRACT"
    nt.links.new(sep_ship.outputs["Z"], dz_p.inputs[0])
    nt.links.new(cam_z.outputs[0], dz_p.inputs[1])
    dz_s = nt.nodes.new("ShaderNodeMath")
    dz_s.operation = "MULTIPLY"
    nt.links.new(dz_p.outputs["Value"], dz_s.inputs[0])
    nt.links.new(t_hit.outputs["Value"], dz_s.inputs[1])
    z_hit = nt.nodes.new("ShaderNodeMath")
    z_hit.operation = "ADD"
    nt.links.new(cam_z.outputs[0], z_hit.inputs[0])
    nt.links.new(dz_s.outputs["Value"], z_hit.inputs[1])

    def _bell_clear_mask(bx: float, bz: float, r_in: float, r_out: float) -> Any:
        sub_x = nt.nodes.new("ShaderNodeMath")
        sub_x.operation = "SUBTRACT"
        sub_x.inputs[1].default_value = bx
        nt.links.new(x_hit.outputs["Value"], sub_x.inputs[0])
        sq_x = nt.nodes.new("ShaderNodeMath")
        sq_x.operation = "MULTIPLY"
        nt.links.new(sub_x.outputs["Value"], sq_x.inputs[0])
        nt.links.new(sub_x.outputs["Value"], sq_x.inputs[1])

        sub_z = nt.nodes.new("ShaderNodeMath")
        sub_z.operation = "SUBTRACT"
        sub_z.inputs[1].default_value = bz
        nt.links.new(z_hit.outputs["Value"], sub_z.inputs[0])
        sq_z = nt.nodes.new("ShaderNodeMath")
        sq_z.operation = "MULTIPLY"
        nt.links.new(sub_z.outputs["Value"], sq_z.inputs[0])
        nt.links.new(sub_z.outputs["Value"], sq_z.inputs[1])

        r2 = nt.nodes.new("ShaderNodeMath")
        r2.operation = "ADD"
        nt.links.new(sq_x.outputs["Value"], r2.inputs[0])
        nt.links.new(sq_z.outputs["Value"], r2.inputs[1])

        dist = nt.nodes.new("ShaderNodeMath")
        dist.operation = "SQRT"
        nt.links.new(r2.outputs["Value"], dist.inputs[0])

        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = r_in
        mr.inputs["From Max"].default_value = r_out
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = 1.0
        nt.links.new(dist.outputs["Value"], mr.inputs["Value"])
        return mr.outputs["Result"]

    # Exact 3 nozzle exit rim exclusion circles (snug 15cm feather -> ZERO overlap & ZERO gap at 3.54s and 3.71s!)
    m_b0 = _bell_clear_mask(-0.12,  2.10, 1.84, 1.99)
    m_b1 = _bell_clear_mask(-1.64, -1.20, 1.76, 1.91)
    m_b2 = _bell_clear_mask( 1.66, -1.68, 1.76, 1.91)

    m_01 = nt.nodes.new("ShaderNodeMath")
    m_01.operation = "MULTIPLY"
    nt.links.new(m_b0, m_01.inputs[0])
    nt.links.new(m_b1, m_01.inputs[1])

    m_bells = nt.nodes.new("ShaderNodeMath")
    m_bells.operation = "MULTIPLY"
    nt.links.new(m_01.outputs["Value"], m_bells.inputs[0])
    nt.links.new(m_b2, m_bells.inputs[1])

    # Gentle horizontal-only screen-left gate (X_hit <= +0.15 -> NEVER creates a diagonal cut line under Bell 1!)
    left_gate = nt.nodes.new("ShaderNodeMapRange")
    left_gate.clamp = True
    left_gate.inputs["From Min"].default_value = 0.15
    left_gate.inputs["From Max"].default_value = -1.25
    left_gate.inputs["To Min"].default_value = 0.0
    left_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(x_hit.outputs["Value"], left_gate.inputs["Value"])

    # Tight curved vertical nozzle-span envelope in projected Z_hit [-2.55 .. +3.55] -> slender focused exhaust plume,
    # NEVER a wide fan sheet!
    z_top_gate = nt.nodes.new("ShaderNodeMapRange")
    z_top_gate.clamp = True
    z_top_gate.inputs["From Min"].default_value = 3.55
    z_top_gate.inputs["From Max"].default_value = 1.85
    z_top_gate.inputs["To Min"].default_value = 0.0
    z_top_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(z_hit.outputs["Value"], z_top_gate.inputs["Value"])

    z_bot_gate = nt.nodes.new("ShaderNodeMapRange")
    z_bot_gate.clamp = True
    z_bot_gate.inputs["From Min"].default_value = -3.05
    z_bot_gate.inputs["From Max"].default_value = -1.25
    z_bot_gate.inputs["To Min"].default_value = 0.0
    z_bot_gate.inputs["To Max"].default_value = 1.0
    nt.links.new(z_hit.outputs["Value"], z_bot_gate.inputs["Value"])

    z_span = nt.nodes.new("ShaderNodeMath")
    z_span.operation = "MULTIPLY"
    nt.links.new(z_top_gate.outputs["Result"], z_span.inputs[0])
    nt.links.new(z_bot_gate.outputs["Result"], z_span.inputs[1])

    # Crisp dark separation notch between Upper Bell (Z=+2.10) & Left-Lower Bell (Z=-1.20) around Z_hit=+0.35
    # so upper-bell wisps & lower-left-bell wisps read as distinct independent streams off each curved bell rim!
    z_sub_gap = nt.nodes.new("ShaderNodeMath")
    z_sub_gap.operation = "SUBTRACT"
    z_sub_gap.inputs[1].default_value = 0.35
    nt.links.new(z_hit.outputs["Value"], z_sub_gap.inputs[0])
    z_abs_gap = nt.nodes.new("ShaderNodeMath")
    z_abs_gap.operation = "ABSOLUTE"
    nt.links.new(z_sub_gap.outputs["Value"], z_abs_gap.inputs[0])
    z_bell_split = nt.nodes.new("ShaderNodeMapRange")
    z_bell_split.clamp = True
    z_bell_split.inputs["From Min"].default_value = 0.12
    z_bell_split.inputs["From Max"].default_value = 0.72
    z_bell_split.inputs["To Min"].default_value = 0.08
    z_bell_split.inputs["To Max"].default_value = 1.0
    nt.links.new(z_abs_gap.outputs["Value"], z_bell_split.inputs["Value"])

    z_span_split = nt.nodes.new("ShaderNodeMath")
    z_span_split.operation = "MULTIPLY"
    nt.links.new(z_span.outputs["Value"], z_span_split.inputs[0])
    nt.links.new(z_bell_split.outputs["Result"], z_span_split.inputs[1])

    lz_gate = nt.nodes.new("ShaderNodeMath")
    lz_gate.operation = "MULTIPLY"
    nt.links.new(left_gate.outputs["Result"], lz_gate.inputs[0])
    nt.links.new(z_span_split.outputs["Value"], lz_gate.inputs[1])

    plane_mask = nt.nodes.new("ShaderNodeMath")
    plane_mask.operation = "MULTIPLY"
    nt.links.new(m_bells.outputs["Value"], plane_mask.inputs[0])
    nt.links.new(lz_gate.outputs["Value"], plane_mask.inputs[1])

    # Soft far-left outer fade (X_gen 0..0.38) & top/bottom Z fade so edges dissolve smoothly into black space
    x_far = nt.nodes.new("ShaderNodeValToRGB")
    x_far.color_ramp.interpolation = "B_SPLINE"
    x_far.color_ramp.elements[0].position = 0.02
    x_far.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    x_far.color_ramp.elements[1].position = 0.42
    x_far.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(sep.outputs["X"], x_far.inputs["Fac"])

    z_ramp = nt.nodes.new("ShaderNodeValToRGB")
    z_ramp.color_ramp.interpolation = "B_SPLINE"
    z_ramp.color_ramp.elements[0].position = 0.04
    z_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    zm = z_ramp.color_ramp.elements.new(0.50)
    zm.color = (1.0, 1.0, 1.0, 1.0)
    z_ramp.color_ramp.elements[2].position = 0.96
    z_ramp.color_ramp.elements[2].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(sep.outputs["Z"], z_ramp.inputs["Fac"])

    xz_mul = nt.nodes.new("ShaderNodeMath")
    xz_mul.operation = "MULTIPLY"
    nt.links.new(x_far.outputs["Color"], xz_mul.inputs[0])
    nt.links.new(z_ramp.outputs["Color"], xz_mul.inputs[1])

    ring_ramp = nt.nodes.new("ShaderNodeMath")
    ring_ramp.operation = "MULTIPLY"
    nt.links.new(xz_mul.outputs["Value"], ring_ramp.inputs[0])
    nt.links.new(plane_mask.outputs["Value"], ring_ramp.inputs[1])

    # Delicate, clearly separated wispy filaments (sparse high-contrast ribbons with dark space between streaks!)
    smap = nt.nodes.new("ShaderNodeMapping")
    smap.inputs["Scale"].default_value = (7.2, 0.16, 7.2)
    nt.links.new(tc.outputs["Generated"], smap.inputs["Vector"])

    n_streak = nt.nodes.new("ShaderNodeTexNoise")
    n_streak.inputs["Scale"].default_value = 3.0
    n_streak.inputs["Detail"].default_value = 7.0
    n_streak.inputs["Roughness"].default_value = 0.62
    nt.links.new(smap.outputs["Vector"], n_streak.inputs["Vector"])

    streak_ramp = nt.nodes.new("ShaderNodeValToRGB")
    streak_ramp.color_ramp.elements[0].position = 0.59
    streak_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    streak_ramp.color_ramp.elements[1].position = 0.84
    streak_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(n_streak.outputs["Fac"], streak_ramp.inputs["Fac"])

    env_mul = nt.nodes.new("ShaderNodeMath")
    env_mul.operation = "MULTIPLY"
    nt.links.new(axial_ramp.outputs["Color"], env_mul.inputs[0])
    nt.links.new(ring_ramp.outputs["Value"], env_mul.inputs[1])

    wisp_raw = nt.nodes.new("ShaderNodeMath")
    wisp_raw.operation = "MULTIPLY"
    nt.links.new(env_mul.outputs["Value"], wisp_raw.inputs[0])
    nt.links.new(streak_ramp.outputs["Color"], wisp_raw.inputs[1])

    # Animatable fade-out node (1.0 in Frame 02 -> 0.0 by f=102 / 4.25s so ZERO detached puff at 4.42s+!)
    fade_val = nt.nodes.new("ShaderNodeValue")
    fade_val.name = "ExhaustFade"
    fade_val.outputs[0].default_value = 1.0

    wisp_faded = nt.nodes.new("ShaderNodeMath")
    wisp_faded.operation = "MULTIPLY"
    nt.links.new(wisp_raw.outputs["Value"], wisp_faded.inputs[0])
    nt.links.new(fade_val.outputs[0], wisp_faded.inputs[1])

    dens = nt.nodes.new("ShaderNodeMath")
    dens.operation = "MULTIPLY"
    dens.inputs[1].default_value = 0.44
    nt.links.new(wisp_faded.outputs["Value"], dens.inputs[0])

    em_str = nt.nodes.new("ShaderNodeMath")
    em_str.operation = "MULTIPLY"
    em_str.inputs[1].default_value = 0.20
    nt.links.new(wisp_faded.outputs["Value"], em_str.inputs[0])

    nt.links.new(dens.outputs["Value"], vol.inputs["Density"])
    nt.links.new(em_str.outputs["Value"], vol.inputs["Emission Strength"])
    nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])

    # Focused wake bounding box extending snugly to Y=-17.60 behind the curved left nozzle rims (ZERO gap at 3.54s/3.71s!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.9, -21.90, 0.25))
    w = bpy.context.active_object
    w.name = "AURORA_ExhaustWake_Outer"
    w.scale = (9.4, 8.60, 6.4)
    w.data.materials.append(mat_vol)
    w.parent = parent_obj
    if hasattr(w, "visible_shadow"):
        w.visible_shadow = False

    return {"objects": [w], "fade_node": fade_val, "cam_nodes": (cam_x, cam_y, cam_z)}


def upgrade_aurora_hero(aurora_asset: dict[str, Any], *, add_exhaust: bool = True, previs_root: Any = None) -> dict[str, Any]:
    """Apply full precision aerospace geometry & material upgrade to loaded AURORA 36m asset."""
    import bpy  # type: ignore[import-not-found]
    import bmesh  # type: ignore[import-not-found]

    from .aurora_forebody import trim_original_forebody

    root = aurora_asset["root"]
    bpy.context.view_layer.update()
    root_inv = root.matrix_world.inverted()

    # 1. Trim wavy Tripo solar blades (|X| > 4.25m) & blobby Tripo radiator fins (r > 3.42m in Y in [-8.4, 4.6])
    # Clear the areas rebuilt as viewport wells and a tapered nose. Keep the propulsion truss, bells and hinge yokes.
    for mesh_obj in aurora_asset["meshes"]:
        to_ship = root_inv @ mesh_obj.matrix_world
        bm = bmesh.new()
        bm.from_mesh(mesh_obj.data)
        del_faces = []
        for f in bm.faces:
            c_ship = to_ship @ f.calc_center_median()
            radius = math.hypot(c_ship.x, c_ship.z)
            angle = math.atan2(c_ship.z, c_ship.x)
            if abs(c_ship.x) > 4.25 or trim_original_forebody(c_ship.y, angle, radius):
                del_faces.append(f)
                continue
            if -8.4 <= c_ship.y <= 4.6:
                if radius > 3.42:
                    del_faces.append(f)
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
        bm.free()

        _upgrade_hull_materials(bpy, mesh_obj)

    mat_frame = _make_titanium_frame_mat(bpy, tone=0.52)
    mat_groove = _make_titanium_frame_mat(bpy, "Mat_AURORA_RadGroove", tone=0.08)
    mat_pv = _make_pv_cell_mat(bpy)
    mat_rad = _make_radiator_panel_mat(bpy)

    # 2. Precision cylindrical hull sleeves (clean ceramic mid & fwd + seamless origami crinkled Silver & Gold MLI + nozzle lips!)
    sleeves = _build_precision_hull_sleeves(bpy, root, mat_frame, previs_root=previs_root)

    # 3. Mount 4 razor-straight thin 3-section articulated solar wings onto the exact Tripo hinge positions!
    #    Fwd_L (-3.45, 10.4, 2.40) embeds solidly into the hull (r_in=2.83 < 3.10) AND sits 100% clear of UL radiators!
    wings = [
        _build_solar_wing(bpy, "AURORA_Wing_Aft_L", (-3.85,  -9.2,  2.75), -1.0, 7.8, 2.25, math.radians( 6.0), math.radians(12.0), root, mat_frame, mat_pv),
        _build_solar_wing(bpy, "AURORA_Wing_Aft_R", ( 3.85, -10.7, -1.15),  1.0, 7.6, 2.25, math.radians(12.0), math.radians(14.0), root, mat_frame, mat_pv),
        _build_solar_wing(bpy, "AURORA_Wing_Fwd_L", (-3.45,  10.4,  2.40), -1.0, 5.8, 1.75, math.radians( 6.0), math.radians(18.0), root, mat_frame, mat_pv),
        _build_solar_wing(bpy, "AURORA_Wing_Fwd_R", ( 3.85,   7.7, -1.65),  1.0, 5.8, 1.75, math.radians(11.0), math.radians(18.0), root, mat_frame, mat_pv),
    ]

    # 4. Mount 4 razor-thin 3D-grooved white thermal radiator bays:
    #    UL pair angled at 128 deg & tucked slightly aft (UL_Fwd at y=-0.6, len=3.4) -> 100% clear of Fwd_L wing AND all 6 bays crisp!
    radiators = [
        _build_radiator_bay(bpy, "AURORA_Rad_UL_Aft", -4.9, 4.2, 1.18, math.radians(128.0), 3.26, root, mat_frame, mat_rad, mat_groove),
        _build_radiator_bay(bpy, "AURORA_Rad_UL_Fwd", -0.6, 3.4, 1.18, math.radians(128.0), 3.26, root, mat_frame, mat_rad, mat_groove),
        _build_radiator_bay(bpy, "AURORA_Rad_LR_Aft", -4.7, 4.4, 1.12, math.radians(342.0), 3.16, root, mat_frame, mat_rad, mat_groove),
        _build_radiator_bay(bpy, "AURORA_Rad_LR_Fwd", -0.1, 3.8, 1.12, math.radians(342.0), 3.16, root, mat_frame, mat_rad, mat_groove),
    ]

    # 5. Hollow annular shear-layer wisps strictly aft of 3 bells (zero haze over dark bell interiors + fade before Frame 03!)
    exhaust = _build_strict_aft_exhaust(bpy, root) if add_exhaust else None

    return {"sleeves": sleeves, "wings": wings, "radiators": radiators, "exhaust": exhaust}
