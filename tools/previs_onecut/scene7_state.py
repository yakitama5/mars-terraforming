"""Scene06の入口と、最終2コマでの火星・題字・機体位置を照合する。"""
import json
import numpy as np

MOTION_SHA = "a1fe8a90fac98ba3c096d69ee6f5f742f350907557abf8006a680963d98d2916"


def matrix(obj):
    return [list(row) for row in obj.matrix_world]


def state(sc):
    obj = sc.objects
    title = obj["title"]
    ship = obj["AUR_glass_aft_flank_1"].parent
    assert title.parent == sc.camera and title.type == "MESH"
    alpha = next(n for n in title.active_material.node_tree.nodes if n.type == "VALUE")
    return dict(
        camera_position=list(sc.camera.matrix_world.translation),
        camera_quaternion_wxyz=list(sc.camera.matrix_world.to_quaternion()),
        clip=[sc.camera.data.clip_start, sc.camera.data.clip_end],
        gold_world=matrix(obj["Gold visor"]),
        helmet_world=matrix(obj["Gold visor"].parent),
        mars_world=matrix(obj["Mars"]),
        ship_world=matrix(ship),
        title=dict(text="Dear Mars", world=matrix(title), alpha=alpha.outputs[0].default_value,
                   vertices=len(title.data.vertices)),
        visible={k: not obj[k].hide_render for k in (
            "Gold visor", "Lunar noon", "Sun_Ship", "Mars", "title", "title_glow",
            "title_shadow", "AUR_glass_aft_flank_1")},
    )


def audit(sc, folder, data, end):
    prior = json.loads((folder.parent / "scene06/end_state.json").read_text())
    start = data["snapshots"][0]
    assert end["frame"] == 264 and end["previous"]["frame"] == 263
    assert start["color"] == prior["color"] and start["lens_mm"] == prior["lens_mm"]
    assert sc.render.use_motion_blur
    for a, b in ((start["camera_world"], prior["camera_world"]),
                 (start["gold_world"], prior["visor"]["world"]),
                 (start["helmet_world"], prior["helmet"]["world"])):
        assert np.allclose(a, b, atol=1e-6, rtol=0)
    assert start["visible"]["Lunar noon"] and not start["visible"]["Mars"]
    assert not start["visible"]["title"]
    metrics = json.loads((folder / "motion_metrics_iter_2.json").read_text())["frames"]
    assert len(metrics) == 264
    for row in metrics:
        sc.frame_set(row["frame"])
        cam = sc.camera
        q = np.array(cam.matrix_world.to_quaternion(), dtype=float)
        q /= np.linalg.norm(q)
        reference = np.array(row["quat"], dtype=float)
        reference /= np.linalg.norm(reference)
        assert np.linalg.norm(np.asarray(cam.matrix_world.translation)-row["pos"]) < 1e-5
        assert abs(abs(np.dot(q, reference)) - 1.) < 1e-10, (row["frame"],q,row["quat"])
        assert abs(cam.data.lens-row["lens"]) < 1e-5
        assert abs(sc.view_settings.exposure-row["ev"]) < 1e-5
        assert sc.objects["title"].hide_render == (row["frame"] < 193)
        assert sc.objects["Lunar noon"].hide_render == (row["frame"] >= 49)
        assert sc.objects["Sun_Ship"].hide_render == (row["frame"] < 49)
        if row["frame"] >= 193:
            assert abs(state(sc)["title"]["alpha"]-row["title_alpha"]) < 1e-6
    for a in (end, end["previous"]):
        assert a["visible"]["title"] and a["visible"]["Mars"] and a["color"][-1] <= -23
        assert a["title"]["vertices"] and a["title"]["alpha"] == 1.
        a["projected"] = {k: metrics[a["frame"]-1]["subjects"][k] for k in ("Mars","title","AURORA")}
    spectrum = json.loads((folder / "spectrum_2.json").read_text())
    end["join06_preview"] = spectrum["seam"]
    end["last_rgb_preview"] = spectrum["reverse"]["264"]["rgb"]
    assert end["join06_preview"]["previous192"]["delta_max"] <= 5
    assert end["last_rgb_preview"][-1] <= 1
    end["packed_sha256"] = data["sha256"]
    end["motion_cache"] = dict(path="assets/motion_cache/scene07_p3_04_pilot.fbx",
                               sha256=MOTION_SHA)
    end["source06_sha256"] = prior["packed_sha256"]
    end["modules"] = ["scene7_v2", "aurora_assembly_v2", "scene1_v2", "scene1_v2_plan", "v2_asset_loader"]
    end["continuity"] = "最終画は火星と題字を残したまま露出で暗転。映像は試写版で検証。本番描画は別途実行。"
