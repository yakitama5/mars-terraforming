#!/usr/bin/env python3
"""ルナの原画6枚から Rive 用のレイヤーと比較用の表情パーツを切り出す。

原画 (1254px) の左上を原点とし、左右は画面から見た向き。色の境界には
原画のカバレッジを使い、同色の重なりと隠れている部分だけを曲線で補う。
RML と原画は書き換えない。
"""

import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets/images"
ASSETS = ROOT / "rive/mina/assets"
CHECK = ROOT / "build/mina_visual_check"
NAMES = ("neutral", "anger", "sorrow", "joy", "delight", "blink")
SIZE = 1254
SKIN = (253, 222, 194)
SHADOW = (235, 185, 154)
INK = (22, 22, 35)
HAIR = (42, 49, 72)
LASH = (38, 27, 26)
Y, X = np.mgrid[:SIZE, :SIZE].astype(np.float32) + 0.5


def byte(value):
    return np.clip(np.rint(value), 0, 255).astype(np.uint8)


def mix(back, front, mask):
    return byte(back + (np.float32(front) - back) * mask[..., None])


def rgba(rgb, mask):
    out = np.empty((SIZE, SIZE, 4), np.uint8)
    out[..., :3] = rgb
    out[..., 3] = byte(mask * 255)
    out[out[..., 3] == 0] = 0
    return Image.fromarray(out)


def shape(start, *segments):
    """直線、二次・三次ベジェを4倍でラスタライズ。座標は画素の境界。"""
    points = [start]
    for segment in segments:
        controls = np.array([points[-1], *np.reshape(segment, (-1, 2))])
        if len(controls) == 2:
            points.append(controls[-1])
            continue
        t = np.linspace(0, 1, 65)[:, None, None]
        while controls.shape[-2] > 1:
            controls = controls[..., :-1, :] * (1 - t) + controls[..., 1:, :] * t
        points.extend(controls[1:, 0])
    buffer = np.zeros((SIZE * 4, SIZE * 4), np.uint8)
    cv2.fillPoly(buffer, [np.rint(np.array(points) * 4 - 0.5).astype(np.int32)], 255)
    return cv2.resize(buffer, (SIZE, SIZE), interpolation=cv2.INTER_AREA) / np.float32(
        255
    )


def expand(mask, radius):
    n = 2 * radius + 1
    return cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)))


def load(name):
    path = SOURCE / ("mission_control.png" if name == "neutral" else f"mina_{name}.png")
    with Image.open(path) as im:
        if im.mode != "RGBA" or im.size != (SIZE, SIZE):
            raise ValueError(f"原画の形式または寸法が変更されています {path}")
        return np.array(im)


def save(name, image, bounds, parts):
    crop = image.crop(bounds)
    if not crop.getbbox():
        raise ValueError(f"空のパーツ {name}")
    if name in ("brow_l", "brow_r"):
        crop = brow_texture(crop)
    path = ASSETS / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    crop.save(path, compress_level=9)
    parts[name] = bounds


def brow_texture(crop):
    """ベクターの眉を照合するため、主線の上下端をサブピクセルで復元し4倍で出力。"""
    alpha = np.asarray(crop)[..., 3] / 255
    width = alpha.sum(axis=0)
    x = np.flatnonzero(width > 0.1)
    center = ((np.arange(crop.height) + 0.5) @ alpha[:, x]) / width[x]
    # 薄い両端では中心と太さが同じ点に収束する。
    xx = np.r_[x[0], x + 0.5, x[-1] + 1]
    yy, uu = (np.mgrid[: crop.height * 4, : crop.width * 4] + 0.5) / 4

    def edge(side):
        y = gaussian_filter1d(center + width[x] * side, 0.77, mode="nearest")
        values = np.r_[center[0], y, center[-1]]
        return PchipInterpolator(xx, values)(np.clip(uu, xx[0], xx[-1]))

    distance = np.minimum(yy - edge(-0.5), edge(0.5) - yy)
    art = np.empty((*yy.shape, 4), np.uint8)
    art[..., :3] = INK
    art[..., 3] = byte(np.clip(0.5 + distance * 1.25, 0, 1) * 255)
    art[:, (uu[0] <= xx[0]) | (uu[0] >= xx[-1]), 3] = 0
    return Image.fromarray(art)


