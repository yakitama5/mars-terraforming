#!/usr/bin/env python3
"""
Exact rest-pose-aware glTF animation retargeter for Tripo 78-bone biped rigs.

Tripo's auto-rigger assigns identical joint names (BoneRoot, Hip, Pelvis, L_Thigh, ...)
across humanoids, but can assign different local bone-roll orientations (often rotated
80-180 deg on BoneRoot / Hip / Pelvis / Thighs). Directly replaying Character A's clip
on Character B twists the pelvis/legs.

This tool converts every animated bone's local delta rotation/translation from Source
into World Space using Source's rest skeleton, then re-projects it into Target's rest
skeleton local space. Zero credits, mathematically exact, works for any Tripo biped.
"""

import json
import math
import struct
import sys
from pathlib import Path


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


def qrot(q, v):
    x, y, z, w = q
    vx, vy, vz = v
    tx = 2.0 * (y * vz - z * vy)
    ty = 2.0 * (z * vx - x * vz)
    tz = 2.0 * (x * vy - y * vx)
    return [
        vx + w * tx + y * tz - z * ty,
        vy + w * ty + z * tx - x * tz,
        vz + w * tz + x * ty - y * tx,
    ]


def load_glb(path):
    with open(path, "rb") as f:
        magic, ver, _ = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF"
        clen, _ = struct.unpack("<I4s", f.read(8))
        g = json.loads(f.read(clen))
        blen, _ = struct.unpack("<I4s", f.read(8))
        b = bytearray(f.read(blen))
    return g, b


def build_rest_maps(g):
    nodes = g["nodes"]
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get("children", []):
            parent[c] = i

    world_rot = {}

    def walk(i, pr=(0.0, 0.0, 0.0, 1.0)):
        r = nodes[i].get("rotation", [0.0, 0.0, 0.0, 1.0])
        wr = qnorm(qmul(pr, r))
        world_rot[i] = wr
        for c in nodes[i].get("children", []):
            walk(c, wr)

    for root in g["scenes"][0]["nodes"]:
        walk(root)

    by_name = {}
    for i, n in enumerate(nodes):
        nm = n.get("name")
        if nm:
            pi = parent.get(i)
            by_name[nm] = {
                "idx": i,
                "parent_world_rot": world_rot[pi] if pi is not None else [0.0, 0.0, 0.0, 1.0],
                "rest_rot": qnorm(n.get("rotation", [0.0, 0.0, 0.0, 1.0])),
                "rest_trans": n.get("translation", [0.0, 0.0, 0.0]),
            }
    return by_name


def retarget(src_rig_path, src_clip_path, dst_rig_path, out_clip_path):
    src_rig, _ = load_glb(src_rig_path)
    dst_rig, _ = load_glb(dst_rig_path)
    clip_g, clip_b = load_glb(src_clip_path)

    src_map = build_rest_maps(src_rig)
    dst_map = build_rest_maps(dst_rig)

    # Update clip's own skeleton nodes' rest transforms to match target rig
    for n in clip_g["nodes"]:
        nm = n.get("name")
        if nm in dst_map:
            n["rotation"] = dst_map[nm]["rest_rot"]
            n["translation"] = dst_map[nm]["rest_trans"]

    anim = clip_g["animations"][0]
    nodes = clip_g["nodes"]

    # Avoid mutating the same accessor twice
    processed_accessors = set()
    rot_count = 0
    trans_count = 0

    for ch in anim["channels"]:
        ni = ch["target"]["node"]
        path = ch["target"]["path"]
        nm = nodes[ni].get("name")
        if nm not in src_map or nm not in dst_map:
            continue

        s_idx = ch["sampler"]
        acc_idx = anim["samplers"][s_idx]["output"]
        if acc_idx in processed_accessors:
            continue
        processed_accessors.add(acc_idx)

        acc = clip_g["accessors"][acc_idx]
        bv = clip_g["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        cnt = acc["count"]

        sm = src_map[nm]
        dm = dst_map[nm]
        Q_sp = sm["parent_world_rot"]
        Q_dp = dm["parent_world_rot"]
        r_s = sm["rest_rot"]
        r_d = dm["rest_rot"]

        if path == "rotation":
            raw = struct.unpack_from(f"<{cnt * 4}f", clip_b, off)
            out_qs = []
            # Precompute:
            # dq_world = Q_sp * (q_s * conj(r_s)) * conj(Q_sp)
            # q_d = conj(Q_dp) * dq_world * Q_dp * r_d
            #     = (conj(Q_dp) * Q_sp) * q_s * (conj(r_s) * conj(Q_sp) * Q_dp * r_d)
            left_q = qnorm(qmul(qconj(Q_dp), Q_sp))
            right_q = qnorm(qmul(qmul(qmul(qconj(r_s), qconj(Q_sp)), Q_dp), r_d))
            for k in range(cnt):
                qs = qnorm(raw[k * 4 : k * 4 + 4])
                qd = qnorm(qmul(qmul(left_q, qs), right_q))
                if out_qs:
                    if sum(out_qs[-1][c] * qd[c] for c in range(4)) < 0.0:
                        qd = [-c for c in qd]
                out_qs.append(qd)
            flat = [x for q in out_qs for x in q]
            struct.pack_into(f"<{cnt * 4}f", clip_b, off, *flat)
            if "min" in acc:
                acc["min"] = [min(flat[c::4]) for c in range(4)]
                acc["max"] = [max(flat[c::4]) for c in range(4)]
            rot_count += 1

        elif path == "translation":
            raw = struct.unpack_from(f"<{cnt * 3}f", clip_b, off)
            ts_rest = sm["rest_trans"]
            td_rest = dm["rest_trans"]
            out_ts = []
            for k in range(cnt):
                ts = raw[k * 3 : k * 3 + 3]
                # Delta in source parent local -> world -> target parent local
                dts_local = [ts[c] - ts_rest[c] for c in range(3)]
                dt_world = qrot(Q_sp, dts_local)
                dtd_local = qrot(qconj(Q_dp), dt_world)
                out_ts.extend([td_rest[c] + dtd_local[c] for c in range(3)])
            struct.pack_into(f"<{cnt * 3}f", clip_b, off, *out_ts)
            if "min" in acc:
                acc["min"] = [min(out_ts[c::3]) for c in range(3)]
                acc["max"] = [max(out_ts[c::3]) for c in range(3)]
            trans_count += 1

    json_bytes = json.dumps(clip_g, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "
    while len(clip_b) % 4 != 0:
        clip_b.append(0)

    total = 12 + 8 + len(json_bytes) + 8 + len(clip_b)
    out_p = Path(out_clip_path)
    with open(out_p, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        f.write(json_bytes)
        f.write(struct.pack("<I4s", len(clip_b), b"BIN\x00"))
        f.write(clip_b)

    print(f"Retargeted -> {out_p} ({out_p.stat().st_size:,}B) | rot_tracks={rot_count} trans_tracks={trans_count}")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        print("Usage: retarget_biped_clip.py <src_rig.glb> <src_clip.glb> <dst_rig.glb> <out_clip.glb>")
        sys.exit(1)
    retarget(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
