"""Run cycles, ground contact, fur, handheld props and moving dust for Scene 2."""

from __future__ import annotations

import bisect
import json
import math
import random
import struct
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from .blender_common import build_clean_prehistoric_spear, load_tripo_asset
from .s02_mammoth_motion import FIRST_STRIKE, animate_mammoth
from .s02_skies import load_volume_grid, mix_colors, place_volume, render_window, set_keys, set_look_keys, socket_look_keys, vector_node
from .s02_terrain import (
    STAGE_ROTATION, TRAVEL_YAW, direction, height, map_texture, math_node,
    mesh_object, noise_texture, pbr, ramp_texture, smoothstep, stage, track,
)
from .s02_timing import (
    MAMMOTH_CROSSES, MAMMOTH_CLEAR, TREMOR_START, look_frame, motion_frame, motion_keys, scene_frame, screen_frame,
)
from .spec import FPS, S02_MAMMOTH_ASSETS, TRIPO_ASSETS


RUN_SPEED = 3.05
PURSUIT_LAYOUT = ((6.7, 0.17), (7.68, 0.56), (8.80, -1.54))


def runner_track(frame, trail=0.0, lane=0.0):
    """Metres along the run and across it, including the approach off camera."""
    frame = motion_frame(frame)
    seconds = (frame - MAMMOTH_CROSSES) / FPS
    distance = RUN_SPEED * seconds - trail
    t = min(1.0, max(0.0, (frame - 331.0) / 12.0))
    easing = 12.0 * (t**3 - 0.5 * t**4) + max(0.0, frame - 343.0)
    distance -= 0.58 * easing / FPS
    # The pursuers run on the same heading and close a little in the wide view.
    finish = smoothstep(409, 492, frame)
    distance += 0.12 * trail * finish
    route = frame - trail / RUN_SPEED * FPS
    lateral = lane * (1.0 + 0.36 * smoothstep(419, 461, frame) + 0.17 * finish)
    lateral -= 1.04 * smoothstep(407, 479, route)
    return distance, lateral


def _glb(path):
    with path.open("rb") as source:
        header = source.read(12)
        if header[:4] != b"glTF":
            raise ValueError(f"Expected a glTF 2.0 binary file: {path}")
        n_json, kind = struct.unpack("<I4s", source.read(8))
        if kind != b"JSON":
            raise ValueError(f"GLB JSON chunk missing: {path}")
        graph = json.loads(source.read(n_json))
        n_bin, kind = struct.unpack("<I4s", source.read(8))
        if kind != b"BIN\0" or len(graph["buffers"]) != 1:
            raise ValueError(f"Expected one bundled GLB buffer: {path}")
        return graph, source.read(n_bin)


def _remove_mammoth_leg_fragment(model, binary):
    # The anatomical Tripo scan contains an isolated patch beside the upper
    # left leg. Keep its original skin, UVs and all connected triangles.
    primitive, = model["meshes"][0]["primitives"]
    position = model["accessors"][primitive["attributes"]["POSITION"]]
    position_view = model["bufferViews"][position["bufferView"]]
    assert position["componentType"] == 5126 and position["type"] == "VEC3"
    points = np.ndarray((position["count"],3),dtype="<f4",buffer=binary,
                        offset=position_view.get("byteOffset",0)+position.get("byteOffset",0),
                        strides=(position_view.get("byteStride",12),4))
    lower = (0.1789,0.2195,-0.1210)
    upper = (0.2112,0.2727,-0.0940)
    island = np.all((points>lower)&(points<upper),axis=1)
    index = model["accessors"][primitive["indices"]]
    index_view = model["bufferViews"][index["bufferView"]]
    assert index["componentType"] == 5125 and index.get("byteOffset",0) == 0
    assert primitive.get("mode",4) == 4
    offset = index_view.get("byteOffset",0)
    triangles = np.frombuffer(binary,dtype="<u4",offset=offset,count=index["count"]).reshape((-1,3))
    membership = island[triangles]
    isolated = membership.all(axis=1)
    if island.sum() != 821 or isolated.sum() != 1414 or np.any(membership.any(axis=1)&~isolated):
        raise ValueError("The mammoth leg fragment no longer matches the verified isolated component")
    retained = triangles[~isolated]
    cleaned = bytearray(binary)
    cleaned[offset:offset+retained.nbytes] = memoryview(retained).cast("B")
    index["count"] = retained.size
    index_view["byteLength"] = retained.nbytes
    return cleaned


def _import_runner(key, name, tripo_dir, previs_root):
    """Import the original skinned GLB and its matching clip as a single armature action.

    Importing the animation-only mammoth GLB yields an ActionSlot per Empty.
    Importing into the existing skin hierarchy makes Blender bind and convert
    the quaternion channels to the correct pose bones on all four actors.
    """
    if key == "mammoth":
        source = previs_root or Path(__file__).resolve().parents[1]
        model_path, clip_path = (source / rel for rel in S02_MAMMOTH_ASSETS)
    else:
        model_path = tripo_dir / TRIPO_ASSETS[key]
        clip_path = tripo_dir / TRIPO_ASSETS[f"anim_{key}_run"]
    model, model_bin = _glb(model_path)
    if key == "mammoth":
        model_bin = _remove_mammoth_leg_fragment(model, model_bin)
    clip, clip_bin = _glb(clip_path)
    node_by_name = {node.get("name"): i for i, node in enumerate(model["nodes"])}
    view_offset = len(model["bufferViews"])
    accessor_offset = len(model["accessors"])
    for view in clip["bufferViews"]:
        view["byteOffset"] = len(model_bin) + view.get("byteOffset", 0)
    for accessor in clip["accessors"]:
        accessor["bufferView"] += view_offset
    model["bufferViews"].extend(clip["bufferViews"])
    model["accessors"].extend(clip["accessors"])
    model["buffers"][0]["byteLength"] = len(model_bin) + len(clip_bin)
    for animation in clip["animations"]:
        for channel in animation["channels"]:
            target = channel["target"]
            target["node"] = node_by_name[clip["nodes"][target["node"]]["name"]]
        for sampler in animation["samplers"]:
            sampler["input"] += accessor_offset
            sampler["output"] += accessor_offset
    model["animations"] = clip["animations"]

    payload = json.dumps(model, separators=(",", ":")).encode("utf-8")
    payload += b" " * (-len(payload) % 4)
    with tempfile.TemporaryDirectory(prefix="s02-skinned-") as folder:
        combined = Path(folder) / model_path.name
        with combined.open("wb") as output:
            output.write(struct.pack("<4sII", b"glTF", 2, 28 + len(payload) + len(model_bin) + len(clip_bin)))
            output.write(struct.pack("<I4s", len(payload), b"JSON"))
            output.write(payload)
            output.write(struct.pack("<I4s", len(model_bin) + len(clip_bin), b"BIN\0"))
            output.write(model_bin)
            output.write(clip_bin)
        asset = load_tripo_asset(str(combined), name=name, ground_z=False, center_xy=False, tripo_dir=tripo_dir)
    arm = asset["armature"]
    if arm is None:
        raise ValueError(f"{key} has no skinned armature")
    meshes = [obj for obj in asset["meshes"] if any(mod.type == "ARMATURE" for mod in obj.modifiers)]
    if not meshes:
        raise ValueError(f"{key} has no skinned meshes")
    asset["meshes"] = meshes
    return asset


def _set_cycle(armature, speed, offset, forward_lean=0.0):
    state = armature.animation_data
    if state.action is None:
        # Blender may stash the first imported animation in the NLA.
        strip = next(strip for track in state.nla_tracks for strip in track.strips)
        state.action = strip.action
        state.action_slot = strip.action_slot
    action = state.action
    slot = state.action_slot
    if slot is None:
        raise ValueError(f"Unbound run clip on {armature.name}")
    for track in list(state.nla_tracks):
        state.nla_tracks.remove(track)
    for layer in action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(slot)
            if bag is None:
                continue
            for curve in bag.fcurves:
                for point in curve.keyframe_points:
                    point.co.x = point.co.x / speed + offset
                    point.handle_left.x = point.handle_left.x / speed + offset
                    point.handle_right.x = point.handle_right.x / speed + offset
                curve.update()
                cycle = curve.modifiers.new("CYCLES")
                cycle.mode_before = cycle.mode_after = "REPEAT"
            if forward_lean:
                _lean_runners(armature, bag, forward_lean)
    return tuple(action.frame_range)


def _lean_runners(armature, channelbag, angle):
    # Pitch only the upper body. Keep the mocap hip and foot cycles available
    # to the ground-contact pass, then match the spear to the posed hand.
    spine = armature.pose.bones["Spine01"]
    channels = [channelbag.fcurves.find(spine.path_from_id("rotation_quaternion"), index=i)
                for i in range(4)]
    if any(channel is None for channel in channels):
        raise ValueError(f"Incomplete spine rotation on {armature.name}")
    world_rest = armature.matrix_world.to_3x3() @ spine.bone.matrix_local.to_3x3()
    axis = (world_rest.inverted() @ Vector((0.0,1.0,0.0))).normalized()
    tilt = Quaternion(axis, math.radians(angle))
    for points in zip(*(channel.keyframe_points for channel in channels), strict=True):
        if any(abs(point.co.x-points[0].co.x) > 1e-4 for point in points):
            raise ValueError(f"Mismatched spine sample times on {armature.name}")
        leaned = tilt @ Quaternion(tuple(point.co.y for point in points))
        for point, value in zip(points, leaned):
            delta = value - point.co.y
            point.co.y = value
            point.handle_left.y += delta
            point.handle_right.y += delta
    for channel in channels:
        channel.update()


def _lean_into_pursuit(armature, angle, *, end_relief=0.0):
    # Lean into the acceleration, then let the chest rise as the runners
    # settle into the chase across the open meadow.
    spine = armature.pose.bones["Spine01"]
    rest = armature.matrix_world.to_3x3() @ spine.bone.matrix_local.to_3x3()
    axis = (rest.inverted() @ Vector((0.0, 1.0, 0.0))).normalized()
    tilt = bpy.data.objects.new(f"{armature.name} • pursuit posture", None)
    bpy.context.collection.objects.link(tilt)
    tilt.rotation_mode = "QUATERNION"
    curve = ((1,0.0),(211,0.0),(227,0.13),(241,0.32),(253,0.12),(271,-0.62),(300,-0.79),(312,-0.76))
    set_look_keys(tilt, "rotation_quaternion", tuple(
        (f, Quaternion(axis, math.radians(angle * weight - end_relief * smoothstep(217, 275, f))))
        for f, weight in curve
    ))
    reach = spine.constraints.new("COPY_ROTATION")
    reach.target = tilt
    reach.owner_space = "LOCAL"
    reach.target_space = "LOCAL"
    reach.mix_mode = "BEFORE"


def _world_vertices(asset):
    graph = bpy.context.evaluated_depsgraph_get()
    all_points = []
    for obj in asset["meshes"]:
        evaluated = obj.evaluated_get(graph)
        mesh = evaluated.to_mesh()
        try:
            values = np.empty((len(mesh.vertices), 3), dtype=np.float32)
            mesh.vertices.foreach_get("co", values.ravel())
            matrix = np.array(evaluated.matrix_world)
            all_points.append(values @ matrix[:3, :3].T + matrix[:3, 3])
        finally:
            evaluated.to_mesh_clear()
    return np.concatenate(all_points)


def _size_actor(asset, target_height):
    arm = asset["armature"]
    arm.data.pose_position = "REST"
    bpy.context.view_layer.update()
    points = _world_vertices(asset)
    bmin, bmax = points.min(axis=0), points.max(axis=0)
    scale = target_height / (bmax[2] - bmin[2])
    center = Vector(((bmax[0] + bmin[0]) / 2, (bmax[1] + bmin[1]) / 2, bmin[2]))
    # Offset the imported hierarchy relative to the animated scene root.
    arm.location -= center
    asset["root"].scale = (scale,) * 3
    bpy.context.view_layer.update()
    arm.data.pose_position = "POSE"


def _positions(frame, trail=0.0, lane=0.0):
    return track(*runner_track(frame, trail, lane))


def _running_direction(frame, trail=0.0, lane=0.0):
    prev = _positions(frame-0.5,trail,lane)
    future = _positions(frame+0.5,trail,lane)
    return Vector((future[0]-prev[0],future[1]-prev[1],0.0)).normalized()


def _palm_axes(across, fingers):
    across = across.normalized()
    fingers = (fingers - across * fingers.dot(across)).normalized()
    return Matrix((across, fingers, across.cross(fingers))).transposed()


def _carrying_hand(arm, spear):
    side = spear["grip_bone"][0]
    bones = arm.pose.bones
    upper, lower, hand = (bones[f"{side}_{name}"] for name in ("Upperarm", "Forearm", "Hand"))
    fingers = [[bones[f"{side}_{name}{i}"] for i in range(1, 4)]
               for name in ("Index", "Mid", "Ring", "Pinky", "Thumb")]
    twist = [bones[f"{side}_{limb}Twist0{i}"] for limb in ("Upperarm", "Forearm") for i in (1, 2)]
    paths = {bone.path_from_id("rotation_quaternion") for bone in (*twist, *(b for chain in fingers for b in chain))}
    for layer in arm.animation_data.action.layers:
        for strip in layer.strips:
            bag = strip.channelbag(arm.animation_data.action_slot)
            if bag is not None:
                for curve in tuple(bag.fcurves):
                    if curve.data_path in paths:
                        bag.fcurves.remove(curve)
    for bone in twist:
        bone.rotation_quaternion = Quaternion()

    first_knuckles = [chain[0].bone.head_local for chain in fingers[:4]]
    palm_center = sum(first_knuckles, Vector((0.0, 0.0, 0.0))) / 4
    palm = _palm_axes(first_knuckles[0] - first_knuckles[-1], palm_center - hand.bone.head_local)
    across, along, normal = palm.col
    thumb = fingers[-1]
    palm_side = 1.0 if (thumb[-1].bone.head_local - palm_center).dot(normal) > 0.0 else -1.0
    scale = arm.matrix_world.to_scale().x
    palmward = palm_side * normal
    grip = palm_center - along * (0.003 / scale) + palmward * (0.023 / scale)
    for index, chain in enumerate(fingers[:4]):
        for bone, angle in zip(chain, (53 + index * 2, 61, 41), strict=True):
            axis = bone.bone.matrix_local.to_quaternion().inverted() @ across
            bone.rotation_quaternion = Quaternion(axis, math.radians(angle * palm_side))
    # Oppose the thumb across the side of the index finger and around the shaft.
    thumb_target = grip + across * (0.024 / scale) - along * (0.017 / scale) + palmward * (0.015 / scale)
    base, middle = (bone.bone.head_local for bone in thumb[:2])
    turned = (middle - base).rotation_difference(thumb_target - base)
    local = thumb[0].bone.matrix_local.to_quaternion()
    thumb[0].rotation_quaternion = local.inverted() @ turned @ local
    for bone, angle in zip(thumb[1:], (24, 16), strict=True):
        axis = bone.bone.matrix_local.to_quaternion().inverted() @ across
        bone.rotation_quaternion = Quaternion(axis, math.radians(-angle * palm_side))

    staff = spear["root"]
    staff.parent = arm
    staff.parent_type = "BONE"
    staff.parent_bone = hand.name
    staff.location = (hand.bone.matrix_local.inverted() @ (grip + across * (0.18 / scale))
                      - Vector((0, hand.bone.length, 0)))
    staff.rotation_mode = "QUATERNION"
    staff.rotation_quaternion = hand.bone.matrix_local.to_quaternion().inverted() @ across.to_track_quat("X", "Z")
    staff.scale = (1.0 / scale,) * 3

    guides = []
    for bone in (upper, lower, hand):
        guide = bpy.data.objects.new(f"{arm.name} • carrying {bone.name}", None)
        bpy.context.collection.objects.link(guide)
        guide.rotation_mode = "QUATERNION"
        constraint = bone.constraints.new("COPY_ROTATION")
        constraint.target = guide
        constraint.owner_space = constraint.target_space = "WORLD"
        guides.append(guide)
    return (upper, lower, hand), guides, palm, side