def lens(cx, cy, rgb):
    """フレームの青い芯を極座標で追跡し、前髪の下を両側の接線でつなぐ。"""
    angles = np.linspace(0, 2 * np.pi, 1440, endpoint=False, dtype=np.float32)
    radii = np.arange(94, 144, 0.25, dtype=np.float32)
    samples = cv2.remap(
        rgb,
        cx - 0.5 + np.cos(angles[:, None]) * radii,
        cy - 0.5 + np.sin(angles[:, None]) * radii,
        cv2.INTER_LINEAR,
    ).astype(np.float32)
    blue = (samples[..., 2] - samples[..., 0] > 38) & (samples[..., 1] > 30)
    center = np.full(len(angles), np.nan)
    for i, row in enumerate(blue):
        spans = np.flatnonzero(np.diff(np.r_[False, row, False])).reshape(-1, 2)
        for a, b in spans:
            if 18 <= b - a <= 40:
                center[i] = (radii[a] + radii[b - 1]) / 2
                break
    # 継ぎ手・鼻当て・前髪で青の帯が太くなる区間は外挿しない。
    degrees = np.degrees(angles)
    skip = (
        ((172, 189), (267, 287), (331, 351)) if cx < 500 else ((316, 346), (166, 184))
    )
    for a, b in skip:
        center[(degrees >= a) & (degrees <= b)] = np.nan
    valid = np.isfinite(center)
    if valid.mean() < 0.7:
        raise ValueError("フレームの形状を確認してください")
    fitted = np.interp(angles, angles[valid], center[valid], period=2 * np.pi)
    fitted = gaussian_filter1d(fitted, 6, mode="wrap")
    angle = np.arctan2(Y - cy, X - cx)
    distance = np.abs(
        np.hypot(X - cx, Y - cy) - np.interp(angle, angles, fitted, period=2 * np.pi)
    )
    return np.clip(7.4 - distance, 0, 1), np.clip(3.85 - distance, 0, 1)


def glasses(rgb):
    left, core_l = lens(430, 678, rgb)
    right, core_r = lens(737, 615, rgb)
    bridge = shape(
        (537, 632),
        (553, 608, 588, 605, 611, 616),
        (615, 642),
        (596, 625, 563, 627, 546, 655),
    )
    left_hinge = shape(
        (308, 653),
        (285, 661),
        (281, 663, 282, 670, 289, 689),
        (291, 696, 295, 695, 313, 691),
    )
    right_hinge = shape(
        (846, 539), (949, 520), (959, 519, 967, 522, 971, 529), (963, 534), (863, 572)
    )
    pads = np.maximum(
        shape((547, 664), (564, 666, 572, 700, 547, 710)),
        shape((620, 650), (638, 642, 653, 670, 646, 690), (623, 668), (617, 654)),
    )
    joints = np.maximum.reduce((bridge, pads, left_hinge, right_hinge))
    mask = np.maximum.reduce((left, right, joints))
    # 眉やまつ毛と接する箇所にも肌色を含めない。隠れた弧には同じ線色を敷く。
    navy = (35, 53, 99)
    dark = (15, 17, 35)
    color = mix(dark, navy, np.maximum(core_l, core_r))
    original = (rgb[..., 0] < 60) & ((joints > 0) | (np.maximum(core_l, core_r) > 0))
    occluded = (X > 417) & (X < 473) & (Y < 600)
    color[original & ~occluded] = rgb[original & ~occluded]
    color[(mask > 0) & (rgb[..., 0] >= 60) & (joints > 0)] = dark
    # 鼻当てとブリッジの内縁を元の線幅に戻す。
    near = (X > 538) & (X < 650) & (Y > 593) & (Y < 702)
    cover = np.clip((249 - rgb[..., 0].astype(np.float32)) / 231, 0, 1)
    mask[near] = cover[near]
    color[near & (rgb[..., 0] < 50)] = rgb[near & (rgb[..., 0] < 50)]
    color[near & (rgb[..., 0] >= 50)] = dark
    return rgba(color, mask), mask


