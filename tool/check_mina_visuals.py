#!/usr/bin/env python3
"""Rive CLI が描いた実フレームを比較する。RML やゲーム用の素材は変更しない。"""

import argparse
import base64
import itertools
import json
import subprocess
import xml.etree.ElementTree as ET
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build/mina_visual_check"
FRAMES = OUT / "frames"
RIVE = ["rive", "rive/mina"]
NAMES = ("neutral", "anger", "sorrow", "joy", "delight", "blink")
LABELS = ("通常", "怒り", "悲しみ", "喜び", "大喜び", "瞬き")
FACE = (300, 400, 938, 933)
EYES = (345, 530, 879, 788)
MOUTH = (540, 740, 787, 920)
TIMES = (0, 3, 6, 9, 13, 17, 35)
BLINK = (0, 2, 3, 4, 7, 9, 12)
IDLE = (1, 28, 66, 78, 100, 122, 149, 176, 191, 214, 239, 240, 241, 242)
PHASES = range(0, 240, 30)
REACTION = (4, 8, 10, 12, 14, 16, 19, 21, 24, 28, 35)
SPEECH = (1, 6, 11, 17, 25, 40, 47)
NOD = (1, 6, 8, 12, 17, 28, 79, 150)
MOVIE_FRAMES = 960


def run(args):
    result = subprocess.run(args, check=False, cwd=ROOT, capture_output=True, text=True)
    errors = [s for s in result.stdout.splitlines() if s.startswith("err")]
    if result.returncode or errors:
        raise RuntimeError(f"{args}\n{errors[:4]}\n{result.stderr[-1500:]}")
    return result.stderr + result.stdout if "--verify" in args else result.stdout


def path(name):
    return FRAMES / f"{name}.png"


class Sequence:
    """状態を維持したまま操作。撮影直前には必ず1フレーム以上進める。"""

    def __init__(self):
        self.commands = []
        self.captures = []

    def set(self, **values):
        for key, value in values.items():
            self.commands.append(f"data {key}={str(value).lower()}")

    def step(self, frames, name=None):
        if frames < 1:
            raise ValueError(frames)
        self.commands.append(f"advance {frames}")
        if name:
            self.commands.append(f"screenshot {path(name)}")
            self.captures.append(name)

    def series(self, prefix, times):
        previous = 0
        for frame in times:
            self.step(frame - previous, f"{prefix}_{frame}")
            previous = frame

    def render(self, name, scale=1):
        script = OUT / f"{name}.txt"
        script.write_text("\n".join([*self.commands, "quit", ""]))
        result = run([*RIVE, f"--scale={scale}", f"--commands={script}"])
        if result.count("ok screenshot") != len(self.captures):
            raise RuntimeError(result[-1000:])
        print(f"{name}  {len(self.captures)}枚", flush=True)


def stress_sequence():
    """4秒周期の異なる位置から表情を変え、襟足と肩が交差する瞬間を調べる。"""
    seq = Sequence()
    seq.set(autoBlink=False)
    elapsed = 0
    for phase in PHASES:
        for i in range(1, 5):
            seq.set(expression=0)
            wait = (phase - elapsed) % 240
            if wait < 40:  # 通常表情への復帰を完了させてから次の入力を渡す。
                wait += 240
            prefix = f"stress/p{phase}_{i}"
            seq.step(wait, f"{prefix}_0" if i == 1 else None)
            seq.set(expression=i)
            seq.series(prefix, REACTION)
            elapsed += wait + REACTION[-1]
    return seq


def speaking_sequence():
    """声の出だしが表情より先・同時・後のいずれでも肩と毛先を確認する。"""
    seq = Sequence()
    seq.set(idle=False, autoBlink=False)
    seq.step(42, "voice/start")
    seq.set(isTalking=True)
    seq.series("voice/nod", NOD)
    seq.set(isTalking=False)
    seq.step(12)
    seq.set(isTalking=True)
    seq.step(8, "voice/restart")
    seq.set(isTalking=False)
    seq.step(12, "voice/end")
    seq.set(idle=True)
    elapsed = 0
    for phase, i, offset in itertools.product((66, 179), range(1, 5), (-8, 0, 8)):
        seq.set(expression=0, isTalking=False)
        wait = (phase - elapsed) % 240
        if wait < 45:
            wait += 240
        seq.step(wait)
        if offset:
            seq.set(**({"isTalking": True} if offset < 0 else {"expression": i}))
            seq.step(abs(offset))
        seq.set(expression=i, isTalking=True)
        times = (4, 6, 8, 10, 12, 14, 17, 22, 30)
        seq.series(f"voice/p{phase}_{i}_{offset}", times)
        elapsed += wait + abs(offset) + times[-1]
    return seq


