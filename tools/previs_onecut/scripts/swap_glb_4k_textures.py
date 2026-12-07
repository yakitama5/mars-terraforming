#!/usr/bin/env python3
"""Swap BaseColor & ORM image bufferViews in a vanilla Blender-ready Tripo GLB with 4K images
extracted from a Tripo Studio 4K PBR GLB, while keeping geometry, UVs, normals, skins & nodes
100% bit-identical to the legacy GLB.

Writes a JSON binary-identity proof alongside the output GLB.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path
from typing import Any


def _parse_glb(data: bytes) -> tuple[dict[str, Any], bytes]:
    magic, version, total_len = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2, f"Not glTF 2.0: {magic!r} v{version}"
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    jdict = json.loads(data[20 : 20 + jlen].decode("utf-8"))
    pos = 20 + jlen
    blen, btype = struct.unpack_from("<II", data, pos)
    assert btype == 0x004E4942
    bin_chunk = data[pos + 8 : pos + 8 + blen]
    return jdict, bin_chunk


def _extract_img(jdict: dict[str, Any], bin_chunk: bytes, img_idx: int) -> tuple[bytes, str]:
    im = jdict["images"][img_idx]
    bv = jdict["bufferViews"][im["bufferView"]]
    off = bv.get("byteOffset", 0)
    raw = bin_chunk[off : off + bv["byteLength"]]
    mime = im.get("mimeType", "image/png")
    return raw, mime


def _img_size(raw: bytes) -> tuple[int, int]:
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack_from(">II", raw, 16)
        return w, h
    if raw[:2] == b"\xff\xd8":
        i = 2
        while i < len(raw):
            while raw[i] == 0xFF:
                i += 1
            marker = raw[i]
            i += 1
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack_from(">HH", raw, i + 3)
                return w, h
            seg_len = struct.unpack_from(">H", raw, i)[0]
            i += seg_len
    return (0, 0)


def _find_material_image_indices(jdict: dict[str, Any]) -> dict[str, int]:
    """Identify baseColor, metallicRoughness(ORM), and normal image indices from material 0."""
    mat = jdict["materials"][0]
    pbr = mat.get("pbrMetallicRoughness", {})
    textures = jdict.get("textures", [])
    res: dict[str, int] = {}
    if "baseColorTexture" in pbr:
        res["color"] = textures[pbr["baseColorTexture"]["index"]]["source"]
    if "metallicRoughnessTexture" in pbr:
        res["orm"] = textures[pbr["metallicRoughnessTexture"]["index"]]["source"]
    if "normalTexture" in mat:
        res["normal"] = textures[mat["normalTexture"]["index"]]["source"]
    return res


def swap_4k_textures(legacy_glb: Path, src_4k_glb: Path, out_glb: Path, proof_json: Path | None = None) -> dict[str, Any]:
    leg_j, leg_bin = _parse_glb(legacy_glb.read_bytes())
    src_j, src_bin = _parse_glb(src_4k_glb.read_bytes())

    leg_map = _find_material_image_indices(leg_j)
    src_map = _find_material_image_indices(src_j)
    assert "color" in leg_map and "color" in src_map, f"Missing color map: {leg_map} / {src_map}"
    assert "orm" in leg_map and "orm" in src_map, f"Missing orm map: {leg_map} / {src_map}"

    # Extract 4K Color & ORM images from Tripo 4K PBR export
    color_4k, color_mime = _extract_img(src_j, src_bin, src_map["color"])
    orm_4k, orm_mime = _extract_img(src_j, src_bin, src_map["orm"])
    color_sz = _img_size(color_4k)
    orm_sz = _img_size(orm_4k)

    # Identify which bufferViews are replaced vs preserved bit-identically
    bv_color = leg_j["images"][leg_map["color"]]["bufferView"]
    bv_orm = leg_j["images"][leg_map["orm"]]["bufferView"]
    replace_bvs = {bv_color: (color_4k, color_mime, leg_map["color"]), bv_orm: (orm_4k, orm_mime, leg_map["orm"])}

    # Rebuild BIN buffer preserving every non-replaced bufferView bit-for-bit!
    new_j = json.loads(json.dumps(leg_j))
    new_bin = bytearray()
    preserved_hashes_before: dict[int, str] = {}
    preserved_hashes_after: dict[int, str] = {}

    for bv_idx, bv in enumerate(new_j["bufferViews"]):
        # Pad to 4-byte alignment
        while len(new_bin) % 4 != 0:
            new_bin.append(0)
        new_off = len(new_bin)
        if bv_idx in replace_bvs:
            payload, mime, img_idx = replace_bvs[bv_idx]
            new_bin.extend(payload)
            bv["byteOffset"] = new_off
            bv["byteLength"] = len(payload)
            new_j["images"][img_idx]["mimeType"] = mime
        else:
            old_bv = leg_j["bufferViews"][bv_idx]
            old_off = old_bv.get("byteOffset", 0)
            old_raw = leg_bin[old_off : old_off + old_bv["byteLength"]]
            preserved_hashes_before[bv_idx] = hashlib.sha256(old_raw).hexdigest()
            new_bin.extend(old_raw)
            bv["byteOffset"] = new_off
            bv["byteLength"] = len(old_raw)
            preserved_hashes_after[bv_idx] = hashlib.sha256(new_bin[new_off : new_off + len(old_raw)]).hexdigest()

    while len(new_bin) % 4 != 0:
        new_bin.append(0)
    new_j["buffers"][0]["byteLength"] = len(new_bin)

    json_bytes = json.dumps(new_j, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    while len(json_bytes) % 4 != 0:
        json_bytes += b" "

    total_len = 12 + 8 + len(json_bytes) + 8 + len(new_bin)
    out_bytes = (
        struct.pack("<4sII", b"glTF", 2, total_len)
        + struct.pack("<II", len(json_bytes), 0x4E4F534A)
        + json_bytes
        + struct.pack("<II", len(new_bin), 0x004E4942)
        + bytes(new_bin)
    )
    out_glb.parent.mkdir(parents=True, exist_ok=True)
    out_glb.write_bytes(out_bytes)

    proof = {
        "legacy_glb": str(legacy_glb.name),
        "legacy_sha256": hashlib.sha256(legacy_glb.read_bytes()).hexdigest(),
        "output_glb": str(out_glb.name),
        "output_bytes": len(out_bytes),
        "output_sha256": hashlib.sha256(out_bytes).hexdigest(),
        "replaced_textures": {
            "base_color": {"size": list(color_sz), "mime": color_mime, "bytes": len(color_4k)},
            "orm": {"size": list(orm_sz), "mime": orm_mime, "bytes": len(orm_4k)},
        },
        "preserved_bufferviews_identical": preserved_hashes_before == preserved_hashes_after,
        "preserved_bufferview_count": len(preserved_hashes_before),
        "accessors_identical": leg_j.get("accessors") == new_j.get("accessors"),
        "meshes_identical": leg_j.get("meshes") == new_j.get("meshes"),
        "skins_identical": leg_j.get("skins") == new_j.get("skins"),
        "nodes_identical": leg_j.get("nodes") == new_j.get("nodes"),
    }
    if proof_json:
        proof_json.parent.mkdir(parents=True, exist_ok=True)
        proof_json.write_text(json.dumps(proof, indent=2), encoding="utf-8")
    print(json.dumps(proof, indent=2))
    return proof


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--legacy", required=True)
    p.add_argument("--src4k", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--proof", default=None)
    args = p.parse_args()
    swap_4k_textures(Path(args.legacy), Path(args.src4k), Path(args.out), Path(args.proof) if args.proof else None)


if __name__ == "__main__":
    main()
