"""A four-beat, ground-locked gait for the existing anatomical Tripo rig."""

import math
from functools import lru_cache

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

from .s02_terrain import ORIGIN, STAGE_ROTATION, direction, height, smoothstep, stage
from .s02_timing import TREMOR_START, motion_frame, screen_frame


FIRST_STRIKE = 322
STRIDE = 30.0
SUPPORT = 0.54
_LEGS = ((1, "Left"), (0, "Left"), (1, "Right"), (0, "Right"))
_VERTICAL = Vector((0.0, 0.0, 1.0))


def gait_phase(motion):
    """Shorten the stride as the mammoth leaves the close footprint."""
    t = min(1.0, max(0.0, (motion - 331.0) / 9.0))
    advance = 9.0 * (t**3 - 0.5*t**4) + max(0.0, motion - 340.0)
    return motion + 0.24 * advance


def limb_phase(phase, leg):
    step = (phase - FIRST_STRIKE - (leg - 3) * STRIDE / 4.0) % STRIDE
    return 0.0 if STRIDE - step < 1e-8 else step


@lru_cache(maxsize=2048)
def _motion_at_phase(phase):
    if phase <= 331.0:
        return phase
    if phase >= 341.08:
        return 340.0 + (phase - 341.08) / 1.24
    start, end = 331.0, 340.0
    for _ in range(22):
        middle = (start + end) * 0.5
        if gait_phase(middle) < phase:
            start = middle
        else:
            end = middle
    return (start + end) * 0.5


def _soles(asset, legs):
    points = []
    for obj in asset["meshes"]:
        xyz = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", xyz)
        transform = np.asarray(obj.matrix_world)
        points.append(xyz.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3])
    points = np.concatenate(points)
    arm = asset["armature"]
    soles = []
    for bones in legs:
        toe = arm.matrix_world @ bones[3].bone.head_local
        region = points[(np.linalg.norm(points[:, :2] - np.asarray(toe.xy), axis=1) < 0.43)
                        & (points[:, 2] < toe.z + 0.02)]
        bottom = np.quantile(region[:, 2], 0.06)
        sole = np.median(region[region[:, 2] < bottom + 0.032], axis=0)
        sole[2] = bottom
        soles.append(Vector(sole))
    return soles


def _leg_rotation(bone, parent_shift, rest_head, rest_child, child, head):
    bend = (rest_child - rest_head).rotation_difference(child - head)
    rest_rotation = (parent_shift @ bone.bone.matrix_local).to_quaternion()
    return Matrix.LocRotScale(head, bend @ rest_rotation, None)


def _key_leg(bones, ankle, ankle_rotation, parent_shift, frame, scapula, load_angle):
    upper, lower, foot, _ = bones
    hip, knee_rest, ankle_rest = (parent_shift @ bone.bone.head_local for bone in bones[:3])
    first = (knee_rest - hip).length
    second = (ankle_rest - knee_rest).length
    # The front shoulder glides slightly underneath the hide when the
    # low stride would otherwise leave the loaded elbow deeply crouched.
    if scapula.length_squared > 0.0:
        axis = scapula.normalized()
        separation = hip - ankle
        reach_for_load = math.sqrt(first**2 + second**2 - 2.0 * first * second * math.cos(load_angle))
        height_need = reach_for_load**2 - separation.length_squared
        if height_need > 0.0:
            along = separation.dot(axis)
            shift = axis * min(scapula.length, math.sqrt(along**2 + height_need) - along)
            hip += shift
            knee_rest += shift
            ankle_rest += shift
    reach = ankle - hip
    axis = reach.normalized()
    length = max(abs(first - second) + 0.0005, min(reach.length, first + second - 0.0005))
    # Project the rig's original bend into the new leg plane. The foreleg
    # hinge faces back and the hind hock faces forward through the swing.
    original_axis = (ankle_rest - hip).normalized()
    bend = knee_rest - hip - original_axis * (knee_rest - hip).dot(original_axis)
    bend = (bend - axis * bend.dot(axis)).normalized()
    along = (first * first - second * second + length * length) / (2.0 * length)
    knee = hip + axis * along + bend * math.sqrt(max(0.0, first * first - along * along))
    ankle = hip + axis * length
    poses = (
        _leg_rotation(upper, parent_shift, hip, knee_rest, knee, hip),
        _leg_rotation(lower, parent_shift, knee_rest, ankle_rest, ankle, knee),
        Matrix.LocRotScale(ankle, ankle_rotation @ foot.bone.matrix_local.to_quaternion(), None),
    )
    parent_pose = parent_shift @ upper.parent.bone.matrix_local
    for bone, pose in zip(bones, poses):
        basis = bone.bone.convert_local_to_pose(
            pose, bone.bone.matrix_local, parent_matrix=parent_pose,
            parent_matrix_local=bone.parent.bone.matrix_local, invert=True,
        )
        _key_rotation(bone, basis.to_quaternion(), frame)
        if bone is upper:
            bone.location = basis.translation
            bone.keyframe_insert("location", frame=frame)
        parent_pose = pose
    return max(0.0, reach.length - length)


