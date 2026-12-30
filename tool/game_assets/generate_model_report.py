#!/usr/bin/env python3
"""ゲーム用 3D モデル100点のサムネイルと、オフラインで開ける HTML 一覧を生成・検査する。

python3 -B tool/game_assets/generate_model_report.py                 # 変更分だけ描画して更新
python3 -B tool/game_assets/generate_model_report.py --skip-render   # 計測値と HTML だけを更新
python3 -B tool/game_assets/generate_model_report.py --check         # 生成物が最新かを検査
"""

import argparse
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE))
from check_budget import (GLB_TOTAL_MAX, RUNTIME, SCENE_TOTAL_MAX, converted_scenes, inspect_glb,  # noqa: E402
                          load_plan, scene_bytes, split_glb, texture_images)

BLENDER = os.environ.get("BLENDER", "/opt/homebrew/bin/blender")
REPORT = ROOT / "docs/assets/game/report"
INDEX, THUMBS = REPORT / "index.html", REPORT / "thumbs"
TEMPLATE = HERE / "model_report_template.html"
CATALOG = ROOT / "lib/rendering/city_model_catalog.dart"
TRIPO = ROOT / "docs/assets/game/tripo.json"
BASELINE = HERE / "baseline_metrics.json"
DATA_BLOCK = re.compile(r'<script type="application/json" id="report-data">(.*?)</script>', re.S)
PRIVATE = re.compile(r"/Users/|/home/|/private/|/var/folders/|/tmp/|file://|localhost|127\.0\.0\.1|https?://|"
                     r"X-Amz-|Signature=|[\w.+-]+@[\w-]+\.\w+", re.I)

# (接尾辞, カメラの方位, 仰角)。方位0は glTF の正面（+Z）。
VIEWS = (("", 35, 28), ("_back", 215, 42))
IMAGE_SIZE, QUALITY, SAMPLES, FILL = 480, 82, 24, 0.76
SLATE = (.0185, .0208, .0252, 1)
ACCENTS = {"mars": "#b85d35", "earth": "#4b8b5e", "moon": "#8a909b", "common": "#6ec8d4"}

# Issue #87 で Tripo HD から作り直した原本。残る92点は以前の原本を焼き直した。
REGENERATED = {
    "mars_hab_dome_v1", "mars_hab_dome_v3", "mars_hab_ug_v1", "mars_greenhouse_v1",
    "mars_ice_mine_v1", "mars_workshop_v1", "mars_power_solar_v1", "mars_power_rtg_v1",
}

# ターン制 M1（アルカディア、地区は常に Lv.1）の画面に出るモデル。city_model_catalog.dart の選択規則に従う。
# 地下居住はクレーターの区画だけで、その番号（14、20）は偶数なので v2 は出ない。
M1_USED = {
    "mars_hab_dome_v1", "mars_hab_dome_v2", "mars_hab_ug_v1", "mars_ice_mine_v1", "mars_ice_mine_v2",
    "mars_greenhouse_v1", "mars_greenhouse_v2", "mars_workshop_v1", "mars_workshop_v2",
    "mars_power_solar_v1", "mars_power_solar_v2", "mars_power_rtg_v1", "veh_const_rover_v1", "veh_const_crane_v1",
}
M1_USED_PREFIXES = ("const_", "env_mars_", "prop_mars_", "veh_mars_")

