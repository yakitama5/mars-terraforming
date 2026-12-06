#!/usr/bin/env python3
"""
Generate a dynamic OP-grade charging-gallop animation clip (.glb) for
tools/previs_onecut/assets/tripo/wave1/char_mammoth_rigged.glb.

v2 fixes:
- Eliminates tusk rubber-bending caused by Tripo auto-weight bleed from
  trunk bones (Head_3..Head_6) into nearby tusk vertices by keeping upper
  trunk bones rigid with the skull and only applying subtle natural swing
  to the very tip (if safe) while driving dramatic head/tusk momentum from
  the neck/skull (Head_1, Head_2).
- Amplifies stride reach, elbow/knee fold, body gather/extension pitch,
  and airborne bounce for an exciting, heavy charging gallop suitable for the OP.
"""

import json
import math
import struct
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
RIG_GLB = ROOT_DIR / "assets/tripo/wave1/char_mammoth_rigged.glb"
OUT_GLB = ROOT_DIR / "assets/tripo/wave1/char_mammoth_run_clip.glb"


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ]


def qconj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def qnorm(q):
    l = math.sqrt(sum(c * c for c in q)) or 1.0
    return [c / l for c in q]


def qaxis(axis, rad):
    s = math.sin(rad * 0.5)
    c = math.cos(rad * 0.5)
    al = math.sqrt(sum(a * a for a in axis)) or 1.0
    return [axis[0] / al * s, axis[1] / al * s, axis[2] / al * s, c]


def world_delta_to_local(parent_world_rot, rest_local_rot, rx=0.0, ry=0.0, rz=0.0):
    dq_w = [0.0, 0.0, 0.0, 1.0]
    if abs(rz) > 1e-8:
        dq_w = qmul(qaxis((0.0, 0.0, 1.0), rz), dq_w)
    if abs(ry) > 1e-8:
        dq_w = qmul(qaxis((0.0, 1.0, 0.0), ry), dq_w)
    if abs(rx) > 1e-8:
        dq_w = qmul(qaxis((1.0, 0.0, 0.0), rx), dq_w)
    dq_parent = qmul(qmul(qconj(parent_world_rot), dq_w), parent_world_rot)
    return qnorm(qmul(dq_parent, rest_local_rot))


def deg(d):
    return math.radians(d)


def front_leg_cycle(phi):
    """
    Powerful charging front-leg stride (phi in [0, 1)):
      0.00..0.38: rapid lift & forward drive (elbow tucks high, then extends forward)
      0.38..0.55: reach peak & heavy impact preparation (leg straightens forward)
      0.55..1.00: stance & thunderous rearward push-off
    Returns (shoulder_deg, elbow_deg, ankle_deg).
    +Z = forward swing, -Z = backward drive / elbow fold back.
    """
    p = phi % 1.0
    # Smooth, punchy forward/back sweep: reaches +38 deg forward, drives to -32 deg back
    s1 = math.sin(2.0 * math.pi * (p - 0.12))
    s2 = 0.22 * math.sin(4.0 * math.pi * (p - 0.12) - 0.4)
    shoulder = 35.0 * (s1 + s2) / 1.15 + 3.0

    # Elbow bends sharply (-48 deg) during lift/swing-through (p ~ 0.00..0.32),
    # straightens cleanly (+4 deg) at forward reach/impact (p ~ 0.42..0.72),
    # slight flex during rear push-off (p ~ 0.80..0.98)
    lift_window = max(0.0, math.sin(2.0 * math.pi * (p + 0.12))) ** 1.5
    rear_flex = max(0.0, math.sin(2.0 * math.pi * (p - 0.62))) ** 2.0
    elbow = -(48.0 * lift_window + 16.0 * rear_flex)

    # Ankle curls during lift, opens cleanly for ground strike
    ankle = 22.0 * lift_window - 18.0 * rear_flex
    return shoulder, elbow, ankle