def _key_rotation(bone, rotation, frame):
    if bone.rotation_mode != "QUATERNION":
        bone.rotation_mode = "QUATERNION"
    rotation.make_compatible(bone.rotation_quaternion)
    bone.rotation_quaternion = rotation
    bone.keyframe_insert("rotation_quaternion", frame=frame)


def _load_at(phase):
    """Compress after touch-down, then rebound through the loaded step."""
    return smoothstep(0.0, 2.35, phase) * (1.0 - smoothstep(3.15, 9.35, phase))


def _settled_load(phase, foreleg=False):
    if foreleg:
        # The shoulder gives over a broader part of the stance than the hip.
        return smoothstep(0.25, 5.8, phase) * (1.0 - smoothstep(5.8, 12.7, phase))
    return smoothstep(0.0, 4.0, phase) * (1.0 - smoothstep(4.0, 11.5, phase))


def _reach_drops(arm_world, legs, shifts, targets):
    drops = []
    for bones, shift, (target, _) in zip(legs, shifts, targets, strict=True):
        shifted_world = arm_world @ shift
        hip, knee, ankle = (shifted_world @ bone.bone.head_local for bone in bones[:3])
        limit = (knee - hip).length + (ankle - knee).length - 0.018
        horizontal = (target.xy - hip.xy).length
        drops.append(hip.z - target.z - math.sqrt(max(0.0, limit * limit - horizontal * horizontal)))
    return drops


