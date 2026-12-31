"""各章の現行採用原撮。Gはこのファイル内でのみ航海を挟む前の上映番号。"""
from functools import lru_cache
import json
from pathlib import Path

from kit import require, sha

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/"assets"
WORK = {"Book01": "run", "Lining01": "lining8", "Fibre01": "fibre8", "Paper01": "takeoff8",
        "Emerge01": "reveal8", "Keel01": "closing8", "Prior01": "neutral8"}
PAD = {"Inshore02": "8/pad/approach", "Flight02": "7/pad/run", "Strike02": "8/pad/contact",
       "Flash01": "7/pad/first_light", "Rise01": "8/pad/rise"}


def asset(name):
    path = ROOT/name
    require(path.is_file() and path.resolve() == path, name)
    return name


def code(name):
    return asset(f"retake_v{name}.py")


def location(directory, f, group="frames", ext="png"):
    version, sub = directory.split("/", 1)
    return f"assets/v{version}_retake_assets/{sub}/{group}/{f:04}.{ext}"


def check_value(name, expected, audit):
    asset(name)
    if audit:
        require(sha(ROOT/name) == expected, f"撮影原本 {name}")
    return name


def read(name):
    return json.loads((ROOT/asset(name)).read_text(encoding="utf-8"))


@lru_cache(maxsize=6)
def index(name):
    return {x["G"]: x for x in read("assets/v7_retake_assets/"+name+"/index.json")}


def record(name, f, audit, group="frames", expected=None, ticket=None):
    path = location(name, f, group)
    page = path[:-3]+"json"
    row = read(page)
    if expected:
        require(row["sha256"] == expected, path)
    if ticket:
        check_value(page, ticket, audit)
    require(row.get("output_frame", row.get("F", row.get("frame"))) == f or "cut8" in row, page)
    check_value(path, row["sha256"], audit)
    return row, path


def plate(g, chapter, f, take):
    """入口、採用したテイク、ファイル番号。番号は起動引数やBlender時刻とは別に管理。"""
    if chapter == 1:
        if g < 61 or 255 <= g <= 343:
            return "4/scene01/shoot", "4/scene01/final01", f
        if g <= 213:
            return "8/orbit/transit", "8/orbit/Quartz01/outbound", f
        if g <= 220:
            return "7/hull/run", "7/hull/Hull01/outbound", f
        if g <= 254:
            return "7/hull/optics/lens_run", "7/hull/optics/Integral02", f
        return "5/scene01/bridge", "5/scene01/out03", f
    if chapter == 2:
        if g <= 577:
            return "5/scene01/stars", "5/scene01/stars01", f
        if g <= 730:
            return "7/basin/run", "7/basin/Terrace04", f
        if g <= 916:
            return "7/basin/forefield", "7/basin/Tension02", f
        if g <= 1081:
            return "6/sward37/run", "6/scene02/sward37D", f
        return "6/heritage38/run", "6/heritage38/orchard38F/S2", f+32
    if chapter == 3:
        if f <= 102:
            return "6/heritage38/run", "6/heritage38/orchard38F/S3", f
        return "4/scene03/still03", "4/scene03/final01", f
    if chapter == 4:
        if f <= 16:
            return "4/scene04/fixed04", "4/scene04/final01", f
        if f <= 44 or 395 <= f <= 423:
            return "6/still86/run", "6/scene04/still86B", f
        if f <= 57:
            return "7/workshop/cloth/soft_run", "7/workshop/Cloth02", f
        label = take.split("/")[-1]
        return "8/workshop/"+WORK[label], "8/workshop/"+label, f
    if 2262 <= g <= 2269:
        # レンズ前を覆う蒸気だけの画。章を跨いで発射側のカメラを使う。
        return "8/pad/steam", "8/steam/Break06", g
    if chapter == 5:
        version = PAD[take][0]
        return PAD[take], f"{version}/pad/{take}", f if g < 1983 else g-1788
    if chapter == 6:
        if g <= 2607:
            return "8/lunar/eva8", "8/lunar/scene06/Regolith01", f
        return "7/lunar/run", "7/lunar/scene06/Landing01", f
    require(chapter == 7, chapter)
    if f <= 16:
        return "6/union54/run", "6/scene07/suit54B", f
    if f <= 72:
        return "7/helmet/run", "7/helmet/scene07/Shield01", f
    if f <= 184:
        return "8/orbit/signal8", "8/orbit/scene07/Signal01", f
    if f <= 419:
        return "8/orbit/transit", "8/orbit/Quartz01/"+("orbital" if f <= 270 else "aurora30D"), f
    if f < 560:
        return "7/hull/run", "7/hull/Hull01/aurora30D", f
    return "6/scene07/approach", "6/scene07/masterV6_01", f