# 制作 ID → (日本語名, 使用地区・施設・建設段階)
LABELS = {
    "mars_hab_dome_v1": ("ドーム居住棟 1型", "火星・居住地区 Lv.1（偶数区画）"),
    "mars_hab_dome_v2": ("ドーム居住棟 2型（双子ドーム）", "火星・居住地区 Lv.1（奇数区画）と Lv.2"),
    "mars_hab_dome_v3": ("ドーム居住棟 3型（複合拠点）", "火星・居住地区 Lv.3（放置型）"),
    "mars_hab_ug_v1": ("地下居住区 1型（岩盤の入口）", "火星・クレーターの居住地区 Lv.1（偶数区画）"),
    "mars_hab_ug_v2": ("地下居住区 2型（クレーター壁）", "火星・クレーターの居住地区 Lv.1（奇数区画）と Lv.2"),
    "mars_hab_ug_v3": ("地下居住区 3型（中央昇降路）", "火星・クレーターの居住地区 Lv.3（放置型）"),
    "mars_ice_mine_v1": ("採氷施設 1型", "火星・採氷／資源採取地区 Lv.1（偶数区画）"),
    "mars_ice_mine_v2": ("採氷施設 2型（二連タンク）", "火星・採氷／資源採取地区 Lv.1（奇数区画）と Lv.2"),
    "mars_ice_mine_v3": ("採氷施設 3型（深部掘削）", "火星・資源採取地区 Lv.3（放置型）"),
    "mars_greenhouse_v1": ("温室 1型（三連トンネル）", "火星・温室地区 Lv.1（偶数区画）"),
    "mars_greenhouse_v2": ("温室 2型（四連アーチ）", "火星・温室地区 Lv.1（奇数区画）と Lv.2"),
    "mars_greenhouse_v3": ("温室 3型（球形バイオドーム）", "火星・温室地区 Lv.3（放置型）"),
    "mars_workshop_v1": ("工房 1型（3D プリント）", "火星・工房／工業地区 Lv.1（偶数区画）"),
    "mars_workshop_v2": ("工房 2型（焼結炉）", "火星・工房／工業地区 Lv.1（奇数区画）と Lv.2"),
    "mars_workshop_v3": ("工房 3型（重工業の組立工場）", "火星・工業地区 Lv.3（放置型）"),
    "mars_power_solar_v1": ("太陽光発電所 1型", "火星・発電地区 Lv.1（尾根以外の偶数区画）"),
    "mars_power_solar_v2": ("太陽光発電所 2型（追尾式）", "火星・発電地区 Lv.1（尾根以外の奇数区画）と Lv.2"),
    "mars_power_rtg_v1": ("小型原子力発電ユニット", "火星・発電地区 Lv.1（尾根）と Lv.3"),
    "mars_lab_v1": ("火星研究棟 1型", "火星・現地研究地区 Lv.1（放置型）"),
    "mars_lab_v2": ("火星研究棟 2型", "火星・現地研究地区 Lv.2 以上（放置型）"),
    "veh_const_rover_v1": ("建設ローバー", "建設中の搬入車両（居住・温室・発電）、研究施設の工事"),
    "veh_const_crane_v1": ("タワークレーン", "建設中の揚重機（全天体）"),
    "const_site_marker_v1": ("測量標識セット", "建設の第1段階（整地）と着工待ち"),
    "const_pad_flat_v1": ("平基礎", "建設の第2段階（基礎）・標準"),
    "const_pad_dome_v1": ("円形基礎", "建設の第2段階（基礎）・ドーム居住棟と月面基地"),
    "const_pad_pit_v1": ("掘削ピット", "建設の第2段階（基礎）・地下居住と採氷"),
    "const_frame_dome_v1": ("ドームの骨組み", "建設の第3段階（骨組み）・ドーム居住棟と月面基地"),
    "const_frame_ug_v1": ("地下入口の骨組み", "建設の第3段階（骨組み）・地下居住"),
    "const_frame_ice_v1": ("掘削やぐらの骨組み", "建設の第3段階（骨組み）・採氷"),
    "const_frame_green_v1": ("温室の骨組み", "建設の第3段階（骨組み）・温室と水耕温室"),
    "const_frame_work_v1": ("鉄骨の骨組み", "建設の第3段階（骨組み）・工房と標準の建物"),
    "const_frame_power_v1": ("発電架台の骨組み", "建設の第3段階（骨組み）・発電"),
    "const_module_drop_v1": ("吊り下げモジュール", "建設の第3段階でクレーンが下ろす部材"),
    "const_scaffold_v1": ("作業足場", "建設の第3段階と工事中の区画"),
    "veh_mars_dozer_v1": ("火星ブルドーザー", "火星・建設の第1段階（整地）"),
    "veh_mars_hauler_v1": ("火星ダンプトラック", "火星・工房の建設中の搬入車両"),
    "veh_mars_mobile_crane_v1": ("移動式クレーン", "火星・温室と発電の建設中の揚重機"),
    "veh_mars_excavator_v1": ("火星ショベル", "火星・地下居住と採氷の建設中の掘削車両"),
    "veh_mars_press_rover_v1": ("与圧探査ローバー", "火星・完成した地区を訪れる車両"),
    "veh_mars_drone_v1": ("火星ドローン", "火星・完成した地区を訪れる小型ヘリ"),
    "env_mars_rock_a": ("風化した岩塊", "火星の景観・平地の岩場"),
    "env_mars_rock_b": ("堆積岩の露頭", "火星の景観・尾根の岩場"),
    "env_mars_rock_c": ("玄武岩の岩塊", "火星の景観・クレーターの岩場"),
    "env_mars_ice_a": ("層状の氷の露頭", "火星の景観・氷層"),
    "env_mars_ice_b": ("氷の結晶群", "火星の景観・氷層"),
    "env_mars_mineral_a": ("赤鉄鉱の鉱脈", "火星の景観・鉱床"),
    "prop_mars_tank_v1": ("極低温貯蔵タンク", "火星・完成した地区の脇の設備"),
    "prop_mars_sphere_tank_v1": ("球形ガスタンク", "火星・完成した地区の脇の設備"),
    "prop_mars_comm_dish_v1": ("深宇宙通信アンテナ", "火星・完成した地区の脇の設備"),
    "prop_mars_crate_stack_v1": ("積み重ねたコンテナ", "火星・完成した地区の脇の設備"),
    "prop_mars_solar_aux_v1": ("補助太陽電池", "火星・完成した地区の脇の設備"),
    "prop_mars_beacon_v1": ("誘導灯と気象センサー", "火星・完成した地区の脇の設備"),
    "earth_housing_v1": ("低層住宅", "地球・住宅地区 Lv.1"),
    "earth_housing_v2": ("中層集合住宅", "地球・住宅地区 Lv.2"),
    "earth_housing_v3": ("緑化高密度住宅", "地球・住宅地区 Lv.3"),
    "earth_campus_v1": ("研究棟", "地球・研究地区 Lv.1"),
    "earth_campus_v2": ("科学キャンパス", "地球・研究地区 Lv.2 以上"),
    "earth_industry_v1": ("のこぎり屋根の工場", "地球・工業地区 Lv.1"),
    "earth_industry_v2": ("大型製造プラント", "地球・工業地区 Lv.2 以上"),
    "earth_solar_v1": ("太陽光発電所", "地球・発電地区 Lv.1"),
    "earth_solar_v2": ("大規模太陽光発電所", "地球・発電地区 Lv.2 以上"),
    "earth_spaceport_v1": ("宇宙港", "地球・宇宙港地区 Lv.1"),
    "earth_spaceport_v2": ("大型宇宙港", "地球・宇宙港地区 Lv.2 以上"),
    "earth_space_elevator_v1": ("宇宙エレベーター地上駅", "地球・宇宙エレベーター"),
    "earth_hq_tower_v1": ("宇宙機関の本部タワー", "地球・デルタ湾岸の本部"),
    "earth_river_bridge_v1": ("石造りの歩道橋", "地球の景観・川の橋"),
    "moon_outpost_v1": ("月面基地 1型（円筒モジュール）", "月・月面基地 Lv.1（偶数区画）"),
    "moon_outpost_v2": ("月面基地 2型（焼結ドーム）", "月・月面基地 Lv.1（奇数区画）と Lv.2 以上"),
    "moon_solar_v1": ("月面太陽光タワー", "月・月面発電地区 Lv.1（偶数区画）"),
    "moon_solar_v2": ("月面太陽光タワー群", "月・月面発電地区 Lv.1（奇数区画）と Lv.2 以上"),
    "moon_extractor_v1": ("月面採氷機", "月・月面資源地区 Lv.1（偶数区画）"),
    "moon_extractor_v2": ("レゴリス処理炉", "月・月面資源地区 Lv.1（奇数区画）と Lv.2 以上"),
    "moon_spaceport_v1": ("月面着陸場", "月・月面打ち上げ基地 Lv.1（偶数区画）"),
    "moon_spaceport_v2": ("月面打ち上げ基地", "月・月面打ち上げ基地 Lv.1（奇数区画）と Lv.2 以上"),
    "fac_base_lab_v1": ("初期研究所", "研究施設 base_lab（単独では配置されず、本部の景観に含まれる）"),
    "fac_b01_hydroponic_v1": ("水耕温室", "研究施設 B01"),
    "fac_b13_food_depot_v1": ("食品検査・保管棟", "研究施設 B13"),
    "fac_r01_analysis_v1": ("資源分析所", "研究施設 R01"),
    "fac_r05_ice_rig_v1": ("採氷区", "研究施設 R05（月・火星の氷層）"),
    "fac_r07_water_plant_v1": ("水処理棟", "研究施設 R07"),
    "fac_r15_fab_lab_v1": ("部品造形工房", "研究施設 R15"),
    "fac_e09_battery_v1": ("蓄電池棟", "研究施設 E09"),
    "fac_e10_electrolysis_v1": ("水電解・ガス貯蔵棟", "研究施設 E10"),
    "fac_e13_grid_hub_v1": ("配電センター", "研究施設 E13"),
    "fac_m08_maint_bay_v1": ("整備センター", "研究施設 M08"),
    "fac_m25_reusable_hangar_v1": ("再使用機の回収・整備棟", "研究施設 M25（地球）"),
    "fac_m13_lunar_hangar_v1": ("月面シャトル整備棟", "研究施設 M13（月）"),
    "sc_cargo_rocket_v1": ("再使用貨物ロケット", "地球・宇宙港地区と研究施設 M25 の駐機"),
    "sc_lunar_shuttle_v1": ("月面シャトル", "月・月面打ち上げ基地と研究施設 M13 の駐機"),
    "veh_moon_rover_v1": ("月面ローバー", "月・建設中の車両と、完成した地区を訪れる車両"),
    "veh_earth_truck_v1": ("建設トラック", "地球・建設中の車両"),
    "veh_earth_car_v1": ("小型電気自動車", "地球・完成した地区を訪れる車両"),
    "env_earth_tree_broad_a": ("広葉樹 A", "地球の景観・植生"),
    "env_earth_tree_broad_b": ("広葉樹 B", "地球の景観・植生"),
    "env_earth_tree_pine_a": ("針葉樹", "地球の景観・植生"),
    "env_earth_rock_a": ("苔むした岩", "地球の景観・岩場"),
    "env_moon_rock_a": ("月の岩塊", "月の景観・岩場"),
    "env_moon_ice_a": ("月の氷結晶", "月の景観・氷層"),
    "prop_earth_park_v1": ("小公園セット", "地球・住宅地区と研究地区の脇"),
    "prop_service_yard_v1": ("サービスヤード", "地球と月・完成した地区の脇の設備"),
}