def animate_mammoth(scene, asset, position_at, heading_at):
    arm, root = (asset[key] for key in ("armature", "root"))
    assert arm.parent is root
    arm.animation_data_clear()
    for bone in arm.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    legs = [tuple(arm.pose.bones[f"tripo::{part}_{side}_Limb_{i}"] for i in range(4))
            for part, side in _LEGS]
    chest = arm.pose.bones["tripo::Spine_3"]
    head = arm.pose.bones["tripo::Head_0"]
    shoulder_rest = arm.pose.bones["tripo::Spine_4"].bone.matrix_local
    head_front = head.bone.matrix_local.inverted() @ arm.pose.bones["tripo::Head_1"].bone.matrix_local
    chest_rest = chest.bone.matrix_local
    chest_inverse = chest_rest.inverted()
    chest_world = arm.matrix_world @ chest_rest
    chest_axes = chest_world.to_quaternion().inverted()
    chest_slide = chest_world.to_3x3().inverted() @ _VERTICAL
    head_world = arm.matrix_world @ head.bone.matrix_local
    head_axes = head_world.to_quaternion().inverted()
    chest_rotates_leg = [chest.name in {p.name for p in bones[0].parent_recursive} for bones in legs]
    unchanged = Matrix.Identity(4)
    soles = _soles(asset, legs)
    offsets = [sole - arm.matrix_world @ bones[2].bone.head_local for sole, bones in zip(soles, legs)]
    # Centre each support interval under its shoulder or hip. The mesh's
    # rest pose has one forefoot set farther forward than the other.
    sole_offsets = [Vector(((arm.matrix_world @ bones[0].bone.head_local).x,
                            sole.y, 0.0)) for sole, bones in zip(soles, legs)]
    arm_offset = arm.matrix_parent_inverse @ arm.matrix_basis
    arm_axis = arm_offset.to_quaternion()
    inv_stage = STAGE_ROTATION.inverted()
    first_motion = TREMOR_START - 24
    first_frame = round(screen_frame(first_motion))
    longest_miss = 0.0
    impacts = []
    planted_counts = []

    def heading(frame):
        forward = direction(*heading_at(frame))
        return math.atan2(forward.y, forward.x)

    def placed_sole(leg, impact):
        mid_support = screen_frame(_motion_at_phase(impact + STRIDE * SUPPORT / 2.0))
        x, y = position_at(mid_support)
        offset = inv_stage @ (Quaternion(_VERTICAL, heading(mid_support)) @ sole_offsets[leg])
        x += offset.x
        y += offset.y
        return stage(x, y, height(x, y) + 0.006)

    for leg in range(len(legs)):
        initial = FIRST_STRIKE + (leg - 3) * STRIDE / 4.0
        impact = initial + math.ceil((first_motion - initial) / STRIDE) * STRIDE
        while screen_frame(_motion_at_phase(impact)) <= scene.frame_end:
            local = inv_stage @ (placed_sole(leg, impact) - ORIGIN)
            contact = screen_frame(_motion_at_phase(impact))
            frame = round(contact) if impact <= FIRST_STRIKE else math.ceil(contact - 1e-7)
            impacts.append((frame, local.x, local.y))
            impact += STRIDE

    frames = range(first_frame, scene.frame_end + 1)
    poses = {}
    for frame in frames:
        motion = motion_frame(frame)
        phase = gait_phase(motion)
        seconds = (phase - FIRST_STRIKE) / STRIDE
        x, y = position_at(frame)
        yaw = heading(frame)
        yaw_rotation = Quaternion(_VERTICAL, yaw)
        sway = math.sin(seconds * math.tau)
        phases = [limb_phase(phase, leg) for leg in range(4)]
        extension = smoothstep(329.0, 345.0, motion)
        load = [(1.0 - extension) * _load_at(at) + extension * _settled_load(at, foreleg=i in (1, 3))
                for i, at in enumerate(phases)]
        hind, fore = load[0] + load[2], load[1] + load[3]
        leftward = sum(load[leg] * math.copysign(1.0, sole.y) for leg, sole in enumerate(soles))
        weight = smoothstep(TREMOR_START, TREMOR_START + 18, motion)
        bob = (-0.010 + 0.008 * extension) * math.cos(seconds * math.tau * 2.0)
        bob -= 0.006 * (1.0 - extension) * math.cos(seconds * math.tau * 4.0)
        bob += weight * (-(0.030 - 0.022 * extension) * fore - (0.024 - 0.005 * extension) * hind)
        roll = (0.017 - 0.004 * extension) * sway - (0.038 - 0.022 * extension) * weight * leftward
        pitch = (0.012 - 0.009 * extension) * math.cos(seconds * math.tau)
        pitch += weight * ((0.042 - 0.034 * extension) * fore - (0.029 - 0.024 * extension) * hind)
        rotation = Euler((roll, pitch, yaw))
        # As the stride opens across the clearing, the supporting legs extend
        # under the body. The reach check below keeps every loaded sole planted.
        rise = smoothstep(323.8, 348.8, motion)
        pos = stage(x, y, height(x, y) - 0.365 + 0.455 * rise + bob)
        pos += yaw_rotation @ Vector((weight * (0.035 * hind - 0.026 * fore),
                                      0.041 * sway + 0.053 * weight * leftward, 0.0))
        chest_rotation = (
            Quaternion(chest_axes @ Vector((0, 1, 0)), weight * ((0.050 - 0.035 * extension) * fore - (0.029 - 0.022 * extension) * hind))
            @ Quaternion(chest_axes @ Vector((1, 0, 0)), -(0.019 - 0.010 * extension) * weight * leftward)
        )
        reach_forward = smoothstep(326.0, 332.5, motion) * (1.0 - smoothstep(341.0, 351.0, motion))
        chest_location = chest_slide * (0.095 * reach_forward + extension * (0.017 - 0.034 * weight * fore))
        chest_shift = chest_rest @ Matrix.LocRotScale(chest_location, chest_rotation, None) @ chest_inverse
        leg_shifts = [chest_shift if follows_chest else unchanged for follows_chest in chest_rotates_leg]
        targets = []
        planted = 0
        for leg, (time_in_cycle, offset) in enumerate(zip(phases, offsets, strict=True)):
            contact = phase - time_in_cycle
            sole = placed_sole(leg, contact)
            stride_yaw = heading(screen_frame(_motion_at_phase(contact + STRIDE * SUPPORT / 2.0)))
            toe = 0.0
            if time_in_cycle > STRIDE * SUPPORT:
                swing = (time_in_cycle / STRIDE - SUPPORT) / (1.0 - SUPPORT)
                progress = swing ** 2 * (3.0 - 2.0 * swing)
                progress += 0.14 * math.sin(math.tau * swing) * math.sin(math.pi * swing) ** 2
                sole = sole.lerp(placed_sole(leg, contact + STRIDE), progress)
                # Lift the unloaded foot by flexing its joints; the sole
                # levels gradually before the next weight-bearing step.
                arch = swing + 0.075 * math.sin(math.pi * swing)
                sole.z += (0.43 if leg in (1, 3) else 0.35) * math.sin(math.pi * arch) ** 1.55
                next_yaw = heading(screen_frame(_motion_at_phase(contact + STRIDE * (1.0 + SUPPORT / 2.0))))
                stride_yaw += (next_yaw - stride_yaw) * progress
                toe = -0.25 * math.sin(math.tau * swing)
            else:
                planted += 1
            foot_rotation = Quaternion(_VERTICAL, stride_yaw) @ Quaternion((0.0, 1.0, 0.0), toe)
            targets.append((sole - foot_rotation @ offset, foot_rotation))
        planted_counts.append(planted)

        # Lower the trunk over an extending support leg before solving it.
        # This preserves bone lengths and keeps the foot locked to its patch.
        arm_world = Matrix.LocRotScale(pos, rotation, root.scale) @ arm_offset
        drop = max(0.0, *_reach_drops(arm_world, legs, leg_shifts, targets))
        poses[frame] = (pos, rotation, arm_world, targets, drop, leg_shifts, chest_rotation, weight, extension, chest_shift, chest_location)

    neck = {}
    # Keep a whole stride within the reachable envelope before adding the
    # small load transfers. A single overextended leg must not drop the body.
    envelope = {}
    for frame in frames:
        envelope[frame] = max(poses[nearby][4]
                              for nearby in range(max(frames.start, frame - 15), min(frames.stop, frame + 16)))
    for frame in frames:
        pos, rotation, arm_world, _, constraint, _, _, _, extension, chest_shift, _ = poses[frame]
        transient = max(poses[nearby][4] * (0.5 + 0.5 * math.cos((nearby - frame) * math.pi / 6))
                        for nearby in range(max(frames.start, frame - 5), min(frames.stop, frame + 6)))
        window = [envelope[max(frames.start, min(frames.stop - 1, frame + i))] for i in range(-8, 9)]
        gentle = sum(window) / len(window)
        drop = max(constraint, (1.0 - extension) * transient + extension * gentle)
        pos.z -= drop
        arm_world.translation -= _VERTICAL * drop
        chest_pose = arm_world @ chest_shift
        matrix = chest_pose @ head.bone.matrix_local
        neutral = Matrix.LocRotScale(pos, Euler((0.0, 0.0, rotation.z)), root.scale) @ arm_offset @ head.bone.matrix_local
        x, y = position_at(frame)
        terrain = stage(x, y, height(x, y)).z
        shoulder = (chest_pose @ shoulder_rest).translation.z - terrain
        neutral_front = (neutral @ head_front).translation.z - terrain
        neck[frame] = matrix, neutral, shoulder, neutral_front, terrain

    for frame in frames:
        pos, rotation, arm_world, targets, _, shifts, chest_rotation, weight, extension, _, chest_location = poses[frame]
        root.location, root.rotation_euler = pos, rotation
        root.keyframe_insert("location", frame=frame)
        root.keyframe_insert("rotation_euler", frame=frame)
        to_arm = arm_world.inverted()
        _key_rotation(chest, chest_rotation, frame)
        chest.location = chest_location
        chest.keyframe_insert("location", frame=frame)
        motion = motion_frame(frame)
        phase = gait_phase(motion)
        brace = smoothstep(329.0, 333.0, motion) * (1.0 - smoothstep(343.0, 348.0, motion))
        for index, (bones, shift, (target, foot_rotation)) in enumerate(zip(legs, shifts, targets, strict=True)):
            orient = to_arm.to_quaternion() @ foot_rotation @ arm_axis
            at = limb_phase(phase, index)
            contact = smoothstep(0.0, 2.1, at) * (1.0 - smoothstep(13.2, STRIDE * SUPPORT, at))
            slide = 0.115 * brace * contact if index in (1, 3) else 0.0
            scapula = to_arm.to_3x3() @ (_VERTICAL * slide)
            load_angle = math.radians(120.0 - 3.2 * _settled_load(at) + 7.0 * smoothstep(5.6, 15.5, at))
            longest_miss = max(longest_miss, _key_leg(bones, to_arm @ target, orient, shift, frame, scapula, load_angle))

        # The neck gives after the shoulder takes the weight. This delay also
        # carries through the lower neck, tusks and trunk as a single mass.
        seconds = (phase - FIRST_STRIKE) / STRIDE
        fore_phases = tuple((phase - FIRST_STRIKE - delay) % STRIDE for delay in (-15.0, 0.0))
        recoil = sum(_load_at((phase - 1.5) % STRIDE) for phase in fore_phases)
        now, neutral, _, _, terrain = neck[frame]
        current = now.to_quaternion()
        initial = Quaternion(head_axes @ Vector((0, 1, 0)), -0.044 * weight * recoil)
        previous = max(frames.start, frame - 2)
        wave = neck[previous]
        # Filter out the moving height of the trail before applying the
        # delayed, smaller displacement to the forehead and tusks.
        sample = [neck[max(frames.start, min(frames.stop - 1, previous + j))] for j in range(-12, 13)]
        center = sum(p[2] for p in sample) / len(sample)
        rest_height = sum(p[3] for p in sample) / len(sample)
        height_goal = terrain + rest_height + 0.46 * (wave[2] - center)
        balance = neutral.to_quaternion().slerp(wave[0].to_quaternion(), 0.34)
        aimed = (current @ initial).slerp(balance, extension)
        relative = current.inverted() @ aimed
        _key_rotation(head, relative, frame)
        head_z = (now @ relative.to_matrix().to_4x4() @ head_front).translation.z
        follow = max(-0.13, min(0.13, height_goal - head_z))
        lag_phase = sum(_settled_load((value - 1.85) % STRIDE) for value in fore_phases)
        head_shift = rotation.to_quaternion() @ Vector((-0.020 * lag_phase, 0.0, 0.0)) + _VERTICAL * follow
        head.location = now.to_3x3().inverted() @ (extension * head_shift)
        head.keyframe_insert("location", frame=frame)
        for i in range(2, 6):
            bone = arm.pose.bones[f"tripo::Head_{i}"]
            lag = seconds * math.tau - i * 0.37
            roll = Quaternion((0.0, 0.0, 1.0), (0.020 + i * 0.016) * math.sin(lag))
            pitch = Quaternion((1.0, 0.0, 0.0), 0.028 * math.sin(lag + 1.1))
            _key_rotation(bone, roll @ pitch, frame)
        _key_rotation(arm.pose.bones["bone_42"], Quaternion((0, 0, 1), 0.12 * math.sin(seconds * math.tau - 0.8)), frame)

    print(f"[S02 GAIT] {min(planted_counts)}–{max(planted_counts)} supporting feet; "
          f"maximum ankle reach error {longest_miss:.5f} in rig units", flush=True)
    assert min(planted_counts) >= 2 and longest_miss * root.scale.x < 0.025
    return tuple(sorted(impacts))
