"""Shared helpers for the one-cut previs QA suite (stdlib only).

The suite must run with a plain local ``python3`` (no Blender, no numpy).
Blender modules are replaced with permissive stubs only when a module under
test imports them at top level, so that registration/contract checks can run
without executing any scene-building code.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import json
import sys
import types
from pathlib import Path
from typing import Any, Iterable
from unittest import mock

VERIFY_DIR = Path(__file__).resolve().parent
PREVIS_DIR = VERIFY_DIR.parent
REPO_ROOT = PREVIS_DIR.parent.parent
DOCS_DIR = REPO_ROOT / "docs" / "opening-previs" / "blender-onecut"
CAMERA_SPEC_PATH = DOCS_DIR / "camera_master_spec.json"
SCENE_PART_DIRS = (PREVIS_DIR / "scenes_part_a", PREVIS_DIR / "scenes_part_b")
COLAB_DIR = PREVIS_DIR / "colab"
NOTEBOOK_PATH = COLAB_DIR / "render_previs_colab.ipynb"

BLENDER_MODULES = (
    "bpy",
    "bpy.types",
    "bpy.props",
    "bpy.app",
    "bpy.app.handlers",
    "bpy.utils",
    "bpy_extras",
    "bpy_extras.object_utils",
    "bpy_extras.io_utils",
    "bmesh",
    "bmesh.ops",
    "mathutils",
    "mathutils.noise",
    "mathutils.geometry",
    "mathutils.bvhtree",
    "mathutils.kdtree",
    "gpu",
    "bl_math",
    "addon_utils",
    "_cycles",
)


def blender_stubbed() -> "mock._patch_dict":
    """Context manager that injects MagicMock Blender modules."""
    stubs: dict[str, Any] = {}
    for name in BLENDER_MODULES:
        module = mock.MagicMock(name=name)
        module.__name__ = name
        module.__path__ = []  # behave like a package for dotted imports
        module.__spec__ = None
        stubs[name] = module
    # Make attribute access consistent with submodule entries.
    for name in BLENDER_MODULES:
        if "." in name:
            parent, child = name.rsplit(".", 1)
            setattr(stubs[parent], child, stubs[name])
    return mock.patch.dict(sys.modules, stubs)


def ensure_previs_on_path() -> None:
    for path in (str(PREVIS_DIR), str(PREVIS_DIR.parent)):
        if path not in sys.path:
            sys.path.insert(0, path)


def import_previs_module(name: str, *, allow_stub: bool = True) -> tuple[types.ModuleType, bool]:
    """Import ``tools/previs_onecut/<name>`` and report whether stubs were needed.

    Returns ``(module, stubbed)``. The module is imported fresh each call.
    """
    ensure_previs_on_path()
    for key in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
        del sys.modules[key]
    try:
        return importlib.import_module(name), False
    except ImportError as exc:  # pragma: no cover - depends on deliverable
        missing = getattr(exc, "name", "") or ""
        root = missing.split(".")[0]
        if not allow_stub or root not in {m.split(".")[0] for m in BLENDER_MODULES}:
            raise
    for key in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
        del sys.modules[key]
    with blender_stubbed():
        module = importlib.import_module(name)
    return module, True


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def load_camera_spec() -> dict[str, Any] | None:
    if not CAMERA_SPEC_PATH.exists():
        return None
    return load_json(CAMERA_SPEC_PATH)


def iter_python_files(root: Path) -> Iterable[Path]:
    if root.is_file() and root.suffix == ".py":
        yield root
        return
    if not root.exists():
        return
    for path in sorted(root.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        yield path


def parse_python(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(REPO_ROOT))
    except ValueError:
        return str(path)


def first_key(mapping: Any, *keys: str, default: Any = None) -> Any:
    """Return the first present key/attribute among ``keys``."""
    for key in keys:
        if isinstance(mapping, dict):
            if key in mapping and mapping[key] is not None:
                return mapping[key]
        elif hasattr(mapping, key) and getattr(mapping, key) is not None:
            return getattr(mapping, key)
    return default


def find_wipes(spec: Any) -> list[dict[str, Any]]:
    """Collect declared foreground-wipe windows from a spec-like object."""
    if spec is None:
        return []
    raw = None
    for key in ("wipes", "foreground_wipes", "WIPES", "wipe_windows", "transitions"):
        raw = first_key(spec, key)
        if raw is not None:
            break
    if callable(raw):
        raw = raw()
    if raw is None and isinstance(spec, list):
        raw = spec
    if isinstance(raw, dict):
        raw = list(raw.values())
    fps = float(first_key(spec, "fps", "FPS", default=24) or 24) if not isinstance(spec, list) else 24.0
    wipes: list[dict[str, Any]] = []
    for item in raw or []:
        if not isinstance(item, dict) and not hasattr(item, "__dict__"):
            continue
        if not isinstance(item, dict):
            item = vars(item)
        start = first_key(item, "frame_start", "start_frame", "start", "frame_in")
        end = first_key(item, "frame_end", "end_frame", "end", "frame_out")
        if start is None and first_key(item, "start_s", "time_start", "t_start") is not None:
            start = float(first_key(item, "start_s", "time_start", "t_start")) * fps
            end = float(first_key(item, "end_s", "time_end", "t_end", default=start / fps)) * fps
        if start is None and first_key(item, "frame") is not None:
            centre = float(first_key(item, "frame"))
            half = float(first_key(item, "duration_frames", default=12)) / 2
            start, end = centre - half, centre + half
        if start is None:
            continue
        wipes.append(
            {
                "frame_start": int(round(float(start))),
                "frame_end": int(round(float(end if end is not None else start))),
                "occluder": first_key(item, "occluder", "kind", "type", "name", default="?"),
            }
        )
    return wipes