def capture():
    FRAMES.mkdir(parents=True, exist_ok=True)
    print(run([*RIVE, "--verify"]), flush=True)
    summary = run(["rive", "inspect", "rive/mina", "--summary"])
    (OUT / "summary.json").write_text(summary)
    if json.loads(summary)["problems"]:
        raise RuntimeError(summary)
    for i, name in enumerate(NAMES):
        flags = ["--data=idle=false", "--data=autoBlink=false"]
        if name == "blink":
            flags += ["--data=blink=true", "--advance=4"]
        else:
            flags += [f"--data=expression={i}", "--advance=40"]
        run(
            [
                *RIVE,
                *flags,
                f"--screenshot={path(name)}",
                f"--data-dump={FRAMES / name}.json",
            ]
        )
    seq = Sequence()
    seq.set(idle=False, autoBlink=False)
    for start, target in itertools.permutations(range(5), 2):
        prefix = f"pair_{start}_{target}"
        seq.set(expression=start)
        seq.step(40, prefix + "_0")
        seq.set(expression=target)
        seq.series(prefix, TIMES[1:])
    for i in range(5):
        seq.set(expression=i)
        seq.step(40, f"lid_{i}_0")
        seq.set(blink=True)
        seq.series(f"lid_{i}", BLINK[1:])
        seq.step(2)
        seq.set(isTalking=True)
        seq.series(f"talk_{i}", SPEECH)
        seq.set(isTalking=False)
        seq.step(12, f"rest_{i}")
    seq.set(expression=0)
    seq.step(40)
    for i, value in enumerate([-1, 0, 0.25, 0.5, 0.75, 1, 2]):
        seq.set(mouthOpenness=value)
        seq.step(2, f"manual_{i}")
    seq.set(mouthOpenness=0)
    # まばたきの途中で閉じ目、その途中で開眼。続けて別表情で割り込む。
    for i, values in enumerate(
        [
            {"blink": True},
            {"expression": 4},
            {"expression": 2},
            {"expression": 1},
            {"expression": 3},
            {"expression": 0},
        ]
    ):
        seq.set(**values)
        seq.series(f"cut_{i}", (1, 2, 3, 4, 5))
    seq.step(42, "recovered")
    seq.render("transitions")
    seq = Sequence()
    seq.set(autoBlink=False)
    seq.series("idle", IDLE)
    seq.step(64)
    seq.set(expression=4)
    seq.step(12, "peak")
    seq.step(60, "release")
    seq.set(idle=False, expression=0)
    seq.step(48, "still")
    seq.step(75, "still_again")
    seq.render("breath")
    (FRAMES / "stress").mkdir(exist_ok=True)
    stress_sequence().render("stress")
    (FRAMES / "voice").mkdir(exist_ok=True)
    speaking_sequence().render("voice")
    seq = Sequence()
    seq.set(idle=False)
    seq.series("auto", range(3, 841, 3))
    seq.set(expression=4)
    seq.step(41)
    seq.series("smile", range(3, 361, 3))
    seq.render("automatic", scale=0.25)


def movie_sequence():
    """最初の4秒は呼吸1周期。話し始め、表情の反応、余韻を分けて見せる。"""
    seq = Sequence()
    cues = {
        1: {"autoBlink": False},
        85: {"blink": True},
        241: {"isTalking": True},
        315: {"expression": 3},
        397: {"isTalking": False},
        421: {"expression": 4},
        530: {"expression": 2},
        613: {"blink": True},
        655: {"expression": 1},
        711: {"isTalking": True},
        778: {"isTalking": False},
        800: {"expression": 3},
        876: {"expression": 0},
        922: {"blink": True},
    }
    for i in range(1, MOVIE_FRAMES + 1):
        if i in cues:
            seq.set(**cues[i])
        seq.step(1, f"clip/{i:04d}")
    return seq


