"""資料索引・モデル台帳・復元を外部通信なしで検証する。"""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_docs
import collect_v2_gallery_models as gallery
import existing_assets as assets
import model_catalog as catalog
import pack_asset_guide as guide
import sync_v2_assets_from_gdrive as sync


class Fixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def write(self, name, value):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(value, encoding="utf-8")
        return p


class DocsTest(Fixture):
    def check(self, local=False):
        tracked = {p.relative_to(self.root) for p in self.root.rglob("*") if p.is_file()}
        with contextlib.redirect_stdout(io.StringIO()):
            return check_docs.check(self.root, tracked, local)

    def test_private_model_archives(self):
        entries = {Path(row["path"]).name: row for row in assets.parse_models_yaml() if "path" in row}
        guide_rows = {Path(r["path"]).name: r for r in guide.entries()}
        for name, size in catalog.OP_ARCHIVE.items():
            row = entries[name]
            self.assertEqual(row["storage"], "archive")
            self.assertEqual(guide_rows[name]["archive"], guide.CURRENT_GUIDE)
            self.assertEqual(sync.restore(self.root/name, row, True), "未取得")
            with self.assertRaisesRegex(ValueError, "Dear_Mars_models"):
                sync.restore(self.root/name, row, False)
            self.assertEqual(int(row["bytes"]), size)
            self.assertEqual(len(row["sha256"]), 64)
            for key in ("drive_id", "drive_folder_id", "tripo_model_id", "tripo_task_id"):
                self.assertFalse(row.get(key))

    def test_fragments_and_legacy_aliases(self):
        self.write("docs/README.md", "[章](a.md#次の-作業-1) [旧](a.md#旧版) [行](a.md#L1-L2)")
        self.write("docs/a.md", '## 次の 作業\n## 次の 作業\n<a name="旧版"></a>\n```\n[例](missing)\n```')
        self.assertEqual(self.check(), [])

    def test_broken_paths_or_anchors_and_orphans_are_errors(self):
        self.write("docs/README.md", "[旧](Gone.md) [節](page.md#old) [行](page.md#L35)")
        self.write("docs/page.md", "# Now")
        self.write("docs/other.md", "[自分](other.md)")
        self.assertEqual(len(self.check()), 4)

    def test_local_media_checked_on_production_machine(self):
        for version in ("v7", "v8"):
            with self.subTest(version=version):
                self.write("docs/README.md", f"[確認](../tools/previs_onecut/assets/{version}_retake_assets/master/film.mp4)")
                self.assertEqual(self.check(), [])
                self.assertEqual(len(self.check(local=True)), 1)

    def test_deeply_nested_list_is_not_a_code_example(self):
        self.write("docs/README.md", "- 索引\n  - 一覧\n    - [資料](a.md)\n    - [旧](missing.md)")
        self.write("docs/a.md", "# 資料")
        errors = self.check()
        self.assertEqual(len(errors), 1)
        self.assertIn("missing.md", errors[0])

    def test_continuation_and_code_block_in_list(self):
        self.write("docs/README.md", "- 親\n  - 子\n    [旧](broken.md)\n"
                   "    ```md\n    - [例](example.md)\n    ```\n    [次](next.md)")
        self.write("docs/next.md", "# 本文")
        errors = self.check()
        self.assertEqual(len(errors), 1)
        self.assertIn("broken.md", errors[0])