# --- 計測値と台帳の統合 ----------------------------------------------------------------------------

def catalog_scopes():
    source = CATALOG.read_text(encoding="utf-8")
    return dict(re.findall(r"CityModelAsset\(\s*'(\w+)',\s*'\w+',\s*CityModelPlanetScope\.(\w+)", source))


def texture_slots(document, info):
    slots = []
    for role, index in texture_images(document).items():
        image = document["images"][index]
        slots.append({"slot": role, "size": info["textures"][role], "mime": image.get("mimeType"),
                      "bytes": document["bufferViews"][image["bufferView"]]["byteLength"]})
    return slots


def embedded(html):
    """生成済み HTML に埋め込んだデータ。"""
    found = DATA_BLOCK.search(html)
    if not found:
        raise ValueError("report-data がありません")
    return json.loads(found[1])


def previous_models():
    try:
        return {m["asset_id"]: m for m in embedded(INDEX.read_text(encoding="utf-8"))["models"]}
    except (OSError, ValueError, KeyError):
        return {}


def build_data(rendered):
    """rendered: 制作 ID → サムネイルの元にした GLB の SHA-256。"""
    plan, scopes, scenes, previous = load_plan(), catalog_scopes(), converted_scenes(), previous_models()
    tripo = {m["asset_id"]: m for m in json.loads(TRIPO.read_text(encoding="utf-8"))["models"]}
    baseline = {m["asset_id"]: m for m in json.loads(BASELINE.read_text(encoding="utf-8"))["models"]}
    for name, keys in (("lib の CityModelCatalog", scopes), ("tripo.json", tripo), ("baseline_metrics.json", baseline),
                       ("LABELS", LABELS), ("GLB", {p.stem for p in RUNTIME.glob("*.glb")})):
        if set(keys) != set(plan):
            raise ValueError(f"{name} と計画の制作 ID が一致しません: {sorted(set(keys) ^ set(plan))}")
    models = []
    for key, spec in plan.items():
        path = RUNTIME / f"{key}.glb"
        data = path.read_bytes()
        info, document = inspect_glb(data), split_glb(data)[0]
        sha, made, before = hashlib.sha256(data).hexdigest(), tripo[key], baseline[key]
        size, _ = scene_bytes(path, scenes)
        old = previous.get(key, {})
        if size is None and old.get("sha256") == sha:
            size = old.get("fsceneb_bytes")  # 未ビルドの環境では、同じ GLB を計測した値を残す。
        low, high = info["min"], info["max"]
        roles = info["textures"]
        models.append({
            "asset_id": key, "label_ja": LABELS[key][0], "usage_ja": LABELS[key][1], "planet": scopes[key],
            "used_in_m1": key in M1_USED or key.startswith(M1_USED_PREFIXES),
            "regenerated_issue87": key in REGENERATED,
            **{k: spec[k] for k in ("index", "phase", "category", "tier", "target_tris", "max_verts", "tex_size",
                                    "pbr_tex_size", "footprint_unit", "prompt")},
            "tris": info["tris"], "verts": info["verts"], "materials": info["materials"], "glb_bytes": len(data),
            "fsceneb_bytes": size, "sha256": sha, "generator": info["generator"],
            "bbox": {"width": round(high[0] - low[0], 4), "height": round(high[1] - low[1], 4),
                     "depth": round(high[2] - low[2], 4), "min_y": round(low[1], 4)},
            "textures": texture_slots(document, info), "has_normal": "normal" in roles, "has_orm": "orm" in roles,
            "has_tangents": info["tangents"],
            "status": made["status"], "tripo_task_id": made["tripo_task_id"],
            "tripo_model_id": made["tripo_model_id"], "source_bytes": made["source"]["bytes"],
            "drive_id": made["source"]["drive_id"],
            "before_tris": before["tris"], "before_verts": before["verts"], "before_tex_size": before["tex_size"],
            "before_glb_bytes": before["glb_bytes"], "before_fsceneb_bytes": before["fsceneb_bytes"],
            "before_has_pbr": before["pbr"],
            "thumb": f"thumbs/{key}.webp", "thumb_back": f"thumbs/{key}_back.webp",
            "thumb_glb_sha256": rendered.get(key), "glb": f"../../../../{path.relative_to(ROOT).as_posix()}",
        })
    return {"version": 1, "limits": {"glb": GLB_TOTAL_MAX, "fsceneb": SCENE_TOTAL_MAX}, "models": models}


