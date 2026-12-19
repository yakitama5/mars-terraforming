"""_blender_check の撮影画像を 1 枚の比較シート contact_sheet.png にまとめる（Blender 同梱 Python 用）。
実行: blender --background --python tools/make_blender_contact_sheet.py
行: 金箔(前/後) / バイザー(前/後) / p2_06 リグ(静止/屈曲) / p3_04 リグ(静止/屈曲) / 傾き(p1_04 / p4_05)
"""
import os

import bpy
import numpy as np

D = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
                 "tools/previs_onecut/assets/v2_gallery_models/_blender_check")
ROWS = [("gold_p2_02_before", "gold_p2_02_after"), ("visor_p3_04_before", "visor_p3_04_after"),
        ("rig_p2_06_rest", "rig_p2_06_bent"), ("rig_p3_04_rest", "rig_p3_04_bent"), ("tilt_p1_04", "tilt_p4_05")]


def load(n):
    im = bpy.data.images.load(os.path.join(D, n + ".png"))
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    return a


rows = [np.concatenate([load(a), load(b)], axis=1) for a, b in ROWS]
sheet = np.concatenate(rows[::-1], axis=0)  # Blender 画像は下から上なので行順を反転
im = bpy.data.images.new("sheet", sheet.shape[1], sheet.shape[0])
im.pixels = sheet.ravel()
im.filepath_raw = os.path.join(D, "contact_sheet.png")
im.file_format = "PNG"
im.save()
print("saved", im.filepath_raw, sheet.shape)
