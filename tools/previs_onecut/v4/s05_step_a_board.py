"""添付順で構図ガイド、または実レンダーとの2列比較を作る。"""
import argparse
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from s05_step_a import plan, DURATIONS

parser = argparse.ArgumentParser()
parser.add_argument("references", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--renders", type=Path)
parser.add_argument("--profile", choices=DURATIONS, default="standard")
args = parser.parse_args()
board = Image.new("RGB", (1920, 1740 if not args.renders else 3480), "#0b121c")
font = ImageFont.load_default(size=20)
draw = ImageDraw.Draw(board)
for i, shot in enumerate(plan(args.profile)):
    suffix = f" ({i})" if i else ""
    ref = args.references / f"Gemini_Generated_Image_9c4rma9c4rma9c4r{suffix}.jpeg"
    x, y = (0, 580*i) if args.renders else (960*(i%2), 580*(i//2))
    title = "CUT {cut:02d}    {name}    /    f{frame:03d}    /    {lens} mm".format(**shot)
    draw.text((x+14,y+7), title + "    /    REFERENCE", "#ffda99", font)
    with Image.open(ref) as im:
        board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(x,y+40))
    if args.renders:
        path = args.renders / "cut{cut:02d}_f{frame:03d}.png".format(**shot)
        with Image.open(path) as im:
            if im.size != (1280,720):
                raise ValueError(path)
            board.paste(im.resize((960,540),Image.Resampling.LANCZOS),(960,y+40))
        draw.text((974,y+7), "CYCLES    /    "+title, "#abdbff", font)
    else:
        for name,(u,v) in shot["marks"].items():
            a,b = x+960*u, y+40+540*v
            draw.ellipse((a-7,b-7,a+7,b+7), outline="#76ffff", width=3)
            draw.text((a,b+11 if v<.90 else b-30),name,"white",font,
                      anchor="mt",stroke_width=2,stroke_fill="black")
board.save(args.output)
