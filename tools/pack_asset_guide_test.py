"""用途ごとの検索範囲、原本と実装版の対応、配布ファイルの保全を検査する。"""

import hashlib
import io
import json
import re
import struct
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pack_asset_guide as guide


class AssetGuideTest(unittest.TestCase):
    def test_separate_catalogs_and_local_links(self):
        for scope, other in (("op", "game"), ("game", "op")):
            with self.subTest(scope=scope), patch.dict(guide.CATALOGS, {other: None}):
                rows = list(guide.entries(scope))
                page = guide.page(scope, rows)
                paths = {r["path"] for r in rows}
                local = {r["path"] for r in rows if not r["drive"] and not r.get("archive")}
                members = local | {p.as_posix() for p in guide.support_files(scope)}
                self.assertIn(f"docs/assets/{scope}/models.yaml", members)
                self.assertNotIn(f"docs/assets/{other}/models.yaml", members)
                self.assertNotIn("/blob/develop/", page)
                for href in re.findall(r'href="([^"]+)"', page):
                    if not href.startswith(("https:", "#")):
                        self.assertIn(href, members | {"SHA256SUMS.txt"})
                for row in rows:
                    self.assertTrue(paths.issuperset(row["links"]))
                    if row["preview"]:
                        self.assertIn(row["preview"], local)
                if scope == "op":
                    self.assertIn("docs/assets/materials.tsv", members)
                    self.assertFalse(any(n.startswith(("assets/", "docs/game/")) for n in members))
                else:
                    self.assertNotIn("docs/assets/materials.tsv", members)
                    self.assertFalse(any(n.startswith(("tools/", "docs/opening-previs/", ".game-models/"))
                                         for n in members))
                    self.assertNotIn("絵コンテ", page)
                    self.assertIn(guide.GITHUB + "docs/assets/game/models.md", page)

    def test_op_archive_is_searchable_without_a_local_file(self):
        record = dict(_top="opening", _sub="spacecraft", storage="archive", sha256="5" * 64,
                      path="tools/previs_onecut/assets/models/legacy.glb")
        url = guide.GITHUB + "docs/opening-previs/render-inputs.md#動画とモデルの保管先"
        for item in (record, dict(record, drive_id=None)):
            rows = list(guide.index_rows("op", [item]))
            self.assertEqual(rows[0]["archive"], url)
            self.assertFalse(rows[0]["drive"])
            self.assertIsNone(rows[0]["bytes"])
            self.assertIn("旧ZIP", rows[0]["label"])
        with patch.object(guide, "entries", return_value=rows), patch.object(guide, "subprocess"), \
                patch.object(guide, "outputs_for", return_value={}), patch.object(guide, "support_files", return_value=[]):
            files = dict(guide.contents("op"))
        self.assertEqual(set(files), {"index.html"})
        self.assertIn(url, files["index.html"].decode())
        self.assertIn(record["path"], files["index.html"].decode())
        with self.assertRaisesRegex(ValueError, "旧 ZIP"):
            list(guide.index_rows("op", [dict(record, drive_id="drive-id")]))
        with self.assertRaisesRegex(ValueError, "旧 ZIP"):
            list(guide.index_rows("game", [dict(record, _top="game", path="assets/game/models/legacy.glb")]))

    def test_private_references_and_same_named_sources(self):
        records = []
        for key in ("habitat", "crawler"):
            base = f".game-models/{key}"
            source, edit, image = f"{base}/model.glb", f"{base}/model.blend", f"{base}/front.png"
            runtime = f"assets/game/models/{key}.glb"
            info = {"asset_id": key, "bytes": 10, "sha256": "1" * 64}
            model = {**info, "_top": "game", "_sub": "other", "reference_images": [image]}
            records.extend([
                dict(model, path=source, role="source", storage="drive", drive_id=key + "_a", derived_path=edit),
                dict(model, path=edit, role="edit", storage="drive", drive_id=key + "_b",
                     source_path=source, derived_path=runtime),
                dict(model, path=runtime, role="runtime", storage="git", source_path=edit),
                dict(info, image=image, storage="drive", drive_id=key + "_c", note=key, models=[source, edit, runtime]),
            ])
        rows = {r["path"]: r for r in guide.index_rows("game", records)}
        self.assertEqual(len(rows), 8)
        for row in rows.values():
            self.assertFalse(row["preview"])
            self.assertEqual(bool(row["drive"]), row["path"].startswith(".game-models/"))
            self.assertTrue(all(rows[p]["asset_id"] == row["asset_id"] for p in row["links"]))
        self.assertEqual(set(rows[runtime]["links"]), {edit, image})
        self.assertEqual(set(rows[edit]["links"]), {source, runtime, image})
        self.assertEqual(set(rows[image]["links"]), {source, edit, runtime})
        with self.assertRaises(ValueError):
            list(guide.index_rows("game", [dict(records[-1], drive_id="")]))

    def test_distribution_checks_include_glb_metadata(self):
        from game_models import check_game_data

        def model(value):
            data = json.dumps({"asset": {"version": "2.0", "extras": {"source": value}}}).encode()
            data += b" " * (-len(data) % 4)
            return struct.pack("<4sIII4s", b"glTF", 2, 20 + len(data), len(data), b"JSON") + data

        check_game_data("model.glb", model("source.fbx"))
        for value in ("/Users/example/private", "https://example.test/asset?signature=test"):
            for name, body in (("models.yaml", value.encode()), ("model.glb", model(value))):
                with self.subTest(name=name, value=value), self.assertRaisesRegex(
                    ValueError, "制作機固有のパスまたは一時 URL"
                ):
                    check_game_data(name, body)

    def test_notices_link_to_packed_files_first(self):
        text = "[同梱](../models/a.glb) [別領域](../../docs/notice.md)"
        updated = guide.notice_links("assets/credits/README.md", text, {"assets/models/a.glb"})
        self.assertEqual(updated, f"[同梱](../models/a.glb) [別領域]({guide.GITHUB}docs/notice.md)")

    def test_archive_root_manifest_and_no_overwrite(self):
        content = b"<html></html>"
        digest = hashlib.sha256(content).hexdigest()
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()), \
                patch.object(guide, "contents", return_value=[("index.html", content)]) as contents:
            for scope, top in (("op", "Dear_Mars_assets"), ("game", "Dear_Mars_game_assets")):
                output = Path(directory) / f"custom-{scope}.zip"
                if scope == "op":
                    guide.pack(output)
                else:
                    guide.pack(output, scope)
                contents.assert_called_with(scope)
                with self.assertRaises(FileExistsError):
                    guide.pack(output, scope)
                with zipfile.ZipFile(output) as archive:
                    self.assertEqual(archive.read(top + "/index.html"), content)
                    self.assertEqual(archive.read(top + "/SHA256SUMS.txt").decode(), f"{digest}  index.html\n")


if __name__ == "__main__":
    unittest.main()