def _carry_spear(arm, carry_pose, body_forward, staff_forward, cycle, frame, hip_clearance, lift):
    (upper, lower, hand), guides, palm, side = carry_pose
    up = Vector((0.0, 0.0, 1.0))
    outer = up.cross(body_forward) * (1.0 if side == "L" else -1.0)
    shoulder = arm.matrix_world @ upper.head
    beat = cycle * math.tau / 60.0
    delta = ((0.209 + 0.022 * math.sin(beat)) * body_forward + (0.097 + hip_clearance) * outer
             - (0.279 + 0.014 * math.sin(beat + 1.1)) * up)
    raised = -0.134 * body_forward + 0.248 * outer + (0.151 + 0.016 * math.sin(beat)) * up
    delta = delta.lerp(raised, lift)
    reach = delta.normalized()
    world = arm.matrix_world.to_3x3()
    upper_rest = world @ (lower.bone.head_local - upper.bone.head_local)
    lower_rest = world @ (hand.bone.head_local - lower.bone.head_local)
    a, b = upper_rest.length, lower_rest.length
    depth = min(delta.length, a + b - 0.009)
    wrist = shoulder + depth * reach
    elbow_bend = -(1.0 - 0.40 * lift) * body_forward + (0.71 + 0.26 * lift) * outer - (0.47 + 0.28 * lift) * up
    elbow_bend = (elbow_bend - reach * reach.dot(elbow_bend)).normalized()
    projection = (depth**2 + a**2 - b**2) / (2 * depth)
    elbow = shoulder + reach * projection + elbow_bend * math.sqrt(max(0.0, a**2 - projection**2))
    forearm = (wrist - elbow).normalized()
    palm_world = _palm_axes(staff_forward, 0.33 * forearm - 0.78 * up + 0.14 * outer).to_quaternion()
    if lift:
        raised_palm = _palm_axes(staff_forward, 0.74 * forearm + 0.20 * outer - 0.18 * up).to_quaternion()
        palm_world = palm_world.slerp(raised_palm, lift)
    rest_to_world = world.to_quaternion()
    target = (
        upper_rest.rotation_difference(elbow - shoulder) @ rest_to_world @ upper.bone.matrix_local.to_quaternion(),
        lower_rest.rotation_difference(wrist - elbow) @ rest_to_world @ lower.bone.matrix_local.to_quaternion(),
        palm_world @ palm.to_quaternion().inverted() @ hand.bone.matrix_local.to_quaternion(),
    )
    for guide, rotation in zip(guides, target, strict=True):
        rotation.make_compatible(guide.rotation_quaternion)
        guide.rotation_quaternion = rotation
        guide.keyframe_insert("rotation_quaternion", frame=frame)


def _ground_hunter(scene, asset, trail, lane, clip_range, spear, mammoth):
    start, end = clip_range
    period = end - start
    contacts = []
    for i in range(61):
        sample = start + period * i / 60
        scene.frame_set(math.floor(sample), subframe=sample % 1.0)
        values = _world_vertices(asset)
        bottom = np.quantile(values[:, 2], 0.00018)
        low = values[values[:, 2] < bottom + 0.016]
        contacts.append((float(bottom), float(np.median(low[:, 0])), float(np.median(low[:, 1]))))

    root = asset["root"]
    arm = asset["armature"]
    carry_pose = _carrying_hand(arm, spear)
    ground_samples = []
    for f in range(round(screen_frame(MAMMOTH_CLEAR - 20)), scene.frame_end + 1):
        scene.frame_set(f)
        look = look_frame(f)
        cycle = 60 * ((f - start) % period) / period
        idx = min(59, int(cycle))
        weight = cycle - idx
        z, sole_x, sole_y = (a * (1.0 - weight) + b * weight for a, b in zip(contacts[idx], contacts[idx + 1]))
        x, y = _positions(f, trail, lane)
        heading = _running_direction(f,trail,lane)
        foot_x = heading.x*sole_x - heading.y*sole_y
        foot_y = heading.y*sole_x + heading.x*sole_y
        body_forward = direction(*heading)
        root.rotation_euler.z = math.atan2(body_forward.y, body_forward.x)
        root.keyframe_insert("rotation_euler", frame=f)
        # An evaluated boot/hoof contact samples the terrain under the foot, including in banked shots.
        root.location = stage(x, y, height(x + foot_x, y + foot_y) - z + 0.008)
        root.keyframe_insert("location", frame=f)
        ground_samples.append((f, x + foot_x, y + foot_y, sole_x, sole_y, z))

        bpy.context.view_layer.update()
        center = arm.matrix_world @ carry_pose[0][0].head + 0.21 * body_forward
        sway = 0.13 + 0.031 * math.sin(cycle*math.tau/60)
        horizontal = direction(heading.x + heading.y*sway, heading.y - heading.x*sway, 0.0)
        chase = smoothstep(216, 237, look) * (1.0 - smoothstep(253, 283, look))
        lift = 0.49 + 0.037*math.sin(cycle*math.tau/60 + 0.8) - 0.057*chase
        lift *= 1.0 - 0.40*smoothstep(214, 241, look)
        # Carry the shaft more upright when cutting past the mammoth.
        # Skimming the flank keeps both ends out of its stride.
        body_axis = mammoth.matrix_world.to_3x3().col[0].normalized()
        relative = center - mammoth.location
        relative.z = 0.0
        along = max(-2.05, min(1.47, relative.dot(body_axis)))
        away = relative - along * body_axis
        clearance = away.length
        carry = 1.0 - smoothstep(1.93, 3.27, clearance)
        away.normalize()
        horizontal -= away * horizontal.dot(away) * carry * 0.98
        neighbor_offsets = (stage(*_positions(f, *other), 0.0).xy - center.xy
                            for other in PURSUIT_LAYOUT if other[1] != lane)
        nearest = min(neighbor_offsets, key=lambda offset: offset.length_squared)
        crowd = 1.0 - smoothstep(0.60, 1.90, nearest.length)
        tangent = Vector((*nearest.normalized(), 0.0))
        horizontal -= tangent * horizontal.dot(tangent) * crowd * 0.93
        elevation = lift + 0.44*carry + 0.77*crowd
        if lane == PURSUIT_LAYOUT[0][1]:
            forward_hold = smoothstep(237, 247, look) * (1.0 - smoothstep(250, 267, look))
            horizontal = Quaternion((0.0, 0.0, 1.0), math.radians(21.5)*forward_hold) @ horizontal
            elevation *= 1.0 - 0.22*forward_hold
        if lane == PURSUIT_LAYOUT[2][1]:
            gap = smoothstep(229, 242, look) * (1.0 - smoothstep(249, 264, look))
            horizontal = Quaternion((0.0, 0.0, 1.0), math.radians(-35.0)*gap) @ horizontal
            elevation = elevation * (1.0 - 0.13*gap) - 0.34*gap
        staff_forward = (horizontal + Vector((0.0, 0.0, elevation))).normalized()
        if lane == PURSUIT_LAYOUT[0][1]:
            room = smoothstep(271, 294, look)
            staff_forward = Quaternion((0.0, 0.0, 1.0), math.radians(-31.0) * room) @ staff_forward
            staff_forward = (staff_forward + Vector((0.0, 0.0, 0.23 * room))).normalized()
        clearance = lift = 0.0
        if carry_pose[3] == "R":
            # In the pursuit the butt of the shaft clears the swinging leg
            # and the thick hide at the hip, while the grip stays closed.
            held = smoothstep(362, 378, motion_frame(f))
            up = Vector((0.0, 0.0, 1.0))
            outward = body_forward.cross(up).normalized()
            (inward, height_bias) = (-0.23, 0.62) if lane == PURSUIT_LAYOUT[0][1] else (-0.12, 0.46)
            tilt = height_bias + 0.021 * math.sin(cycle * math.tau / 60)
            guarded = (body_forward + outward * inward + up * tilt).normalized()
            staff_forward = staff_forward.slerp(guarded, held)
            clearance = 0.061 * held
        elif lane == PURSUIT_LAYOUT[2][1]:
            # The nearest hunter draws back during the orbit. The closed
            # hand takes the shaft with it, then eases into the wide chase.
            motion = motion_frame(f)
            lift = smoothstep(406, 439, motion) * (1.0 - smoothstep(455, 481, motion))
            up = Vector((0, 0, 1.0))
            outward = up.cross(body_forward).normalized()
            ready = (body_forward - 0.19 * outward + 0.30 * up).normalized()
            staff_forward = staff_forward.slerp(ready, lift)
            # Carry the tip high through the turn so its silhouette clears
            # the two runners when the camera lines up their lanes.
            high_carry = smoothstep(408, 416, motion) * (1.0 - smoothstep(429, 441, motion))
            raised_tip = (body_forward + 0.15 * outward + 1.03 * up).normalized()
            staff_forward = staff_forward.slerp(raised_tip, high_carry)
        _carry_spear(arm, carry_pose, body_forward, staff_forward, cycle, f, clearance, lift)

    print(f"[S02 CONTACT] {root.name}: clip {period:.2f} frames; uncorrected sole Z "
          f"{min(s[0] for s in contacts):.3f} to {max(s[0] for s in contacts):.3f}m", flush=True)
    return ground_samples


def _shoulder_wool(tree, axes):
    x, y, z = (axes.outputs[axis] for axis in "XYZ")
    between_ear_and_rump = math_node(tree, "MULTIPLY", map_texture(tree, x, 0.26, 0.42),
                                    math_node(tree, "SUBTRACT", 1.0, map_texture(tree, x, 0.58, 0.71)))
    distance_from_center = math_node(tree, "ABSOLUTE", math_node(tree, "SUBTRACT", y, 0.5), 0.0)
    shoulder = math_node(tree, "MULTIPLY", map_texture(tree, z, 0.61, 0.75),
                         map_texture(tree, distance_from_center, 0.16, 0.28))
    return math_node(tree, "MULTIPLY", between_ear_and_rump, shoulder)


