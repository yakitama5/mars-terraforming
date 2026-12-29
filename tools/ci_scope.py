"""対象ブランチとファイル一覧から、CI の検査範囲とモバイルビルドの要否を決める。"""
from __future__ import annotations

import os
import re
import subprocess


BRANCHES = {"develop-game": "game", "develop-op": "op"}
MOBILE_DIRS = ("lib/", "android/", "ios/", "assets/", "hook/", "tool/", "third_party/rive/", "fastlane/")
MOBILE_FILES = {
    "Gemfile", "Gemfile.lock", "pubspec.yaml", "pubspec.lock",
    ".github/workflows/mobile-builds.yaml", ".github/workflows/mobile-internal.yaml",
    ".github/workflows/android-bootstrap.yaml", "tools/mobile_cd.py",
    "tools/mobile_cd_test.py", "tools/mobile_cd_fastlane_test.rb",
}
SHARED_BUILD = {"mise.toml", ".github/workflows/check.yaml", "tools/ci_scope.py", "tools/check.sh"}
GAME_DIRS = MOBILE_DIRS + (
    "test/", "test_driver/", "integration_test/", "web/", "macos/", "linux/",
    "windows/", "rive/", "docs/game/", "docs/assets/game/", "docs/screenshots/",
    "docs/videos/", "tools/audio/",
)
GAME_FILES = MOBILE_FILES | {
    "analysis_options.yaml", ".metadata", "docs/archive/game.md", ".github/workflows/pages.yaml",
    "tools/build_web_preview.sh", "tools/prepare_web_preview.py", "tools/site_hosting.json",
    "tools/check_architecture.dart", "tools/city_progression_route.dart", "tools/verify_investments.dart",
    "tools/verify_map_buildings.dart", "tools/verify_progression.dart", "tools/verify_research.dart",
    "tools/verify_turn_city.dart", "tools/complete_first_run.cjs", "tools/luna_smoke.cjs",
    "tools/opening_smoke.cjs", "tools/pages_smoke.cjs", "tools/title_smoke.cjs", "tools/web_smoke.cjs",
    "tools/prepare_title_gas_giants.py", "tools/game_models.py", "tools/game_models_test.py",
    "tools/generate_luna_voice.py", "tools/generate_opening_music.py", "tools/mix_opening_audio.py",
}
OP_DIRS = (
    "tools/previs_onecut/", "docs/opening-previs/", "docs/assets/op/",
    ".agents/skills/previs-", ".agents/skills/sfx-pipeline/",
)
OP_FILES = {
    "docs/assets/materials.tsv", "docs/archive/opening.md", "tools/build_ref_gallery.py",
    "tools/collect_v2_gallery_models.py", "tools/render_v2_blender_check.py",
    "tools/validate_v2_blender_assets.py", "tools/sync_v2_assets_from_gdrive.py",
    "tools/make_blender_contact_sheet.py",
}


def area(path: str) -> str:
    if path.startswith(OP_DIRS) or path in OP_FILES:
        return "op"
    if path.startswith(GAME_DIRS) or path in GAME_FILES:
        return "game"
    # 共通ファイルと未分類のパスは両方で確認する。
    return "all"


def select(branch: str, event: str, paths: list[str]) -> tuple[str, bool]:
    scope = BRANCHES.get(branch, "all")
    if not paths or any(area(path) != scope for path in paths):
        scope = "all"
    mobile = event == "pull_request" and (not paths or any(
        p in MOBILE_FILES or p in SHARED_BUILD or p.startswith(MOBILE_DIRS) for p in paths
    ))
    return scope, mobile


def changed_paths(base: str) -> list[str]:
    """PR はマージ結果と base、push は HEAD と before を比較する。"""
    if not re.fullmatch(r"[0-9a-f]{40}", base) or base == "0" * 40:
        return []
    # 移動元も検査対象。複数コミットの push 等で浅い履歴に base がなければ全検査。
    diff = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", base, "HEAD", "--"],
        capture_output=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"},
    )
    if diff.returncode:
        print("比較元を取得できないため、全検査を実行します。")
        return []
    return [os.fsdecode(path) for path in diff.stdout.split(b"\0") if path]


if __name__ == "__main__":
    paths = changed_paths(os.environ.get("CHECK_BASE", ""))
    scope, mobile = select(os.environ["CHECK_BRANCH"], os.environ["GITHUB_EVENT_NAME"], paths)
    print(f"変更 {len(paths)} パス / 検査 {scope} / モバイルビルド {mobile}")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"scope={scope}", file=output)
        print(f"mobile={str(mobile).lower()}", file=output)