def movie(reuse):
    from imageio_ffmpeg import get_ffmpeg_exe

    (FRAMES / "clip").mkdir(parents=True, exist_ok=True)
    seq = movie_sequence()
    if not reuse:
        seq.render("clip", scale=0.625)
    run(
        [
            get_ffmpeg_exe(),
            "-y",
            "-framerate",
            "60",
            "-start_number",
            "1",
            "-i",
            str(FRAMES / "clip/%04d.png"),
            "-frames:v",
            str(len(seq.captures)),
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(OUT / "mina.mp4"),
        ]
    )
    return seq.captures


@cache
def font(size):
    result = ImageFont.truetype(str(ROOT / "assets/fonts/NotoSansJP.ttf"), size)
    result.set_variation_by_axes([550])
    return result


def label(image, x, y, text, size=17, color="#dbe5ed"):
    ImageDraw.Draw(image).text((x, y), text, font=font(size), fill=color, anchor="lt")


def page(width, height, title, subtitle):
    result = Image.new("RGB", (width, height), "#111923")
    label(result, 22, 20, title, 26)
    label(result, 24, 61, subtitle, 16, "#98b3c7")
    label(result, width - 212, 24, "LUNA    /    RIVE    60 fps", 16, "#76dec6")
    return result


def get(name):
    with Image.open(path(name)) as im:
        return im.convert("RGB")


def place(sheet, img, xy, box, width):
    x, y, right, bottom = box
    size = width, round(width * (bottom - y) / (right - x))
    sheet.paste(img.crop(box).resize(size, Image.Resampling.LANCZOS), xy)


def portrait_transform():
    portrait = ET.parse(ROOT / "rive/mina/scene.rml").find('.//Node[@name="Portrait"]')
    scale = float(portrait.get("scaleX", 1))
    if scale != float(portrait.get("scaleY", 1)):
        raise ValueError("原画の縦横比が変わっています")
    return scale, tuple(round(float(portrait.get(key, 0))) for key in "xy")