class ModelsTest(Fixture):
    def setUp(self):
        super().setUp()
        self.rel = str(assets.ASSETS / "tripo_v2/lunar/p2_01_test.fbx")
        self.source = self.write(self.rel, "original")
        self.record = dict(path=self.rel, sha256=catalog.file_digest(self.source),
                           drive_id="test", storage="drive")
        self.sources = {"p2_01_test": dict(path=self.rel, status="done", reuse_note="")}
        self.out = self.root / assets.ASSETS / "v2_gallery_models"

    def collect(self, check=False):
        with contextlib.redirect_stdout(io.StringIO()):
            return gallery.collect(self.sources, {self.rel: self.record}, self.root, self.out, check)

    def test_op_image_cannot_import_from_game_or_non_image(self):
        table = self.write("docs/opening-previs/tripo-refs/references.tsv", "")
        dirs = self.root / "docs/opening-previs"
        for image in ("assets/title/spacecraft/nasa_mro.glb", "assets/images/mina_joy.png",
                      "docs/opening-previs/tripo-refs/references.tsv"):
            table.write_text(f"image\tmodels\tnote\n{image}\t\ttest\n")
            with patch.object(catalog, "ROOT", self.root), patch.object(catalog, "DOCS", dirs), \
                    patch.object(catalog, "REFERENCES", table), \
                    patch.object(catalog.subprocess, "check_output", return_value=(image + "\0").encode()):
                with self.assertRaisesRegex(ValueError, "OP の参照画像"):
                    catalog.references({})

    def test_changed_bytes_require_explicit_drive_id(self):
        path = catalog.TRIPO / "pipe.fbx"
        old = self.write("models.yaml", 'opening:\n  launch:\n'
                         f'    - path: "{path}"\n      storage: "drive"\n'
                         '      sha256: "before"\n      drive_id: "old-id"\n')
        with patch.object(catalog, "checksums", return_value={path: "before"}):
            self.assertEqual(catalog.saved_drive_ids(old), {"pipe.fbx": "old-id"})
        with patch.object(catalog, "checksums", return_value={path: "after"}):
            self.assertEqual(catalog.saved_drive_ids(old), {})

    def test_stable_identity_and_flow(self):
        self.assertEqual(assets.group_key("p1_28_desk_model_v2.fbx"), "p1_28_desk_model_v2")
        source = self.write("reuse.tsv", "id\tpath\tnote\nr1\ttools/previs_onecut/assets/prop.glb\t近似\n")
        rows = [dict(id="r1", status="reuse")]
        self.assertEqual(assets.gallery_sources(rows, source)["r1"]["reuse_note"], "近似")
        with self.assertRaises(ValueError):
            assets.gallery_sources(rows * 2, source)
        with self.assertRaises(ValueError):
            assets.gallery_sources([], source)
        with self.assertRaises(ValueError):
            assets.gallery_sources([dict(id="missing", status="reuse")], source)

    def test_apollo_sources_and_sidecars_use_same_subtree(self):
        for item in ("crew.fbx", "crew.fbm/texture.jpg"):
            relative = Path("astronaut_male") / item
            self.assertEqual(catalog.apollo_path(relative), Path("interior") / relative)
        self.assertEqual(catalog.apollo_path(Path("lox_tank/tank.fbx")), Path("launch/lox_tank/tank.fbx"))
        for unsafe in ("/tmp/a", "../a"):
            with self.assertRaises(ValueError):
                catalog.apollo_path(Path(unsafe))

    def test_pack_has_no_machine_paths_and_previews_are_local(self):
        rows = list(guide.entries())
        local = {r["path"] for r in rows if not r["drive"] and not r.get("archive")}
        gallery_text = (assets.REPO_ROOT / guide.GALLERY).read_text(encoding="utf-8")
        self.assertNotIn(str(assets.REPO_ROOT), gallery_text)
        self.assertNotRegex(gallery_text, r"(?:file:///|/Users/|/home/)[^\s]+/")
        for row in rows:
            if row["preview"]:
                self.assertIn(row["preview"], local)
            if not row["drive"] and not row.get("archive"):
                self.assertTrue((assets.REPO_ROOT / row["path"]).is_file())
        for record in sync.targets(scene5=True).values():
            self.assertTrue(record["drive_id"])

    def test_unrelated_backup_cannot_be_selected_by_name(self):
        self.write(assets.ASSETS / "tripo_v2/_retake_backup/p2_01_test.fbx", "backup")
        manual = self.write(self.out / "work" / "memo.txt", "manual")
        self.assertEqual(self.collect(), 0)
        self.assertEqual(self.collect(check=True), 0)
        self.assertEqual((self.out / self.source.name).resolve(), self.source.resolve())
        self.assertEqual(manual.read_text(), "manual")

    def test_conflict_is_preserved_without_partial_changes(self):
        original = self.write(self.out / self.source.name, "manual")
        self.assertEqual(self.collect(), 1)
        self.assertEqual(original.read_text(), "manual")
        self.assertFalse((self.out / "README_INDEX.md").exists())

    def test_mismatched_local_file_is_preserved(self):
        local = self.write("local.fbx", "other")
        with patch.object(sync.subprocess, "run") as run:
            with self.assertRaises(ValueError):
                sync.restore(local, self.record, False)
            self.assertEqual(sync.restore(self.source, self.record, False), "照合済み")
            self.assertEqual(sync.restore(self.root / "absent.fbx", self.record, True), "未取得")
            run.assert_not_called()
        self.assertEqual(local.read_text(), "other")

    def test_local_check_distinguishes_missing_and_modified(self):
        table = self.write("materials.tsv", "kind\tpath\tbytes\tsha256\n")
        record = dict(self.record, bytes=self.source.stat().st_size)
        with patch.object(catalog, "ROOT", self.root), patch.object(catalog, "MATERIALS", table), \
                patch.object(catalog, "parse_models_yaml", side_effect=lambda: [record]), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(catalog.check_local(), [])
            self.source.write_text("mismatch")
            self.assertIn("不一致", catalog.check_local()[0])
            record["path"] = "missing.fbx"
            self.assertIn("未復元", catalog.check_local()[0])

    def test_only_verified_download_is_installed(self):
        dest = self.root / "download" / self.source.name

        def download(args, **kwargs):
            (Path(args[-1]) / dest.name).write_text(content)

        with patch.object(sync.subprocess, "run", side_effect=download):
            content = "different"
            with self.assertRaises(ValueError):
                sync.restore(dest, self.record, False)
            self.assertFalse(dest.exists())
            content = "original"
            self.assertEqual(sync.restore(dest, self.record, False), "取得済み")
        self.assertEqual(dest.read_bytes(), self.source.read_bytes())


if __name__ == "__main__":
    unittest.main()