def _fur_material(*, mammoth=True):
    material, nt, bsdf = pbr("Mammoth • copper guard hair and dark undercoat")
    tip = nt.nodes.new("ShaderNodeAttribute")
    tip.attribute_name = "strand_shade"
    color = ramp_texture(nt, tip.outputs["Fac"], (
        (0.03, (0.026, 0.011, 0.004)), (0.38, (0.126, 0.043, 0.012)),
        (0.67, (0.31, 0.139, 0.041)), (0.99, (0.70, 0.340, 0.093)),
    ))
    pursuit = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(247,0.42),(294,0.59),(312,0.59)))
    color = mix_colors(nt, "MULTIPLY", pursuit, color, (0.67,0.73,0.75,1.0))
    run_coat = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(run_coat, ((1,0.0),(214,0.0),(245,0.86),(291,1.0),(312,1.0)))
    umber_wool = ramp_texture(nt, tip.outputs["Fac"], (
        (0.02, (0.019, 0.010, 0.006)), (0.37, (0.061, 0.027, 0.015)),
        (0.65, (0.139, 0.060, 0.034)), (0.86, (0.32, 0.14, 0.066)),
        (1.00, (0.68, 0.35, 0.13)),
    ))
    color = mix_colors(nt, "MIX", run_coat, color, umber_wool)
    luminous_tips = map_texture(nt, tip.outputs["Fac"], 0.66, 0.92)
    tip_exposure = math_node(nt, "MULTIPLY", run_coat, luminous_tips)
    bsdf.inputs["Roughness"].default_value = 0.40
    bsdf.inputs["Sheen Tint"].default_value = (0.91, 0.63, 0.32, 1.0)
    sheen = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(sheen, ((1, 0.47), (193, 0.47), (235, 0.47), (312, 0.49)))
    socket_look_keys(bsdf.inputs["Specular IOR Level"], ((1, 0.35), (193, 0.35), (235, 0.31), (312, 0.30)))
    trans = nt.nodes.new("ShaderNodeBsdfTranslucent")
    transmission = ramp_texture(nt, tip.outputs["Fac"], (
        (0.03, (0.018, 0.008, 0.004)), (0.38, (0.135, 0.047, 0.013)),
        (0.67, (0.67, 0.31, 0.076)), (0.99, (1.0, 0.68, 0.24)),
    ))
    highlighted_tips = map_texture(nt, tip.outputs["Fac"], 0.64, 0.94)
    trans_reduction = math_node(nt, "MULTIPLY", run_coat,
                                math_node(nt, "SUBTRACT", 1.0, highlighted_tips))
    transmission = mix_colors(nt, "MULTIPLY", trans_reduction, transmission, (0.42,0.48,0.61,1.0))
    nt.links.new(transmission, trans.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    scatter = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(scatter, ((1, 0.65), (165, 0.63), (181, 0.38), (193, 0.42), (218, 0.60), (312, 0.64)))
    roots = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, tip.outputs["Fac"], 0.41, 0.88))
    dense_wool = math_node(nt, "MULTIPLY", pursuit, math_node(nt, "ADD", 0.18,
                           math_node(nt, "MULTIPLY", roots, 0.49)))
    wool_transmission = math_node(nt, "MULTIPLY", scatter, math_node(nt, "SUBTRACT", 1.0, dense_wool))
    wool_transmission = math_node(nt, "MULTIPLY", wool_transmission,
                                  math_node(nt, "SUBTRACT", 1.0,
                                            math_node(nt, "MULTIPLY", trans_reduction, 0.57)))
    if mammoth:
        coords = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
        axes = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(coords, axes.inputs[0])
        hind_coat = math_node(nt,"SUBTRACT",1.0,map_texture(nt,axes.outputs["X"],0.17,0.39))
        hind_coat = math_node(nt,"MULTIPLY",hind_coat,run_coat)
        shoulder_wool = math_node(nt, "MULTIPLY", run_coat, _shoulder_wool(nt, axes))
        diffuse_coat = math_node(nt, "MAXIMUM", hind_coat, shoulder_wool)
        color = mix_colors(nt, "MULTIPLY", diffuse_coat, color, (0.65,0.45,0.32,1.0))
        sheen = math_node(nt, "MULTIPLY", sheen,
                          math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", diffuse_coat, 0.77)))
        wool_transmission = math_node(nt,"MULTIPLY",wool_transmission,
                                      math_node(nt,"SUBTRACT",1.0,math_node(nt,"MULTIPLY",diffuse_coat,0.81)))
        crest = map_texture(nt, axes.outputs["Z"], 0.81, 0.95)
        crest = math_node(nt, "MULTIPLY", crest, map_texture(nt, axes.outputs["X"], 0.24, 0.49))
        tip_exposure = math_node(nt, "MULTIPLY", tip_exposure,
                                 math_node(nt, "ADD", 1.0, math_node(nt, "MULTIPLY", crest, 1.65)))
    _amber_edge(nt, bsdf, tip_exposure, 0.63)
    nt.links.new(color, bsdf.inputs["Base Color"])
    nt.links.new(sheen, bsdf.inputs["Sheen Weight"])
    nt.links.new(wool_transmission, mix.inputs[0])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(trans.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes.get("Material Output").inputs[0])
    return material


def _amber_edge(tree, surface, pursuit, strength):
    fresnel = tree.nodes.new("ShaderNodeFresnel")
    fresnel.inputs["IOR"].default_value = 1.39
    fringe = map_texture(tree, fresnel.outputs["Fac"], 0.24, 0.83)
    normals = tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
    incidence = vector_node(tree, "DOT_PRODUCT", normals, direction(0.64, -0.51, 0.61))
    lit_edge = map_texture(tree, incidence, -0.41, 0.50)
    fringe = math_node(tree, "MULTIPLY", fringe, math_node(tree,"ADD",0.34,math_node(tree,"MULTIPLY",lit_edge,0.66)))
    warm_scatter = math_node(tree, "MULTIPLY", fringe, math_node(tree,"MULTIPLY",pursuit,strength))
    surface.inputs["Emission Color"].default_value = (1.0,0.54,0.125,1.0)
    tree.links.new(warm_scatter, surface.inputs["Emission Strength"])


def _anatomical_skin(source):
    """Keep the sculpted ankles and add dusty wear to the native nails."""
    nt = source.active_material.node_tree
    bsdf = next(node for node in nt.nodes if node.type == "BSDF_PRINCIPLED")
    color = bsdf.inputs["Base Color"].links[0].from_socket
    image = color.node.image
    axes = nt.nodes.new("ShaderNodeSeparateXYZ")
    coords = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    nt.links.new(coords, axes.inputs[0])
    low = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, axes.outputs["Z"], 0.08, 0.16))
    light = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(color, light.inputs[0])
    keratin = math_node(nt, "MULTIPLY", low, map_texture(nt, light.outputs[0], 0.21, 0.57))
    soil = noise_texture(nt, vector_node(nt, "MULTIPLY", coords, (1.0, 1.5, 2.3)), 12.7, 3.9)
    scuffs = ramp_texture(nt, soil.outputs["Fac"], (
        (0.22, (0.30, 0.23, 0.16)), (0.48, (0.58, 0.46, 0.34)), (0.74, (0.89, 0.76, 0.56)),
    ))
    patina = math_node(nt, "MULTIPLY", keratin, 0.58)
    leather = mix_colors(nt, "MULTIPLY", low, color, (0.87, 0.91, 0.92, 1.0))
    ivory = mix_colors(nt, "MIX", 0.34, scuffs, (0.71, 0.58, 0.42, 1.0))
    dusty_color = mix_colors(nt, "MIX", patina, leather, ivory)
    sole = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, axes.outputs["Z"], 0.013, 0.041))
    cells = nt.nodes.new("ShaderNodeTexVoronoi")
    cells.feature = "DISTANCE_TO_EDGE"
    cells.inputs["Scale"].default_value = 87.0
    abrasion = vector_node(nt, "MULTIPLY", soil.outputs["Color"], (0.023, 0.026, 0.014))
    nt.links.new(vector_node(nt, "ADD", coords, abrasion), cells.inputs["Vector"])
    creases = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, cells.outputs["Distance"], 0.009, 0.082))
    plantar = math_node(nt, "MULTIPLY", sole, creases)
    dust_stains = ramp_texture(nt, soil.outputs["Fac"], (
        (0.20, (0.082, 0.056, 0.039)), (0.44, (0.157, 0.107, 0.074)),
        (0.60, (0.248, 0.171, 0.114)), (0.79, (0.337, 0.241, 0.162)),
    ))
    dust_coat = math_node(nt, "MULTIPLY", sole, 0.53)
    dusty_color = mix_colors(nt, "MIX", dust_coat, dusty_color, dust_stains)
    # The old surface map keeps its native scattering. Horizontal folds
    # exaggerate the compressible skin exposed above the individual nails.
    upright = axes.outputs["Z"]
    grain = math_node(nt, "MULTIPLY", soil.outputs["Fac"], 5.3)
    folded = math_node(nt, "ADD", math_node(nt, "MULTIPLY", upright, 244.0), grain)
    fold_edge = map_texture(nt, math_node(nt, "COSINE", folded, 0.0), 0.59, 0.97)
    ankle = math_node(nt, "MULTIPLY", low, map_texture(nt, upright, 0.019, 0.056))
    ankle = math_node(nt, "MULTIPLY", ankle, math_node(nt, "SUBTRACT", 1.0, keratin))
    folds = math_node(nt, "MULTIPLY", ankle, fold_edge)
    compressed = math_node(nt, "MAXIMUM", plantar, math_node(nt, "MULTIPLY", folds, 0.49))
    dusty_color = mix_colors(nt, "MULTIPLY", compressed, dusty_color, (0.64, 0.61, 0.58, 1.0))
    pursuit = nt.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(247,0.82),(285,1.0),(312,1.0)))
    lifted_pad = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, upright, 0.038, 0.088))
    strike = nt.nodes.new("ShaderNodeValue").outputs[0]
    set_keys(strike, "default_value", motion_keys((
        (317.8, 0.0), (319.7, 0.46), (321.5, 0.66), (323.6, 0.66), (327.5, 0.0),
    )))
    close_pad = math_node(nt, "MULTIPLY", lifted_pad, strike)
    dusty_color = mix_colors(nt, "MIX", close_pad, dusty_color, dust_stains)
    pad_wear = math_node(nt, "MULTIPLY", pursuit, lifted_pad)
    dusty_color = mix_colors(nt, "MULTIPLY", pad_wear, dusty_color, (0.30,0.28,0.25,1.0))
    high_coat = map_texture(nt, upright, 0.65, 0.85)
    blond_guard_hair = map_texture(nt, light.outputs[0], 0.20, 0.48)
    bright_coat = math_node(nt, "MULTIPLY", high_coat, blond_guard_hair)
    coat_wear = math_node(nt, "MULTIPLY", pursuit, bright_coat)
    dusty_color = mix_colors(nt, "MULTIPLY", coat_wear, dusty_color, (0.67,0.47,0.35,1.0))
    wool_prior_to_face = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, axes.outputs["X"], 0.63, 0.83))
    pelt_surface = math_node(nt, "MULTIPLY", wool_prior_to_face, map_texture(nt, upright, 0.34, 0.67))
    dark_undercoat = math_node(nt, "MULTIPLY", pursuit, pelt_surface)
    dusty_color = mix_colors(nt, "MULTIPLY", dark_undercoat, dusty_color, (0.48,0.56,0.68,1.0))
    haunch = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, axes.outputs["X"], 0.11, 0.33))
    haunch = math_node(nt, "MULTIPLY", haunch, map_texture(nt, upright, 0.26, 0.64))
    rump_tint = math_node(nt, "MULTIPLY", pursuit, haunch)
    dusty_color = mix_colors(nt, "MULTIPLY", rump_tint, dusty_color, (0.35,0.34,0.36,1.0))
    shoulder_tint = math_node(nt, "MULTIPLY", pursuit, _shoulder_wool(nt, axes))
    dusty_color = mix_colors(nt, "MULTIPLY", shoulder_tint, dusty_color, (0.57,0.54,0.51,1.0))
    upper_head = []
    for axis, limits in (("X", (0.636,0.661,0.730,0.763)), ("Z", (0.757,0.796,0.895,0.932))):
        begin, inner, outer, end = limits
        turn_in = map_texture(nt, axes.outputs[axis], begin, inner)
        turn_out = math_node(nt, "SUBTRACT", 1.0, map_texture(nt, axes.outputs[axis], outer, end))
        upper_head.append(math_node(nt, "MULTIPLY", turn_in, turn_out))
    cheek_distance = math_node(nt, "ABSOLUTE", math_node(nt, "SUBTRACT", axes.outputs["Y"], 0.5), 0.0)
    cheek_sides = map_texture(nt, cheek_distance, 0.24, 0.38)
    head_region = math_node(nt, "MULTIPLY", math_node(nt, "MULTIPLY", *upper_head), cheek_sides)
    head_finish = math_node(nt, "MULTIPLY", pursuit, head_region)
    fur_near_ear = ramp_texture(nt, soil.outputs["Fac"], (
        (0.16,(0.057,0.037,0.029)),(0.43,(0.123,0.078,0.053)),
        (0.72,(0.246,0.157,0.091)),(0.87,(0.36,0.219,0.126)),
    ))
    dusty_color = mix_colors(nt, "MIX", head_finish, dusty_color, fur_near_ear)
    dusty_color = mix_colors(nt, "MULTIPLY", head_finish, dusty_color, (0.60,0.51,0.47,1.0))
    tusk_height = map_texture(nt, upright, 0.29, 0.43)
    tusk_height = math_node(nt, "MULTIPLY", tusk_height,
                            math_node(nt, "SUBTRACT", 1.0, map_texture(nt, upright, 0.60, 0.72)))
    tusk_side = map_texture(nt, cheek_distance, 0.18, 0.29)
    tusk_length = map_texture(nt, axes.outputs["X"], 0.763, 0.858)
    ivory_region = math_node(nt, "MULTIPLY", tusk_height, math_node(nt, "MULTIPLY", tusk_side, tusk_length))
    ivory_wear = math_node(nt, "MULTIPLY", ivory_region, pursuit)
    ivory_tone = ramp_texture(nt, axes.outputs["X"], (
        (0.73,(0.57,0.44,0.30)),(0.86,(0.81,0.67,0.46)),(0.99,(0.98,0.91,0.75)),
    ))
    dusty_color = mix_colors(nt, "MULTIPLY", ivory_wear, dusty_color, ivory_tone)
    nt.links.new(dusty_color, bsdf.inputs["Base Color"])
    roughness = bsdf.inputs["Roughness"]
    source_roughness = roughness.links[0].from_socket if roughness.is_linked else roughness.default_value
    matte_body = math_node(nt, "MAXIMUM", head_finish,
                          math_node(nt, "MAXIMUM", rump_tint, shoulder_tint))
    matte = math_node(nt, "MAXIMUM", matte_body, close_pad)
    nt.links.new(math_node(nt, "MAXIMUM", source_roughness, math_node(nt, "MULTIPLY", matte, 0.91)), roughness)
    specular = bsdf.inputs["Specular IOR Level"]
    source_specular = specular.links[0].from_socket if specular.is_linked else specular.default_value
    restrained_sheen = math_node(nt, "SUBTRACT", 1.0, math_node(nt, "MULTIPLY", matte, 0.77))
    nt.links.new(math_node(nt, "MULTIPLY", source_specular, restrained_sheen), specular)
    pad = nt.nodes.new("ShaderNodeBump")
    pad.label = "Dry creases in the sole"
    pad.inputs["Distance"].default_value = 0.013
    pad.inputs["Strength"].default_value = 0.73
    normal = bsdf.inputs["Normal"]
    if normal.is_linked:
        nt.links.new(normal.links[0].from_socket, pad.inputs["Normal"])
    nt.links.new(math_node(nt, "SUBTRACT", 1.0, compressed), pad.inputs["Height"])
    nt.links.new(pad.outputs[0], normal)
    nt.links.new(math_node(nt, "MULTIPLY", restrained_sheen, 0.23), bsdf.inputs["Sheen Weight"])
    bsdf.inputs["Sheen Tint"].default_value = (0.75, 0.48, 0.22, 1.0)
    _amber_edge(nt, bsdf, pursuit, 0.15)
    return image


def _add_leather_normal(source):
    """Retain the Tripo PBR map and add small hoof/skin detail for the low camera."""
    mat = source.active_material
    nt = mat.node_tree
    bsdf = next(node for node in nt.nodes if node.type == "BSDF_PRINCIPLED")
    coords = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    pores = noise_texture(nt, coords, 240.0, 2.2, 0.69)
    stretch = vector_node(nt, "MULTIPLY", coords, (3.45, 4.0, 31.0))
    folds = noise_texture(nt, stretch, 4.4, 2.9)
    detail = math_node(nt, "ADD", math_node(nt, "MULTIPLY", folds.outputs["Fac"], 0.87),
                       math_node(nt, "MULTIPLY", pores.outputs["Fac"], 0.27))
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.023
    bump.inputs["Strength"].default_value = 0.43
    normal = bsdf.inputs["Normal"]
    if normal.is_linked:
        nt.links.new(normal.links[0].from_socket, bump.inputs["Normal"])
    nt.links.new(detail, bump.inputs["Height"])
    nt.links.new(bump.outputs[0], normal)


