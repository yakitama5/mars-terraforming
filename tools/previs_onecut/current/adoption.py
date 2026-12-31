"""旧章の主露光と副露光を上映Gで引き、原撮時の照合値を再開・現像時まで保持する。"""
from functools import lru_cache
from pathlib import Path
import sys

import cues
import reels
from kit import require, sha

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/"retake_v9"))
import clock9 as clk


@lru_cache(maxsize=1)
def order():
    return clk.load(clk.OLD/"prints/RunE/order.json")


def source(g, layer=None):
    old = clk.prior(g)
    item = order()[old-1]
    c, n, take = cues.select(g, layer)
    require(item["G"] == old and item["scene"] == c, g)
    f = item["F"]
    if layer is None:
        _, directory, number = reels.plate(old, c, f, take)
        require(number == n and (take in directory.split("/") or take == "Sable02"), g)
    else:
        directory = {
            1: {"Hull01": "7/hull/Hull01/outbound"},
            2: {"final02": "4/scene02/final02", "final01": "5/scene02/final01",
                "masterV6_01": "6/scene02/masterV6_01", "orchard38F": "6/heritage38/orchard38F/S2"},
            3: {"final01": "4/scene03/final01"},
            4: {"Cloth02": "7/workshop/Cloth02", "still86B": "6/scene04/still86B",
                "Paper01": "8/workshop/Paper01", "Prior01": "8/workshop/Prior01",
                "Jetty01": "7/cape/Jetty01/S4"},
            5: {"masterV6_01": "6/scene05/masterV6_01"},
            6: {"Landing01": "7/lunar/scene06/Landing01", "Traverse01": "7/lunar/scene06/Traverse01"},
            7: {"Hull01": "7/hull/Hull01/aurora30D", "Shield01": "7/helmet/scene07/Shield01"},
        }[c][layer]
    image = BASE/reels.location(directory, n)
    card = clk.load(image.with_suffix(".json"))
    return image, card, item


def signature(image, card, key="sha256"):
    sheet = image.with_suffix(".json")
    require(image.resolve() == image and sheet.resolve() == sheet and sha(image) == card[key],
            f"採用した原撮との不一致 {image}")
    return dict(file=image.relative_to(BASE).as_posix(), image=card[key], card=sha(sheet))


def reference(g, layer):
    if layer == "Bed01":
        require(cues.bed_required(g), g)
        image = clk.OLD/f"landscape/Bed01/{g:04}.png"
        card = clk.load(image.with_suffix(".json"))
        require(card["G"] == g and sha(image.with_suffix(".npz")) == card["blades"], image)
        return signature(image, card, "source")
    if layer == "ClearMoon":
        require(g == 1208, g)
        image = clk.ASSETS/"v4_retake_assets/scene03/final01_tests/clear_moon/0124.png"
        return signature(image, clk.load(image.with_suffix(".json")))
    image, card, _ = source(g, layer)
    return signature(image, card)
