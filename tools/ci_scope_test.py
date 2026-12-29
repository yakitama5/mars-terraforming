"""検査範囲、ローカルの実行内容、配信禁止条件を外部接続なしで確認する。"""
from pathlib import Path
import re
import subprocess
import unittest
from unittest.mock import patch

from ci_scope import changed_paths, select

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"


class ScopeTest(unittest.TestCase):
    def test_main_checks_both_on_push_and_pr(self):
        for event in ("push", "pull_request"):
            for path in ("lib/main.dart", "docs/assets/op/models.yaml"):
                self.assertEqual(select("main", event, [path])[0], "all")
        workflow = [".github/workflows/check.yaml"]
        self.assertEqual(select("main", "pull_request", workflow), ("all", True))
        self.assertEqual(select("main", "push", workflow), ("all", False))

    def test_single_area_depends_on_paths_not_branch_name(self):
        op = ["tools/previs_onecut/scene.py", "docs/opening-previs/TASKS.md",
              "docs/assets/op/models.yaml", "docs/assets/materials.tsv", "tools/build_ref_gallery.py"]
        game = ["test/a.dart", "docs/game/TASKS.md", "docs/assets/game/models.yaml",
                "tools/game_models.py", "web/index.html", "tools/pages_smoke.cjs"]
        for event in ("push", "pull_request"):
            for branch in ("develop-1", "develop-ui"):
                self.assertEqual(select(branch, event, op), ("op", False))
                self.assertEqual(select(branch, event, game), ("game", False))

    def test_mixed_shared_unknown_changes_check_both(self):
        for paths in (["docs/game/a.md", "docs/assets/materials.tsv"], ["README.md"],
                      ["tools/model_catalog.py"], ["tools/docs_assets_test.py"],
                      ["new/file"], ["tools/unknown.dart"], []):
            self.assertEqual(select("develop-1", "push", paths), ("all", False))
        self.assertEqual(select("develop-1", "pull_request", ["lib/main.dart", "docs/assets/op/models.md"]),
                         ("all", True))
        self.assertEqual(select("other", "push", ["test/a.dart"]), ("all", False))

    def test_mobile_pr_inputs_are_not_limited_to_the_first_300_paths(self):
        for path in ("lib/main_turn.dart", "assets/rive/x.riv", "pubspec.lock", "ios/Podfile",
                     "android/app/build.gradle.kts", "hook/build.dart", "tool/rive_pods.rb",
                     "third_party/rive/runtime", "tools/mobile_cd.py", "fastlane/Fastfile"):
            with self.subTest(path=path):
                paths = ["test/x.dart"] * 301 + [path]
                self.assertEqual(select("develop-1", "pull_request", paths), ("game", True))
                self.assertEqual(select("develop-1", "push", paths), ("game", False))

    @patch("ci_scope.subprocess.run")
    def test_diff_keeps_move_source_and_unusual_names(self, run):
        paths = ["lib/old.dart", "docs/opening-previs/画像\nREADME.md"]
        run.return_value = subprocess.CompletedProcess([], 0, ("\0".join(paths) + "\0").encode())
        self.assertEqual(changed_paths("1" * 40), paths)
        self.assertIn("--no-renames", run.call_args.args[0])
        self.assertIn("-z", run.call_args.args[0])

    @patch("ci_scope.subprocess.run")
    def test_missing_base_falls_back_to_full_checks(self, run):
        self.assertEqual(changed_paths("0" * 40), [])
        self.assertEqual(changed_paths("--bad-ref"), [])
        run.assert_not_called()
        run.return_value = subprocess.CompletedProcess([], 128)
        with patch("builtins.print"):
            paths = changed_paths("a" * 40)
        self.assertEqual(select("develop-1", "pull_request", paths), ("all", True))

    def test_local_dispatch(self):
        # 共通検査からこのテストを呼ぶため、ツールは記録だけ行い再帰実行を防ぐ。
        mock_tools = """
        function python3() { echo python3 "$@"; }
        function dart() { echo dart "$@"; }
        function flutter() { echo flutter "$@"; }
        source "$0"
        """
        for args in ([], ["all"], ["op"], ["game"], ["typo"], ["op", "game"]):
            result = subprocess.run(
                ["bash", "-c", mock_tools, "tools/check.sh", *args],
                cwd=ROOT, capture_output=True, text=True,
            )
            if args in (["typo"], ["op", "game"]):
                self.assertEqual(result.returncode, 2)
                continue
            self.assertEqual(result.returncode, 0, result.stderr)
            out = result.stdout
            self.assertIn("check_docs.py", out)
            self.assertIn("docs_assets_test.py", out)
            self.assertIn("pack_asset_guide_test.py", out)
            flags = "" if args in ([], ["all"]) else f"--scope {args[0]} "
            self.assertIn(f"model_catalog.py {flags}--check", out)
            for item in ("build_ref_gallery.py", "test_spec_v5.py", "test_delivery.py"):
                self.assertEqual(item in out, args != ["game"])
            for item in ("game_models_test.py", "mobile_cd_test.py", "dart ", "flutter "):
                self.assertEqual(item in out, args != ["op"])


