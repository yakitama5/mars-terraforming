#!/usr/bin/env python3
"""Local macOS preflight checker & dual-ZIP bundler for Google Colab Tesla T4 v4 rendering.

Produces two ZIP archives in `.previs_colab_dist/`:
  1. `tripo_v4_assets.zip` contains the shared Blender-ready GLBs and animation clips.
  2. `previs_v4_code.zip` contains the renderer, bootstrap scripts, QA tools and textures.
     The Scene 2 mammoth mesh and clip ship with the full or Scene 2 code bundle.

See docs/opening-previs/render-inputs.md for the model archives and restore paths.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import py_compile
import shutil
import sys
import zipfile
from pathlib import Path

V4_DIR = Path(__file__).resolve().parent
PREVIS_ROOT = V4_DIR.parent
REPO_ROOT = PREVIS_ROOT.parent.parent
DIST_DIR = REPO_ROOT / ".previs_colab_dist"

if str(PREVIS_ROOT) not in sys.path:
    sys.path.insert(0, str(PREVIS_ROOT))

from v4.spec import (  # noqa: E402
    KEYFRAMES_32,
    S02_MAMMOTH_ASSETS,
    S04_FORMA_ASSETS,
    SCENE_BY_ID,
    SCENES,
    TEXTURE_ASSETS,
    TRIPO_ASSETS,
    resolve_tripo_dir,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sync_v4_textures() -> None:
    """Copy clean 2D blueprint & international flag textures into tools/previs_onecut/assets/textures_v4/."""
    dst_dir = PREVIS_ROOT / "assets" / "textures_v4"
    dst_dir.mkdir(parents=True, exist_ok=True)
    src_dir = REPO_ROOT / "docs" / "opening-previs" / "tripo-refs" / "batch_d_env_textures"
    for fname in ("tex_saturn_v_blueprint_clean.png", "tex_international_flag_clean.png"):
        src = src_dir / fname
        dst = dst_dir / fname
        if src.exists() and (not dst.exists() or src.stat().st_size != dst.stat().st_size):
            shutil.copy2(src, dst)
            print(f"[SYNC] Copied {fname} -> {dst.relative_to(REPO_ROOT)}")


def preflight(*, require_tripo: bool, extra_assets: tuple[str, ...]) -> None:
    sync_v4_textures()
    py_files = sorted(V4_DIR.rglob("*.py"))
    for pf in py_files:
        py_compile.compile(str(pf), doraise=True)
    print(f"[SYNTAX] Compiled {len(py_files)} v4 Python files cleanly.")

    if require_tripo:
        tripo_dir = resolve_tripo_dir()
        missing_glb = [f for f in TRIPO_ASSETS.values() if not (tripo_dir / f).is_file()]
        if missing_glb:
            raise FileNotFoundError(
                f"Missing Blender-ready GLBs in {tripo_dir}: {missing_glb}. "
                "See docs/opening-previs/render-inputs.md."
            )
        print(f"[GLB] Verified all {len(TRIPO_ASSETS)} Blender-ready GLBs & clips in {tripo_dir}.")
    if extra_assets:
        missing_extra = [rel for rel in extra_assets if not (PREVIS_ROOT / rel).is_file()]
        if missing_extra:
            raise FileNotFoundError(
                f"Missing scene extra assets under {PREVIS_ROOT}: {missing_extra}. "
                "See docs/opening-previs/render-inputs.md."
            )
        print(f"[EXTRA GLB] Verified {len(extra_assets)} scene-specific asset(s).")

    missing_tex = [rel for rel in TEXTURE_ASSETS.values() if not (PREVIS_ROOT / rel).exists()]
    if missing_tex:
        raise FileNotFoundError(f"Missing textures under {PREVIS_ROOT}: {missing_tex}")
    print(f"[TEX] Verified all {len(TEXTURE_ASSETS)} planetary/cosmos/2D textures.")
    print(f"[SPEC] {len(SCENES)} scenes, {len(KEYFRAMES_32)} storyboard keyframes verified.")


def build_code_zip(extra_assets: tuple[str, ...]) -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_zip = DIST_DIR / "previs_v4_code.zip"

    files: list[tuple[Path, str]] = []
    # 1. All tools/previs_onecut/v4/**/*.py
    for p in sorted(V4_DIR.rglob("*.py")):
        files.append((p, p.relative_to(REPO_ROOT).as_posix()))
    # 2. Colab bootstrap scripts
    for p in sorted((PREVIS_ROOT / "colab").glob("bootstrap_*.sh")):
        files.append((p, p.relative_to(REPO_ROOT).as_posix()))
    # 3. Verify 0.1s QA tool
    for fname in ("inspect_render_01s.py", "_common.py"):
        p = PREVIS_ROOT / "verify" / fname
        if p.exists():
            files.append((p, p.relative_to(REPO_ROOT).as_posix()))
    # 4. Planetary, cosmos & v4 textures and scene-specific extra assets.
    for rel in (*TEXTURE_ASSETS.values(), *extra_assets):
        p = PREVIS_ROOT / rel
        files.append((p, p.relative_to(REPO_ROOT).as_posix()))

    manifest_entries = []
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for abs_p, rel_p in files:
            zf.write(abs_p, arcname=rel_p)
            manifest_entries.append({"path": rel_p, "bytes": abs_p.stat().st_size, "sha256": _sha256(abs_p)})
        zf.writestr("v4_code_manifest.json", json.dumps({"files": manifest_entries}, indent=2))

    print(f"[CODE ZIP] {out_zip} ({out_zip.stat().st_size / 1e6:.2f} MB, {len(files)} files)")
    return out_zip


def build_assets_zip() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out_zip = DIST_DIR / "tripo_v4_assets.zip"
    tripo_dir = resolve_tripo_dir()

    manifest_entries = []
    # GLB textures are already PNG/JPEG compressed; STORED is instant and avoids wasting CPU
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
        for fname in sorted(set(TRIPO_ASSETS.values())):
            p = tripo_dir / fname
            arc = f"tripo_blender/{fname}"
            zf.write(p, arcname=arc)
            manifest_entries.append({"path": arc, "bytes": p.stat().st_size, "sha256": _sha256(p)})
        zf.writestr("tripo_blender/assets_manifest.json", json.dumps({"files": manifest_entries}, indent=2))

    print(f"[ASSETS ZIP] {out_zip} ({out_zip.stat().st_size / 1e6:.2f} MB, {len(manifest_entries)} GLBs)")
    return out_zip


def main() -> None:
    p = argparse.ArgumentParser(description="Dear Mars OP v4 Colab Preflight & Bundler")
    p.add_argument("action", choices=["preflight", "code", "assets", "all"], default="all", nargs="?")
    p.add_argument("--scene", choices=SCENE_BY_ID, help="Build code for a single scene.")
    args = p.parse_args()
    if args.scene and args.action != "code":
        p.error("--scene is only supported with the code action")

    include_mammoth = args.action != "assets" and args.scene in (None, "s02_mars_sun_savanna", "s03_hunt_moon_sea")
    include_s04_forma = args.action != "assets" and args.scene in (None, "s04_workshop_to_pad")
    include_s05_forma = args.action != "assets" and args.scene in (None, "s05_launch_multicut")
    extra_assets: tuple[str, ...] = (
        *(S02_MAMMOTH_ASSETS if include_mammoth else ()),
        *(S04_FORMA_ASSETS if include_s04_forma else ()),
        *(("assets/forma_s05/cockpit_window.glb", "assets/forma_s05/cockpit_window_glow.glb", "assets/forma_s05/sps_plume.glb") if include_s05_forma else ()),
    )
    preflight(require_tripo=args.action != "code", extra_assets=extra_assets)
    if args.action in ("code", "all"):
        build_code_zip(extra_assets)
    if args.action in ("assets", "all"):
        build_assets_zip()


if __name__ == "__main__":
    main()