def _guard_hair(asset):
    source = max(asset["meshes"], key=lambda obj: len(obj.data.vertices))
    image = _anatomical_skin(source)
    _add_leather_normal(source)
    mesh = source.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active
    if uv is None:
        raise ValueError("Mammoth needs its source UVs to protect the tusks and eyes")
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, 4)
    edges = np.cumsum([tri.area for tri in mesh.loop_triangles])
    world = source.matrix_world.copy()
    to_local = world.to_3x3().inverted()
    z_min = asset["root"].location.z
    scale = world.to_scale().x
    verts, faces, shade, skin = [], [], [], []
    guard_hair_flow, foreleg_sweep = [], []
    rng = random.Random(2254)
    for _ in range(110000):
        tri = mesh.loop_triangles[bisect.bisect_left(edges, rng.random() * edges[-1])]
        a, b = rng.random(), rng.random()
        if a + b > 1.0:
            a, b = 1.0 - a, 1.0 - b
        weights = (1.0 - a - b, a, b)
        corners = [mesh.vertices[i] for i in tri.vertices]
        root = sum((v.co * k for v, k in zip(corners, weights)), Vector())
        normal = sum((v.normal * k for v, k in zip(corners, weights)), Vector()).normalized()
        p = world @ root
        tx = sum(uv.data[i].uv.x * k for i, k in zip(tri.loops, weights))
        ty = sum(uv.data[i].uv.y * k for i, k in zip(tri.loops, weights))
        red, green, blue = pixels[int(ty * h) % h, int(tx * w) % w, :3]
        z = p.z - z_min
        hairline = z + 0.093*math.sin(12.5*p.x + 11.4*p.y)
        hairline += 0.049*math.sin(35.4*p.y-8.3*p.x) + 0.023*math.sin(63.5*p.x + 24.1*p.y)
        ankle_taper = smoothstep(0.14, 0.70, hairline)
        foot_coat = 1.0 - smoothstep(0.65, 0.97, z)
        if hairline < 0.09 or (p.x > 1.17 and 0.37 < z < 2.61):
            continue
        if z < 0.72:
            nail = z < 0.29 and min(red, green, blue) > 0.143
            if nail or a > 0.27 + 0.67*ankle_taper:
                continue
        elif min(red, green, blue) > 0.28 + 0.15*foot_coat:
            continue
        # Keep the embedded eyes around the upper forward cheek open.
        if p.x > 0.76 and 2.39 < z < 2.92 and 0.30 < abs(p.y) < 0.59:
            continue

        bundle = 0.5 + 0.5 * math.sin(11.5*p.x + 15.1*p.y + 7.3*z)
        base_shade = rng.uniform(0.14, 0.55) * (0.72 + 0.40*bundle)
        long_coat = smoothstep(0.58, 1.81, z)
        length = rng.uniform(0.053, 0.239 + 0.098*long_coat) * (0.75 + 0.39*bundle) * (1.0-foot_coat*(1.0-ankle_taper)**0.81)
        length += 0.118*long_coat*bundle
        length = max(length, 0.013 + 0.016 * foot_coat)
        length += foot_coat * ankle_taper * (0.047 + 0.032 * math.sin(19.3*p.x + 18.2*p.y))
        # Heavy wool folds downward and trails towards the haunch.
        bias = to_local @ Vector((rng.uniform(-0.65, -0.19)-0.14*long_coat,
                                  rng.uniform(-0.15, 0.15)+0.32*(bundle-0.5), -0.65 - 0.45*foot_coat))
        fall = bias.normalized()
        tangent = normal.cross(fall).normalized()
        if tangent.length < 0.01:
            continue
        width = rng.uniform(0.00104, 0.00339) / scale
        length /= scale
        start = len(verts)
        influences = {}
        for corner, weight in zip(corners, weights):
            for group in corner.groups:
                influences[group.group] = influences.get(group.group, 0.0) + weight * group.weight
        skin.append(influences)
        drape = 0.083 + 0.132*smoothstep(0.24, 0.68, abs(p.y))
        rump = 1.0 - smoothstep(-1.10, -0.35, p.x)
        crest = smoothstep(2.60,3.21,z) * smoothstep(-1.05,-0.37,p.x)
        crest *= 1.0 - smoothstep(0.55, 1.01, p.x)
        thigh = smoothstep(0.31, 0.86, z) * (1.0 - smoothstep(1.44, 2.18, z))
        thigh *= smoothstep(0.32, 0.62, abs(p.y)) * (1.0 - smoothstep(0.69, 0.90, p.x))
        trailing = (-0.15 + 0.112*rump)*long_coat - 0.05*thigh
        drape = -drape*long_coat - 0.136*thigh
        drag = to_local @ Vector((trailing+0.18*rump*long_coat-0.19*crest,
                                  0.089*(bundle-0.5)*long_coat, drape-0.096*rump*long_coat+0.18*crest))
        guard_hair_flow.append(drag * (0.29 + 0.71*bundle))
        foreleg_sweep.append(smoothstep(0.05, 0.73, p.x) * (1.0 - smoothstep(1.30, 1.78, z)))
        for index, frac in enumerate((0.0, 0.22, 0.49, 0.76, 1.0)):
            tuft_center = root + normal * (0.0015 / scale + length * 0.19 * math.sin(frac * 1.85))
            tuft_center += fall * (length * frac ** 1.53)
            tuft_center += tangent * (math.sin(frac * 4.2 + bundle * 3.0) * 0.153 * length * frac)
            half = tangent * (width * (1.0 - frac) ** 0.73 + width * 0.04)
            verts.extend((tuft_center - half, tuft_center + half))
            shade.extend([min(1.0, base_shade + 0.48 * frac)] * 2)
            if index:
                j = start + 2 * (index - 1)
                faces.append((j, j + 1, j + 3, j + 2))

    fur = _attach_strands("Mammoth • weighted guard hairs",asset,source,verts,faces,shade,skin,
                          _fur_material(),10)
    fur.shape_key_add(name="Rest coat", from_mix=False)
    running = fur.shape_key_add(name="Wind along the guard hairs", from_mix=False)
    points = np.asarray(verts, dtype=np.float32).reshape((-1, 5, 2, 3))
    flow = np.asarray(guard_hair_flow, dtype=np.float32)[:,None,None,:]
    length = np.asarray((0, 0.10, 0.35, 0.68, 1.0), dtype=np.float32)[None,:,None,None]
    running.data.foreach_set("co", np.ascontiguousarray(points + flow*length).reshape(-1))
    set_look_keys(running, "value", ((1,0.0),(214,0.0),(246,0.57),(279,0.81),(297,0.89),(312,0.77)))
    swept = fur.shape_key_add(name="Foreleg hair brushes backwards", from_mix=False)
    bias = np.asarray(foreleg_sweep, dtype=np.float32)[:,None,None,None]
    swept_back = np.asarray(to_local @ Vector((-0.14, 0.018, 0.021)), dtype=np.float32)
    brushed = 0.33 * (points[:,:1] - points) + length * swept_back
    swept.data.foreach_set("co", np.ascontiguousarray(points + bias * brushed).reshape(-1))
    set_keys(swept, "value", tuple((screen_frame(m), amount) for m, amount in (
        (1,0.0),(314.4,0.0),(318.2,0.72),(320.6,1.0),(323.4,0.85),(327.2,0.0),
    )))
    _sculpt_mammoth_profile(source, fur)
    print(f"[S02 FUR] {len(skin):,} hairs on the mammoth",flush=True)
    return fur


def _sculpt_mammoth_profile(body, coat):
    """Shape the skull and shoulder through the continuous skin and its attached coat."""
    center = np.asarray(body.data.texspace_location, dtype=np.float32)
    size = np.asarray(body.data.texspace_size, dtype=np.float32) * 2
    for surface in (body, coat):
        vertices = np.empty((len(surface.data.vertices),3), dtype=np.float32)
        surface.data.vertices.foreach_get("co", vertices.ravel())
        x, y, z = ((vertices-center)/size+0.5).T
        side = np.abs(y-0.5)
        upper = np.clip((z-0.62)/0.26,0.0,1.0)
        upper = upper*upper*(3.0-2.0*upper)
        shoulder = 0.138*np.exp(-0.5*((x-0.497)/0.109)**2)
        forehead = 0.086*np.exp(-0.5*((x-0.754)/0.059)**2)
        skull = forehead * (1.0-0.38*np.clip(side*2.0,0.0,1.0)**2)
        neck_dip = 0.037*np.exp(-0.5*((x-0.675)/0.024)**2)
        vertices[:,2] += size[2]*upper*(shoulder+skull-neck_dip)
        vertices[:,0] += size[0]*0.038*upper*np.exp(-0.5*((x-0.758)/0.048)**2)
        tail = np.clip((0.195-x)/0.20,0.0,1.0)*np.clip((0.23-side)/0.18,0.0,1.0)
        tail *= np.clip((z-0.21)/0.15,0.0,1.0)*np.clip((0.65-z)/0.16,0.0,1.0)
        vertices[:,0] += size[0]*0.072*tail
        vertices[:,2] -= size[2]*0.084*tail

        outer_ear = np.exp(-0.5*((x-0.683)/0.048)**2-0.5*((z-0.832)/0.072)**2)
        ears = outer_ear*np.clip((side-0.215)/0.198,0.0,1.0)
        vertices[:,1] -= size[1]*(y-0.5)*0.25*ears

        ivory = np.clip((x-0.795)/0.181,0.0,1.0)*np.clip((side-0.185)/0.105,0.0,1.0)
        ivory *= np.clip((z-0.35)/0.11,0.0,1.0)*np.clip((0.711-z)/0.105,0.0,1.0)
        ivory *= ivory
        vertices[:,0] += size[0]*0.059*ivory
        vertices[:,1] += size[1]*0.079*(y-0.5)*ivory
        vertices[:,2] += size[2]*0.066*ivory

        if surface.data.shape_keys is None:
            surface.shape_key_add(name="Rest outline", from_mix=False)
        profile = surface.shape_key_add(name="Woolly skull and shoulder", from_mix=False)
        profile.data.foreach_set("co", vertices.ravel())
        set_look_keys(profile, "value", ((1,0.0),(214,0.0),(247,0.84),(287,1.0),(312,1.0)))

        trunk_groups = {surface.vertex_groups[name].index for name in
                        ("tripo::Head_3", "tripo::Head_4", "tripo::Head_5", "bone_18")}
        surface.data.vertices.foreach_get("co", vertices.ravel())
        candidates = np.flatnonzero((x > 0.69) & (x < 0.93) & (z < 0.437))
        membership = np.fromiter((sum(group.weight for group in surface.data.vertices[int(index)].groups
                                      if group.group in trunk_groups) for index in candidates),
                                 dtype=np.float32, count=len(candidates))
        influence = np.clip((membership-0.10)/0.70, 0, 1)
        influence *= influence*(3.0-2.0*influence)
        distance = size[2] * (0.437-z[candidates])
        radius = 0.264 * size[2]
        bend = distance/radius
        # A circular bend preserves the length through the lower trunk.
        # Its influence fades through the existing weights above the tusks.
        vertices[candidates,0] += influence*radius*(1.0-np.cos(bend))
        vertices[candidates,2] += influence*(distance-radius*np.sin(bend))
        curl = surface.shape_key_add(name="Trunk lifts into the gallop", from_mix=False)
        curl.data.foreach_set("co", vertices.ravel())
        set_look_keys(curl, "value", ((1,0.0),(214,0.0),(246,0.49),(268,0.68),(284,0.87),
                                 (298,1.0),(304,0.74),(312,0.87)))


def _attach_strands(name,asset,source,verts,faces,shade,skin,material,vertices_per_strand):
    strands = mesh_object(name,verts,faces,material)
    strands.parent = source
    attr = strands.data.attributes.new("strand_shade","FLOAT","POINT")
    attr.data.foreach_set("value",shade)
    groups = [strands.vertex_groups.new(name=group.name) for group in source.vertex_groups]
    for i, weights in enumerate(skin):
        indices = list(range(i*vertices_per_strand,(i+1)*vertices_per_strand))
        for group,weight in weights.items():
            if weight > 0.0003:
                groups[group].add(indices,weight,"REPLACE")
    modifier = strands.modifiers.new("Strands follow the garment skin","ARMATURE")
    modifier.object = asset["armature"]
    return strands


def _loose_fibres(asset, index):
    source = max(asset["meshes"],key=lambda o:len(o.data.vertices))
    mesh = source.data
    raw = next((n.image for n in source.active_material.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image.name.startswith("Color_")),None)
    uv = mesh.uv_layers.active
    if raw is None or uv is None:
        return None
    width,height = raw.size
    pixels = np.empty(width*height*4,dtype=np.float32)
    raw.pixels.foreach_get(pixels)
    pixels = pixels.reshape(height,width,4)
    mesh.calc_loop_triangles()
    cumulative = np.cumsum([tri.area for tri in mesh.loop_triangles])
    matrix = source.matrix_world
    local = matrix.to_3x3().inverted()
    scale = matrix.to_scale().x
    rng = random.Random(5318+index)
    shade, skin, verts, faces, wind = [],[],[],[],[]
    for _ in range(19200):
        tri = mesh.loop_triangles[bisect.bisect_left(cumulative,rng.random()*cumulative[-1])]
        corners = [mesh.vertices[i] for i in tri.vertices]
        a,b = rng.random(),rng.random()
        if a+b>1.0:
            a,b=1.0-a,1.0-b
        weights = (1.0-a-b,a,b)
        point = sum((v.co*k for v,k in zip(corners,weights)),Vector())
        normal = sum((v.normal*k for v,k in zip(corners,weights)),Vector()).normalized()
        world = matrix @ point
        tx = sum(uv.data[i].uv.x*k for i,k in zip(tri.loops,weights))
        ty = sum(uv.data[i].uv.y*k for i,k in zip(tri.loops,weights))
        red,green,blue = pixels[int(ty*height)%height,int(tx*width)%width,:3]
        # Only fur and the back of the head. Keep the eye and the exposed arms clear.
        hair = world.z > 1.53 and world.x < 0.058 and red < 0.20
        pelt = (0.49 < world.z < 1.49 and abs(world.y)<0.221 and
                (red < 0.17 or (green > 0.49*red and blue < 0.66*red)))
        if not (hair or pelt) or (pelt and world.x>0.13 and world.z>1.20):
            continue
        length = rng.uniform(0.048,0.166) if hair else rng.uniform(0.015,0.059)
        length /= scale
        backward = local @ Vector((rng.uniform(-1.0,-0.38),rng.uniform(-0.31,0.31),rng.uniform(-0.63,-0.19)))
        fall = backward.normalized()
        side = normal.cross(fall).normalized()
        if side.length<0.01:
            continue
        width_world = (0.00026 if hair else 0.00056)/scale
        start = len(verts)
        group_weights = {}
        for corner,k in zip(corners,weights):
            for group in corner.groups:
                group_weights[group.group] = group_weights.get(group.group,0.0)+group.weight*k
        skin.append(group_weights)
        if hair:
            strand_phase = math.sin(29.0*world.y+58.0*world.z)
            drift = local @ Vector((-0.12-0.087*strand_phase, 0.04*strand_phase, 0.036))
        else:
            drift = local @ Vector((-0.026,0.009,-0.021))
        for j,t in enumerate((0.0,0.35,0.72,1.0)):
            base = point + normal*(0.0011/scale+length*0.21*math.sin(1.8*t)) + fall*length*t**1.25
            spread = side * width_world*(1.0-t+0.035)
            verts.extend((base-spread,base+spread))
            wind.extend((drift*t**1.9,)*2)
            shade.extend((min(0.98,0.20+0.31*t+1.23*float(red)),)*2)
            if j:
                k = start+2*(j-1)
                faces.append((k,k+1,k+3,k+2))
    if not verts:
        return None
    material = bpy.data.materials.get("Fur clothes • highlighted fibres")
    if material is None:
        material = _fur_material(mammoth=False)
        material.name = "Fur clothes • highlighted fibres"
    fibre = _attach_strands(f"{asset['root'].name} • loose hairs and fur",asset,source,verts,faces,shade,skin,material,8)
    fibre.shape_key_add(name="Loose hairs at rest",from_mix=False)
    trails = fibre.shape_key_add(name="Backlit flyaway hair in the run",from_mix=False)
    coordinates = np.array(verts,dtype=np.float32)+np.array(wind,dtype=np.float32)
    trails.data.foreach_set("co",coordinates.ravel())
    set_look_keys(trails,"value",((1,0.0),(214,0.0),(244,0.76),(273,0.88),(312,0.91)))
    return fibre


