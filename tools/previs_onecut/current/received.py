"""採用した原撮または別展開先の実露光を、上映時刻と照合して現像に渡す。"""
from pathlib import Path
import re
import sys

import cues
from adoption import signature, source
from kit import require

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk


def read(path, width):
    import cv2 as cv
    import numpy as np
    a = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    require(a is not None and a.shape == (width*9//16, width, 3) and a.dtype == np.uint8, path)
    return a


def dawn_projection(g, stage, width, digest, record, receipts, group):
    """紙・建物などの副露光が主露光と同じ夜明けの画素を使ったか確認する。"""
    dawn = record["exposure"].get("dawn", {})
    require(record["G_v9"] == g and record["sha256"] == digest and record["stage"] == stage
            and dawn.get("stage") == stage and dawn.get("width") == width
            and dawn.get("height") == width*9//16
            and re.fullmatch("[a-f0-9]{64}", dawn.get("gate_sha256", "")), f"夜明けの投影 G{g}")
    if group != "Main":
        require(receipts.get("Main", {}).get("dawn") == dawn, f"夜明けの重ね撮り G{g}")
    return dawn


def expose(g, name, width, receipts, layer=None):
    """name は call_sheet の新規名。無指定時は720pの再現検査だけに使う。"""
    c, n, take = cues.select(g, layer)
    orig, card, item = source(g, layer)
    group = layer or "Main"
    if name:
        require(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", name), name)
        home = clk.ASSETS/f"current/{name}_{group}/G{g:04}"
        ticket = clk.load(home/"check.json")
        require(ticket["G"] == g and ticket["chapter"] == c and ticket["fps"] == 30
                and ticket["take"] == take and ticket["exposure"] == n
                and bool(ticket.get("secondary")) == bool(layer)
                and ticket["resolution"] == [width, width*9//16] and ticket["frame_pts"] == (g-1)*512
                and ticket["sample"] == clk.sample(g) and ticket["metal"] and ticket["oidn"]
                and ticket["reference"] == signature(orig, card), home)
        frame, = ticket["frames"]
        path, digest = home/frame["file"], frame["sha256"]
        require(path.resolve() == path and home in path.parents and path.suffix == ".png", path)
    else:
        require(width == 1280, "新しい画寸の露光を指定")
        path, digest = orig, card["sha256"]
    require(clk.sha(path) == digest, path)
    receipts[group] = dict(image=path.relative_to(BASE).as_posix(), sha256=digest,
                           clock=n, source=card["sha256"], take=take)
    if name and c == 4 and 575 <= card["frame"] <= 633:
        slip = path.parents[2]/"capture.json"
        require(home in slip.parents and slip.resolve() == slip, slip)
        receipts[group]["dawn"] = dawn_projection(g, card["frame"], width, digest,
                                                  clk.load(slip), receipts, group)
    return read(path, width), card, item


def save(folder, g, image, notes, compare):
    import cv2 as cv
    import numpy as np
    h, w = image.shape[:2]
    require(image.dtype == np.uint8 and image.shape == (w*9//16, w, 3), f"G{g} の画寸")
    path = folder/f"plates/{g:04}.png"
    require(not path.exists(), path)
    require(cv.imwrite(str(path), image, [cv.IMWRITE_PNG_COMPRESSION, 2]), path)
    stats = {}
    if compare:
        before = read(clk.BASE/f"{clk.prior(g):04}.png", 1280)
        down = cv.resize(image, (1280, 720), interpolation=cv.INTER_AREA)
        error = cv.absdiff(down, before)
        stats.update(mean=float(error.mean()), peak=int(error.max()), different=int(np.count_nonzero(error)))
        print(g, round(stats["mean"], 6), stats["peak"], flush=True)
    return dict(G=g, width=w, height=h, sample=clk.sample(g), pts=(g-1)*512,
                sha256=clk.sha(path), sources=notes, **stats)