def comparison():
    scale, origin = portrait_transform()
    for box, width, filename in [
        (FACE, 397, "comparison"),
        ((0, 0, 1280, 1280), 310, "full"),
    ]:
        stride_x = width * 2 + 24
        stride_y = round(width * (box[3] - box[1]) / (box[2] - box[0])) + 55
        sheet = page(
            stride_x * 2 + 22,
            105 + stride_y * 3,
            "原画とポートレート",
            "各組の左が原画、右が Rive CLI の描画。表情を固定し、瞬きは閉じ切った4フレーム目を比較。",
        )
        for i, name in enumerate(NAMES):
            x, y = 20 + (i % 2) * stride_x, 105 + (i // 2) * stride_y
            original = "mission_control" if not i else f"mina_{name}"
            src = Image.open(ROOT / "assets/images" / f"{original}.png")
            canvas = Image.new("RGB", (1280, 1280), get(name).getpixel((0, 0)))
            src = src.resize(
                tuple(round(v * scale) for v in src.size), Image.Resampling.LANCZOS
            )
            canvas.paste(src, origin, src)
            label(sheet, x, y, f"{LABELS[i]}    {name}", 18)
            label(sheet, x + width - 45, y, "原画", 15, "#98b3c7")
            label(sheet, x + width + 8, y, "Rive", 15, "#76dec6")
            place(sheet, canvas, (x, y + 29), box, width)
            place(sheet, get(name), (x + width + 5, y + 29), box, width)
        sheet.save(OUT / f"{filename}.png")


def strip(filename, title, subtitle, groups, box=FACE, width=232):
    count = max(len(names) for _, names in groups)
    stride = round(width * (box[3] - box[1]) / (box[2] - box[0])) + 46
    sheet = page(count * (width + 4) + 36, 106 + stride * len(groups), title, subtitle)
    for row, (description, names) in enumerate(groups):
        y = 104 + row * stride
        label(sheet, 21, y, description, 17, "#76dec6")
        for i, name in enumerate(names):
            place(sheet, get(name), (20 + i * (width + 4), y + 28), box, width)
    sheet.save(OUT / f"{filename}.png")


def sheets():
    comparison()
    for i in range(5):
        groups = [
            (f"{LABELS[i]} → {LABELS[j]}", [f"pair_{i}_{j}_{f}" for f in TIMES])
            for j in range(5)
            if j != i
        ]
        if i == 0:
            groups.append(
                (
                    "通常 → 瞬き → 通常     0 / 2 / 3 / 4 / 7 / 9 / 12 f",
                    [f"lid_0_{f}" for f in BLINK],
                )
            )
        strip(
            "transitions" if i == 0 else f"from_{NAMES[i]}",
            f"{LABELS[i]}からの表情変化",
            "指示の直前から  0 / 3 / 6 / 9 / 13 / 17 / 35 f    ｜    最終列は頭と髪の動きが収まった後",
            groups,
        )
    strip(
        "blink",
        "まぶたの開閉",
        "手動トリガー    0 / 2 / 3 / 4 / 7 / 9 / 12 f    ｜    大喜びでは閉じ目を維持",
        [(LABELS[i], [f"lid_{i}_{f}" for f in BLINK]) for i in range(5)],
        EYES,
    )
    strip(
        "speech",
        "会話中の口元",
        "自動開閉    1 / 6 / 11 / 17 / 25 / 40 / 47 f    ｜    最下段は手動入力の上限と下限も確認",
        [(LABELS[i], [f"talk_{i}_{f}" for f in SPEECH]) for i in range(5)]
        + [
            (
                "手動   −1 / 0 / 0.25 / 0.5 / 0.75 / 1 / 2",
                [f"manual_{i}" for i in range(7)],
            )
        ],
        MOUTH,
        194,
    )
    strip(
        "interruptions",
        "連続操作での割り込み",
        "5フレームごとに次の操作へ。上から下へ連続した30フレーム。",
        [
            (caption, [f"cut_{i}_{j}" for j in range(1, 6)])
            for i, caption in enumerate(
                ["通常から瞬き", "大喜び", "悲しみ", "怒り", "喜び", "通常"]
            )
        ],
        width=241,
    )
    capture_names = ["idle_1", "idle_28", "idle_78", "idle_191", "peak"]
    sheet = page(
        1650,
        1375,
        "呼吸と髪の追従",
        "4秒周期。最後の列では吸気と大喜びが重なり、頭が最も高くなる。",
    )
    for i, name in enumerate(capture_names):
        x = 20 + 323 * i
        label(
            sheet,
            x,
            105,
            [
                "吸い始め",
                "前髪が右に振れる",
                "吸気の頂点付近",
                "呼気の底",
                "最大の跳ね上がり",
            ][i],
            color="#76dec6",
        )
        img = get(name)
        for y, box in [
            (135, (0, 0, 1280, 1280)),
            (469, (292, 450, 590, 751)),
            (810, (784, 436, 1125, 777)),
            (1142, (447, 786, 1007, 1150)),
        ]:
            place(sheet, img, (x, y), box, 318)
    sheet.save(OUT / "idle.png")
    strip(
        "follow_through",
        "頭と毛先の切り返し",
        "呼吸を続けながら表情を変更    4 / 8 / 12 / 16 / 21 / 28 / 35 f",
        [
            (
                LABELS[i],
                [f"stress/p{phase}_{i}_{f}" for f in (4, 8, 12, 16, 21, 28, 35)],
            )
            for i, phase in enumerate((30, 180, 120, 60), start=1)
        ],
        (0, 0, 1280, 1280),
        245,
    )
    strip(
        "utterance",
        "話し始めのうなずきと毛先の戻り",
        "1 / 6 / 8 / 12 / 17 / 28 / 79 / 150 f    ｜    口パクの2、3周目は頭を揺らさない",
        [
            ("会話サイズ", [f"voice/nod_{f}" for f in NOD]),
            (
                "発話を切り替える    開始前 / 発話 / 戻り / 再開 / 停止",
                [
                    "voice/start",
                    "voice/nod_8",
                    "voice/nod_28",
                    "voice/restart",
                    "voice/end",
                ],
            ),
        ],
        (0, 0, 1280, 1280),
        220,
    )


def mesh_limits():
    """根元・揺れ・追従の相対移動。X/Y の全端点で三角形の符号付き面積を比較する。"""
    art = ET.parse(ROOT / "rive/mina/scene.rml")

    def bounds(node, axis, origin=0):
        keys = art.findall(
            f'.//KeyedObject[@objectId="{node}"]/KeyedProperty[@property="{axis}"]/KeyFrameDouble'
        )
        samples = [float(key.get("value", 0)) - origin for key in keys] + [0]
        return min(samples), max(samples)

    def area(coords, faces):
        a, b, c = coords[faces.T]
        u, v = b - a, c - a
        return u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]

    follow = art.find('.//Node[@name="Hair reaction"]').get("id")
    tip = art.find('.//RootBone[@name="Follow through"]')
    depth = art.find('.//Node[@name="Depth"]').get("id")
    nape = art.find('.//Node[@name="Nape pivot"]')
    nape_nod = art.find('.//Node[@name="Nape nod"]')
    report = {}
    for mesh in art.findall(".//Mesh"):
        name = mesh.get("name")
        vertices = [v for v in mesh if v.tag in {"ContourMeshVertex", "MeshVertex"}]
        points = np.array([[float(v.get(axis, 0)) for axis in "xy"] for v in vertices])
        faces = np.frombuffer(
            base64.b64decode(mesh.get("triangleIndexBytes")), dtype=np.uint8
        ).reshape(-1, 3)
        tendons = mesh.findall("Skin/Tendon")
        if [t.get("name") for t in tendons] != ["Root", "Sway", "Reaction"]:
            raise ValueError(f"メッシュのボーン構成が変わっています {name}")
        sway = tendons[1]
        weights = []
        for v in vertices:
            weight = v.find("Weight")
            # Rive の Weight は骨番号・比重がそれぞれ下位から1バイトずつ。
            indices = int(weight.get("indices")).to_bytes(4, "little")
            if list(indices) not in ([1, 0, 0, 0], [1, 2, 3, 0]):
                raise ValueError(f"骨の割り当てを確認してください {name}")
            weights.append(
                list(int(weight.get("values", "255")).to_bytes(4, "little")[:3])
            )
        weights = np.array(weights)
        if not (weights.sum(axis=1) == 255).all() or not (weights[:, 0] == 255).any():
            raise ValueError(f"根元の固定を確認してください {name}")

        limits = [bounds(sway.get("boneId"), axis) for axis in "xy"]
        # 頭全体の移動を除き、揺れの影響が最も大きい頂点の横移動幅を原画座標で残す。
        left, right = limits[0]
        span = (right - left) * weights[:, 1].max() / 255
        if span <= 0 or not weights[:, 2].any():
            raise ValueError(f"髪の横揺れと表情への追従を確認してください {name}")
        if name == "Nape":
            # 襟足だけは肩に沿わせる親ノードの補正も揺れに加算する。
            for node in (nape, nape_nod):
                extra = bounds(node.get("id"), "y", float(node.get("y", 0)))
                limits[1] = limits[1][0] + extra[0], limits[1][1] + extra[1]
        for axis in "xy":
            low, high = bounds(follow, axis)
            # 発話と表情の開始時刻は独立。親の表情反応に、子の発話の変位を重ねる。
            onset = bounds(tip.get("id"), axis, float(tip.get(axis)))
            low += onset[0]
            high += onset[1]
            if name == "Nape":
                back_low, back_high = bounds(depth, axis)
                low -= back_high
                high -= back_low
            limits.append((low, high))
        rest = area(points, faces)
        ratios = []
        for delta in itertools.product(*limits):
            positions = points + (weights[:, 1:] / 255) @ np.reshape(delta, (2, 2))
            ratios.extend(area(positions, faces) / rest)
        if not (min(ratios) > 0 and np.isfinite(ratios).all()):
            raise ValueError(f"メッシュの反転または退化 {name}")
        report[name] = {
            "triangles": len(rest),
            "sway_span_x": round(float(span), 2),
            "min_area_ratio": round(float(min(ratios)), 4),
            "max_area_ratio": round(float(max(ratios)), 4),
        }
    if len(report) != 5:
        raise ValueError("髪のメッシュ数が変わっています")
    return report