def face(rgb):
    """顎と耳の線を保持。こめかみと額は動く髪より奥まで塗る。"""
    skin = shape(
        (351, 604),
        (350, 449, 412, 265, 657, 260),
        (826, 251, 897, 453, 900, 602),
        (902, 697, 890, 737, 866, 767),
        (833, 824, 731, 883, 664, 914),
        (654, 919, 646, 919, 637, 917),
        (538, 894, 447, 878, 420, 813),
        (402, 770, 397, 746, 371, 695),
        (353, 659, 350, 637, 351, 604),
    )
    ear_l = shape(
        (345, 756),
        (346, 735, 359, 716, 375, 695),
        (421, 816),
        (388, 816, 351, 784, 345, 756),
    )
    ear_r = shape(
        (899, 586),
        (925, 542, 977, 510, 1008, 533),
        (1047, 554, 1049, 620, 1017, 662),
        (993, 705, 945, 744, 899, 725),
    )
    base = mix(INK, SHADOW, ear_l)
    base = mix(base, SKIN, ear_r)
    base = mix(base, INK, expand(skin, 7))
    base = mix(base, SKIN, skin)
    mask = expand(np.maximum.reduce((skin, ear_l, ear_r)), 7)
    # 元の主線（特に耳のイヤホン、顎・口元のほくろ・鼻）は差分で消さない。
    retained = (
        ((X > 920) & (X < 997) & (Y > 661) & (Y < 700))
        | ((X > 962) & (Y >= 550) & (X < 1015) & (Y < 637))
        | ((X > 940) & (X < 1015) & (Y > 575) & (Y < 636))
        | ((X > 947) & (X < 1001) & (Y >= 636) & (Y < 677))
        | ((X > 567) & (X < 593) & (Y > 728) & (Y < 758))
        | ((X > 718) & (X < 745) & (Y > 778) & (Y < 803))
    )
    retained &= (ear_r > 0.99) | (X < 800)
    base[retained] = rgb[retained]
    # もみあげの下にレシーバー左辺を延長する。
    receiver = shape((953, 627), (952, 639, 941, 648, 933, 668), (945, 663), (958, 635))
    base = mix(base, INK, receiver)
    base = mix(
        base,
        HAIR,
        shape((958, 629), (949, 647, 943, 655, 938, 666), (949, 664), (964, 639)),
    )
    return rgba(base, mask)


def torso(rgb, alpha):
    outline = shape(
        (245, 1120),
        (371, 1048),
        (459, 1046, 489, 1002),
        (481, 982, 485, 979, 524, 957),
        (596, 919),
        (588, 816),
        (793, 805),
        (788, 911),
        (839, 919, 859, 926, 859, 940),
        (863, 1022),
        (1000, 1062),
        (1100, 1100),
        (1100, 1254),
        (245, 1254),
    )
    # 顎が持ち上がったときの首の続きと首に落ちる影。
    color = rgb.copy()
    under = shape(
        (585, 794), (800, 794), (786, 856), (717, 894), (651, 935, 623, 946), (595, 914)
    )
    color = mix(color, (32, 25, 27), under * (Y < 918))
    neck = shape((617, 802), (785, 802), (784, 856), (741, 886, 659, 951, 632, 949))
    color = mix(color, (32, 25, 27), neck)
    collar = shape((595, 933), (615, 922), (630, 994), (530, 1115), (504, 982))
    color = mix(color, rgb, expand(collar, 3))
    outline = expand(outline, 4)
    # 右肩の真上に別の毛先がある。身頃に連結しない断片を除く。
    _, components = cv2.connectedComponents(np.uint8(outline * alpha > 0.35))
    outline *= expand(np.float32(components == components[1100, 650]), 1)
    # 跳ね上がりで見える首の両端。元の頬と、襟より上に残った毛先も消す。
    color[((Y < 918) & (X < 609)) | ((Y < 856) & (X > 784))] = INK
    collar_edge = 914 + 0.18 * (X - 789) + 0.0015 * (X - 789) ** 2
    color[(X > 789) & (Y < collar_edge)] = INK
    # 原画で髪と襟が接する2か所の小さな突起は、髪が離れても襟に残さない。
    mask = outline * alpha
    left = (X > 492) & (X < 581) & (Y < 990)
    right = (X > 858) & (Y > 991) & (Y < 1024)
    mask[left] = np.minimum(mask, np.clip(Y - 960 + 0.62 * (X - 520), 0, 1))[left]
    mask[right] = np.minimum(mask, np.clip(865.8 + 0.02 * (Y - 997) - X, 0, 1))[right]
    return rgba(color, mask)