class WorkflowTest(unittest.TestCase):
    def test_pr_retarget_and_successive_pushes(self):
        check = (WORKFLOWS / "check.yaml").read_text()
        pr = check.split("\n  pull_request:\n", 1)[1].split("\n\n", 1)[0]
        self.assertIn("edited", pr)
        self.assertEqual(check.count("branches: [main, 'develop-*']"), 2)
        self.assertIn("github.base_ref || github.ref_name", check)
        self.assertIn("github.event_name == 'pull_request' && github.ref || github.run_id", check)
        op = ["docs/opening-previs/README.md"]
        self.assertEqual(select("develop-1", "pull_request", op), ("op", False))
        self.assertEqual(select("main", "pull_request", op), ("all", False))

    def test_distribution_workflows_are_manual_only(self):
        for name in ("pages", "mobile-internal", "android-bootstrap"):
            content = (WORKFLOWS / f"{name}.yaml").read_text()
            events = content.split("\non:\n", 1)[1].split("\n\n", 1)[0]
            self.assertEqual(re.findall(r"^  (\w+):", events, re.M), ["workflow_dispatch"])
        mobile = (WORKFLOWS / "mobile-builds.yaml").read_text()
        self.assertIn("  workflow_call:", mobile)
        self.assertNotIn("secrets.", mobile)
        self.assertNotIn("fastlane android internal", mobile)
        self.assertNotIn("fastlane ios internal", mobile)

    def test_pages_pins_one_main_commit_and_keeps_both_channel_ids(self):
        pages = (WORKFLOWS / "pages.yaml").read_text()
        self.assertEqual(pages.count("if: github.ref == 'refs/heads/main'\n"), 2)
        self.assertEqual(pages.count("uses: actions/checkout@"), 1)
        self.assertIn("ref: ${{ github.sha }}", pages)
        self.assertEqual(re.findall(r'git/ref/heads/([^"]+)', pages), ["main"])
        self.assertIn('if [[ "$GITHUB_SHA" == "$current_main" ]]', pages)
        self.assertEqual(pages.count("bash tools/build_web_preview.sh"), 2)
        self.assertIn("MARS_DEV_TOOLS: 'true'", pages)
        self.assertIn("MARS_DEV_TOOLS: 'false'", pages)
        self.assertIn("MARS_WEB_BASE_HREF: /mars-terraforming/develop/\n", pages)
        for channel in ("main", "develop"):
            self.assertIn(f"MARS_WEB_SAVE_NAMESPACE: mars-terraforming-{channel}\n", pages)
            self.assertIn(f"'{channel}': os.environ['GITHUB_SHA']", pages)
        self.assertIn("if: steps.current.outputs.publish == 'true'", pages)


if __name__ == "__main__":
    unittest.main()