def validate_inputs():
    """実際にロードした ViewModel の型と、静止画で使った状態を確認する。"""
    types = {
        "expression": "number",
        "blink": "trigger",
        "isTalking": "boolean",
        "mouthOpenness": "number",
        "idle": "boolean",
        "autoBlink": "boolean",
    }
    for i, name in enumerate(NAMES):
        state = json.loads((FRAMES / f"{name}.json").read_text())
        model = state["viewModel"]
        properties = model["properties"]
        values = {p["path"]: p.get("value") for p in properties}
        if (
            state["artboard"] != "Mina"
            or state["stateMachine"] != "Portrait"
            or model["viewModel"] != "MinaPortrait"
            or model["name"] != "Default"
            or {p["path"]: p["type"] for p in properties} != types
            or values["expression"] != (0 if name == "blink" else i)
            or any(
                values[key]
                for key in ("idle", "autoBlink", "isTalking", "mouthOpenness")
            )
        ):
            raise ValueError(f"ViewModel または静止条件を確認してください {name}")


def check_silhouette(movie_frames):
    """髪の間に元からある2か所だけが透ける。動いた頭頂を基準に位置を照合。"""

    def openings(mask):
        _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
        # 最初の2要素はキャラと外周の背景。4画素以下のサブピクセル誤差も除く。
        return [
            (center, size)
            for center, size in zip(centers[2:], stats[2:, cv2.CC_STAT_AREA])
            if size > 4
        ]

    scale, (origin_x, _) = portrait_transform()
    alpha = np.asarray(Image.open(ROOT / "assets/images/mission_control.png"))[..., 3]
    reference = openings(np.uint8(alpha < 9))
    top = cv2.boundingRect(np.uint8(alpha >= 9))[1]
    if len(reference) != 2:
        raise ValueError("原画の頭頂と頬下の透けを確認してください")
    stress = stress_sequence().captures
    voice = speaking_sequence().captures
    margins = {}
    for name in [
        *(f"idle_{f}" for f in IDLE),
        "peak",
        "release",
        *stress,
        *voice,
        *movie_frames,
    ]:
        image = cv2.imread(str(path(name)))
        if image is None:
            raise FileNotFoundError(path(name))
        color = tuple(map(int, image[0, 0]))
        background = cv2.inRange(image, color, color)
        x, y, w, h = cv2.boundingRect(cv2.bitwise_not(background))
        # 動画用の縮小フレームも同じアートボード座標に戻して比較する。
        ratio = image.shape[1] / 1280
        margins[name] = tuple(
            round(v / ratio)
            for v in (x, y, image.shape[1] - x - w, image.shape[0] - y - h)
        )
        holes = openings(background)
        if len(holes) > len(reference):
            # 細い毛束の透けがアンチエイリアスで1画素だけ分断される場合がある。
            # 検査用マスクの隣り合った背景をつなぎ、独立した隙間は残して再判定する。
            joined = cv2.morphologyEx(
                background, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)
            )
            holes = openings(joined)
        if min(margins[name]) <= 0 or len(holes) != len(reference):
            raise ValueError(
                f"輪郭の欠けを確認してください {name} {margins[name]} {holes}"
            )
        # 顎を支点にした傾きで頭頂ほど左右に動き、頬下は毛先で開口面積が変わる。
        for (center, area), (original, ref_area), (dx, dy, min_ratio) in zip(
            holes, reference, [(65, 14, 0.75), (26, 22, 0.12)]
        ):
            expected = original * scale + (origin_x, y / ratio - top * scale)
            if not (
                np.all(np.abs(center / ratio - expected) < (dx, dy))
                and min_ratio < area / (ref_area * (scale * ratio) ** 2) < 1.3
            ):
                raise ValueError(f"髪の透けを確認してください {name} {holes}")
    positions = [margins[f"idle_{f}"][1] for f in IDLE]
    idle = max(positions) - min(positions)
    lift = min(positions) - margins["peak"][1]
    if not (0 < idle < lift / 2):
        raise ValueError(f"呼吸と表情の強弱を確認してください {idle} / {lift}")
    resting = margins["voice/start"]
    nod = margins["voice/nod_8"][1] - resting[1]
    if not (
        nod > 0
        and margins["voice/nod_17"][1] < resting[1]
        and margins["voice/restart"] == margins["voice/nod_8"]
        and all(margins[f"voice/nod_{f}"] == resting for f in (28, 79, 150))
    ):
        raise ValueError("発話の初回・口パクの反復・話し直しを確認してください")
    return {
        "phase_samples": len(stress),
        "voice_samples": len(voice),
        "movie_samples": len(movie_frames),
        "min_margins_ltrb": np.min(list(margins.values()), axis=0).tolist(),
        "idle_vertical_px": idle,
        "delight_lift_px": lift,
        "nod_drop_px": nod,
    }