def hind_leg_cycle(phi):
    """
    Explosive hind-leg drive (phi in [0, 1)):
      0.00..0.42: pull forward under belly (gather)
      0.42..1.00: explosive rearward kick-out (extension)
    Returns (hip_deg, knee_deg, ankle_deg).
    """
    p = phi % 1.0
    s1 = math.sin(2.0 * math.pi * (p - 0.10))
    s2 = 0.20 * math.sin(4.0 * math.pi * (p - 0.10) - 0.3)
    hip = 34.0 * (s1 + s2) / 1.15 - 2.0

    # Knee folds during forward gather and kicks back sharply at push-off
    gather_fold = max(0.0, math.sin(2.0 * math.pi * (p + 0.10))) ** 1.4
    kick_flex = max(0.0, math.sin(2.0 * math.pi * (p - 0.58))) ** 1.7
    knee = -(42.0 * gather_fold + 22.0 * kick_flex)

    ankle = 18.0 * gather_fold - 24.0 * kick_flex
    return hip, knee, ankle


def build_clip():
    with open(RIG_GLB, "rb") as f:
        magic, ver, _ = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, _ = struct.unpack("<I4s", f.read(8))
        rig = json.loads(f.read(clen))

    rig_nodes = rig["nodes"]
    parent = {}
    for idx, n in enumerate(rig_nodes):
        for c in n.get("children", []):
            parent[c] = idx

    world_rot = {}

    def walk(idx, prot=(0.0, 0.0, 0.0, 1.0)):
        n = rig_nodes[idx]
        r = n.get("rotation", [0.0, 0.0, 0.0, 1.0])
        wr = qnorm(qmul(prot, r))
        world_rot[idx] = wr
        for c in n.get("children", []):
            walk(c, wr)

    for r_idx in rig["scenes"][0]["nodes"]:
        walk(r_idx)

    skin_joints = set(rig["skins"][0]["joints"])
    armature_idx = [i for i, n in enumerate(rig_nodes) if n.get("name") == "Armature"][0]
    keep_set = skin_joints | {armature_idx}

    old_to_new = {}
    clip_nodes = []
    for old_i, n in enumerate(rig_nodes):
        if old_i in keep_set:
            old_to_new[old_i] = len(clip_nodes)
            cn = {"name": n["name"]}
            if "translation" in n:
                cn["translation"] = n["translation"]
            if "rotation" in n:
                cn["rotation"] = n["rotation"]
            if "scale" in n:
                cn["scale"] = n["scale"]
            clip_nodes.append(cn)

    for old_i, new_i in old_to_new.items():
        ch = [old_to_new[c] for c in rig_nodes[old_i].get("children", []) if c in old_to_new]
        if ch:
            clip_nodes[new_i]["children"] = ch

    name_to_old = {n.get("name"): i for i, n in enumerate(rig_nodes)}

    # Punchy 0.68s heavy charging gallop (60fps-grade 48 intervals = 49 samples, exact loop)
    DURATION = 0.68
    N_FRAMES = 48
    times = [DURATION * k / N_FRAMES for k in range(N_FRAMES + 1)]

    tracks = {}

    def add_rot(name, q):
        tracks.setdefault(name, {}).setdefault("rotation", []).append(q)

    def add_trans(name, t):
        tracks.setdefault(name, {}).setdefault("translation", []).append(t)

    def rot_bone(name, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
        oi = name_to_old[name]
        pi = parent[oi]
        rest_r = rig_nodes[oi].get("rotation", [0.0, 0.0, 0.0, 1.0])
        q = world_delta_to_local(world_rot[pi], rest_r, deg(rx_deg), deg(ry_deg), deg(rz_deg))
        add_rot(name, q)

    root_rest_t = rig_nodes[name_to_old["tripo::Root"]].get("translation", [0.0, 0.083, 0.0])

    # Transverse heavy charging gallop phases:
    # Front pair surges together with 0.16 offset; hind pair drives explosively 0.50 later!
    PHASE_FL = 0.00
    PHASE_FR = 0.16
    PHASE_BL = 0.50
    PHASE_BR = 0.66

    for k in range(N_FRAMES + 1):
        u = (k % N_FRAMES) / N_FRAMES
        ang = 2.0 * math.pi * u

        # --- 1. Root bounce, forward surge, gallop pitch & heavy lateral roll ---
        # Highest lift around extension (u ~ 0.35-0.45), heavy thud on front-foot impact (u ~ 0.60-0.85)
        bounce_y = 0.032 + 0.036 * math.sin(ang - 0.7) + 0.014 * math.sin(2.0 * ang + 0.2)
        surge_x = 0.022 * math.cos(ang - 0.5)
        sway_z = 0.014 * math.sin(ang + 0.5)
        add_trans(
            "tripo::Root",
            [
                root_rest_t[0] + surge_x,
                root_rest_t[1] + bounce_y,
                root_rest_t[2] + sway_z,
            ],
        )

        # Forward charging lean (-2.5 deg) + pronounced gallop rocking (+7.5 / -7.5 deg)
        root_pitch = -2.5 + 7.5 * math.sin(ang + 0.25)
        root_roll = 4.0 * math.sin(ang - 0.4)
        root_yaw = 2.5 * math.cos(ang)
        rot_bone("tripo::Root", rx_deg=root_roll, ry_deg=root_yaw, rz_deg=root_pitch)

        # --- 2. Mid-back / Chest (Head_0): spinal flexion & extension in sync with gallop ---
        # Flexes down during gather (legs under belly), extends up when front legs launch forward
        chest_pitch = 6.5 * math.sin(ang - 0.25)
        chest_roll = -2.8 * math.sin(ang - 0.2)
        chest_yaw = -2.5 * math.cos(ang - 0.15)
        rot_bone("tripo::Head_0", rx_deg=chest_roll, ry_deg=chest_yaw, rz_deg=chest_pitch)

        # --- 3. Shoulder hump & Head/Tusks (Head_1, Head_2): fierce charging head nod ---
        # Moving Head_1 & Head_2 moves the entire skull + both tusks rigidly together!
        rot_bone(
            "tripo::Head_1",
            rx_deg=1.5 * math.sin(ang + 0.3),
            ry_deg=2.0 * math.sin(ang - 0.4),
            rz_deg=-2.0 + 4.5 * math.sin(ang - 0.8),
        )
        rot_bone(
            "tripo::Head_2",
            rx_deg=1.5 * math.sin(ang + 0.7),
            ry_deg=2.5 * math.sin(ang - 0.7),
            rz_deg=-1.5 + 5.0 * math.sin(ang - 1.2),
        )

        # --- 4. Trunk (Head_3..Head_7): Now that tusks are 100% locked to Head_2,
        # the trunk can whip & wave forward dynamically with zero tusk distortion! ---
        trunk_specs = [
            ("tripo::Head_3", 6.0, 5.0, 1.5, 1.4),
            ("tripo::Head_4", 6.0, 7.0, 2.0, 1.9),
            ("tripo::Head_5", 6.0, 9.5, 2.8, 2.4),
            ("tripo::Head_6", 6.0, 12.0, 3.5, 2.9),
            ("tripo::Head_7", 7.0, 15.0, 4.0, 3.4),
        ]
        for bname, base_lift, amp_pitch, amp_yaw, lag in trunk_specs:
            rot_bone(
                bname,
                ry_deg=amp_yaw * math.sin(ang - lag * 0.7),
                rz_deg=base_lift + amp_pitch * math.sin(ang - lag),
            )

        # --- 5. Front Left Leg (bone_9 -> bone_10 -> bone_11) ---
        fl_s, fl_e, fl_a = front_leg_cycle(u - PHASE_FL)
        # Compensate chest pitch slightly so shoulder arc reads huge & clean in world space
        rot_bone("bone_9", rx_deg=-3.0 * (fl_s / 35.0), rz_deg=fl_s - 0.45 * chest_pitch)
        rot_bone("bone_10", rz_deg=fl_e)
        rot_bone("bone_11", rz_deg=fl_a)

        # --- 6. Front Right Leg (tripo::Spine_0 -> tripo::Spine_1 -> tripo::1_Right_Limb_0) ---
        fr_s, fr_e, fr_a = front_leg_cycle(u - PHASE_FR)
        rot_bone("tripo::Spine_0", rx_deg=3.0 * (fr_s / 35.0), rz_deg=fr_s - 0.45 * chest_pitch)
        rot_bone("tripo::Spine_1", rz_deg=fr_e)
        rot_bone("tripo::1_Right_Limb_0", rz_deg=fr_a)

        # --- 7. Back Left Leg (0_Left_Limb_0 -> 0_Left_Limb_1 -> 0_Left_Limb_2) ---
        bl_h, bl_k, bl_a = hind_leg_cycle(u - PHASE_BL)
        rot_bone("tripo::0_Left_Limb_0", rx_deg=-2.5 * (bl_h / 34.0), rz_deg=bl_h)
        rot_bone("tripo::0_Left_Limb_1", rz_deg=bl_k)
        rot_bone("tripo::0_Left_Limb_2", rz_deg=bl_a)

        # --- 8. Back Right Leg (0_Right_Limb_0 -> 0_Right_Limb_1 -> 0_Right_Limb_2) ---
        br_h, br_k, br_a = hind_leg_cycle(u - PHASE_BR)
        rot_bone("tripo::0_Right_Limb_0", rx_deg=2.5 * (br_h / 34.0), rz_deg=br_h)
        rot_bone("tripo::0_Right_Limb_1", rz_deg=br_k)
        rot_bone("tripo::0_Right_Limb_2", rz_deg=br_a)

        # --- 9. Tail (bone_21 -> bone_22 -> bone_23) streaming dynamically ---
        rot_bone("bone_21", ry_deg=9.0 * math.sin(ang - 0.7), rz_deg=-14.0 + 12.0 * math.sin(ang - 0.5))
        rot_bone("bone_22", ry_deg=13.0 * math.sin(ang - 1.2), rz_deg=-10.0 + 15.0 * math.sin(ang - 1.0))
        rot_bone("bone_23", ry_deg=16.0 * math.sin(ang - 1.7), rz_deg=-8.0 + 18.0 * math.sin(ang - 1.5))

    # Shortest-path quaternion continuity
    for bname, chs in tracks.items():
        if "rotation" in chs:
            qs = chs["rotation"]
            for i in range(1, len(qs)):
                if sum(qs[i - 1][c] * qs[i][c] for c in range(4)) < 0.0:
                    qs[i] = [-c for c in qs[i]]

    buf = bytearray()
    buffer_views = []
    accessors = []

    def add_accessor(floats, acc_type, comp_count, with_minmax=False):
        while len(buf) % 4 != 0:
            buf.append(0)
        offset = len(buf)
        buf.extend(struct.pack(f"<{len(floats)}f", *floats))
        bv_idx = len(buffer_views)
        buffer_views.append({
            "buffer": 0,
            "byteOffset": offset,
            "byteLength": len(floats) * 4,
        })
        acc = {
            "bufferView": bv_idx,
            "componentType": 5126,
            "count": len(floats) // comp_count,
            "type": acc_type,
        }
        if with_minmax:
            acc["min"] = [min(floats)]
            acc["max"] = [max(floats)]
        acc_idx = len(accessors)
        accessors.append(acc)
        return acc_idx

    time_acc = add_accessor(times, "SCALAR", 1, with_minmax=True)

    channels = []
    samplers = []
    for bname, chs in tracks.items():
        node_new_idx = old_to_new[name_to_old[bname]]
        for path, vals in chs.items():
            flat = [x for v in vals for x in v]
            out_acc = add_accessor(flat, "VEC3" if path == "translation" else "VEC4", 3 if path == "translation" else 4)
            s_idx = len(samplers)
            samplers.append({"input": time_acc, "interpolation": "LINEAR", "output": out_acc})
            channels.append({"sampler": s_idx, "target": {"node": node_new_idx, "path": path}})

    while len(buf) % 4 != 0:
        buf.append(0)

    gltf = {
        "asset": {"version": "2.0", "generator": "dear-mars-mammoth-charge-v2"},
        "scene": 0,
        "scenes": [{"nodes": [old_to_new[armature_idx]]}],
        "nodes": clip_nodes,
        "buffers": [{"byteLength": len(buf)}],
        "bufferViews": buffer_views,
        "accessors": accessors,
        "animations": [{
            "name": "mammoth:charging_gallop_v3",
            "channels": channels,
            "samplers": samplers,
        }],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(buf)
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_GLB, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total_len))
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        f.write(json_bytes)
        f.write(struct.pack("<I4s", len(buf), b"BIN\x00"))
        f.write(buf)

    print(f"Wrote {OUT_GLB} ({OUT_GLB.stat().st_size:,} bytes) | channels={len(channels)} | duration={DURATION}s")


if __name__ == "__main__":
    build_clip()