def lunar_pass(raw, row, audit, optional):
    """採用時の月面の線形出力。現行の原画再編集・再撮影用の入力とは別に管理。"""
    name = raw[:-3]+"npz"
    expected = row["linear"]["npz"]
    path = ROOT/name
    if optional is not None and not path.exists() and not path.is_symlink():
        require(len(expected) == 64 and all(c in "0123456789abcdef" for c in expected), name)
        optional.append((name, expected))
        return None
    return check_value(name, expected, audit)


def mixed(g, f, cap, old, layers, scripts, audit, optional):
    """追加の露光が必要な区間。重ねる層は計算順に列挙する。"""
    def add(entry, home, n, **checks):
        scripts.append(code(entry))
        receipt, raw = record(home, n, audit, **checks)
        layers.append(raw)
        if "/lunar/scene06/" in home:
            linear = lunar_pass(raw, receipt, audit, optional)
            if linear:
                layers.append(linear)

    if cap.get("take_fraction", 1.) < 1.:
        key = old["G"]
        if old["take"] == "Hull01":
            row = index("hull/Refined")[key]
            require(row["sha256"] == old["negative_sha"] and row["F"] == f, g)
            add("7/hull/run", "7/hull/Hull01/"+row["key"], f,
                expected=row["raw_sha256"], ticket=row["raw"])
        else:
            name = old["take"]
            require(name in ("Shield01", "Traverse01"), name)
            row = index("changed/"+name)[key]
            require(row["sha256"] == old["negative_sha"] and row["F"] == f, g)
            entry, home = ("helmet/run", "helmet/scene07") if name == "Shield01" else (
                "lunar/traverse_run", "lunar/scene06")
            add("7/"+entry, "7/"+home+"/"+name, f, expected=row["input_sha"], ticket=row["record"])
            if name == "Traverse01":
                add("7/lunar/run", "7/lunar/scene06/Landing01", f)

    if 221 <= g <= 254:
        # Integral02 の中心外には同時刻の Hull01 を残す。どちらも線形積分前の入力が必要。
        base = index("hull/Selected")[g]
        require(base["take"] == "Hull01" and old["take"] == "Integral02", g)
        add("7/hull/run", "7/hull/Hull01/outbound", f,
            expected=base["raw_sha256"], ticket=base["raw"])
        scripts.append(code("7/hull/optics/proof"))
    if 546 <= g <= 599:
        add("4/scene02/final_frames", "4/scene02/final02", f)
    if 731 <= g <= 738:
        add("5/scene02/run_scene", "5/scene02/final01", f)
        scripts.append(code("7/finish/regions"))
    if 917 <= g <= 922:
        add("6/scene02/plate", "6/scene02/masterV6_01", f)
    if 1067 <= g <= 1081:
        add("6/heritage38/run", "6/heritage38/orchard38F/S2", f+32)
    if 1181 <= g <= 1186:
        add("4/scene03/still03", "4/scene03/final01", f)
    if 1442 <= g <= 1561:
        add("7/workshop/cloth/soft_run", "7/workshop/Cloth02", f)
    if 1562 <= g <= 1632:
        add("6/still86/run", "6/scene04/still86B", f)
    if 1890 <= g <= 1926:
        add("8/workshop/takeoff8", "8/workshop/Paper01", f)
    if 1927 <= g <= 1933:
        add("8/workshop/neutral8", "8/workshop/Prior01", f)
        add("7/cape/film_site", "7/cape/Jetty01/S4", f)
    if 1983 <= g <= 1999:
        q = g-1887
        add("6/scene05/measured", "6/scene05/masterV6_01", q)
        layers.append(asset(location("6/C/01", 1933+q, "plates")))
        scripts.append(code("6/master/negative"))