def _hunter_finish(asset, index):
    for obj in asset["meshes"]:
        if index == 2:
            points = np.empty((len(obj.data.vertices), 3), dtype=np.float32)
            obj.data.vertices.foreach_get("co", points.ravel())
            matrix = np.asarray(obj.matrix_world)
            points = points @ matrix[:3, :3].T + matrix[:3, 3]
            x, y, z = points.T
            upper = np.clip((z - 1.08 + 0.12 * y) / 0.16, 0.0, 1.0)
            neck = np.clip((1.50 - z) / 0.08, 0.0, 1.0)
            rear = np.clip((0.031 - x) / 0.10, 0.0, 1.0)
            shoulder = np.clip((0.238 - np.abs(y)) / 0.085, 0.0, 1.0)
            mantle = upper * neck * rear * shoulder
            obj.data.attributes.new("russet_mantle", "FLOAT", "POINT").data.foreach_set(
                "value", np.ascontiguousarray(mantle, dtype=np.float32),
            )
            cloak = np.clip((z-0.985+0.13*y)/0.17,0.0,1.0) * np.clip((1.56-z)/0.10,0.0,1.0)
            cloak *= rear * np.clip((0.283-np.abs(y))/0.105,0.0,1.0)
            obj.data.attributes.new("rust_mantle_pursuit", "FLOAT", "POINT").data.foreach_set(
                "value", np.ascontiguousarray(cloak,dtype=np.float32),
            )
        for material in obj.data.materials:
            if material is None or not material.use_nodes:
                continue
            tree = material.node_tree
            surface = next((n for n in tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            if surface is None or not surface.inputs["Base Color"].is_linked:
                continue
            color = surface.inputs["Base Color"].links[0].from_socket
            luma = tree.nodes.new("ShaderNodeRGBToBW")
            tree.links.new(color,luma.inputs[0])
            brightness = map_texture(tree,luma.outputs[0],0.06,0.29)
            pursuit = tree.nodes.new("ShaderNodeValue").outputs[0]
            socket_look_keys(pursuit, ((1,0.0),(216,0.0),(244,0.78),(291,0.96),(312,0.96)))
            uvw = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
            scars = noise_texture(tree,uvw,24.0,3.7,0.72)
            pores = noise_texture(tree,uvw,117.0,2.7,0.65)
            flecks = map_texture(tree,scars.outputs["Fac"],0.29,0.69)
            muted = mix_colors(tree,"MULTIPLY",flecks,color,(0.76,0.81,0.78,1.0))
            skin_tone = math_node(tree, "MULTIPLY", brightness, 0.72)
            muted = mix_colors(tree, "MULTIPLY", skin_tone, muted, (0.87, 0.99, 1.17, 1.0))
            pelt = math_node(tree,"SUBTRACT",1.0,brightness)
            hide_tint = ((1.19,1.07,0.86,1.0),(1.15,0.83,0.55,1.0),(0.88,0.70,0.55,1.0))[index-1]
            leather = mix_colors(tree,"MULTIPLY",math_node(tree,"MULTIPLY",pelt,0.68),muted,hide_tint)
            if index == 2:
                mantle_region = tree.nodes.new("ShaderNodeAttribute")
                mantle_region.attribute_name = "russet_mantle"
                mantle_dye = mix_colors(tree, "MIX", flecks, (0.155, 0.044, 0.021, 1.0),
                                        (0.42, 0.146, 0.058, 1.0))
                leather = mix_colors(tree, "MIX", math_node(tree, "MULTIPLY", mantle_region.outputs["Fac"], 0.78),
                                     leather, mantle_dye)
                clear_mantle = tree.nodes.new("ShaderNodeValue").outputs[0]
                socket_look_keys(clear_mantle, ((1,0.0),(249,0.0),(269,0.64),(294,0.98),(312,0.98)))
                ash_red = mix_colors(tree, "MIX", flecks, (0.227,0.037,0.019,1.0), (0.56,0.065,0.029,1.0))
                cloak_region = tree.nodes.new("ShaderNodeAttribute")
                cloak_region.attribute_name = "rust_mantle_pursuit"
                wide_cloak = math_node(tree,"MULTIPLY",clear_mantle,cloak_region.outputs["Fac"])
                leather = mix_colors(tree,"MIX",wide_cloak,leather,ash_red)
            if index == 1:
                tawny_hide = tree.nodes.new("ShaderNodeValue").outputs[0]
                socket_look_keys(tawny_hide, ((1, 0.0), (215, 0.0), (246, 0.43), (275, 0.73), (298, 0.97), (312, 0.97)))
                leather = mix_colors(tree, "MULTIPLY", tawny_hide, leather, (0.46, 0.36, 0.28, 1.0))
            lit_skin = math_node(tree,"MULTIPLY",pursuit,brightness)
            if index == 3:
                tone = tree.nodes.new("ShaderNodeHueSaturation")
                tone.inputs["Saturation"].default_value=0.64
                tone.inputs["Value"].default_value=0.93
                tree.links.new(lit_skin,tone.inputs["Fac"])
                tree.links.new(leather,tone.inputs["Color"])
                leather = tone.outputs["Color"]
            tree.links.new(leather,surface.inputs["Base Color"])
            tree.links.new(math_node(tree,"MULTIPLY",pelt,0.28),surface.inputs["Sheen Weight"])
            rough = math_node(tree,"ADD",0.235,math_node(tree,"MULTIPLY",pelt,0.35))
            rough = math_node(tree,"ADD",rough,math_node(tree,"MULTIPLY",flecks,0.18))
            roughness = surface.inputs["Roughness"]
            if roughness.is_linked:
                original_roughness = roughness.links[0].from_socket
                rough = math_node(tree,"ADD",math_node(tree,"MULTIPLY",rough,0.75),
                                  math_node(tree,"MULTIPLY",original_roughness,0.25))
            if index == 3:
                pores_in_sun = map_texture(tree,pores.outputs["Fac"],0.20,0.78)
                shine = math_node(tree,"MULTIPLY",lit_skin,math_node(tree,"MULTIPLY",pores_in_sun,0.19))
                rough = math_node(tree,"MAXIMUM",0.14,math_node(tree,"SUBTRACT",rough,shine))
            tree.links.new(rough,roughness)
            surface.inputs["Specular IOR Level"].default_value = 0.51
            coat = math_node(tree,"MULTIPLY",brightness,
                             math_node(tree,"SUBTRACT",0.23,math_node(tree,"MULTIPLY",flecks,0.136)))
            if index == 1:
                dry_hide = math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", tawny_hide, 0.76))
                coat = math_node(tree, "MULTIPLY", coat, dry_hide)
                grazing = math_node(tree, "SUBTRACT", 0.51, math_node(tree, "MULTIPLY", tawny_hide, 0.22))
                tree.links.new(grazing, surface.inputs["Specular IOR Level"])
            tree.links.new(coat,surface.inputs["Coat Weight"])
            surface.inputs["Coat Roughness"].default_value = 0.25
            subsurface = math_node(tree,"ADD",math_node(tree,"MULTIPLY",brightness,0.068),
                                   math_node(tree,"MULTIPLY",lit_skin,0.077))
            tree.links.new(subsurface,surface.inputs["Subsurface Weight"])
            surface.inputs["Subsurface Scale"].default_value = 0.034
            bump = tree.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = 0.014
            bump.inputs["Strength"].default_value = 0.43
            normal = surface.inputs["Normal"]
            if normal.is_linked:
                tree.links.new(normal.links[0].from_socket,bump.inputs["Normal"])
            detail = math_node(tree,"ADD",pores.outputs["Fac"],math_node(tree,"MULTIPLY",flecks,0.28))
            tree.links.new(detail,bump.inputs["Height"])
            tree.links.new(bump.outputs[0],normal)
            _amber_edge(tree, surface, pursuit, 0.51)


def _dust_material(*, early_impact=False):
    label = "Dust • first pulse at the sole" if early_impact else "Savanna • saltating dust with eddies"
    material = bpy.data.materials.new(label)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    uvw = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    element = tree.nodes.new("ShaderNodeObjectInfo")
    coords = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(uvw,coords.inputs[0])
    base = math_node(tree,"SUBTRACT",1.0,map_texture(tree,coords.outputs["Z"],0.41,0.88))
    field = noise_texture(tree,uvw,3.8,4.7,0.70)
    field.noise_dimensions = "4D"
    w = math_node(tree,"MULTIPLY",element.outputs["Random"],8.8)
    w = math_node(tree,"ADD",w,0.25)
    tree.links.new(w,field.inputs["W"])
    field.inputs["Distortion"].default_value = 0.68
    rolling_boundary = vector_node(tree,"MULTIPLY",field.outputs["Color"],(0.21,0.16,0.25))
    rolling_boundary = vector_node(tree,"ADD",uvw,rolling_boundary)
    center = vector_node(tree,"DISTANCE",rolling_boundary,(0.58,0.56,0.53))
    edge = math_node(tree,"SUBTRACT",1.0,map_texture(tree,center,0.19,0.495))
    # Leave a density-free margin around the container, including while its
    # turbulent boundary is distorted by a gust.
    for axis in "XYZ":
        coordinate = coords.outputs[axis]
        start = map_texture(tree, coordinate, 0.009, 0.13)
        end = math_node(tree, "SUBTRACT", 1.0, map_texture(tree, coordinate, 0.87, 0.991))
        edge = math_node(tree, "MULTIPLY", edge, math_node(tree, "MULTIPLY", start, end))
    fine = noise_texture(tree,uvw,13.7,2.5,0.68)
    turbulence = math_node(tree,"MULTIPLY",map_texture(tree,field.outputs["Fac"],0.30,0.70),
                           map_texture(tree,fine.outputs["Fac"],0.25,0.69))
    profile = math_node(tree,"MULTIPLY",edge,base)
    opacity = math_node(tree,"MULTIPLY",turbulence,profile)
    strength = tree.nodes.new("ShaderNodeValue")
    set_look_keys(strength.outputs[0],"default_value",(
        (1,0.40),(175,0.29),(179,0.44),(184,0.41),(201,0.34),(239,0.24),(276,0.20),(312,0.22),
    ))
    strength = math_node(tree,"MULTIPLY",element.outputs["Alpha"],strength.outputs[0])
    density = math_node(tree,"MULTIPLY",opacity,strength)
    fog = tree.nodes.new("ShaderNodeVolumePrincipled")
    dust_color = ramp_texture(tree, coords.outputs["Z"], (
        (0.0, (0.86, 0.49, 0.20)), (0.53, (0.97, 0.64, 0.29)), (1.0, (1.0, 0.81, 0.50)),
    ))
    tree.links.new(dust_color, fog.inputs["Color"])
    fog.inputs["Anisotropy"].default_value = 0.61
    if early_impact:
        density = math_node(tree, "MULTIPLY", density, 3.17)
        warm_dust = mix_colors(tree, "MIX", 0.51, dust_color, (1.0, 0.63, 0.29, 1.0))
        fog.inputs["Anisotropy"].default_value = 0.49
        tree.links.new(warm_dust, fog.inputs["Color"])
        fog.inputs["Emission Color"].default_value = (1.0, 0.57, 0.20, 1.0)
        tree.links.new(math_node(tree, "MULTIPLY", density, 0.81), fog.inputs["Emission Strength"])
    else:
        chase_depth = tree.nodes.new("ShaderNodeValue").outputs[0]
        socket_look_keys(chase_depth, ((1,0.0),(214,0.0),(244,0.86),(287,1.0),(312,1.0)))
        grit_layer = math_node(tree, "MULTIPLY", chase_depth, base)
        density = math_node(tree, "MULTIPLY", density, math_node(tree, "ADD", 1.0,
                            math_node(tree, "MULTIPLY", grit_layer, 0.68)))
        socket_look_keys(fog.inputs["Emission Color"], (
            (1,(1.0,0.78,0.46,1.0)),(214,(1.0,0.78,0.46,1.0)),
            (248,(1.0,0.68,0.29,1.0)),(312,(1.0,0.67,0.27,1.0)),
        ))
        reflected = tree.nodes.new("ShaderNodeValue").outputs[0]
        set_look_keys(reflected, "default_value", ((1, 0.37),(201, 0.37),(220, 0.76),(244, 1.24),
                                               (263,1.35),(288,0.94),(312,1.06)))
        tree.links.new(math_node(tree, "MULTIPLY", density, reflected), fog.inputs["Emission Strength"])
    tree.links.new(density,fog.inputs["Density"])
    tree.links.new(fog.outputs[0],tree.nodes.get("Material Output").inputs["Volume"])
    return material


def _hunter_footfalls(samples):
    """Find the phase changes between supporting feet in the actual run clips."""
    scores = [0.0]
    for before, after in zip(samples,samples[1:]):
        jump = math.hypot(after[3]-before[3],after[4]-before[4])
        scores.append(jump + max(0.0,before[5]-after[5])*0.44)
    candidates = []
    for i in range(2,len(scores)-2):
        if samples[i][0] >= round(screen_frame(MAMMOTH_CLEAR)) and scores[i] == max(scores[i-2:i+3]):
            candidates.append(i)
    chosen = []
    for i in sorted(candidates,key=scores.__getitem__,reverse=True):
        if len(chosen) >= 23:
            break
        if all(abs(i-j) >= 7 for j in chosen):
            chosen.append(i)
    return [samples[i][:3] for i in sorted(chosen)]


def _rising_dust(previs_root, *, hoof_eddy=False):
    name = "Dust • dense eddies above the mammoth's hoofprints" if hoof_eddy else "Dust • curled particles lifted off the track"
    material = bpy.data.materials.new(name)
    material.use_nodes=True
    tree=material.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    obj = tree.nodes.new("ShaderNodeObjectInfo")
    volume=tree.nodes.new("ShaderNodeVolumePrincipled")
    pursuit = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(pursuit, ((1,0.0),(214,0.0),(246,0.76),(283,0.86),(312,0.86)))
    body_color = tree.nodes.new("ShaderNodeRGB").outputs[0]
    socket_look_keys(body_color, ((1, (0.96, 0.61, 0.27, 1.0)), (200, (0.96, 0.61, 0.27, 1.0)),
                             (238, (0.98, 0.55, 0.21, 1.0)), (312, (1.0, 0.59, 0.23, 1.0))))
    gold = mix_colors(tree, "MIX", pursuit, body_color, (0.98,0.70,0.37,1.0))
    tree.links.new(gold, volume.inputs["Color"])
    volume.inputs["Anisotropy"].default_value = 0.58
    thick = tree.nodes.new("ShaderNodeValue")
    atmosphere = (
        (1, 0.065), (180, 0.062), (198, 0.068), (212, 0.052), (231, 0.064),
        (243, 0.073), (276, 0.068), (312, 0.072),
    )
    eddy_density = ((1,0.071),(216,0.071),(246,0.092),(285,0.145),(312,0.155))
    socket_look_keys(thick.outputs[0], eddy_density if hoof_eddy else atmosphere)
    shape = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    turbulence = noise_texture(tree, shape, 5.6, 2.7, 0.72)
    pockets = math_node(tree, "ADD", 0.30, map_texture(tree, turbulence.outputs["Fac"], 0.39, 0.74))
    density = math_node(tree, "MULTIPLY", obj.outputs["Alpha"], thick.outputs[0])
    density = math_node(tree, "MULTIPLY", density, pockets)
    density = math_node(tree, "MULTIPLY", density,
                        math_node(tree, "ADD", 1.0, math_node(tree, "MULTIPLY", pursuit, 0.13)))
    tree.links.new(density,volume.inputs["Density"])
    scattered_color = tree.nodes.new("ShaderNodeRGB").outputs[0]
    socket_look_keys(scattered_color, (
        (1, (1.0, 0.69, 0.32, 1.0)), (200, (1.0, 0.69, 0.32, 1.0)),
        (240, (1.0, 0.56, 0.22, 1.0)), (312, (1.0, 0.58, 0.24, 1.0)),
    ))
    reflected_color = mix_colors(tree, "MIX", pursuit, scattered_color, (1.0,0.69,0.31,1.0))
    tree.links.new(reflected_color, volume.inputs["Emission Color"])
    grid = tree.nodes.new("ShaderNodeVolumeInfo").outputs["Density"]
    lit_particles = math_node(tree, "MULTIPLY", density, grid)
    scattered = tree.nodes.new("ShaderNodeValue").outputs[0]
    set_look_keys(scattered, "default_value", ((1, 0.86),(201, 0.86),(226, 1.41),(242, 1.96),(271, 1.57),(312, 1.68)))
    daylight = math_node(tree, "SUBTRACT", 1.0, math_node(tree, "MULTIPLY", pursuit, 0.32))
    exposure = math_node(tree, "MULTIPLY", scattered, daylight)
    tree.links.new(math_node(tree, "MULTIPLY", lit_particles, exposure), volume.inputs["Emission Strength"])
    tree.links.new(volume.outputs[0],tree.nodes.get("Material Output").inputs["Volume"])
    return load_volume_grid(previs_root,"s02_cloud_scattered",material,2.5)


def _same_impact(first, second):
    return (second is not None and abs(first[0]-second[0]) <= 3
            and math.hypot(first[1]-second[1], first[2]-second[2]) <= 0.44)


def _initial_dust_burst(footprint, prototype):
    frame, x, y = footprint
    mesh = prototype.data.copy()
    mesh.materials.clear()
    mesh.materials.append(_dust_material(early_impact=True))
    for i, (dx, dy, bearing, width, opacity) in enumerate((
        (0.12, -0.39, -19.0, 1.03, 1.04),
        (0.31, -0.22, 24.0, 1.12, 0.86),
        (-0.16, -0.47, -43.0, 0.92, 1.03),
        (-0.24, -0.26, 57.0, 0.99, 0.75),
    )):
        obj = bpy.data.objects.new(f"Contact plume initial pulse {i + 1}", mesh)
        bpy.context.collection.objects.link(obj)
        obj.visible_shadow = False
        obj.rotation_euler.z = math.radians(bearing)
        for f, (travel, spread, tall, density) in (
            (0, (0.018, 0.28, 0.084, 0.52)), (1, (0.061, 0.44, 0.117, 0.74)),
            (3, (0.13, 0.61, 0.175, 0.54)), (6, (0.23, 0.77, 0.257, 0.32)),
            (9, (0.45, 0.87, 0.360, 0.16)), (13, (0.60, 1.05, 0.462, 0.051)),
            (18, (0.78, 1.22, 0.557, 0.0)),
        ):
            wind_lift = 0.21 * smoothstep(0.0, 2.3, f)
            px = x + dx + travel * (0.44 - 0.29 * i) + 0.20*wind_lift
            py = y + dy - travel * (0.74 + 0.12 * i) + 0.28*wind_lift
            obj.location = stage(px, py, height(px, py) + tall * 0.46)
            obj.scale = (spread * width, spread * (0.54 + 0.09 * i), tall)
            obj.color = (1.0, 1.0, 1.0, min(0.99, density * opacity))
            for channel in ("location", "scale", "color"):
                obj.keyframe_insert(channel, frame=frame + f)
        render_window(obj, frame, frame + 18)


def _wake_material():
    material = bpy.data.materials.new("Savanna • ochre dust along the running track")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.remove(tree.nodes.get("Principled BSDF"))
    uvw = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(uvw, separate.inputs[0])
    along, across, altitude = (separate.outputs[axis] for axis in "XYZ")
    obj = tree.nodes.new("ShaderNodeObjectInfo")
    cloud = noise_texture(tree, vector_node(tree,"MULTIPLY",uvw,(7.2,2.7,1.85)), 2.09, 3.9, 0.69)
    cloud.noise_dimensions = "4D"
    drift = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(drift, ((214,0.0),(312,2.54)))
    phase = math_node(tree, "ADD", drift, math_node(tree,"MULTIPLY",obj.outputs["Random"],7.6))
    tree.links.new(phase, cloud.inputs["W"])
    grain = noise_texture(tree, uvw, 17.0, 2.3, 0.67).outputs["Fac"]
    wind = math_node(tree,"MULTIPLY",math_node(tree,"SUBTRACT",cloud.outputs["Fac"],0.47),0.44)
    crosswind = math_node(tree,"ABSOLUTE",math_node(tree,"ADD",math_node(tree,"SUBTRACT",across,0.5),wind),0.0)
    sides = math_node(tree,"SUBTRACT",1.0,map_texture(tree,crosswind,0.09,0.40))
    billowing_top = math_node(tree,"ADD",altitude,math_node(tree,"MULTIPLY",wind,1.85))
    belly = math_node(tree,"MULTIPLY",map_texture(tree,altitude,0.009,0.16),
                      math_node(tree,"SUBTRACT",1.0,map_texture(tree,billowing_top,0.22,0.89)))
    front = math_node(tree,"SUBTRACT",1.0,map_texture(tree,along,0.71,0.997))
    taper = math_node(tree,"MULTIPLY",map_texture(tree,along,0.007,0.30),front)
    dust = math_node(tree,"ADD",0.17,math_node(tree,"MULTIPLY",map_texture(tree,cloud.outputs["Fac"],0.28,0.69),0.83))
    dust = math_node(tree,"MULTIPLY",dust,math_node(tree,"ADD",0.27,map_texture(tree,grain,0.21,0.71)))
    density = math_node(tree,"MULTIPLY",math_node(tree,"MULTIPLY",sides,belly),math_node(tree,"MULTIPLY",taper,dust))
    density = math_node(tree,"MULTIPLY",density,obj.outputs["Alpha"])
    wide_dry_spell = tree.nodes.new("ShaderNodeValue").outputs[0]
    socket_look_keys(wide_dry_spell, ((214,1.53),(250,1.53),(290,2.15),(312,2.15)))
    density = math_node(tree,"MULTIPLY",density,wide_dry_spell)
    tone = ramp_texture(tree, cloud.outputs["Fac"], (
        (0.16,(0.48,0.25,0.091)), (0.38,(0.76,0.45,0.17)),
        (0.61,(0.98,0.60,0.22)), (0.82,(1.0,0.79,0.32)),
    ))
    volume = tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Anisotropy"].default_value = 0.61
    volume.inputs["Emission Color"].default_value = (1.0,0.65,0.25,1.0)
    tree.links.new(tone, volume.inputs["Color"])
    tree.links.new(density, volume.inputs["Density"])
    reflected = math_node(tree,"MULTIPLY",density,math_node(tree,"ADD",0.03,math_node(tree,"MULTIPLY",grain,0.53)))
    tree.links.new(reflected, volume.inputs["Emission Strength"])
    tree.links.new(volume.outputs[0], tree.nodes.get("Material Output").inputs["Volume"])
    return material


def _mammoth_dust_fade(frame):
    """Gradually clear the dust around the legs as the camera turns beside the mammoth."""
    return smoothstep(221, 240, look_frame(frame))


def _grounded_wakes(events, prototype, frame_end, volume_grid):
    envelope = prototype.data.copy()
    envelope.materials.clear()
    envelope.materials.append(_wake_material())
    layout = ((0.0, 0.0), *PURSUIT_LAYOUT)
    for index, (path, impacts) in enumerate(zip(layout, events)):
        mammoth = index == 0
        wake = bpy.data.objects.new(f"Contact plume on the running track {index}", envelope)
        bpy.context.collection.objects.link(wake)
        wake.visible_shadow = False
        for frame in sorted(set(range(round(scene_frame(214)), frame_end + 1, 2)) | {frame_end}):
            heading = _running_direction(frame,*path).xy
            front = Vector(_positions(frame,*path)) + heading * (0.69 if mammoth else 0.17)
            rear = Vector(_positions(frame-(27 if mammoth else 24),*path)) - heading*0.35
            delta = front - rear
            center = 0.5*(front + rear)
            wide = smoothstep(258, 284, look_frame(frame))
            thickness = (0.75 if mammoth else 0.42) * (1.0+0.11*wide)
            clear_legs = _mammoth_dust_fade(frame) if mammoth else 0.0
            thickness *= 1.0 - 0.27 * clear_legs
            wake.location = stage(*center, height(*center) + thickness*0.56)
            wake.rotation_euler.z = math.atan2(delta.y,delta.x) + STAGE_ROTATION.to_euler().z
            wake.scale = (max(0.53,0.5*delta.length), 1.04 if mammoth else 0.69, thickness)
            active = smoothstep(215, 231, look_frame(frame))
            footfall = max((smoothstep(-0.5,1.4,frame-f) * (1.0-smoothstep(4.0,13.0,frame-f))
                            for f,_,_ in impacts if abs(frame-f)<15), default=0.0)
            cloud = 0.83+0.42*footfall if mammoth else (0.59-0.23*wide)+0.27*footfall
            cloud *= 1.0 - 0.64 * clear_legs
            wake.color = (1.0,1.0,1.0,active*cloud)
            for channel in ("location", "rotation_euler", "scale", "color"):
                wake.keyframe_insert(channel, frame=frame)
        render_window(wake, round(scene_frame(215)))

        for frame, x, y in impacts:
            if frame < round(scene_frame(216)) or frame >= frame_end:
                continue
            heading = _running_direction(frame, *path).xy
            puff = bpy.data.objects.new(f"Contact plume at the point of impact {index}.{frame}", envelope)
            bpy.context.collection.objects.link(puff)
            puff.rotation_euler.z = math.atan2(heading.y,heading.x) + STAGE_ROTATION.to_euler().z
            puff.visible_shadow = False
            end = min(frame + (24 if mammoth else 19), frame_end)
            for t in sorted(set(range(frame,end+1,2)) | {end}):
                age = (t-frame)/24.0
                center = Vector((x,y)) - heading*(0.08+1.26*age)
                rising = smoothstep(0.0,0.45,age)
                thick = (0.56+0.80*rising) if mammoth else (0.34+0.34*rising)
                clear_legs = _mammoth_dust_fade(t) if mammoth else 0.0
                thick *= 1.0 - 0.25 * clear_legs
                puff.location = stage(*center, height(*center)+0.59*thick)
                puff.scale = (0.48+1.11*age, (0.59 if mammoth else 0.35)+0.40*age, thick)
                pulse = smoothstep(-0.019,0.10,age)*(1.0-smoothstep(0.19,0.98 if mammoth else 0.77,age))
                density = 1.75 if mammoth else 1.43-0.41*smoothstep(256,286,look_frame(t))
                density *= 1.0 - 0.64 * clear_legs
                puff.color = (1.0,1.0,1.0,density*pulse*smoothstep(215,228,look_frame(t)))
                for channel in ("location", "scale", "color"):
                    puff.keyframe_insert(channel, frame=t)
            render_window(puff, frame, end)

            if mammoth:
                plume, middle, bounds = volume_grid
                vortex = bpy.data.objects.new(f"Contact plume rising from the hoof {frame}", plume)
                bpy.context.collection.objects.link(vortex)
                vortex.visible_shadow = False
                vortex.rotation_euler.z = puff.rotation_euler.z
                for t in sorted(set(range(frame,end+1,3)) | {end}):
                    age = (t-frame)/24.0
                    rolling = smoothstep(0.0,0.43,age)
                    center = Vector((x,y)) - heading*(0.11+0.99*age)
                    wide = smoothstep(256, 291, look_frame(t))
                    tall = 0.55 + (1.32+0.48*wide)*rolling
                    clear_legs = _mammoth_dust_fade(t)
                    tall *= 1.0 - 0.36 * clear_legs
                    base = height(*center)
                    place_volume(vortex,middle,bounds,stage(*center,base+0.42*tall),
                                 (0.67+1.11*age+0.23*wide,0.60+0.44*age+0.19*wide,tall))
                    swell=smoothstep(-0.018,0.15,age)*(1.0-smoothstep(0.21,0.97,age))
                    swell *= 1.0 - 0.71 * clear_legs
                    vortex.color=(1.0,1.0,1.0,1.38*swell*smoothstep(216,232,look_frame(t)))
                    for channel in ("location","scale","color"):
                        vortex.keyframe_insert(channel,frame=t)
                render_window(vortex,frame,end)


def _dust_wake(events, frame_end, previs_root, near_hoof):
    material = _dust_material()
    plume,mid,bounds = _rising_dust(previs_root)
    rng = random.Random(4813)
    bpy.ops.mesh.primitive_cube_add(size=2)
    prototype = bpy.context.object
    prototype.data.materials.append(material)
    for index, impacts in enumerate(events):
        mammoth = index == 0
        for footfall, x, y in impacts:
            impact_strength = rng.uniform(1.08,1.60) if mammoth else rng.uniform(0.69,1.00)
            near_lens = mammoth and _same_impact((footfall, x, y), near_hoof)
            underfoot = 1.04 if near_lens else 1.0
            wide_trail = smoothstep(264,287,look_frame(footfall))
            lead_in_wide = wide_trail if index == 1 else 0.0
            chase = smoothstep(212,238,look_frame(footfall))
            side_light = smoothstep(205,230,look_frame(footfall)) * (1.0-smoothstep(255,282,look_frame(footfall)))
            pass_wake = smoothstep(178, 188, look_frame(footfall)) * (1.0-smoothstep(211, 230, look_frame(footfall))) if mammoth else 0.0
            underfoot *= 1.0 - 0.12*wide_trail
            # The mammoth's wake carries the thicker cloud while the runners'
            # footfalls leave openings around their legs.
            underfoot *= 1.0 + (0.39 if mammoth else 0.09)*side_light + 0.78*pass_wake
            approach = 0.0
            if mammoth and near_hoof is not None and not near_lens:
                proximity = 1.0-smoothstep(0.0, 8.0, abs(footfall-near_hoof[0]))
                underfoot *= 1.0 - 0.63 * proximity
                # Older, distant impacts trail close to the ground until the
                # forward hoof throws dirt into the camera's path.
                approach = smoothstep(near_hoof[0] - 30, near_hoof[0] - 16, footfall)
                approach *= 1.0 - smoothstep(near_hoof[0] - 6, near_hoof[0] + 1, footfall)
                underfoot *= 1.0 - 0.83 * approach
                # Keep the retreating silhouette and the hunters' entrance
                # legible through the settling dust from the back feet.
                settle = smoothstep(near_hoof[0] + 6, near_hoof[0] + 26, footfall)
                settle *= 1.0 - smoothstep(scene_frame(221), scene_frame(245), footfall)
                underfoot *= 1.0 - 0.45 * settle
            # A low expanding toe puff followed by a more diffuse plume above it.
            for j,(width, top, duration, intensity) in enumerate((
                (0.46,0.165,34,1.02), (0.43,0.255,39,0.76),
            )):
                if not near_lens:
                    pursuit = smoothstep(202, 235, look_frame(footfall))
                    duration -= round((11 if j == 0 else 8) * pursuit)
                    duration -= round(13 * approach)
                    if mammoth and j:
                        turning_wake = smoothstep(205, 218, look_frame(footfall)) * (1.0 - smoothstep(237, 260, look_frame(footfall)))
                        # Clear the already settling wake in front of the
                        # lens before the nearer hunters turn into the shot.
                        renewed = smoothstep(220, 238, look_frame(footfall))
                        duration -= round((11 - 5*renewed) * turning_wake)
                        intensity *= 1.0 - (0.70 - 0.32*renewed) * turning_wake
                        top *= 1.0 - (0.43 - 0.19*renewed) * turning_wake
                    if not mammoth and j:
                        # Fine dust behind a runner stays close to the heel.
                        # The slower, heavier mammoth's wake can build higher.
                        intensity *= 1.0 - 0.23 * pursuit
                        top *= 1.0 - 0.18 * pursuit
                start = motion_frame(footfall) + j * (1 if near_lens or not mammoth else 3)
                first = round(screen_frame(start))
                if first >= frame_end:
                    continue
                obj = bpy.data.objects.new(f"Contact plume {index}.{footfall}.{j}",plume if j else prototype.data)
                bpy.context.collection.objects.link(obj)
                obj.visible_shadow = False
                obj.rotation_euler.z = math.radians(90.0 - TRAVEL_YAW - 40.5)+rng.uniform(-0.28,0.28)
                wind = rng.uniform(0.58,1.13)
                burst = rng.uniform(0.66,1.21)
                end = min(round(screen_frame(start + duration)), frame_end)
                for f in sorted(set(range(first,end,3))|{first,end}):
                    age = max(0.0, motion_frame(f) - start) / FPS
                    growth = 1.0+(1.44 if near_lens else 2.32)*age**0.66
                    gust = age*wind
                    if near_lens:
                        wind_lift = 0.20 * smoothstep(0.0, 0.13, age + j/24.0)
                        px = x + 0.09 - 0.09*j + gust*(0.76+0.20*j) + 0.72*wind_lift
                        py = y + 0.21 - 0.05*j + gust*(1.19+0.23*j) + 0.68*wind_lift
                    else:
                        px, py = x + gust*(0.62+0.10*j), y - gust*(0.91-0.10*j)
                        if j:
                            eddy = chase * age * burst * math.sin(3.7*age + 5.6*wind)
                            px += 0.50*eddy
                            py -= 0.26*eddy + 0.24*chase*age
                    roughness = 1.0 + age*(0.48 if j else 0.18)
                    plume_height = top*impact_strength*roughness*(1.0+0.33*side_light)
                    plume_height *= 1.0 + (0.49 if j else -0.08)*wide_trail + (0.48 if j else 0.31)*near_lens
                    plume_height *= 1.0 + (0.30 if j else -0.08) * chase
                    plume_height *= 1.0 + (1.15 if j else 0.40)*pass_wake + 0.15*j*side_light
                    plume_height *= 1.0 - (0.54 if j else 0.37) * approach
                    if mammoth and j:
                        plume_height *= 1.0 + 0.42*wide_trail
                    lift = (0.20 if j else 0.065) + j*(0.26*near_lens+0.34*wide_trail+0.23*chase*burst)
                    cloud_center = stage(px,py,height(px,py)+plume_height*(0.44+0.12*j)+age*lift)
                    airborne_wake = smoothstep(269, 299, look_frame(f))
                    clear_view = smoothstep(267, 294, look_frame(f)) * (0.74 if mammoth else 1.0)
                    near_view = smoothstep(216, 242, look_frame(f)) * (1.0 - smoothstep(268, 295, look_frame(f)))
                    retreat = smoothstep(0.07, 0.46, age) * max(clear_view, 0.57*near_view)
                    cloud_center += direction(*track(-0.86*retreat, 0.26*retreat), -0.14*retreat)
                    settled = wide_trail * smoothstep(0.28, 0.72, age) if mammoth else 0.0
                    drift_x, drift_y = track(0.74*settled, -0.24*settled)
                    cloud_center += direction(drift_x, drift_y, 0.0)
                    spreading = smoothstep(214, 238, look_frame(f)) * (1.0-smoothstep(248, 277, look_frame(f)))
                    separate = 1.0 - (0.29 if mammoth else 0.38) * smoothstep(205, 232, look_frame(f))
                    stretch = 1.0 + (0.33 if mammoth else 0.23)*airborne_wake + 0.53*spreading
                    drift_width = 1.0 + 0.62*spreading + 1.07*pass_wake
                    low_wake = 1.0 - (0.19 if j else 0.05) * airborne_wake
                    footprint_width = width * (0.64 if near_lens else 1.0)
                    if j:
                        # The low cloud stays around the runners' legs during
                        # the orbit, leaving the ridge visible above the wake.
                        compression = 0.25*smoothstep(219, 237, look_frame(f))*(1.0-smoothstep(252, 274, look_frame(f)))
                        plume_extent = 1.82 * plume_height * low_wake * (0.89 + 0.25*burst)
                        plume_extent *= 1.0 - 0.32*clear_view
                        chase_rise = smoothstep(222, 242, look_frame(f)) * (1.0 - smoothstep(252, 270, look_frame(f)))
                        plume_extent *= 1.0 + (0.49 if mammoth else 0.64)*chase_rise
                        cloud_center.z += (0.18 if mammoth else 0.16)*chase_rise
                        plume_extent *= 1.0 - 0.24*chase_rise if not mammoth else 1.0
                        if near_lens:
                            plume_extent *= 0.85
                        elif mammoth:
                            plume_extent *= 0.73 + 0.27 * smoothstep(scene_frame(219), scene_frame(246), f)
                        plume_width = footprint_width
                        if not mammoth:
                            rising = smoothstep(207, 239, look_frame(f))
                            plume_extent *= 1.0 + 0.62*rising + 0.39*wide_trail
                            cloud_center.z += 0.045 + 0.17*rising + 0.11*wide_trail - 0.18*lead_in_wide
                            drift = smoothstep(0.0, 0.25, age)
                            trail_x, trail_y = track(drift*(0.38*rising+0.26*wide_trail), -0.11*rising*drift)
                            cloud_center += direction(trail_x, trail_y, 0.0)
                            plume_width *= 1.0 - 0.19*rising
                        cloud_center.z -= 0.5*plume_extent*compression
                        place_volume(obj,mid,bounds,cloud_center,
                                     ((2.58+(0.52 if mammoth else 1.04)*wide_trail+0.49*side_light)*plume_width*growth*impact_strength*stretch*separate,
                                      (1.71-0.21*wide_trail)*plume_width*growth*burst*drift_width,
                                      plume_extent*(1.0-compression)))
                    else:
                        obj.location = cloud_center
                        obj.scale = (footprint_width*growth*impact_strength*(1.72+0.43*wide_trail+0.39*side_light)*stretch*separate,
                                     footprint_width*growth*burst*(1.0+0.15*wide_trail)*drift_width,plume_height*low_wake)
                    alpha = (0.45+0.55*smoothstep(0,0.16,age)) * (1.0-smoothstep(0.34,duration/24.0,age))
                    young = smoothstep(0.0, 0.10, age) * (1.0 - smoothstep(0.22, 0.43, age))
                    alpha *= 1.0 + 0.33 * young * smoothstep(211, 238, look_frame(f))
                    alpha *= 1.0 - (0.24 if mammoth else 0.08) * airborne_wake
                    alpha *= 1.0 - (0.50 if j else 0.28) * clear_view
                    alpha *= 1.0 - (0.31 if j else 0.16) * near_view
                    alpha *= 1.0 - 0.62*settled
                    if mammoth and j:
                        alpha *= (1.0 + 0.36*pass_wake + 0.40*side_light) * (1.0 - 0.31*wide_trail)
                    elif j:
                        alpha *= (1.0 + 0.52*chase + 0.46*wide_trail) * (1.0 - 0.51*lead_in_wide)
                    if mammoth and not near_lens:
                        # As the camera comes out from below the body, keep
                        # the thinner wakes separate between the steps.
                        motion = motion_frame(f)
                        clearing = smoothstep(333.0, 343.0, motion) * (1.0 - smoothstep(356.0, 364.0, motion))
                        alpha *= 1.0 - (0.74 if j else 0.51) * clearing
                        alpha *= 1.0 - (0.51 if j else 0.38) * _mammoth_dust_fade(f)
                    if near_lens:
                        # The initial burst is lit through a shallow layer at the sole.
                        # The rising VDB follows that impact and dissipates in the wake.
                        toe_burst = (0.73 if j == 0 else 0.21) * (1.0-smoothstep(0.025,0.21,age))
                        alpha = alpha * (1.0 + 0.65*(1.0-smoothstep(0.10,0.38,age))) + toe_burst
                        alpha *= 1.0 - (0.51 if j else 0.34) * smoothstep(0.03, 0.16, age)
                        alpha *= smoothstep(-0.10, 0.85, age * FPS + j)
                        # Let the flattened stems and clasts read through the wake.
                        dispersal = smoothstep(0.8, 3.8, f - footfall)
                        alpha *= 1.0 - (0.63 if j else 0.69) * dispersal
                    alpha *= 1.0-smoothstep(217,234,look_frame(f))
                    obj.color = (1.0,1.0,1.0,alpha*intensity*impact_strength*underfoot)
                    for channel in ("location","scale","color"):
                        obj.keyframe_insert(channel,frame=f)
                if first <= scene_frame(234):
                    render_window(obj,first,min(end, round(scene_frame(234))))
                else:
                    obj.hide_render = True
    if near_hoof is not None:
        _initial_dust_burst(near_hoof, prototype)
    _grounded_wakes(events, prototype, frame_end, _rising_dust(previs_root, hoof_eddy=True))
    bpy.data.objects.remove(prototype,do_unlink=True)


def _airborne_grit(events, frame_end, near_hoof):
    # This low-poly earth clod was modeled and checked for watertightness in Forma.
    rng = random.Random(192)
    material, tree, bsdf = pbr("Ochre earth thrown from hoof and boot strikes")
    coords = tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    grains = noise_texture(tree, coords, 10.3, 3.5, 0.73).outputs["Fac"]
    minerals = ramp_texture(tree, grains, (
        (0.20, (0.081, 0.043, 0.019)), (0.49, (0.179, 0.105, 0.042)), (0.79, (0.34, 0.211, 0.098)),
    ))
    tree.links.new(minerals, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.89
    chipped = tree.nodes.new("ShaderNodeBump")
    chipped.inputs["Distance"].default_value = 0.0028
    chipped.inputs["Strength"].default_value = 0.46
    tree.links.new(grains, chipped.inputs["Height"])
    tree.links.new(chipped.outputs[0], bsdf.inputs["Normal"])
    prototype = mesh_object("Chipped dry earth",
        ((-0.66, -0.34, 0.0), (-0.54, -0.32, 0.41), (-0.5253, 0.1275, 0.41), (-0.4967, 0.0973, 0.0),
         (-0.299, 0.1502, 0.82), (-0.29, -0.13, 0.82), (-0.2584, 0.4034, 0.41), (-0.2471, 0.4026, 0.0),
         (-0.2425, -0.5488, 0.0), (-0.1088, -0.4196, 0.41), (-0.0936, -0.265, 0.82), (-0.0868, 0.3117,
         0.82), (0.1501, 0.5138, 0.41), (0.1611, 0.339, 0.82), (0.1729, -0.1778, 0.82), (0.2104,
         -0.5079, 0.0), (0.2189, 0.3767, 0.0), (0.3252, -0.3095, 0.41), (0.3873, -0.048, 0.82),
         (0.4195, 0.2302, 0.82), (0.5404, -0.2698, 0.0), (0.5479, 0.3083, 0.41), (0.5996, 0.1419, 0.0),
         (0.6089, -0.0504, 0.41)),
        ((0, 1, 3), (0, 8, 1), (0, 3, 20), (0, 20, 8), (1, 2, 3), (1, 5, 2), (1, 9, 5), (1, 8, 9), (2,
         6, 3), (2, 5, 4), (2, 4, 6), (3, 6, 7), (3, 7, 20), (4, 5, 14), (4, 11, 6), (4, 14, 11), (5,
         9, 10), (5, 10, 14), (6, 12, 7), (6, 11, 12), (7, 12, 16), (7, 16, 20), (8, 15, 9), (8, 20,
         15), (9, 14, 10), (9, 17, 14), (9, 15, 17), (11, 13, 12), (11, 14, 13), (12, 13, 21), (12, 21,
         16), (13, 14, 19), (13, 19, 21), (14, 17, 18), (14, 18, 19), (15, 20, 17), (16, 22, 20), (16,
         21, 22), (17, 23, 18), (17, 20, 23), (18, 23, 19), (19, 23, 21), (20, 22, 23), (21, 23, 22)),
        material)
    # The close bounce light brings out the toe texture. Keep the grit
    # matte and darker so it reads as earth against that light.
    close_mesh = prototype.data.copy()
    close_material = material.copy()
    close_material.name = "Matte ochre pebbles at the close footprint"
    close_tree = close_material.node_tree
    rock_surface = close_tree.nodes[bsdf.name].inputs
    rock_surface["Specular IOR Level"].default_value = 0.08
    # Give the backlit fragments a diffuse bounce floor so the smaller grains
    # stay readable against the darker grass and soil.
    rock_ramp = close_tree.nodes[minerals.node.name]
    fragment = close_tree.nodes.new("ShaderNodeObjectInfo").outputs["Random"]
    stone_color = ramp_texture(close_tree, fragment, (
        (0.02, (0.65, 0.53, 0.45)),
        (0.34, (0.92, 0.73, 0.53)),
        (0.64, (1.00, 0.94, 0.78)),
        (0.98, (0.84, 0.98, 1.00)),
    ))
    ochre = mix_colors(close_tree, "MULTIPLY", 1.0, rock_ramp.outputs["Color"], stone_color)
    close_tree.links.new(ochre, rock_surface["Base Color"])
    close_tree.links.new(ochre, rock_surface["Emission Color"])
    normal = close_tree.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
    bounce = vector_node(close_tree, "DOT_PRODUCT", normal, direction(-0.32, -0.63, 0.70))
    bounce = math_node(close_tree, "MULTIPLY", map_texture(close_tree, bounce, -0.62, 0.88), 0.72)
    close_tree.links.new(math_node(close_tree, "ADD", bounce, 0.25), rock_surface["Emission Strength"])
    close_material.cycles.emission_sampling = "NONE"
    for band in rock_ramp.color_ramp.elements:
        r, g, b, alpha = band.color
        band.color = (0.69 * r, 0.64 * g, 0.58 * b, alpha)
    close_mesh.materials[0] = close_material
    pebble_rng = random.Random(4219)
    for index,impacts in enumerate(events):
        for impact,x,y in impacts:
            mammoth = index == 0
            if index and impact < scene_frame(205):
                continue
            fragments = 28 if mammoth else 14
            near_lens = mammoth and _same_impact((impact, x, y), near_hoof)
            if near_lens:
                fragments = 148
            extra = 88 if near_lens else 0
            for chunk in range(fragments + extra):
                pebble = chunk >= fragments
                randomizer = pebble_rng if pebble else rng
                mesh = close_mesh if near_lens else prototype.data
                obj = bpy.data.objects.new(f"Earth clast {index}.{impact}.{chunk}", mesh)
                bpy.context.collection.objects.link(obj)
                xx,yy = x+randomizer.uniform(-0.27,0.27),y+randomizer.uniform(-0.26,0.26)
                vx,vy,vz = randomizer.uniform(-0.7,1.51),randomizer.uniform(-2.25,-0.45),randomizer.uniform(0.79,2.25)
                if near_lens and not pebble:
                    if randomizer.random() < 0.68:
                        xx += randomizer.uniform(0.27,0.48)
                        yy -= randomizer.uniform(0.06,0.26)
                        vx += randomizer.uniform(1.03,2.34)
                    vy = 2.42 + 0.89*vy
                    vz *= 1.49
                    if chunk % 3 == 0:
                        vx += 1.05
                        vy -= 1.88
                    if chunk % 9 == 0:
                        vz *= 1.29
                radius = randomizer.uniform(0.004,0.023 if mammoth else 0.017)
                pursuit = smoothstep(210, 234, look_frame(impact))
                vz *= 1.0 + 0.40*pursuit
                radius *= 1.0 - 0.28*pursuit
                late_particles = smoothstep(214, 244, look_frame(impact))
                vz *= 1.0 + (0.32 if mammoth else 0.10)*late_particles
                radius *= 1.0 + (0.97 if mammoth else 0.39)*late_particles
                if near_lens:
                    rank = ((chunk * 673) % 31) / 30
                    radius *= 0.40 + 1.56 * rank**2.5
                exposed_clod = near_lens and not pebble and chunk % 5 == 0
                if exposed_clod:
                    xx, yy = x - 0.23 + 0.026 * (chunk % 19), y - 0.35 - 0.015 * (chunk % 7)
                    vx, vy, vz = vx * 0.52, -1.7 - 0.28 * (chunk % 9), 1.05 + 0.18 * (chunk % 10)
                    radius = max(radius, 0.011 + 0.0014 * (chunk % 8))
                if pebble:
                    # Spread a low, staggered fan in front of the footprint.
                    # Most pieces are small enough that the pressed grass stays legible.
                    xx, yy = x + randomizer.uniform(-0.38, 0.34), y - randomizer.uniform(0.25, 0.52)
                    vx, vy, vz = randomizer.uniform(-1.50, 2.04), -randomizer.uniform(1.3, 2.75), randomizer.uniform(1.42, 2.29)
                    radius = randomizer.uniform(0.014, 0.030 if chunk % 4 == 0 else 0.022)
                obj.scale = (radius,radius*randomizer.uniform(0.65,1.19),radius*randomizer.uniform(0.48,0.99))
                if near_lens:
                    launch = impact + randomizer.uniform(0.0, 1.9 if pebble else 1.8)
                    if exposed_clod:
                        launch = impact + 0.42 * (chunk % 3)
                    first, stop = math.ceil(launch), round(launch + 24)
                else:
                    launch = motion_frame(impact)
                    first, stop = math.ceil(screen_frame(launch) - 1e-6), round(screen_frame(launch + 11))
                first = min(frame_end, first)
                last = first
                for f in range(first, min(frame_end, stop) + 1):
                    t = f + 0.32 if near_lens else motion_frame(f)
                    elapsed = max(0.0, t - launch) / FPS
                    z = (0.038 if near_lens else 0.017)+vz*elapsed-4.9*elapsed**2
                    if z <= 0.0:
                        break
                    px,py = xx+vx*elapsed,yy+vy*elapsed
                    obj.location = stage(px,py,height(px,py)+z)
                    obj.rotation_euler = (9*elapsed+chunk,11*elapsed,6*elapsed)
                    obj.keyframe_insert("location",frame=f)
                    obj.keyframe_insert("rotation_euler",frame=f)
                    last = f
                render_window(obj, first, last)
    bpy.data.objects.remove(prototype,do_unlink=True)


def _torn_straw(impact, frame_end):
    if impact is None:
        return
    start, x, y = impact
    material, tree, blade = pbr("Bent seed stems • dry gold and green")
    blade.inputs["Base Color"].default_value = (0.19, 0.128, 0.033, 1.0)
    blade.inputs["Roughness"].default_value = 0.68
    blade.inputs["Sheen Weight"].default_value = 0.12
    # Thin faces pick up transmitted light when the sun is behind the stem.
    diffuse = tree.nodes.new("ShaderNodeBsdfTranslucent")
    diffuse.inputs["Color"].default_value = (0.34, 0.22, 0.067, 1.0)
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.38
    tree.links.new(blade.outputs[0], mix.inputs[1])
    tree.links.new(diffuse.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs["Surface"])
    profile = mesh_object("Torn blades from the strike", (
        (-0.0018, 0, 0), (0.0018, 0, 0), (-0.0027, 0.006, 0.037),
        (0.0027, 0.006, 0.036), (-0.0014, 0.030, 0.079), (0.0014, 0.030, 0.079),
        (0.000, 0.062, 0.113),
    ), ((0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)), material)
    rng = random.Random(2347)
    for member in range(58):
        leaf = bpy.data.objects.new(f"Straw lifted by the hoof {member:02d}", profile.data)
        bpy.context.collection.objects.link(leaf)
        near_x = x + rng.uniform(0.38, 0.65)
        near_y = y + rng.uniform(-0.12, 0.17)
        velocity = Vector((rng.uniform(0.46, 1.82), rng.uniform(0.37, 1.94), rng.uniform(0.92, 2.38)))
        if member % 4 == 0:
            # A few pale blades lift into the opening between the legs.
            near_x = x - 0.24 + 0.034 * (member % 13)
            near_y = y - 0.37 - 0.011 * (member % 11)
            velocity.x *= 0.55
            velocity.y = -1.37 - 0.09 * (member % 14)
            velocity.z *= 1.34
        amount = rng.uniform(0.52, 1.44)
        leaf.scale = (amount, amount, amount)
        initial_angle = rng.uniform(-1.5, 1.5)
        blade_height = rng.uniform(0.092, 0.22)
        launch = start + rng.uniform(0.0, 1.8)
        first = math.ceil(launch)
        final = first
        for frame in range(first, min(round(launch + 21), frame_end) + 1):
            elapsed = max(0.0, frame - launch) / FPS
            lift = blade_height + velocity.z * elapsed - 3.4 * elapsed**2
            if lift <= 0.0:
                break
            lx, ly = near_x + velocity.x * elapsed, near_y + velocity.y * elapsed
            leaf.location = stage(lx, ly, height(lx, ly) + lift)
            leaf.rotation_euler = (initial_angle + 8.2 * elapsed, 7.1 * elapsed, member + 5.0 * elapsed)
            leaf.keyframe_insert("location", frame=frame)
            leaf.keyframe_insert("rotation_euler", frame=frame)
            final = frame
        render_window(leaf, first, final)
    bpy.data.objects.remove(profile, do_unlink=True)


def build_performers(scene, tripo_dir, previs_root):
    mammoth = _import_runner("mammoth", "Woolly Mammoth", tripo_dir, previs_root)
    scene.frame_set(0)
    _size_actor(mammoth, 3.75)
    mammoth["lit_meshes"] = [*mammoth["meshes"], _guard_hair(mammoth)]
    for obj in mammoth["lit_meshes"]:
        render_window(obj, round(screen_frame(TREMOR_START - 24)))
    gait_impacts = animate_mammoth(scene, mammoth, _positions, _running_direction)
    near_hoof = next(impact for impact in gait_impacts if impact[0] == round(screen_frame(FIRST_STRIKE)))
    mammoth["footfalls"] = gait_impacts
    mammoth["near_hoof"] = near_hoof
    # Approaching feet drive the camera while they are still behind it. The
    # visible wake starts when the front hoof enters the grass in the shot.
    events = [[impact for impact in gait_impacts if impact[0] >= near_hoof[0]]]
    actors = [mammoth]
    specification = (
        ("hunter_a", "Hunter A", 1.78, 1.26, 0.0, 14.0, 10.0),
        ("hunter_b", "Hunter B", 1.74, 1.30, 6.0, 11.0, 12.5),
        ("hunter_c", "Hunter C", 1.85, 1.28, 12.5, 10.5, 13.0),
    )
    for index, ((key, name, stature, tempo, phase, lean, torso), (trail, lane)) in enumerate(
        zip(specification, PURSUIT_LAYOUT), start=1,
    ):
        asset = _import_runner(key, name, tripo_dir, previs_root)
        scene.frame_set(0)
        _size_actor(asset, stature)
        period = _set_cycle(asset["armature"], tempo, phase, lean)
        spear = build_clean_prehistoric_spear(length=2.08 if index == 3 else 2.19, tripo_dir=tripo_dir)
        bpy.context.view_layer.update()
        _lean_into_pursuit(asset["armature"], torso, end_relief=3.4 if index == 3 else 0.0)
        spear["grip_bone"] = "L_Hand" if index == 3 else "R_Hand"
        _hunter_finish(asset, index)
        fur = _loose_fibres(asset, index)
        foot = _ground_hunter(scene, asset, trail, lane, period, spear, mammoth["root"])
        events.append(_hunter_footfalls(foot))
        asset["lit_meshes"] = [*asset["meshes"], *spear["meshes"]]
        if fur is not None:
            asset["lit_meshes"].append(fur)
        for obj in asset["lit_meshes"]:
            render_window(obj, round(screen_frame(MAMMOTH_CLEAR - 20)))
        actors.append(asset)
    print("[S02 DUST] Footfalls:", [len(v) for v in events], flush=True)
    print("[S02 STOMP] Near contact:", near_hoof, flush=True)
    _dust_wake(events, scene.frame_end, previs_root, near_hoof)
    _airborne_grit(events, scene.frame_end, near_hoof)
    _torn_straw(near_hoof, scene.frame_end)
    return actors