def hair(rgb, alpha, rim):
    # 色が接している根元には十分な重なりを設け、輪郭は同じ原画から一度だけ取る。
    rear = shape(
        (228, 582),
        (345, 411),
        (1033, 393),
        (1080, 657),
        (1020, 749),
        (1014, 813),
        (1015, 855),
        (986, 868),
        (973, 873),
        (999, 907),
        (994, 1058),
        (925, 1040),
        (847, 1016),
        (840, 941),
        (785, 946),
        (766, 911),
        (630, 907),
        (533, 953),
        (450, 988),
        (303, 966),
        (198, 883),
        (214, 754),
    )
    rear_color = rgb.copy()
    behind = shape(
        (350, 399),
        (964, 379),
        (1048, 575),
        (1012, 729),
        (879, 763),
        (794, 862),
        (784, 915),
        (610, 924),
        (473, 884),
        (340, 786),
        (350, 580),
    )
    rear_color = mix(rear_color, INK, behind)
    # 襟の縁とそのアンチエイリアスまで含めて、奥の髪色で描き足す。
    occluded = shape(
        (545, 885),
        (790, 886),
        (804, 910),
        (848, 916, 865, 921, 865, 941),
        (869, 1048),
        (547, 1053),
    )
    rear_color = mix(rear_color, INK, occluded)
    # 顎が上がると、髪と襟に挟まれた元の透明部分も開く。
    # 奥の影を襟の下へ延ばし、右側は毛束の内側の曲線へつなげる。
    under_collar = shape(
        (525, 922),
        (619, 892),
        (775, 881),
        (857, 928),
        (865, 969),
        (880, 996),
        (870, 1025, 848, 1040, 816, 1048),
        (813, 989, 793, 963, 749, 946),
        # 左端は短い毛先の内側へ回り込ませ、顎を引いたときに襟の上に突起を出さない。
        (667, 949, 598, 985, 552, 977),
        (513, 969, 507, 963, 520, 940),
    )
    rear = np.maximum(rear * alpha, under_collar)
    rear_color = mix(rear_color, INK, under_collar)
    # 前髪で見えないつるの下と、フレームが動いたときに出る髪を補う。
    clean = rgb.copy()
    left_side = (X < 351) & (Y > 573) & (Y < 758)
    right_side = (X > 847) & (Y > 506) & (Y < 618)
    hidden = expand(rim, 2) > 0
    clean[left_side & hidden] = HAIR
    clean[right_side & hidden] = HAIR
    rear_color[left_side & hidden] = HAIR
    rear_color[(Y < 875) & (rear_color[..., 0] > 70)] = INK
    inner = shape(
        (340, 720), (333, 703, 344, 664, 345, 613), (338, 568), (371, 555), (363, 755)
    )
    rear_color = mix(rear_color, INK, inner)
    rear_color[
        (Y > 590) & (Y < 680) & (X > 280) & (X < 313) & (rear_color[..., 0] < 31)
    ] = HAIR
    # 被る部分の線をつるの裏に沿って補う。
    clean = mix(clean, INK, shape((903, 515), (910, 515), (920, 589), (915, 598)))
    clean = mix(
        clean, INK, shape((837, 498), (850, 497), (870, 585), (897, 619), (863, 583))
    )
    clean[(clean[..., 0] > 68) & (Y < 790)] = INK
    # 背面とつながる左右の毛先。
    left = shape(
        (33, 420),
        (150, 394),
        (225, 325),
        (414, 323),
        (386, 505),
        (314, 573),
        (268, 661),
        (258, 727),
        (254, 819),
        (205, 902),
        (26, 780),
    )
    # 右上のハネの下を通る横髪。主線は上の束の裏まで伸ばし、透けた縁を二重に拾わない。
    right = shape(
        (883, 280),
        (1024, 359),
        (1054, 405),
        (1066, 428),
        (1081, 447),
        (1215, 451),
        (1215, 890),
        (1027, 899),
        (969, 813),
        (989, 722),
        (1058, 652),
        (1052, 532, 985, 518),
        (930, 503),
        (866, 410),
    )
    # 画面右側のもみあげはイヤホンの上を通り、つるの下に潜る。
    temple = shape(
        (784, 315),
        (914, 295),
        (993, 525),
        (961, 527, 938, 559, 924, 599),
        (930, 626, 942, 647, 952, 660),
        (929, 651, 918, 643),
        (916, 746, 913, 852, 835, 907),
        (865, 857, 873, 808, 881, 728),
        (865, 760, 840, 779, 817, 784),
        (872, 741, 883, 678, 885, 611),
        (861, 563),
        (836, 490),
    )
    front = shape(
        (20, 337),
        (20, 0),
        (1225, 0),
        (1217, 454),
        (1097, 443),
        (1065, 426),
        (1055, 424, 1041, 418, 1033, 408),
        (1025, 423),
        (1001, 444),
        (952, 461, 919, 449, 888, 429),
        (882, 492),
        (845, 511),
        (840, 507),
        (795, 479, 744, 378, 722, 326),
        (711, 318, 699, 313, 685, 312),
        (689, 307, 697, 303, 703, 301),
        (684, 298, 676, 303, 667, 308),
        (656, 297, 643, 291, 631, 293),
        (642, 298, 649, 307),
        (638, 308, 627, 312, 622, 319),
        (607, 427, 576, 531, 498, 583),
        (525, 541, 536, 498, 537, 456),
        (499, 530, 455, 595, 403, 616),
        (465.6, 542.3, 461.5, 469.7, 474, 398),
        (429, 463, 403, 527, 347, 592),
        (309, 600),
        (235, 533),
        (173, 474),
        (136, 403),
        (51, 404),
    )
    # 原画のサブピクセルをアルファに戻す。肌色を縁に残さない。
    coverage = np.clip((253 - rgb[..., 0].astype(np.float32)) / 232, 0, 1)
    window = (X > 330) & (X < 864) & (Y > 283)
    edge = expand(front, 3) * expand(1 - front, 3)
    refine = window & (edge > 0) & ((X > 540) | (Y < 430)) & (Y < 489)
    front[refine] = coverage[refine]
    # 重なる面が暗色の場合はアルファの色分離を避け、尖った先端を残す。
    tip = shape((411, 653), (417, 571), (444, 562), (458, 587), (468, 588), (470, 622))
    detail = np.maximum(edge, tip) * (front > 0) * (X > 350) * (X < 837) * (Y > 275)
    fringe_color = mix(clean, INK, detail)
    fringe_color[(X < 370) & (X > 302) & (Y >= 552) & (Y <= 613) & hidden] = INK
    return {
        "nape": (rgba(rear_color, rear), (175, 380, 1105, 1060)),
        "side_l": (rgba(clean, left * alpha), (50, 230, 470, 910)),
        "side_r": (rgba(clean, right * alpha), (850, 245, 1210, 905)),
        "temple": (rgba(clean, temple * alpha), (765, 285, 1005, 925)),
        "fringe": (rgba(fringe_color, front * alpha), (55, 0, 1215, 640)),
    }


