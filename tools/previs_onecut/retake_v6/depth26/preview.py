"""保存済み写真と幾何の比較。"""
import json
from time import perf_counter
import numpy as np
from PIL import Image, ImageDraw
from solids import MASTER, OUT, depth

FRAMES = (134, 206, 345, 365, 403, 445, 515, 552, 615, 670)


def gradient_offsets(image, valid):
    # 予測した外周の前後4画素にある、写真のRGB差が最大の位置。
    delta = np.abs(np.diff(image.astype('i2'), axis=1)).max(2)
    y, x = np.where(valid[:, :-1] != valid[:, 1:])
    keep = (x >= 4) & (x + 4 < delta.shape[1])
    samples = delta[y[keep, None], x[keep, None] + np.arange(-4, 5)]
    strong = samples[samples.max(1) >= 24]
    offset = np.abs(strong.argmax(1) - 4)
    return dict(eligible=len(samples), strong=len(strong), within_one=int((offset <= 1).sum()),
                within_two=int((offset <= 2).sum()))


def preview():
    sheet = Image.new('RGB', (1280, 1800))
    stats = []
    for i, f in enumerate(FRAMES):
        path = MASTER / 'frames' / f'{f:04}'
        row = json.loads(path.with_suffix('.json').read_text())
        start = perf_counter()
        z = depth(row)
        seconds = perf_counter() - start
        valid = np.isfinite(z)
        edge = np.zeros_like(valid)
        for axis in [0, 1]:
            a, b = np.moveaxis(z, axis, 0), np.moveaxis(edge, axis, 0)
            b[1:] |= a[1:] * 1.08 < a[:-1]
            b[:-1] |= a[:-1] * 1.08 < a[1:]
        image = np.array(Image.open(path.with_suffix('.png')).convert('RGB'))
        offsets = gradient_offsets(image, valid)
        image[edge] = .3*image[edge] + .7*np.array([0, 255, 223])
        overlay = Image.fromarray(image)
        ImageDraw.Draw(overlay).text((12, 8), f'F{f}', fill='white', stroke_width=2, stroke_fill='black', font_size=24)
        overlay.save(OUT / f'{f:04}.png')
        sheet.paste(overlay.resize((640, 360)), (640*(i%2), 360*(i//2)))
        stats.append(dict(frame=f, seconds=seconds, coverage=float(valid.mean()),
                          nearest_m=float(z.min()), edges=int(edge.sum()), **offsets))
        print(stats[-1])
    sheet.save(OUT / 'sheet.jpg', quality=94)
    (OUT / 'stats.json').write_text(json.dumps(stats, indent=2)+'\n')


if __name__ == '__main__':
    preview()