def build_html(data):
    # 文字列中の < をすべて退避し、script 要素が途中で閉じないようにする。
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    payload = payload.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return TEMPLATE.read_text(encoding="utf-8").replace("__REPORT_DATA__", payload)


# --- 検査 ----------------------------------------------------------------------------------------

def webp_size(blob):
    """非可逆・可逆・拡張 WebP の (幅, 高さ)。"""
    if blob[:4] != b"RIFF" or blob[8:12] != b"WEBP":
        raise ValueError("WebP ではありません")
    kind = blob[12:16]
    if kind == b"VP8 ":
        width, height = struct.unpack_from("<HH", blob, 26)
        return width & 0x3FFF, height & 0x3FFF
    if kind == b"VP8L":
        bits = struct.unpack_from("<I", blob, 21)[0]
        return (bits & 0x3FFF) + 1, (bits >> 14 & 0x3FFF) + 1
    return tuple(int.from_bytes(blob[i:i + 3], "little") + 1 for i in (24, 27))


def check():
    errors, plan = [], load_plan()
    if not INDEX.is_file():
        return [f"{INDEX.relative_to(ROOT)} がありません"]
    html = INDEX.read_text(encoding="utf-8")
    try:
        shown = embedded(html)["models"]
    except (ValueError, KeyError) as error:
        return [f"埋め込みデータを読めません: {error}"]
    if len(shown) != 100 or [m["asset_id"] for m in shown] != list(plan):
        errors.append(f"収録が計画の100点と一致しません（{len(shown)} 点）")
    for model in shown:
        key = model["asset_id"]
        path = RUNTIME / f"{key}.glb"
        sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        if model["sha256"] != sha:
            errors.append(f"{key}: GLB のハッシュが一致しません")
        if model["thumb_glb_sha256"] != sha:
            errors.append(f"{key}: サムネイルが現在の GLB より古い版です")
        if model["fsceneb_bytes"] is None:
            errors.append(f"{key}: .fsceneb が未計測です")
        for name in (model["thumb"], model["thumb_back"]):
            try:
                if webp_size((REPORT / name).read_bytes()) != (IMAGE_SIZE, IMAGE_SIZE):
                    errors.append(f"{name}: 寸法が {IMAGE_SIZE}px 四方ではありません")
            except (OSError, ValueError, struct.error) as error:
                errors.append(f"{name}: 読めません ({error})")
    expected = {f"{key}{suffix}.webp" for key in plan for suffix, *_ in VIEWS}
    extra = {p.name for p in THUMBS.glob("*")} - expected
    if extra:
        errors.append(f"計画にない画像があります: {sorted(extra)}")
    for path in [INDEX, *THUMBS.glob("*.webp")]:
        found = PRIVATE.search(path.read_bytes().decode("latin-1") if path != INDEX else html)
        if found and (path == INDEX or found[0].startswith("/Users")):
            errors.append(f"{path.name}: 私的なパスまたは URL があります: {found[0]}")
    if "innerHTML" in html:
        errors.append("innerHTML は使いません")
    if not errors and html != build_html(build_data({m["asset_id"]: m["thumb_glb_sha256"] for m in shown})):
        errors.append("index.html が現在の計測値・台帳・テンプレートと一致しません（--skip-render で更新）")
    return errors


