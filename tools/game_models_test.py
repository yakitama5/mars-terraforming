"""Tripo の制作段階と台帳の相互独立性をネットワークなしで検査する。"""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import game_models
import model_catalog as catalog
from existing_assets import GAME_MODELS_YAML, MODELS_YAML, parse_models_yaml


def glb(**kwargs):
    data = json.dumps({"asset": {"version": "2.0"}, **kwargs}).encode()
    data += b" " * (-len(data) % 4)
    return (b"glTF" + (2).to_bytes(4, "little") + (20 + len(data)).to_bytes(4, "little")
            + len(data).to_bytes(4, "little") + b"JSON" + data)


class GameModelsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.files = set()
        self.item = dict(asset_id="habitat_a", category="buildings", status="planned")
        self.manifest = self.root / game_models.MANIFEST
        self.manifest.parent.mkdir(parents=True)

    def collect(self, *items):
        payload = {"version": 1, "models": items}
        self.manifest.write_text(json.dumps(payload))
        return game_models.collect(self.root, self.files, catalog.file_digest, {})

    @staticmethod
    def source(name="original.fbx", id_="source-id"):
        return dict(file=name, bytes=4, drive_id=id_, sha256=hashlib.sha256(b"test").hexdigest())

    def ready(self):
        self.item.update(status="ready", tripo_task_id="task-01", tripo_model_id="model-01",
                         drive_folder_id="folder-01", source=self.source())

    def adopt(self):
        self.ready()
        path = game_models.RUNTIME / "habitat_a.glb"
        local = self.root / path
        local.parent.mkdir(parents=True)
        local.write_bytes(glb())
        self.files.add(path)
        self.item.update(status="adopted", runtime=path.as_posix())
        return local

    def test_plan_and_generation_do_not_invent_a_model(self):
        groups, images, rows = self.collect(self.item)
        self.assertEqual((len(groups), images, rows[0]["status"]), (0, [], "計画中"))
        self.item.update(status="generating")
        with self.assertRaisesRegex(ValueError, "タスク ID"):
            self.collect(self.item)
        self.item.update(tripo_task_id="mesh-01", drive_folder_id="folder-01",
                         references=[self.source("front.jpg", "front-id")])
        groups, images, rows = self.collect(self.item)
        self.assertFalse(groups)
        self.assertEqual(images[0]["models"], [])
        self.assertEqual(rows[0]["status"], "生成中")

    def test_source_edit_and_runtime_round_trip(self):
        path = self.adopt()
        self.item.update(edit=self.source("work.blend", "work-id"),
                         references=[self.source("front.png", "front-id")])
        tables = catalog.render("game", *self.collect(self.item))
        doc = self.root / "models.yaml"
        doc.write_text(tables[GAME_MODELS_YAML])
        source, edit, result, image = parse_models_yaml(doc)
        self.assertEqual(source["derived_path"], edit["path"])
        self.assertEqual(edit["derived_path"], result["path"])
        self.assertEqual(edit["source_path"], source["path"])
        self.assertEqual(result["source_path"], edit["path"])
        self.assertEqual(result["sha256"], catalog.file_digest(path))
        self.assertIsNone(result["drive_id"])
        self.assertEqual(image["models"], [r["path"] for r in (source, edit, result)])
        self.assertEqual(source["reference_images"], [image["image"]])
        self.assertEqual(source["drive_id"], "source-id")
        self.assertIn("/d/front-id/view", tables[GAME_MODELS_YAML.with_suffix(".md")])

    def test_two_assets_may_have_the_same_local_name(self):
        self.ready()
        other = dict(self.item, asset_id="habitat_b", drive_folder_id="other-folder",
                     source=self.source(id_="second-source"))
        groups, _, _ = self.collect(self.item, other)
        a, b = groups["game", "buildings"]
        self.assertNotEqual(a["path"], b["path"])
        self.assertNotEqual(a["drive_id"], b["drive_id"])
        with self.assertRaises(ValueError):
            self.collect(self.item, dict(other, source=self.source()))

    def test_missing_duplicate_and_unsafe_records_fail(self):
        self.ready()
        for bad in [dict(asset_id="../op"), dict(asset_id="A"), dict(category="unknown"),
                    dict(tripo_model_id="https://invalid.test/signed?key=abc"),
                    dict(source=self.source("../source.fbx")), dict(source=self.source("private.blend")),
                    dict(source={**self.source(), "bytes": True}), dict(source={**self.source(), "sha256": "old"}),
                    dict(source=self.source(id_="folder-01")), dict(url="private"),
                    dict(status="planned"), dict(status="adopted")]:
            with self.subTest(field=list(bad)[0]), self.assertRaises(ValueError):
                self.collect({**self.item, **bad})
        with self.assertRaisesRegex(ValueError, "制作 ID"):
            self.collect(self.item, self.item)
        self.item.pop("tripo_model_id")
        with self.assertRaises(ValueError):
            self.collect(self.item)

    def test_wrong_runtime_and_unregistered_glb_rejected(self):
        local = self.adopt()
        with self.assertRaises(ValueError):
            self.collect(dict(self.item, runtime="tools/previs_onecut/assets/models/nasa_saturn_v.glb"))
        with self.assertRaises(ValueError):
            self.collect(dict(self.item, runtime="assets/game/models/other.glb"))
        with self.assertRaisesRegex(ValueError, "未登録"):
            self.collect()
        local.unlink()
        with self.assertRaisesRegex(ValueError, "Git 登録"):
            self.collect(self.item)
        local.symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, "Git 登録"):
            self.collect(self.item)

    def test_reference_cannot_point_outside_private_folder(self):
        self.ready()
        for image in ("/tmp/a.png", "../../front.jpg", "bad.txt", "image.png?key=x", r"folder\photo.jpg"):
            with self.subTest(image=image), self.assertRaises(ValueError):
                self.collect(dict(self.item, references=[self.source(image, "image-1")]))
        with self.assertRaises(ValueError):
            self.collect(dict(self.item, references=[self.source("front.jpg", "a"),
                                                     self.source("Front.jpg", "b")]))

    def test_duplicate_json_fields_rejected_at_every_depth(self):
        for payload in ('{"version":1,"models":[{}],"models":[]}',
                        '{"version":1,"models":[{"asset_id":"a","asset_id":"b"}]}'):
            self.manifest.write_text(payload)
            with self.assertRaisesRegex(ValueError, "項目が重複"):
                game_models.collect(self.root, set(), catalog.file_digest, {})

    def test_folder_and_file_ids_do_not_overlap(self):
        self.ready()
        for folder in ("folder-01", "source-id"):
            other = dict(self.item, asset_id="habitat_b", drive_folder_id=folder,
                         source=self.source(id_="second-source"))
            for pair in [(self.item, other), (other, self.item)]:
                with self.assertRaisesRegex(ValueError, "重複"):
                    self.collect(*pair)

    def test_public_runtime_cannot_be_a_renamed_private_source(self):
        path = self.adopt()
        source = dict(self.source("raw.glb", "raw-id"), sha256=catalog.file_digest(path),
                      bytes=path.stat().st_size)
        other = dict(asset_id="other", category="vehicles", status="ready", tripo_model_id="second",
                     drive_folder_id="folder-02", source=source)
        for items in [(dict(self.item, source=source),), (self.item, other), (other, self.item)]:
            with self.assertRaisesRegex(ValueError, "非公開原本"):
                self.collect(*items)

    def test_public_glb_cannot_embed_local_paths_urls_or_external_textures(self):
        path = self.adopt()
        for data in [b"other format", glb(extras={"origin": "file:///tmp/src"}),
                     glb(extras={"original": "https://example.test/asset?signature=test"}),
                     glb(images=[{"uri": "../original.jpg"}]), glb(buffers=[{"uri": "original.bin"}])]:
            path.write_bytes(data)
            with self.assertRaises(ValueError):
                self.collect(self.item)

    def test_private_image_in_data_uri_or_binary_buffer_is_not_a_public_texture(self):
        local = self.adopt()
        self.item.update(references=[self.source("front.png", "front-id")])
        # 参照画像のダミー本体は4バイトの test、同一画像を二通りの格納形式でテストする。
        inline = glb(images=[{"uri": "data:image/png;base64,dGVzdA=="}])
        binary = glb(images=[{"bufferView": 0, "mimeType": "image/png"}],
                     buffers=[{"byteLength": 4}], bufferViews=[{"buffer": 0, "byteLength": 4}])
        binary += (4).to_bytes(4, "little") + b"BIN\0test"
        binary = binary[:8] + len(binary).to_bytes(4, "little") + binary[12:]
        for data in (inline, binary):
            local.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "非公開の参照画像"):
                self.collect(self.item)
        local.write_bytes(binary[:-4] + b"edit")
        self.collect(self.item)

    def test_game_only_never_loads_op_inputs(self):
        with patch.object(catalog, "saved_drive_ids", side_effect=AssertionError), \
                patch.object(catalog, "op_models", side_effect=AssertionError):
            outputs = catalog.outputs_for("game")
        self.assertEqual(set(outputs), {GAME_MODELS_YAML, GAME_MODELS_YAML.with_suffix(".md")})
        with self.assertRaises(ValueError):
            catalog.outputs_for("game", {"original.fbx": "op-id"})

    def test_op_only_never_loads_game_inputs(self):
        with patch.object(game_models, "collect", side_effect=AssertionError):
            outputs = catalog.outputs_for("op")
        self.assertEqual(set(outputs), {MODELS_YAML, MODELS_YAML.with_suffix(".md"), catalog.MATERIALS})
        self.assertNotIn("assets/title/spacecraft/", outputs[MODELS_YAML])

    def test_no_private_file_can_be_force_added(self):
        with patch.object(catalog.subprocess, "check_output", return_value=b".game-models/x/a.png\0"):
            with self.assertRaisesRegex(ValueError, "非公開"):
                catalog.outputs_for("all")

    def test_unassigned_model_is_detected_during_integration(self):
        with patch.object(catalog.subprocess, "check_output", return_value=b"misc/lost.blend\0"):
            with self.assertRaisesRegex(ValueError, "用途が不明"):
                catalog.outputs_for("all")


if __name__ == "__main__":
    unittest.main()