# 6枚で描き直された線は単純な RGB の差分では抽出できない。差分の集中域を
# 原画座標で区切り、主線と白目を肌色から分離する。左眉の髪に隠れた先を補完。
BROW_L = (
    ((373, 538), (402, 507, 466, 505, 484, 536), (447, 524, 403, 530, 373, 538)),
    (
        (371, 532),
        (424, 545, 491, 562, 509, 559),
        (506, 574, 501, 575),
        (448, 566, 408, 548, 371, 532),
    ),
    ((379, 564), (409, 549, 451, 524, 466, 497), (472, 526, 417, 563, 379, 564)),
    ((371, 536), (409, 503, 466, 505, 484, 532), (457, 520, 415, 523, 371, 536)),
    ((373, 556), (402, 522, 451, 507, 479, 527), (453, 535, 426, 530, 373, 556)),
    ((375, 539), (402, 510, 468, 508, 483, 538), (449, 527, 409, 532, 375, 539)),
)


def matte(rgb, region, *, eyes=False, mouth=False):
    """肌を透過させ、主線の縁に混色した背景を逆算して取り除く。"""
    r, g, b = rgb.astype(np.float32).transpose(2, 0, 1)
    ink = (251 - r) / 217
    near_ink = cv2.erode(r, np.ones((5, 5), np.uint8)) < 115
    if eyes:
        # 白目は明るさで、茶色の虹彩は緑成分で補う。
        ink = np.where(
            near_ink, ink, np.maximum.reduce((ink, (b - 198) / 39, (222 - g) / 142))
        )
    if mouth:
        ink = np.where(
            near_ink, ink, np.maximum.reduce((ink, (b - 198) / 46, (222 - g) / 70))
        )
        # 舌は主線より明るく、顎より赤い。歯と同様に口内の不透明な色。
        ink = np.maximum(ink, (r - g - 34) / 39)
    alpha = np.clip((ink - 0.02) / 0.96, 0, 1)
    binary = ((alpha > 0.45) & (region > 0.5)).astype(np.uint8)
    if eyes or mouth:
        # 主線のそばの白目・歯も内部に含める。細い透明の溝を埋める対象は
        # 内側だけ。独立した二重線とまつ毛の間の肌はそのまま残す。
        connected = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        binary |= connected & ((b > 220) | (mouth & (r - g > 42)))
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = cv2.drawContours(
        binary, [c for c in contours if cv2.contourArea(c) > 8], -1, 1, cv2.FILLED
    )
    interior = cv2.erode(filled, np.ones((3, 3), np.uint8)).astype(bool)
    alpha[interior] = 1
    _, labels, stats, _ = cv2.connectedComponentsWithStats(filled)
    keep = stats[:, -1] > 54
    keep[0] = False
    alpha *= expand(np.float32(keep[labels]), 1)
    result = rgb.copy()
    edge = (region > 0) & (alpha > 0) & (alpha < 1)
    result[edge] = byte(
        SKIN + (rgb[edge].astype(np.float32) - SKIN) / alpha[edge, None]
    )
    # 極細のアンチエイリアスには肌の色ゆらぎが残りやすい。白目との境界は
    # 不透明な原画のまま、外周でだけ主線色を延長する。
    result[edge & near_ink] = LASH
    return rgba(result, alpha * region)