# --- Blender の中で動く描画 ---------------------------------------------------------------------------

def render_in_blender(keys):
    import bpy
    from mathutils import Matrix, Vector

    scopes = catalog_scopes()

    def linear(value):
        channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return (*(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels), 1)

    def direction(azimuth, elevation):
        a, e = math.radians(azimuth), math.radians(elevation)
        return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))

    def material(name, color, roughness=.9, emission=0.0):
        made = bpy.data.materials.new(name)
        made.use_nodes = True
        shader = next(n for n in made.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = linear(color)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Emission Color"].default_value = linear(color)
        shader.inputs["Emission Strength"].default_value = emission
        return made

    def ring(name, inner, outer, z, surface, segments=128):
        points = [(r * math.cos(t), r * math.sin(t), z) for r in (inner, outer)
                  for t in (2 * math.pi * i / segments for i in range(segments))]
        faces = [(i, (i + 1) % segments, segments + (i + 1) % segments, segments + i) for i in range(segments)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([(x, y, z) for x, y, z in points], [], [f[::-1] for f in faces])
        mesh.materials.append(surface)
        made = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(made)

    def light(kind, energy, color, position, target, size=1.0):
        data = bpy.data.lights.new(kind, kind)
        data.energy, data.color = energy, color
        if kind == "AREA":
            data.size = size
        else:
            data.angle = math.radians(4)
        made = bpy.data.objects.new(kind, data)
        made.location = position
        made.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(made)
        return made

    def background(scene):
        """カメラには暗いスレート、反射と環境光には明るい灰色を見せる。"""
        world = bpy.data.worlds.new("studio")
        world.use_nodes = True
        nodes, links = world.node_tree.nodes, world.node_tree.links
        nodes.clear()
        path, mix, out = (nodes.new(n) for n in ("ShaderNodeLightPath", "ShaderNodeMixShader", "ShaderNodeOutputWorld"))
        ambient, slate = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeBackground")
        ambient.inputs["Color"].default_value = (.62, .72, .85, 1)
        ambient.inputs["Strength"].default_value = .32
        # AgX を通した後の表示色が #14171c になる明るさ。
        slate.inputs["Color"].default_value = SLATE
        links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        links.new(ambient.outputs[0], mix.inputs[1])
        links.new(slate.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs[0])
        scene.world = world

    def frame(camera, points, center, radius, toward):
        """外接球から距離を決め、投影した外形が画面の FILL を占めるまで寄せる。"""
        right = Vector((0, 0, 1)).cross(toward).normalized()  # 水平を保つ（傾きと浮きを見分けるため）
        rotation = Matrix((right, toward.cross(right), toward)).transposed()
        half = math.tan(camera.data.angle / 2)
        local = [rotation.transposed() @ (p - center) for p in points]
        x = y = 0.0
        distance = radius / math.sin(camera.data.angle / 2) / FILL
        for _ in range(8):
            us = [(p.x - x) / (distance - p.z) for p in local]
            vs = [(p.y - y) / (distance - p.z) for p in local]
            x += (max(us) + min(us)) / 2 * distance
            y += (max(vs) + min(vs)) / 2 * distance
            distance *= max(max(us) - min(us), max(vs) - min(vs)) / 2 / half / FILL
            distance = max(distance, radius * 1.05)
        location = center + rotation @ Vector((x, y, distance))
        camera.matrix_world = Matrix.Translation(location) @ rotation.to_4x4()
        camera.data.clip_start, camera.data.clip_end = distance / 100, distance * 100

    for key in keys:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        bpy.ops.import_scene.gltf(filepath=str(RUNTIME / f"{key}.glb"))
        bpy.context.view_layer.update()
        points = [o.matrix_world @ v.co for o in scene.objects if o.type == "MESH" for v in o.data.vertices]
        low, high = (Vector(f(p[a] for p in points) for a in range(3)) for f in (min, max))
        center = (low + high) / 2
        radius = max((p - center).length for p in points)
        spread = max(math.hypot(p.x, p.y) for p in points)

        base = -spread * .004
        ring("stage", 1e-5, spread * 1.22, base, material("stage", "#30353d"))
        ring("accent", spread * 1.1, spread * 1.14, base * .5,
             material("accent", ACCENTS[scopes[key]], emission=.35))
        scale = material("scale", "#8d96a3", emission=.12)
        for diameter in (.5, 1.0):
            if diameter / 2 < spread * 1.22:
                ring(f"scale{diameter}", diameter / 2 - spread * .006, diameter / 2, base * .5, scale)

        background(scene)
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = SAMPLES
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.max_bounces = 4
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
        scene.render.resolution_x = scene.render.resolution_y = IMAGE_SIZE
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "WEBP"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.image_settings.quality = QUALITY
        scene.render.use_stamp = False
        for name in ("use_stamp_filename", "use_stamp_date", "use_stamp_time", "use_stamp_render_time",
                     "use_stamp_scene", "use_stamp_camera", "use_stamp_frame", "use_stamp_hostname"):
            setattr(scene.render, name, False)
        camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        camera.data.lens = 85
        scene.collection.objects.link(camera)
        scene.camera = camera

        for suffix, azimuth, elevation in VIEWS:
            # 照明はカメラと一緒に回し、背面も同じ条件で比べられるようにする。
            lights = [
                light("SUN", 3.4, (1, .93, .82), center + direction(azimuth - 30, 36), center),
                light("AREA", 34 * radius ** 2, (.72, .84, 1), center + direction(azimuth + 60, 25) * radius * 4,
                      center, radius * 3),
                light("AREA", 80 * radius ** 2, (1, .82, .62), center + direction(azimuth + 165, 40) * radius * 4,
                      center, radius * 2),
            ]
            frame(camera, points, center, radius, direction(azimuth, elevation))
            # 書き出し途中の画像を採用しないよう、別名で保存してから置き換える。
            target = THUMBS / f"{key}{suffix}.webp"
            partial = THUMBS / f".{key}{suffix}.partial.webp"
            scene.render.filepath = str(partial)
            bpy.ops.render.render(write_still=True)
            partial.replace(target)
            for made in lights:
                bpy.data.objects.remove(made)
        print(f"RESULT {key}", flush=True)


def render(keys, workers):
    """制作 ID を等分し、Blender ごとに続けて描画する。描画できた制作 ID を返す。"""
    THUMBS.mkdir(parents=True, exist_ok=True)
    workers = max(1, min(workers, len(keys)))
    threads = max(1, (os.cpu_count() or 4) // workers)

    def run(chunk):
        process = subprocess.run(
            [BLENDER, "--background", "--factory-startup", "--threads", str(threads), "--python-exit-code", "1",
             "--python", str(Path(__file__).resolve()), "--", "--render-worker", ",".join(chunk)],
            cwd=ROOT, capture_output=True, text=True)
        done = {line[7:] for line in process.stdout.splitlines() if line.startswith("RESULT ")}
        return done, set(chunk) - done, (process.stderr or process.stdout)[-1500:]

    finished = set()
    with ThreadPoolExecutor(workers) as pool:
        for future in as_completed([pool.submit(run, keys[i::workers]) for i in range(workers)]):
            done, failed, log = future.result()
            finished |= done
            print(f"描画 {len(finished)}/{len(keys)}", flush=True)
            if failed:
                print(f"NG 描画できません: {sorted(failed)}\n{log}", file=sys.stderr)
    return finished


# --- 入口 ----------------------------------------------------------------------------------------

def main():
    if "--render-worker" in sys.argv:
        render_in_blender(sys.argv[sys.argv.index("--render-worker") + 1].split(","))
        return 0
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workers", type=int, default=4, help="同時に動かす Blender の数（既定 4）")
    parser.add_argument("--skip-render", action="store_true", help="描画せず、計測値と HTML だけを更新")
    parser.add_argument("--asset", action="append", help="描画の対象にする制作 ID（複数指定可）")
    parser.add_argument("--force-render", action="store_true", help="変更がなくても描画し直す")
    parser.add_argument("--check", action="store_true", help="生成物が最新かを検査し、何も書き換えない")
    args = parser.parse_args()
    if args.check:
        errors = check()
        print("\n".join(f"NG {e}" for e in errors) or "OK レポートは最新です（100点、画像200枚）")
        return int(bool(errors))

    plan = load_plan()
    if unknown := set(args.asset or ()) - set(plan):
        parser.error(f"計画にない制作 ID: {sorted(unknown)}")
    rendered = {k: m.get("thumb_glb_sha256") for k, m in previous_models().items()}
    current = {k: hashlib.sha256((RUNTIME / f"{k}.glb").read_bytes()).hexdigest() for k in plan}
    failed = set()
    if not args.skip_render:
        keys = [k for k in args.asset or plan if args.force_render or rendered.get(k) != current[k]
                or any(not (THUMBS / f"{k}{suffix}.webp").is_file() for suffix, *_ in VIEWS)]
        if keys:
            done = render(keys, args.workers)
            rendered.update({k: current[k] for k in done})
            failed = set(keys) - done
    REPORT.mkdir(parents=True, exist_ok=True)
    INDEX.write_text(build_html(build_data(rendered)), encoding="utf-8")
    images = list(THUMBS.glob("*.webp"))
    print(f"{INDEX.relative_to(ROOT)}: {INDEX.stat().st_size / 1024:.0f} KB、"
          f"画像 {len(images)} 枚 {sum(p.stat().st_size for p in images) / 1048576:.2f} MB")
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
