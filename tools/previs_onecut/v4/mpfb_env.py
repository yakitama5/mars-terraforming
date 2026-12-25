"""Shared helper: enable MPFB 2.0.18 under `blender --factory-startup` from the Colab cache (MPFB_CACHE)."""
import os, sys, time, zipfile
from pathlib import Path
import bpy, addon_utils

CACHE = Path(os.environ.get("MPFB_CACHE", "/content/v4_env_cache/mpfb"))
PKG = "bl_ext.user_default.mpfb"

def ensure_mpfb():
    ext_root = Path(bpy.utils.user_resource('EXTENSIONS'))
    repo = ext_root / "user_default"
    repo.mkdir(parents=True, exist_ok=True)
    dst = repo / "mpfb"
    if not (dst / "blender_manifest.toml").exists():
        with zipfile.ZipFile(CACHE / "dl/mpfb-2.0.18.zip") as z:
            z.extractall(dst)
    user_data = ext_root / ".user/user_default/mpfb/data"
    if not user_data.exists():
        user_data.parent.mkdir(parents=True, exist_ok=True)
        src = CACHE / "user_data"
        if not (src / ".ready").exists():
            src.mkdir(parents=True, exist_ok=True)
            for zn in ("makehuman_system_assets_cc0.zip", "skins02_cc0.zip"):
                with zipfile.ZipFile(CACHE / "dl" / zn) as z:
                    z.extractall(src)
            (src / ".ready").write_text("ok")
        os.symlink(src, user_data)
    # make sure the repo is known in factory prefs
    bpy.ops.extensions.repo_refresh_all() if hasattr(bpy.ops.extensions, "repo_refresh_all") else None
    mod = addon_utils.enable(PKG, default_set=True, handle_error=lambda e: print("ENABLE_ERR", repr(e)))
    assert mod is not None, "MPFB enable failed"
    import importlib
    return importlib.import_module(PKG)