def expression_parts(index, rgb):
    left = shape(*BROW_L[index])
    # 髪の間の見える区間は原画の眉の形に従う。
    hairless = (X >= 400) & (X < 443) & (Y > (514 - (X - 403) * 1.5))
    detail = hairless & (expand(left, 6) > 0) & (Y < 563)
    weight = np.clip((X - 400) / 10, 0, 1) * np.clip((444 - X) / 10, 0, 1)
    observed = np.clip((249 - rgb[..., 0][detail].astype(float)) / 226, 0, 1)
    if index != 1:
        left[detail] += weight[detail] * (observed - left[detail])
    if index == 1:
        # つると眉が完全に接している怒りのみ、主線をフレームの下までつなぐ。
        right = shape(
            (600, 539),
            (612, 548, 696, 504, 795, 458),
            (751, 490, 661, 541, 626, 554),
            (611, 555, 602, 544, 600, 539),
        )
    else:
        roi = (X > 604) & (X < 778) & (Y > 415) & (Y < 514)
        _, labels = cv2.connectedComponents(
            ((rgb[..., 0] < 165) & roi).astype(np.uint8)
        )
        component = labels[
            490 if index == 2 else [449, 0, 0, 448, 465, 455][index], 680
        ]
        if not component:
            raise ValueError(f"右眉が見つかりません {NAMES[index]}")
        right = expand(np.float32(labels == component), 2)
        right *= np.clip((249 - rgb[..., 0].astype(np.float32)) / 226, 0, 1)
    brows = rgba(INK, np.maximum(left, right))
    left_eye = shape(
        (353, 644),
        (364, 618),
        (369, 610),
        (406, 616),
        (430, 600),
        (479, 594),
        (520, 623),
        (527, 725),
        (428, 743),
        (388, 708),
        (366, 678),
    )
    right_eye = shape(
        (650, 572),
        (680, 546),
        (734, 521),
        (802, 520),
        (825, 541),
        (842, 549),
        (851, 593),
        (840, 635),
        (812, 676),
        (688, 688),
        (656, 646),
    )
    if index == 2:
        left_eye *= Y > 606
        right_eye *= (X < 836) | (Y > 557)
    if index >= 4:
        left_eye *= shape((375, 628), (555, 626), (559, 750), (392, 740), (375, 693))
        right_eye *= Y > 562
    mouth = (X > 552) & (X < 712) & (Y > 758) & (Y < 869)
    return {
        "brows": (brows, (356, 404, 804, 586)),
        "eyes": (
            matte(rgb, np.maximum(left_eye, right_eye), eyes=True),
            (340, 510, 860, 750),
        ),
        "mouth": (matte(rgb, mouth, mouth=True), (550, 754, 714, 874)),
    }