def check_loop():
    """同一姿勢への復帰と境界前後の移動量を別々に検査する。"""
    breath = ET.parse(ROOT / "rive/mina/scene.rml").find(
        './/LinearAnimation[@name="Breathing"]'
    )
    for prop in breath.findall("KeyedObject/KeyedProperty"):
        keys = prop.findall("KeyFrameDouble")
        if (
            int(keys[0].get("frame", 0)) != 0
            or int(keys[-1].get("frame")) != 240
            or float(keys[0].get("value")) != float(keys[-1].get("value"))
        ):
            raise ValueError(f"呼吸の始点・終点が不一致 {prop.get('property')}")
    frames = [np.asarray(get(f"idle_{i}")) for i in range(239, 243)]
    # 1周後の浮動小数点の丸めで、輪郭上のごく少数の画素だけ濃度が変わる。
    delta = cv2.absdiff(np.asarray(get("idle_1")), frames[2]).max(axis=2)
    changed = int((delta > 5).sum())
    steps = [float(cv2.absdiff(a, b).mean()) for a, b in itertools.pairwise(frames)]
    if (
        delta.max() > 16
        or changed > delta.size * 0.00002
        or min(steps) <= 0
        or max(steps) > 1.25 * min(steps)
    ):
        raise ValueError(f"呼吸の継ぎ目を確認してください {changed}画素 {steps}")
    return {"pixels_over_5": changed, "adjacent_mae": [round(v, 4) for v in steps]}


