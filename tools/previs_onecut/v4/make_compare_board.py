#!/usr/bin/env python3
"""Generate Top=Storyboard v4 / Bottom=Blender Render comparison board on macOS (zero pip deps, uses Swift CoreGraphics)."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

PREVIS_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PREVIS_ROOT.parent.parent
sys.path.insert(0, str(PREVIS_ROOT))

from v4.spec import KEYFRAMES_32  # noqa: E402


SWIFT_TEMPLATE = r'''
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
let outPath = args[1]
let cols = Int(args[2])!
let tileW = 640
let tileH = 360
let headerH = 26
let rowH = tileH + headerH
let canvasW = cols * tileW
let canvasH = 2 * rowH

let colorSpace = CGColorSpaceCreateDeviceRGB()
guard let ctx = CGContext(
    data: nil, width: canvasW, height: canvasH,
    bitsPerComponent: 8, bytesPerRow: 0,
    space: colorSpace,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
) else { exit(1) }

ctx.setFillColor(CGColor(red: 0.05, green: 0.06, blue: 0.09, alpha: 1.0))
ctx.fill(CGRect(x: 0, y: 0, width: canvasW, height: canvasH))

func drawImage(_ path: String, rect: CGRect) {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: path) as CFURL, nil),
          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { return }
    ctx.interpolationQuality = .high
    ctx.draw(img, in: rect)
}

// args: outPath cols top0 top1 ... bot0 bot1 ...
for c in 0..<cols {
    let topPath = args[3 + c]
    let botPath = args[3 + cols + c]
    let x = CGFloat(c * tileW)
    // CoreGraphics origin is bottom-left: Top row is y = rowH, Bottom row is y = 0
    drawImage(topPath, rect: CGRect(x: x, y: CGFloat(rowH), width: CGFloat(tileW), height: CGFloat(tileH)))
    drawImage(botPath, rect: CGRect(x: x, y: 0, width: CGFloat(tileW), height: CGFloat(tileH)))
}

// Thin divider bar between Storyboard (top) and Blender Render (bottom)
ctx.setFillColor(CGColor(red: 0.92, green: 0.74, blue: 0.32, alpha: 1.0))
ctx.fill(CGRect(x: 0, y: CGFloat(rowH - 2), width: CGFloat(canvasW), height: 4))

guard let outImg = ctx.makeImage(),
      let dest = CGImageDestinationCreateWithURL(URL(fileURLWithPath: outPath) as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else {
    exit(2)
}
let opts: [CFString: Any] = [kCGImageDestinationLossyCompressionQuality: 0.92]
CGImageDestinationAddImage(dest, outImg, opts as CFDictionary)
if !CGImageDestinationFinalize(dest) { exit(3) }
print("WROTE:", outPath)
'''


def main() -> None:
    p = argparse.ArgumentParser(description="Build Top=Storyboard / Bottom=Blender comparison JPEG")
    p.add_argument("--scene", required=True, help="Scene ID (e.g. s01_space_aurora_mars)")
    p.add_argument("--renders-dir", required=True, help="Directory containing kf_XX_<scene>.png")
    p.add_argument("--out", required=True, help="Output JPEG path")
    args = p.parse_args()

    kfs = [k for k in KEYFRAMES_32 if k.scene_id == args.scene]
    if not kfs:
        raise ValueError(f"No keyframes found for scene {args.scene}")

    sb_root = REPO_ROOT / "docs/opening-previs/storyboard-v4"
    rdir = Path(args.renders_dir).resolve()
    top_paths = [str((sb_root / k.storyboard_relpath).resolve()) for k in kfs]
    bot_paths = [str((rdir / f"kf_{k.frame_num:02d}_{k.scene_id}.png").resolve()) for k in kfs]

    for pth in top_paths + bot_paths:
        if not Path(pth).exists():
            raise FileNotFoundError(f"Missing image for comparison board: {pth}")

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as tf:
        tf.write(SWIFT_TEMPLATE)
        swift_file = Path(tf.name)
    try:
        subprocess.run(
            ["swift", str(swift_file), str(out_path), str(len(kfs)), *top_paths, *bot_paths],
            check=True,
        )
    finally:
        swift_file.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
