#!/usr/bin/env python3
"""OPの既存アセット台帳（op/models.yaml + Drive 棚卸し + ローカル参照画像）と、
Tripo v2 の制作表（dearmars_assets_master.csv）との重複・類似候補の突合。

標準ライブラリのみ。build_ref_gallery.py から import して使う。
単体実行すると突合結果を Markdown 表で標準出力へ出す。
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFESTS = REPO_ROOT / "tools/previs_onecut/assets/manifests"
MODELS_YAML = REPO_ROOT / "docs/assets/op/models.yaml"
GAME_MODELS_YAML = REPO_ROOT / "docs/assets/game/models.yaml"
REFS_ROOT = REPO_ROOT / "docs/opening-previs/tripo-refs"
REFERENCES_TSV = REFS_ROOT / "references.tsv"
INVENTORY_JSON = MANIFESTS / "gdrive_dearmars_inventory.json"
MASTER_CSV = MANIFESTS / "dearmars_assets_master.csv"
REUSE_TSV = REFS_ROOT / "v2/reuse.tsv"
ASSETS = MANIFESTS.parent.relative_to(REPO_ROOT)

MODEL_EXTS = {"fbx", "glb", "blend", "gltf"}
IMAGE_EXTS = {"png", "jpg", "jpeg"}
DRIVE_FILE_URL = "https://drive.google.com/file/d/{id}/view"
DRIVE_FOLDER_URL = "https://drive.google.com/drive/folders/{id}"
TRIPO_V2_DRIVE_ROOT = "3Dモデル/tripo_v2"


# ---------------------------------------------------------------- models.yaml
def _parse_value(raw: str):
    raw = raw.strip()
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def parse_models_yaml(path: Path = MODELS_YAML) -> list[dict]:
    """生成済みの定型 YAML を読み取る。既定は OP のみ。"""
    entries: list[dict] = []
    top = sub = None
    cur: dict | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = len(line) - len(line.lstrip())
        body = line.strip()
        if body.startswith("- "):
            cur = {"_top": top, "_sub": sub if indent >= 4 else None}
            entries.append(cur)
            body = body[2:]
        elif indent == 0 and body.endswith(":"):
            top, sub, cur = body[:-1], None, None
            continue
        elif indent == 2 and body.endswith(":"):
            sub, cur = body[:-1], None
            continue
        if cur is None or ":" not in body:
            continue
        key, _, val = body.partition(":")
        cur[key.strip()] = _parse_value(val)
    return entries


# ----------------------------------------------------------------- group keys
_SUFFIX = re.compile(r"_(1k|2k|4k|8k|hero|connected|open|anatomical|v\d+)$")
_RES = re.compile(r"(?:^|_)(1k|2k|4k|8k)(?:_|$)")


def group_key(name: str, rel_path: str = "") -> str:
    stem = name.rsplit(".", 1)[0].lower()
    if re.match(r"p[0-9]+_[0-9]", stem):
        return stem  # 制作 ID の末尾 _v2 も識別子の一部。
    if stem.startswith("tripo_convert_"):
        parts = [p for p in rel_path.split("/") if p]
        # 原本/Scene 05 - FBX/<key>/tripo_convert_*.fbx → <key>
        # tripo_blender/char_von_braun_v40/tripo_convert_*.fbx → char_von_braun
        stem = parts[-2].lower() if len(parts) >= 2 else stem
    if stem.startswith("s05_"):
        stem = stem[4:]
    while True:
        new = _SUFFIX.sub("", stem)
        if new == stem:
            break
        stem = new
    return stem


def resolution_of(name: str, note: str = "") -> str:
    m = _RES.search(name.lower().rsplit(".", 1)[0])
    if m:
        return m.group(1).upper()
    m = re.search(r"Tripo v2 (\dK)", note)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- local images
def collect_local_images() -> dict[str, list[dict]]:
    """対応表から画像を引く。制作機だけにある分割・退避画像を配布用 HTML に含めない。"""
    out: dict[str, list[dict]] = {}
    with REFERENCES_TSV.open(encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            image = Path(row["image"])
            if image.stem.endswith("_4view") and image.parent.name == "v2":
                continue  # _ref.jpg の別名。入力方向は下の分割画像で確認できる。
            models = [m for m in row["models"].split(",") if m]
            stem = re.sub(r"_(?:[34]view|small|medium|\d+variants)$", "", image.stem)
            keys = {group_key(m) for m in models} or {group_key(stem.removesuffix("_ref"))}
            if image.parent.name.endswith("_views"):
                kind = {"01_front": "正面", "02_right": "右", "03_back": "背面", "04_left": "左"}[image.stem]
            elif image.stem.endswith(("4view", "3view")):
                kind = image.stem[-5] + "面図"
            else:
                kind = "参照画像"
            for key in sorted(keys):
                out.setdefault(key, []).append({"path": row["image"], "kind": kind})
    return out


# ---------------------------------------------------------------- catalog
def build_catalog() -> dict:
    """既存アセットを group_key 単位にまとめる。"""
    yaml_entries = parse_models_yaml()
    inv = json.loads(INVENTORY_JSON.read_text(encoding="utf-8")) if INVENTORY_JSON.is_file() else {"roots": {}}
    drive_entries = [dict(e, root=rn) for rn, r in inv["roots"].items() for e in r["entries"]]
    drive_by_id = {e["id"]: e for e in drive_entries}

    note_by_model: dict[str, str] = {}
    for e in yaml_entries:
        if "image" in e:
            for m in e.get("models") or []:
                note_by_model.setdefault(m, e.get("note", ""))

    groups: dict[str, dict] = {}

    def grp(key: str) -> dict:
        return groups.setdefault(key, {
            "key": key, "forms": [], "images": [], "drive_images": [],
            "yaml_category": "", "flags": set(), "self_v2": False,
        })

    seen_drive: set[str] = set()
    for e in yaml_entries:
        path = e.get("path")
        if not path or "image" in e:
            continue
        name = path.rsplit("/", 1)[-1]
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        rel = e.get("drive_path") or path
        key = group_key(name, rel)
        is_v2 = "tripo_v2" in path
        g = grp(key)
        g["self_v2"] = g["self_v2"] or is_v2
        did = e.get("drive_id")
        d = drive_by_id.get(did) if did else None
        if did and d:
            seen_drive.add(did)
        local = (REPO_ROOT / path).is_file() if not path.startswith("/") else False
        g["forms"].append({
            "name": name, "fmt": ext.upper(), "bytes": e.get("bytes") or (d or {}).get("size_bytes"),
            "res": resolution_of(name, note_by_model.get(name, "")),
            "storage": e.get("storage", ""), "yaml_path": path,
            "drive_id": did, "drive_exists": bool(d),
            "drive_rel": (d or {}).get("rel_path", ""),
            "drive_url": DRIVE_FILE_URL.format(id=did) if did else "",
            "local_exists": local, "in_yaml": True,
            "kind": "原本" if e.get("storage") == "drive_source" else "加工後",
        })
        g["yaml_category"] = g["yaml_category"] or f"{e['_top']}/{e['_sub']}"

    # Drive にあるが models.yaml にないモデル/画像
    for d in drive_entries:
        if d["is_folder"] or d["id"] in seen_drive:
            continue
        ext = d["ext"]
        parts = d["rel_path"].split("/")
        if ext in MODEL_EXTS:
            key = group_key(d["name"], d["rel_path"])
            g = grp(key)
            g["self_v2"] = g["self_v2"] or "tripo_v2" in parts
            g["forms"].append({
                "name": d["name"], "fmt": ext.upper(), "bytes": d["size_bytes"],
                "res": resolution_of(d["name"]), "storage": "drive", "yaml_path": "",
                "drive_id": d["id"], "drive_exists": True, "drive_rel": d["rel_path"],
                "drive_url": d["web_url"] or DRIVE_FILE_URL.format(id=d["id"]),
                "local_exists": False, "in_yaml": False, "kind": "Drive のみ",
            })
        elif ext in IMAGE_EXTS and parts[0] == "image" and len(parts) >= 3:
            g = grp(group_key(parts[1]))
            g["drive_images"].append({"name": d["name"], "rel": d["rel_path"],
                                      "url": d["web_url"] or DRIVE_FILE_URL.format(id=d["id"])})

    # 同名ファイルの二重（Drive 上の重複アップロード等）をまとめ、重複数を記録する
    for g in groups.values():
        by_name: dict[tuple, dict] = {}
        for f in g["forms"]:
            # 同名の Git 素材は配置先ごとに表示する。
            identity = f["yaml_path"] if f["storage"] == "git" else f["name"]
            first = by_name.setdefault((identity, f["fmt"]), f)
            first.setdefault("dup_ids", [])
            if first is not f:
                if f["drive_id"]:
                    first["dup_ids"].append(f["drive_id"])
                first["drive_exists"] = first["drive_exists"] or f["drive_exists"]
                first["in_yaml"] = first["in_yaml"] or f["in_yaml"]
        g["forms"] = list(by_name.values())
        for f in g["forms"]:
            if f["drive_exists"]:
                f["drive_state"] = "drive"
            elif f["storage"] == "archive":
                f["drive_state"] = "archive"
            elif f["storage"] in ("drive", "drive_source"):
                f["drive_state"] = "missing"   # 台帳は Drive 保管だが棚卸しに実体なし
            else:
                f["drive_state"] = "git"       # 台帳上 Git 管理（Drive に置かない方針）

    for key, imgs in collect_local_images().items():
        grp(key)["images"].extend(imgs)

    for g in groups.values():
        g["drive_actual"] = any(f["drive_exists"] for f in g["forms"])
        g["yaml_listed"] = any(f["in_yaml"] for f in g["forms"])
        g["drive_only"] = any(f["drive_exists"] and not f["in_yaml"] for f in g["forms"])
        g["yaml_only"] = any(f["in_yaml"] and not f["drive_exists"] for f in g["forms"])
        g["dup_on_drive"] = any(f.get("dup_ids") for f in g["forms"])
        g["flags"] = set()
        if g["yaml_only"]:
            g["flags"].add("yaml_only")
        if g["drive_only"]:
            g["flags"].add("drive_only")
    return {"groups": groups, "inventory_generated": inv.get("generated_at", "")}


def images_for(catalog: dict, key: str) -> list[dict]:
    """自分の画像＋実体を持たない上位グループ（env_savanna_acacia 等）の画像。"""
    g = catalog["groups"][key]
    imgs = list(g["images"])
    for k, o in catalog["groups"].items():
        if k != key and not o["forms"] and key.startswith(k + "_"):
            imgs.extend(i for i in o["images"] if i not in imgs)
    return imgs


# ---------------------------------------------------------------- matching
# 新規 ID 正規表現 → [(既存グループキー, 理由)]。緩め。強=意味が同一/代替可、弱=関連あり。
HINTS: list[tuple[str, list[tuple[str, str, str]]]] = [
    # ---- Phase 1 発射場（p1_01〜11 は同 ID の v2 FBX が Drive tripo_v2 にある）
    (r"p1_01_s1_fin|p1_02_interstage|p1_03_interstage", [
        ("saturn_v_stage1_spent", "弱", "Scene5 第1段（尾翼・段間の流用元候補）"),
        ("saturn_v_full", "弱", "Scene5 Saturn V 全体"),
        ("saturn_v_upper_stage", "弱", "Scene5 上段")]),
    (r"p1_04_service_module", [
        ("ship_s06_csm", "強", "Scene6 CSM 8K（機械船＋SPS を含む）"),
        ("ship_apollo_csm", "弱", "CSM 旧版")]),
    (r"p1_05_cable_tunnel", [("saturn_v_full", "弱", "Saturn V 全体（外部配管を含む）")]),
    (r"p1_06_rcs_pod", [("ship_s06_csm", "弱", "CSM に RCS ポッド"), ("ship_apollo_csm", "弱", "CSM 旧版")]),
    (r"p1_07_hammerhead|p1_08_swing|p1_09_swing", [
        ("launch_tower_section", "強", "Scene5 発射タワー区画"),
        ("prop_saturn_v_lut", "弱", "Saturn V + 発射台(LUT) 旧版")]),
    (r"p1_10_mlp|p1_11_crawler|p1_12_pad_rail", [
        ("prop_saturn_v_lut", "強", "発射台(LUT) 旧版"),
        ("pad_equipment_pipes", "弱", "Scene5 パッド配管"),
        ("pad_rubble_gravel", "弱", "Scene5 パッド砂利"),
        ("pad_barrier_cables", "弱", "Scene5 パッド柵・ケーブル"),
        ("prop_vab_complex", "弱", "VAB 複合施設")]),
    (r"p1_13_pipe_rack", [
        ("pad_equipment_pipes", "強", "Scene5 パッド配管"),
        ("water_deluge_manifold", "強", "Scene5 散水マニホールド配管")]),
    (r"p1_14_transformer|p1_15_control_box", [
        ("pad_equipment_pipes", "弱", "Scene5 パッド設備"),
        ("prop_vab_complex", "弱", "VAB 複合施設")]),
    (r"p1_15_control_box", [("control_stick", "弱", "Scene5 操縦桿（制御盤の参考）")]),
    (r"p1_16_lightning", [("launch_tower_section", "弱", "Scene5 発射タワー区画")]),
    (r"p1_17_water_tower", [
        ("water_deluge_manifold", "弱", "Scene5 散水マニホールド（給水系）"),
        ("launch_tower_section", "弱", "Scene5 発射タワー区画")]),
    (r"p1_18_lox_tanker", [("lox_tank", "弱", "Scene5 LOX タンク（タンクローリー参考）")]),
    (r"p1_22_guardrail", [("pad_barrier_cables", "強", "Scene5 パッド柵・ケーブル")]),
    # 工房
    (r"p1_23_drafting_table", [
        ("prop_workshop_chair", "弱", "工房の椅子（同工房セット）"),
        ("prop_pencil_cup", "弱", "製図机上の小物"),
        ("prop_workshop_desk_tools_set", "弱", "工房の机と工具（参照画像のみ）")]),
    (r"p1_24_bankers_lamp", [("prop_bankers_lamp", "強", "バンカーズランプ（既存GLB）")]),
    (r"p1_25_t_square", [
        ("s04_brass_ruler", "弱", "Scene4 真鍮定規（Forma 造形）"),
        ("prop_set_squares", "弱", "三角定規（T定規は無い）"),
        ("prop_protractor", "弱", "分度器（同製図セット）")]),
    (r"p1_26_set_square", [
        ("prop_set_squares", "強", "三角定規（既存GLB）"),
        ("prop_protractor", "弱", "分度器（同製図セット）")]),
    (r"p1_27_brass_compass", [
        ("prop_drafting_compass", "強", "製図コンパス（既存GLB）"),
        ("s04_drafting_compass", "強", "Scene4 製図コンパス（Forma 造形）"),
        ("s04_brass_compass_case", "弱", "Scene4 真鍮コンパスケース")]),
    (r"p1_28_desk_model_v2", [
        ("prop_model_rocket_1", "強", "模型ロケット（小）"),
        ("prop_model_rocket_2", "強", "模型ロケット（中）"),
        ("prop_model_rocket_3_saturn_v", "弱", "模型ロケット（サターンV）")]),
    (r"p1_29_desk_model_saturn", [
        ("prop_model_rocket_3_saturn_v", "強", "模型ロケット（サターンV）"),
        ("prop_model_rocket_1", "弱", "模型ロケット（小）"),
        ("prop_model_rocket_2", "弱", "模型ロケット（中）")]),
    (r"p1_28_|p1_29_", [("prop_workshop_desk_tools_set", "弱", "工房の机と工具（参照画像のみ）")]),
    (r"p1_30_vintage_bookshelf", [
        ("prop_shelf_books_row", "強", "書棚の本の列"),
        ("prop_workshop_books", "弱", "工房の本")]),
    (r"p1_31_stacked_books", [
        ("prop_workshop_books", "強", "工房の本（既存GLB）"),
        ("prop_shelf_books_row", "弱", "書棚の本の列")]),
    (r"p1_32_blueprint_rolls", [
        ("prop_workshop_books", "弱", "工房の紙もの小物"),
        ("tex_saturn_v_blueprint_clean", "弱", "Saturn V 設計図テクスチャ（図面柄）")]),
    # ---- Phase 2 月面
    (r"p2_0[1-5]_lm_", [
        ("apollo_lunar_module", "強", "LM（Git 管理の apollo_lunar_module.glb）"),
        ("ship_s06_lm", "強", "Scene6 LM 8K（ユーザー承認済み・一体モデル）"),
        ("ship_apollo_lm", "強", "LM 旧版（一体）")]),
    (r"p2_06_lunar_astronaut", [
        ("char_astronaut_apollo_male", "強", "アポロ飛行士（男性）"),
        ("char_astronaut_apollo_female", "強", "アポロ飛行士（女性）"),
        ("astronaut_male", "弱", "Scene5 船内飛行士"),
        ("astronaut_female", "弱", "Scene5 船内飛行士")]),
    (r"p2_07_hero_helmet", [
        ("char_astronaut_apollo_male", "弱", "ヘルメット込みの飛行士"),
        ("char_astronaut_apollo_female", "弱", "ヘルメット込みの飛行士")]),
    (r"p2_06_|p2_07_|p3_04_", [("宇宙飛行士", "弱", "Drive image/宇宙飛行士 の参考画像")]),
    (r"p2_08_lunar_flag", [("tex_international_flag_clean", "強", "国際旗テクスチャ（布面に流用）")]),
    (r"p2_09_lunar_boulder_l1", [
        ("env_lunar_boulder_a", "強", "月面の岩 A"), ("env_lunar_boulder_b", "弱", "月面の岩 B"),
        ("env_lunar_boulder_c", "弱", "月面の岩 C")]),
    (r"p2_1[0-3]_", [
        ("env_lunar_boulder_a", "強", "月面の岩 A"), ("env_lunar_boulder_b", "強", "月面の岩 B"),
        ("env_lunar_boulder_c", "強", "月面の岩 C")]),
    (r"p2_16_chest_camera", [("space_camera", "弱", "Scene5 宇宙カメラ")]),
    # ---- Phase 3 AURORA
    (r"p3_01_aurora_cockpit", [
        ("ship_aurora_cockpit_detail", "強", "オーロラ号の操縦席（既存GLB）"),
        ("ship_aurora_36m", "強", "オーロラ号 全体（既存GLB）"),
        ("cockpit_window", "弱", "Scene5 コックピット窓（Forma）")]),
    (r"p3_02_aurora_seat", [
        ("seat", "強", "Scene5 座席"),
        ("ship_aurora_cockpit_detail", "弱", "オーロラ号の操縦席"),
        ("prop_apollo_cockpit_chair", "弱", "アポロ船内の座席")]),
    (r"p3_03_aurora_console", [
        ("console_main", "強", "Scene5 メインコンソール"),
        ("ship_aurora_cockpit_detail", "弱", "オーロラ号の操縦席"),
        ("panel_breaker", "弱", "Scene5 ブレーカーパネル")]),
    (r"p3_04_aurora_pilot", [
        ("char_astronaut_mars_future", "強", "火星の未来の飛行士"),
        ("char_astronaut_apollo_male", "弱", "アポロ飛行士")]),
    (r"p3_(0[5-9]|1[0-9])_", [("ship_aurora_36m", "弱", "オーロラ号 全体（既存GLB・分割元）")]),
    (r"p3_14_main_engine", [
        ("prop_f1_engine_bell", "弱", "F-1 エンジンのベル（ノズル形状の参考）"),
        ("rocket_engines_f1", "弱", "Scene5 F-1 エンジン")]),
    (r"p3_1[1-2]_propellant", [("lox_tank", "弱", "Scene5 LOX タンク")]),
    (r"p3_19_pipe", [("wall_pipes", "弱", "Scene5 壁配管"), ("pad_equipment_pipes", "弱", "パッド配管")]),
    # ---- Phase 4 先史サバンナ
    (r"p4_01_woolly_mammoth", [
        ("char_mammoth", "強", "マンモス（既存GLB／走行アニメ付き）"),
        ("char_mammoth_s02", "強", "Scene2 採用版 anatomical マンモス"),
        ("anim_mammoth_run", "弱", "マンモス走行アニメ")]),
    (r"p4_02_hunter_a", [("char_hunter_a", "強", "ハンターA"), ("char_hunter_b", "弱", "ハンターB"),
                         ("char_hunter_c", "弱", "ハンターC"), ("anim_hunter_a_run", "弱", "ハンターA走行アニメ")]),
    (r"p4_03_hunter_b", [("char_hunter_b", "強", "ハンターB"), ("char_hunter_a", "弱", "ハンターA"),
                         ("char_hunter_c", "弱", "ハンターC"), ("anim_hunter_b_run", "弱", "ハンターB走行アニメ")]),
    (r"p4_04_hunter_c", [("char_hunter_c", "強", "ハンターC"), ("char_hunter_a", "弱", "ハンターA"),
                         ("char_hunter_b", "弱", "ハンターB"), ("anim_hunter_c_run", "弱", "ハンターC走行アニメ")]),
    (r"p4_05_stone_spear", [("prop_prehistoric_spear", "強", "槍（既存GLB）")]),
    (r"p4_06_stone_axe", [("prop_prehistoric_spear", "弱", "同系統の石器小物")]),
    (r"p4_07_acacia_tree_a", [("env_savanna_acacia_a", "強", "サバンナのアカシア A"),
                              ("env_savanna_acacia_b", "弱", "サバンナのアカシア B")]),
    (r"p4_08_acacia_tree_b", [("env_savanna_acacia_b", "強", "サバンナのアカシア B"),
                              ("env_savanna_acacia_a", "弱", "サバンナのアカシア A")]),
    (r"p4_09_|p4_10_", [("env_lunar_boulder_a", "弱", "岩（月面用。形状の流用余地）"),
                        ("env_s02_sandstone_shelves", "弱", "Scene2 砂岩の棚（岩質の流用余地）")]),
]

_STOP = {"a", "b", "c", "l1", "l2", "m1", "m2", "stage", "ring", "panel", "module", "block", "cluster",
         "set", "small", "rocks", "tool", "tools", "main", "pod", "box", "table", "mast", "arm", "nasa",
         "savanna", "lunar", "aurora", "apollo", "p1", "p2", "p3", "p4", "prop", "env", "char", "ship", "v2",
         "tree", "grass", "rock", "gold", "foil"}


def _tokens(s: str) -> set[str]:
    return {t for t in re.split(r"[_\W]+", s.lower()) if t and not re.fullmatch(r"\d+", t) and t not in _STOP}


def master_rows() -> list[dict]:
    with MASTER_CSV.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def gallery_sources(rows=None, reuse_tsv=REUSE_TSV) -> dict[str, dict]:
    """各制作 ID の実体。候補の類似度やローカルの同名バックアップでは選ばない。"""
    with reuse_tsv.open(encoding="utf-8", newline="") as f:
        reuse = {}
        for item in csv.DictReader(f, delimiter="\t"):
            rid = item["id"]
            if rid in reuse or not item["note"].strip():
                raise ValueError(f"重複または理由のない流用: {rid}")
            reuse[rid] = item
    sources = {}
    seen = set()
    for row in master_rows() if rows is None else rows:
        rid, status = row["id"], row["status"]
        if rid in seen or not re.fullmatch(r"[a-zA-Z0-9_]+", rid):
            raise ValueError(f"制作 ID の重複または不正値: {rid}")
        seen.add(rid)
        note = ""
        if status == "done":
            path = ASSETS / "tripo_v2" / row["output_subdir"] / f"{rid}.fbx"
        elif status == "reuse":
            if rid not in reuse:
                raise ValueError(f"流用先が未登録: {rid}")
            item = reuse.pop(rid)
            path, note = Path(item["path"]), item["note"]
        elif status in {"todo", "retake"}:
            continue
        else:
            raise ValueError(f"制作状態が不正: {rid} / {status}")
        if ASSETS not in path.parents or ".." in path.parts:
            raise ValueError(f"制作素材の範囲外: {path}")
        sources[rid] = {**row, "path": path.as_posix(), "reuse_note": note}
    if reuse:
        raise ValueError(f"制作表の状態と異なる流用指定: {sorted(reuse)}")
    return sources


def _find_group(groups: dict, key: str) -> dict | None:
    if key in groups:
        return groups[key]
    # 前方一致（char_mammoth_s02 → s02 系）
    for k, g in groups.items():
        if k == key or k.startswith(key + "_") or key.startswith(k + "_"):
            return g
    return None


def match_all(rows: list[dict], catalog: dict) -> dict[str, list[dict]]:
    """新規 ID → 候補 [{group, strength, reason}]。強→弱の順。"""
    groups = {k: g for k, g in catalog["groups"].items() if not g["self_v2"]}
    result: dict[str, list[dict]] = {}
    for r in rows:
        rid = r["id"].strip()
        found: dict[str, dict] = {}
        for pattern, hints in HINTS:
            if re.search(pattern, rid):
                for key, strength, reason in hints:
                    g = _find_group(groups, key)
                    if g and (g["key"] not in found or (strength == "強" and found[g["key"]]["strength"] != "強")):
                        found[g["key"]] = {"group": g["key"], "strength": strength, "reason": reason}
        # 自動：ID/名前トークンの重なり（弱）
        rtok = _tokens(rid)
        for k, g in groups.items():
            if k in found:
                continue
            shared = rtok & _tokens(k)
            if shared:
                found[k] = {"group": k, "strength": "弱", "reason": "名前トークン一致: " + ", ".join(sorted(shared))}
        result[rid] = sorted(found.values(), key=lambda c: (c["strength"] != "強", c["group"]))
    return result


def self_v2_info(catalog: dict, rid: str) -> dict | None:
    """同一 ID の v2 FBX（既に生成済み）があれば返す。"""
    g = catalog["groups"].get(group_key(rid + ".fbx"))
    return g if g and g["self_v2"] else None


# ----------------------------------------------------------------- CLI
def _fmt_size(b) -> str:
    if not b:
        return "—"
    return f"{b / 1e6:.1f}MB"


def main() -> int:
    cat = build_catalog()
    rows = master_rows()
    res = match_all(rows, cat)
    print("| 新規ID | 新規名 | 既存候補 | 形式・サイズ・Drive実体 | 既存画像/4面図 | 備考 |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        rid = r["id"].strip()
        cs = res[rid]
        selfg = self_v2_info(cat, rid)
        cells = []
        for c in cs[:6]:
            g = cat["groups"][c["group"]]
            fm = ", ".join(sorted({f["fmt"] for f in g["forms"]})) or "—"
            sz = _fmt_size(max((f["bytes"] or 0 for f in g["forms"]), default=0))
            cells.append((c, g, fm, sz))
        print(f"| {rid} | {r['asset_name']} | " + "<br>".join(f"{c['group']}[{c['strength']}]" for c, *_ in cells)
              + " | " + "<br>".join(f"{fm}/{sz}/{'Drive有' if g['drive_actual'] else 'Drive無'}" for c, g, fm, sz in cells)
              + " | " + "<br>".join(("有" if g["images"] else "無") for c, g, *_ in cells)
              + f" | {'同ID FBX生成済' if selfg else ''} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
