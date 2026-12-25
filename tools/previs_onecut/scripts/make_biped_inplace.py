#!/usr/bin/env python3
"""Strip horizontal root-motion drift (World X/Z) from a Tripo biped retarget clip
while preserving natural vertical stride bounce (World Y), outputting a clean in-place loop."""
import json, struct, math, sys
from pathlib import Path

IN_PATH = Path(sys.argv[1])
OUT_PATH = Path(sys.argv[2])

def qmul(a, b):
    ax,ay,az,aw = a; bx,by,bz,bw = b
    return [
        aw*bx + ax*bw + ay*bz - az*by,
        aw*by - ax*bz + ay*bw + az*bx,
        aw*bz + ax*by - ay*bx + az*bw,
        aw*bw - ax*bx - ay*by - az*bz,
    ]
def qconj(q): return [-q[0], -q[1], -q[2], q[3]]
def qrot(q, v):
    x,y,z,w = q; vx,vy,vz = v
    tx = 2*(y*vz - z*vy); ty = 2*(z*vx - x*vz); tz = 2*(x*vy - y*vx)
    return [vx + w*tx + y*tz - z*ty, vy + w*ty + z*tx - x*tz, vz + w*tz + x*ty - y*tx]

with open(IN_PATH, "rb") as f:
    magic, ver, _ = struct.unpack("<4sII", f.read(12))
    clen, _ = struct.unpack("<I4s", f.read(8))
    g = json.loads(f.read(clen))
    blen, _ = struct.unpack("<I4s", f.read(8))
    b = bytearray(f.read(blen))

nodes = g["nodes"]
parent = {}
for i, n in enumerate(nodes):
    for c in n.get("children", []):
        parent[c] = i

world_rot = {}
def walk(i, pr=(0,0,0,1)):
    r = nodes[i].get("rotation", [0,0,0,1])
    wr = qmul(pr, r)
    world_rot[i] = wr
    for c in nodes[i].get("children", []):
        walk(c, wr)
for r in g["scenes"][0]["nodes"]:
    walk(r)

anim = g["animations"][0]
for ch in anim["channels"]:
    if ch["target"]["path"] == "translation":
        ni = ch["target"]["node"]
        n = nodes[ni]
        pi = parent.get(ni)
        pr = world_rot[pi] if pi is not None else [0,0,0,1]
        s = anim["samplers"][ch["sampler"]]
        acc = g["accessors"][s["output"]]
        bv = g["bufferViews"][acc["bufferView"]]
        off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        cnt = acc["count"]
        raw = list(struct.unpack_from(f"<{cnt*3}f", b, off))
        wpts = [qrot(pr, raw[i*3:i*3+3]) for i in range(cnt)]
        print(f"Node {n.get('name')} world start={[round(x,3) for x in wpts[0]]} end={[round(x,3) for x in wpts[-1]]}")
        # Determine linear horizontal drift in X and Z (and pin X,Z to rest position w_rest)
        w_rest = qrot(pr, n.get("translation", [0,0,0]))
        # Keep vertical Y bounce relative to rest Y (or world Y directly), zero out X/Z drift around rest X/Z
        mean_x = sum(p[0] for p in wpts) / cnt
        mean_z = sum(p[2] for p in wpts) / cnt
        dx_total = wpts[-1][0] - wpts[0][0]
        dz_total = wpts[-1][2] - wpts[0][2]
        new_local = []
        for idx, wp in enumerate(wpts):
            t_frac = idx / max(1, cnt - 1)
            # Remove linear progression along X and Z, keeping only tiny natural lateral sway around rest X/Z
            nx = w_rest[0] + (wp[0] - (wpts[0][0] + dx_total * t_frac))
            nz = w_rest[2] + (wp[2] - (wpts[0][2] + dz_total * t_frac))
            ny = wp[1]  # preserve exact vertical bounce height!
            loc = qrot(qconj(pr), [nx, ny, nz])
            new_local.extend(loc)
        struct.pack_into(f"<{cnt*3}f", b, off, *new_local)
        if "min" in acc:
            xs = new_local[0::3]; ys = new_local[1::3]; zs = new_local[2::3]
            acc["min"] = [min(xs), min(ys), min(zs)]
            acc["max"] = [max(xs), max(ys), max(zs)]
        print(f"  -> Converted to in-place! Rest world={[round(x,3) for x in w_rest]}, drift removed dx={dx_total:.3f}, dz={dz_total:.3f}")

json_bytes = json.dumps(g, separators=(",", ":")).encode("utf-8")
while len(json_bytes) % 4 != 0:
    json_bytes += b" "
while len(b) % 4 != 0:
    b.append(0)
total = 12 + 8 + len(json_bytes) + 8 + len(b)
with open(OUT_PATH, "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, total))
    f.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
    f.write(json_bytes)
    f.write(struct.pack("<I4s", len(b), b"BIN\x00"))
    f.write(b)
print(f"Wrote {OUT_PATH} ({OUT_PATH.stat().st_size:,} bytes)")