def moving_parts(features, parts):
    """1枚の眉の中心線を曲げるため、6枚の傾き・反りを二次式に分解する。"""
    curves = {}
    for name, f in features.items():
        alpha = np.asarray(f["brows"][0])[..., 3].astype(float)
        curves[name] = {}
        for side, region in (("l", X[0] < 550), ("r", X[0] > 550)):
            idx = np.where((alpha.sum(axis=0) > 30) & region)[0]
            u = (idx - idx.min()) / (idx.max() - idx.min())
            weights = np.stack(((1 - u) ** 2, 2 * u * (1 - u), u**2), axis=1)
            mid = (alpha[:, idx] * Y[:, idx]).sum(axis=0) / alpha[:, idx].sum(axis=0)
            controls = np.linalg.lstsq(weights, mid, rcond=None)[0]
            curves[name][side] = [int(idx.min()), int(idx.max()), *controls.round(2)]
    (CHECK / "brows.json").write_text(json.dumps(curves, indent=2) + "\n")

    brow = features["neutral"]["brows"][0]
    save("brow_l", brow, (364, 505, 492, 545), parts)
    save("brow_r", brow, (604, 418, 780, 506), parts)
    # 閉じ目のまつ毛と二重線は一緒に動かす。瞳・白目・下まつ毛には上から
    # 追従するマスクを置くので、上端はまつ毛の太さの分だけ延長しておく。
    lids = features["blink"]["eyes"][0]
    save("lid_l", lids, (365, 640, 535, 720), parts)
    save("lid_r", lids, (658, 570, 858, 670), parts)
    eyes = np.asarray(features["neutral"]["eyes"][0])
    lower_l = shape(
        (377, 656), (415, 614, 462, 614, 504, 646), (520, 675), (521, 742), (379, 739)
    )
    lower_r = shape(
        (663, 625), (704, 545, 780, 537, 825, 560), (830, 587), (820, 680), (667, 683)
    )
    for side, region, box in (
        ("l", lower_l, (365, 610, 535, 740)),
        ("r", lower_r, (650, 530, 840, 690)),
    ):
        save(
            f"eye_{side}",
            rgba(eyes[..., :3], region * (eyes[..., 3] / 255)),
            box,
            parts,
        )

    # 喜びの歯と舌を口の両端を結ぶ座標系に変換。輪郭はランタイムでクリップ。
    src = np.array(features["joy"]["mouth"][0])
    dx, dy = X - 634, Y - 787
    c, s = np.cos(-0.245), np.sin(-0.245)
    mouth = cv2.remap(
        src,
        np.float32(634 + c * dx - s * dy),
        np.float32(787 + s * dx + c * dy),
        cv2.INTER_LINEAR,
    )
    r, _g, b, a = mouth.astype(np.float32).transpose(2, 0, 1)
    teeth = np.clip((b - 125) / 110, 0, 1) * (a > 196) * (dy < 26)
    _, labels = cv2.connectedComponents(np.uint8(teeth > 0.1))
    teeth *= labels == labels[794, 634]
    tongue = np.clip((r - 97) / 126, 0, 1) * (b < 183) * (a > 200) * (dy > 15)
    save("teeth", rgba((252, 249, 247), teeth), (564, 777, 704, 817), parts)
    # 下唇に隠れる部分も左右へ広げ、口パクの途中で途切れないようにする。
    y, x = np.where(tongue > 0.8)
    top = [y[x == i].min() for i in range(602, 675) if np.any(x == i)]
    p = np.polyfit(np.arange(len(top)) + 602, top, 2)
    contour = np.polyval(p, X)
    tongue = np.clip(Y - contour + 0.5, 0, 1)
    save("tongue", rgba((234, 151, 129), tongue), (554, 787, 714, 887), parts)