def validate(movie_frames=()):
    """終端への復帰、目の開閉、静止、透明な穴を画像から検査する。"""
    validate_inputs()

    def pixels(name):
        return np.asarray(get(name))

    def similar(first, second, tolerance=5):
        difference = int(cv2.absdiff(pixels(first), pixels(second)).max())
        if difference > tolerance:
            raise ValueError(f"{first} と {second} の最大差 {difference}")

    def white(name):
        rgb = pixels(name)
        scale = rgb.shape[1] / 1280
        x, y, r, b = [round(v * scale) for v in EYES]
        return int((rgb[y:b, x:r, 2] > 225).sum())

    for i, j in itertools.permutations(range(5), 2):
        similar(f"pair_{i}_{j}_0", NAMES[i])
        similar(f"pair_{i}_{j}_35", NAMES[j])
    for i in range(5):
        first = f"lid_{i}_0"
        similar(first, f"rest_{i}")
        similar(first, f"lid_{i}_12")
        if i == 4:
            for f in BLINK[1:]:
                similar(first, f"lid_{i}_{f}")
            continue
        amounts = [white(f"lid_{i}_{f}") for f in BLINK]
        if not (
            amounts[0] > amounts[1] > amounts[2] >= amounts[3] == 0
            and 0 < amounts[4] < amounts[5] < amounts[6]
        ):
            raise ValueError(f"瞬き {i} {amounts}")
        for start, end in ((i, 4), (4, i)):
            samples = [white(f"pair_{start}_{end}_{t}") for t in (0, 3, 6, 35)]
            if start != 4:
                samples.reverse()
            if not (0 == samples[0] < samples[1] < samples[2] < samples[3]):
                raise ValueError(f"笑い目の補間 {samples}")
    similar("manual_0", "manual_1")
    similar("manual_5", "manual_6")
    similar("neutral", "recovered")
    similar("neutral", "voice/end")
    similar("still", "still_again", 0)

    threshold = white("auto_30") * 0.1
    closed = [f for f in range(3, 841, 3) if white(f"auto_{f}") < threshold]
    starts = [f for f in closed if f - 3 not in closed]
    if len(starts) < 2 or any(
        white(f"smile_{f}") >= threshold for f in range(3, 361, 3)
    ):
        raise ValueError(f"自動瞬きまたは大喜びの抑止を確認してください {starts}")
    report = {
        "pairs": 20,
        "blink_samples": closed,
        "automatic_blinks": starts,
        "intervals": [round(v / 60, 3) for v in np.diff(starts).tolist()],
        "blink_suppressed": True,
        "loop_frames": 240,
        "loop_boundary": check_loop(),
        "frame_rate": 60,
        "silhouette": check_silhouette(movie_frames),
        "meshes": mesh_limits(),
    }
    (OUT / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse", action="store_true", help="撮影済みのPNGを使う")
    parser.add_argument("--movie", action="store_true", help="無音の確認用動画も作る")
    args = parser.parse_args()
    if not args.reuse:
        capture()
    sheets()
    validate(movie(args.reuse) if args.movie else ())
