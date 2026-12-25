"""Camera-independent Scene 4 motion diagnostics on evaluated v40 meshes.

Run through s04_stills_qa.py with S04_QA_MOTION_SCAN=1. Triangle intersection
is a surface-crossing test, not proof that one closed volume contains no other.
"""
from __future__ import annotations

import math
from typing import Any
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def scan(info: dict[str, Any], *, times_override: list[float] | None = None, pose_override: Any = None) -> dict[str, Any]:
    ws = info['workshop']
    body = ws['engineer']['body']
    arm = ws['engineer']['armature']
    root_inv = ws['root'].matrix_world.inverted()
    mesh = body.data
    mesh.calc_loop_triangles()
    names = {g.index: g.name for g in body.vertex_groups}
    labels = []
    for vertex in mesh.vertices:
        weights = sorted(((g.weight, names.get(g.group, '')) for g in vertex.groups), reverse=True)
        labels.append(weights[0][1] if weights else '')
    def arm_label(name: str, side: str) -> bool:
        return name.startswith(side + '_') and any(part in name for part in
            ('Upperarm', 'Forearm', 'Hand', 'Index', 'Mid', 'Ring', 'Pinky', 'Thumb'))
    def torso_label(name: str) -> bool:
        return name.startswith(('Spine', 'Pelvis', 'Neck', 'L_Clavicle', 'R_Clavicle'))
    triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
    triangle_poly = {tuple(t.vertices): t.polygon_index for t in mesh.loop_triangles}
    region_attr = mesh.color_attributes.get('S04_Region')
    rim_attr = mesh.color_attributes.get('S04_Rim')
    def surface_tag(triangle: tuple[int, ...]) -> str:
        polygon = mesh.polygons[triangle_poly[triangle]]
        loop = polygon.loop_start
        if rim_attr is not None and rim_attr.data[loop].color[0] > .5:
            return 'tagged_rim'
        if region_attr is None:
            return 'unknown'
        r, g, b, a = region_attr.data[loop].color
        if r > .5:
            return 'skin'
        if g > .5:
            return 'hair'
        if b > .5:
            return 'skin_candidate'
        return 'dark_wool' if a < .5 else 'fabric'
    torso = [t for t in triangles if all(torso_label(labels[i]) for i in t)]
    limbs = {side: [t for t in triangles if all(arm_label(labels[i], side) for i in t)] for side in ('L', 'R')}
    if not torso or any(not x for x in limbs.values()):
        raise RuntimeError(f'Motion scan cannot partition torso and limbs: torso={len(torso)} limbs={ {s:len(v) for s,v in limbs.items()} }')
    mixed = sum(1 for t in triangles if not all(labels[i] == labels[t[0]] for i in t))
    result = {'method': 'evaluated viewport mesh surface crossings; shared vertices and proximal upper-arm adjacency excluded',
              'triangle_counts': {'total': len(triangles), 'mixed_dominant_groups': mixed, 'torso': len(torso), **{s: len(v) for s, v in limbs.items()}}, 'frames': {}}
    previous = {}
    cumulative = {'L': 0.0, 'R': 0.0}
    previous_bones = {}
    previous_forearm = {}
    cumulative_forearm_twist = {'L': 0.0, 'R': 0.0}
    previous_time = None
    scene = bpy.context.scene
    times = times_override if times_override is not None else sorted(set(float(f) for f in range(92, 332)) | {f + .5 for f in range(100, 266)} | {f + d for f in (154, 155, 156, 170, 171, 172, 254, 255, 256) for d in (.25, .75)})
    for f in times:
        scene.frame_set(int(f), subframe=f % 1)
        bpy.context.view_layer.update()
        if pose_override is not None:
            pose_override(f)
            bpy.context.view_layer.update()
        ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated = ev.to_mesh()
        try:
            coords = np.empty(len(evaluated.vertices) * 3, dtype=np.float32)
            evaluated.vertices.foreach_get('co', coords)
            xyz = coords.reshape(-1, 3)
            vertices = [tuple(p) for p in xyz]
            torso_bvh = BVHTree.FromPolygons(vertices, torso, all_triangles=True, epsilon=0.0)
            rec = {}
            limb_bvhs = {}
            for side in ('L', 'R'):
                limb_bvh = BVHTree.FromPolygons(vertices, limbs[side], all_triangles=True, epsilon=0.0)
                limb_bvhs[side] = limb_bvh
                shoulder_world = arm.matrix_world @ arm.pose.bones[f'{side}_Upperarm'].head
                shoulder = ev.matrix_world.inverted() @ shoulder_world
                hits = []
                torso_regions = {'spine_pelvis': 0, 'neck': 0, 'clavicle': 0}
                pair_regions = {k: {'upperarm': 0, 'forearm': 0, 'hand_fingers': 0} for k in torso_regions}
                surface_pairs = {}
                for ti, li in torso_bvh.overlap(limb_bvh):
                    a, b = torso[ti], limbs[side][li]
                    if set(a) & set(b):
                        continue
                    pts = [Vector(vertices[i]) for i in b]
                    proximal = all(labels[i] == f'{side}_Upperarm' for i in b)
                    if proximal and max((p - shoulder).length for p in pts) < .08 / float(ev.matrix_world.to_scale().x):
                        continue
                    hits.append(li)
                    torso_names = [labels[i] for i in a]
                    region = ('neck' if sum(n.startswith('Neck') for n in torso_names) >= 2 else
                              'clavicle' if sum('Clavicle' in n for n in torso_names) >= 2 else 'spine_pelvis')
                    torso_regions[region] += 1
                    limb_names = [labels[i] for i in b]
                    part = ('upperarm' if sum('Upperarm' in n for n in limb_names) >= 2 else
                            'forearm' if sum('Forearm' in n for n in limb_names) >= 2 else 'hand_fingers')
                    pair_regions[region][part] += 1
                    tag = surface_tag(a) + ':' + surface_tag(b)
                    surface_pairs[tag] = surface_pairs.get(tag, 0) + 1
                counts = {'upperarm': 0, 'forearm': 0, 'hand_fingers': 0}
                hit_points = []
                signed_nearest = []
                mesh_to_local = root_inv @ ev.matrix_world
                for li in set(hits):
                    tri = limbs[side][li]
                    group = [labels[i] for i in tri]
                    kind = ('upperarm' if sum('Upperarm' in n for n in group) >= 2 else
                            'forearm' if sum('Forearm' in n for n in group) >= 2 else 'hand_fingers')
                    counts[kind] += 1
                    hit_points.append(mesh_to_local @ (sum((Vector(vertices[i]) for i in tri), Vector()) / 3.0))
                    for i in tri:
                        point = Vector(vertices[i])
                        nearest = torso_bvh.find_nearest(point)
                        if nearest[0] is not None:
                            signed_nearest.append((point - nearest[0]).dot(nearest[1]) * float(ev.matrix_world.to_scale().x))
                def head(name: str) -> Vector:
                    return root_inv @ (arm.matrix_world @ arm.pose.bones[f'{side}_{name}'].head)
                sh, elbow, wrist, mid = (head(n) for n in ('Upperarm', 'Forearm', 'Hand', 'Mid1'))
                # Nearest open torso surface is only a directional diagnostic, not
                # a watertight containment test. Keep raw signed values for review.
                axis_distances = {}
                body_inv = ev.matrix_world.inverted()
                for key, point_local in (("upper_35", sh.lerp(elbow, .35)),
                                         ("upper_55", sh.lerp(elbow, .55)),
                                         ("upper_75", sh.lerp(elbow, .75)),
                                         ("fore_mid", elbow.lerp(wrist, .5))):
                    point = body_inv @ (ws['root'].matrix_world @ point_local)
                    near = torso_bvh.find_nearest(point)
                    axis_distances[key] = round((point - near[0]).dot(near[1]) * float(ev.matrix_world.to_scale().x), 5) if near[0] is not None else None
                flex = 180.0 - math.degrees((sh - elbow).angle(wrist - elbow))
                bend = math.degrees((wrist - elbow).angle(mid - wrist))
                fore_basis = (root_inv @ arm.matrix_world @ arm.pose.bones[f'{side}_Forearm'].matrix).to_3x3().normalized()
                fore_axis = (wrist - elbow).normalized()
                fore_dorsal = fore_basis @ Vector((0.0, 0.0, 1.0))
                dorsal_proj = fore_dorsal - fore_axis * fore_dorsal.dot(fore_axis)
                reference = Vector((0.0, 0.0, 1.0))
                reference -= fore_axis * reference.dot(fore_axis)
                if reference.length < 1e-5:
                    reference = Vector((1.0, 0.0, 0.0))
                    reference -= fore_axis * reference.dot(fore_axis)
                if dorsal_proj.length > 1e-5 and reference.length > 1e-5:
                    reference.normalize()
                    dorsal_proj.normalize()
                    fore_roll = math.degrees(math.atan2(fore_axis.dot(reference.cross(dorsal_proj)), reference.dot(dorsal_proj)))
                else:
                    fore_roll = None
                twist = 0.0
                if side in previous_forearm and dorsal_proj.length > 1e-5:
                    old_axis, old_dorsal = previous_forearm[side]
                    transported = old_axis.rotation_difference(fore_axis) @ old_dorsal
                    transported -= fore_axis * transported.dot(fore_axis)
                    if transported.length > 1e-5:
                        transported.normalize()
                        twist = math.degrees(math.atan2(fore_axis.dot(transported.cross(dorsal_proj)), transported.dot(dorsal_proj)))
                previous_forearm[side] = (fore_axis.copy(), dorsal_proj.copy())
                cumulative_forearm_twist[side] += abs(twist)
                local_hand = fore_basis.inverted() @ (mid - wrist).normalized()
                wrist_x = math.degrees(math.atan2(local_hand.x, local_hand.y))
                wrist_z = math.degrees(math.atan2(local_hand.z, local_hand.y))
                q = (arm.matrix_world @ arm.pose.bones[f'{side}_Hand'].matrix).to_quaternion().normalized()
                delta = math.degrees(previous[side].rotation_difference(q).angle) if side in previous else 0.0
                delta = min(delta, 360.0 - delta)
                cumulative[side] += delta
                previous[side] = q.copy()
                step = (f - previous_time) / 24.0 if previous_time is not None else None
                rotations = {}
                for bone in ('Upperarm', 'Forearm'):
                    bq = (arm.matrix_world @ arm.pose.bones[f'{side}_{bone}'].matrix).to_quaternion().normalized()
                    key = (side, bone)
                    angle = math.degrees(previous_bones[key].rotation_difference(bq).angle) if key in previous_bones else 0.0
                    rotations[bone] = round(min(angle, 360.0 - angle) / step, 2) if step else 0.0
                    previous_bones[key] = bq.copy()
                plane = (elbow - sh).cross(wrist - elbow)
                if plane.length > 1e-8:
                    plane.normalize()
                rec[side] = {'crossing_limb_triangles': len(set(hits)), 'elbow_flex_deg': round(flex, 2),
                             'crossings_by_region': counts,
                             'overlap_pairs_by_torso_region': torso_regions,
                             'overlap_pairs_by_torso_and_limb_region': pair_regions,
                             'overlap_pairs_by_surface_tag': surface_pairs,
                             'crossing_centroid_local': [round(x, 5) for x in (sum(hit_points, Vector()) / len(hit_points))] if hit_points else None,
                             'nearest_surface_signed_minmax_m': [round(min(signed_nearest), 5), round(max(signed_nearest), 5)] if signed_nearest else None,
                             'wrist_axis_bend_deg': round(bend, 2), 'hand_rotation_delta_deg': round(delta, 2),
                             'hand_rotation_speed_deg_s': round(delta / step, 2) if step else 0.0,
                             'bone_rotation_speed_deg_s': rotations,
                             'elbow_plane_normal': [round(x, 5) for x in plane],
                             'axis_to_open_torso_signed_m': axis_distances,
                             'shoulder_xyz': [round(x, 5) for x in sh],
                             'forearm_roll_reference_deg': round(fore_roll, 2) if fore_roll is not None else None,
                             'forearm_axial_twist_delta_deg': round(twist, 2),
                             'forearm_axial_twist_speed_deg_s': round(twist / step, 2) if step else 0.0,
                             'forearm_axial_twist_cumulative_deg': round(cumulative_forearm_twist[side], 2),
                             'hand_in_forearm_x_deg': round(wrist_x, 2), 'hand_in_forearm_z_deg': round(wrist_z, 2),
                             'cumulative_hand_rotation_deg': round(cumulative[side], 2),
                             'elbow_xyz': [round(x, 5) for x in elbow], 'wrist_xyz': [round(x, 5) for x in wrist]}
            cross = limb_bvhs['L'].overlap(limb_bvhs['R'])
            rec['left_right_overlap_pairs'] = len(cross)
            pair_parts = {}
            def part_for(side: str, tri: tuple[int, ...]) -> str:
                groups = [labels[i] for i in tri]
                return ('upperarm' if sum('Upperarm' in n for n in groups) >= 2 else
                        'forearm' if sum('Forearm' in n for n in groups) >= 2 else 'hand_fingers')
            for li, ri in cross:
                key = part_for('L', limbs['L'][li]) + ':' + part_for('R', limbs['R'][ri])
                pair_parts[key] = pair_parts.get(key, 0) + 1
            rec['left_right_overlap_by_region'] = pair_parts
            result['frames'][str(f)] = rec
            previous_time = f
        finally:
            ev.to_mesh_clear()
        if f.is_integer() and (int(f) % 24 == 0 or 100 <= f <= 120 or 280 <= f <= 312):
            print(f'[MOTION SCAN] f={f:g} L={rec["L"]} R={rec["R"]}', flush=True)
    return result