def checker(size, tile=16):
    w, h = size
    y, x = np.indices((h, w), dtype=np.int32)
    return Image.fromarray(
        np.where(
            ((x // tile + y // tile) % 2)[..., None],
            np.uint8([160, 178, 190]),
            np.uint8([211, 221, 226]),
        )
    )


def contact_sheet(parts, columns, width, height):
    rows = (len(parts) + columns - 1) // columns
    sheet = checker((width * columns, height * rows))
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(parts):
        x = i % columns * width
        y = i // columns * height
        im = Image.open(ASSETS / f"{name}.png")
        im.thumbnail((width - 12, height - 36), Image.Resampling.LANCZOS)
        sheet.paste(
            im,
            (x + (width - im.width) // 2, y + 26 + (height - 26 - im.height) // 2),
            im,
        )
        draw.rectangle((x, y, x + width - 1, y + 25), fill="#172435")
        draw.text((x + 8, y + 4), name, fill="white", font_size=16)
    return sheet


def check_parts(layers, parts):
    details = [key for key in parts if key not in layers and "/" not in key]
    references = [key for key in parts if key.startswith("expressions/")]
    contact_sheet(layers, 2, 660, 420).save(CHECK / "parts.png")
    contact_sheet(details, 2, 310, 200).save(CHECK / "moving.png")
    expressions = contact_sheet(references, 3, 500, 258)
    expressions.save(CHECK / "expressions.png")
    sections = [
        ("ルナ   /   髪・体・顔・メガネ", contact_sheet(layers, 4, 375, 328)),
        ("眉の作画見本と可動パーツ", contact_sheet(details, 4, 375, 175)),
        ("6枚の原画から分離した表情   /   眉・目・口", expressions),
    ]
    overview = Image.new(
        "RGB", (1500, sum(img.height + 64 for _, img in sections)), "#101923"
    )
    draw = ImageDraw.Draw(overview)
    font = ImageFont.truetype(str(ROOT / "assets/fonts/NotoSansJP.ttf"), 24)
    font.set_variation_by_axes([550])
    y = 0
    for title, image in sections:
        draw.text((16, y + 15), title, fill="#daebfa", font=font)
        overview.paste(image, (0, y + 64))
        y += image.height + 64
    overview.save(CHECK / "all_parts.png")


def main():
    CHECK.mkdir(exist_ok=True, parents=True)
    originals = [load(name) for name in NAMES]
    a = originals[0]
    rgb = a[..., :3]
    alpha = np.clip((a[..., 3].astype(np.float32) - 8) / 238, 0, 1)
    frame, rim = glasses(rgb)
    layers = hair(rgb, alpha, rim)
    layers.update(
        {
            "body": (torso(rgb, alpha), (240, 785, 1100, 1253)),
            "face": (face(rgb), (325, 235, 1065, 935)),
            "glasses": (frame, (270, 485, 990, 805)),
        }
    )
    parts = {}
    for name, (image, bounds) in layers.items():
        save(name, image, bounds, parts)

    diagnostics = {}
    expressions = {}
    for i, name in enumerate(NAMES):
        src = originals[i][:, :, :3]
        difference = np.max(np.abs(src.astype(np.int16) - rgb), axis=-1)
        changed = (difference > 44) & (alpha > 0.95)
        Image.fromarray(byte(changed * 255)).save(CHECK / f"delta_{name}.png")
        features = expression_parts(i, src)
        expressions[name] = features
        counts = {}
        for feature, (image, bounds) in features.items():
            save(f"expressions/{name}_{feature}", image, bounds, parts)
            x0, y0, x1, y1 = bounds
            counts[feature] = int(changed[y0:y1, x0:x1].sum())
        diagnostics[name] = counts
        composite = Image.new("RGBA", (SIZE, SIZE))
        for key in (
            "nape",
            "body",
            "face",
            "brows",
            "eyes",
            "mouth",
            "temple",
            "glasses",
            "side_l",
            "side_r",
            "fringe",
        ):
            image = (features if key in features else layers)[key][0]
            composite.alpha_composite(image)
        composite.save(CHECK / f"assembled_{name}.png")
    moving_parts(expressions, parts)
    (CHECK / "extraction.json").write_text(
        json.dumps({"changes": diagnostics, "bounds": parts}, indent=2) + "\n"
    )
    check_parts(layers, parts)
    print(f"{len(parts)} PNG → {ASSETS}")
    print(f"確認画像 → {CHECK}")


if __name__ == "__main__":
    main()