def primary(g, item, take, old, audit, optional=None):
    """照合対象の原撮を決める。章F、撮影指示、露光中央、合成層は必ずしも同じ番号ではない。"""
    f, chapter, cap = item["F"], item["scene"], item["capture"]
    script, directory, number = plate(g, chapter, f, take)
    scripts, layers = [], []
    dust = 2262 <= g <= 2269
    result = dict(start=code(script), unit=directory, take_F=number, plate_F=number,
                  physical=cap.get("p"), fraction=cap.get("take_fraction"))
    if dust:
        require(take == "Break06" and "input" not in cap, g)
        result["raw"] = asset(f"assets/v8_retake_assets/steam/Break06/{g:04}.npy")
    else:
        expected = ticket = None
        if cap.get("input") == location(directory, number):
            expected, ticket = cap["sha"], cap.get("record")
        elif 1983 <= g <= 2261:
            light = read(cap["input"][:-3]+"json")
            require(light["sha256"] == cap["sha"] and number == cap["p"], g)
            ticket = light["record"]
        row, raw = record(directory, number, audit, expected=expected, ticket=ticket)
        result["raw"] = raw
        result["raw_sha256"] = row["sha256"]
        camera = row.get("camera", {})
        stage = camera.get("stage", camera.get("frame")) if isinstance(camera, dict) else None
        result["stage"] = row.get("actual_frame", stage if stage is not None else row.get("frame", number))
        result["assembly"] = row.get("assembly_clock")
        if "area" in row and chapter == 1:
            if directory == "7/hull/optics/Integral02":
                page = location(directory, number, "area", "json")
                path = page[:-4]+"exr"
                digest = read(page)["sha256"]
            else:
                path = raw[:-3]+"exr"
                digest = row["area"]["sha256"]
            layers.append(check_value(path, digest, audit))
        if 1934 <= g <= 1982:
            times = row["cut8"]
            require(times == cap["clock"] and times["F"] == f and times["mechanical"] == row["frame"], g)
            result.update(projection=times["projected"], mechanical=times["mechanical"],
                          shutter_open=times["open"], shutter_close=times["close"])
        if 1983 <= g <= 2261:
            q = number-99
            require(row["screening"]["frame"] == q and int(Path(cap["input"]).stem) == q, g)
            # V7の実行引数はq、V8のRiseはp。Strikeは指定範囲を一括で露光。
            result.update(projection=row["screening"]["projected"], print_F=q,
                          take_F=q if script.startswith("7/") else number)
            layers.append(asset(f"assets/v6_retake_assets/scene05/trench/trace{number+86:04}.vdb"))
            scripts.append(code("7/pad/expose" if script.startswith("7/") else "8/pad/develop"))
        if 2270 <= g <= 2624:
            require(row["G"] == g+16 and number == g-2264, g)
            result["camera_G"] = row["G"]
            result["linear"] = lunar_pass(raw, row, audit, optional)
    mixed(g, f, cap, old, layers, scripts, audit, optional)
    if 361 <= g <= 505:
        scripts.append(code("8/finish/space"))
    if 578 <= g <= 1188:
        scripts.append(code("8/landscape/depth"))
    if 895 <= g <= 1168:
        scripts.append(code("8/landscape/retread"))
        bed = f"assets/v8_retake_assets/landscape/Bed01/{g:04}"
        other = read(bed+".json")
        require(other["G"] == g, g)
        result["bed_stage"] = other["stage"]
        layers.append(check_value(bed+".png", other["source"], audit))
        if other["blades"] is not None:
            layers.append(check_value(bed+".npz", other["blades"], audit))
    if 927 <= g <= 1079:
        scripts.append(code("8/landscape/take_shutter"))
    if 917 <= g <= 1187:
        scripts.append(code("6/director/valley"))
    if 1085 <= g <= 1435:
        scripts.extend([code("6/moon24d/anchor"), code("7/skies/nightfall"), code("8/landscape/coast")])
    if 1385 <= g <= 1632:
        scripts.append(code("8/workshop/window8"))
    if 1890 <= g <= 1933:
        scripts.append(code("8/workshop/stays8"))
    if 2170 <= g <= 2292:
        p = g-1788
        result["steam_p"] = p
        scripts.append(code("8/pad/steam"))
        layers.append(asset(location("6/scene05/masterV6_01", p, ext="json")))
    result["layers"] = " + ".join(layers)
    result["also"] = " + ".join(dict.fromkeys(scripts))
    return result
