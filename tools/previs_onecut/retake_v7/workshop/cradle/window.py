"""海面の差分を通した独立2テイクを、前後2コマ込みの等倍・同時刻で比較する。"""
import json
import subprocess
import sys

import cv2
import numpy as np

from run import ASSETS, STORE, HERE, PROOF, sha
sys.path.insert(0, str(HERE.parents[1]))
from ocean import glints, cradle

FRAMES = tuple(range(43, 180))
REFERENCE = ASSETS/'v6_retake_assets/C/01/show/plates'


def read(path):
    return json.loads(path.read_text())


def shot(f, before, records):
    g = f+1384
    if 45 <= f <= 177:
        folder = STORE.parent if before else STORE
        source = folder/f'plates/{f:04}.png'
    else:
        source = REFERENCE/f'{g:04}.png'
    sea = glints if before else cradle
    receipt = records[g]
    assert sha(source) == receipt['source_sha256']
    assert sha(sea.MAPS/f'{g:04}.png') == receipt['map_sha256']
    bgr = cv2.imread(str(source))
    adjusted = sea.apply(bgr, 4, f)
    if 45 <= f <= 177:
        take = STORE.parent/'Support02' if before else STORE
        mask = take/f'mattes/{f:04}.npz'
        with np.load(mask) as matte:
            actor = matte['coverage'] > 0
        assert not np.any(actor & np.any(bgr != adjusted, axis=2)), f
    return adjusted


def panel(image, key, f, color):
    # 支持中の顎先と手首、製図に戻る時の両手を同じ画角に置く。
    canvas = np.full((720, 640, 3), (26, 22, 18), dtype='u1')
    canvas[40:680] = image[80:, 640:]
    cv2.putText(canvas, key, (14, 27), 0, .69, color, 1, cv2.LINE_AA)
    cv2.putText(canvas, f'G{f+1384}     F{f:03}', (456, 27), 0, .56, (209, 208, 200), 1, cv2.LINE_AA)
    cv2.line(canvas, (14, 700), (626, 700), (81, 75, 72), 1)
    def pos(t):
        return (round(14+612*(t-FRAMES[0])/(FRAMES[-1]-FRAMES[0])), 700)
    cv2.line(canvas, pos(43), pos(f), color, 2, cv2.LINE_AA)
    cv2.circle(canvas, pos(f), 3, color, -1, cv2.LINE_AA)
    return canvas


def main():
    reference = read(glints.ROOT/'review.json')
    current = read(glints.ROOT/'review02.json')
    assert current['development_sha256'] == sha(STORE/'development.json')
    a, z = [{r['g']: r for r in p['frames']} for p in (reference, current)]
    dest = STORE/'window.mp4'
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'bgr24',
           '-video_size', '1280x720', '-framerate', '30', '-i', 'pipe:0',
           '-an', '-c:v', 'libx264', '-threads', '2', '-preset', 'fast', '-crf', '14',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dest)]
    last = None
    pairs = []
    motion = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for f in FRAMES:
            left = shot(f, True, a)
            right = shot(f, False, z)
            if not 45 <= f <= 177:
                assert np.array_equal(left, right)
            if last is not None:
                difference = cv2.absdiff(right, last)
                assert difference.max() > 0
                motion.append(dict(F=f, G=f+1384, frame_mae=float(difference.mean())))
            last = right
            frame = np.hstack((panel(left, 'Support02', f, (203, 198, 195)),
                               panel(right, 'Cradle01', f, (161, 205, 249))))
            frame[:, 639:641] = (26, 22, 18)
            encoder.stdin.write(frame.tobytes())
            if f in (67, 87, 135, 148, 158, 174):
                assert cv2.imwrite(str(PROOF/f'window{f}.png'), frame)
                pairs.append(cv2.resize(frame, (640, 360), interpolation=cv2.INTER_AREA))
        encoder.stdin.close()
        assert encoder.wait() == 0
    assert cv2.imwrite(str(STORE/'window.png'), np.vstack([
        np.hstack(pairs[i:i+2]) for i in range(0, len(pairs), 2)]))
    movie = cv2.VideoCapture(str(dest))
    assert movie.isOpened() and movie.get(cv2.CAP_PROP_FPS) == 30
    for f in FRAMES:
        ok, image = movie.read()
        assert ok and image.shape == (720, 1280, 3), f
    assert not movie.read()[0]
    movie.release()
    result = dict(frames=len(FRAMES), size=[1280, 720], fps=30, actor_changed=0,
                  movie=sha(dest), review=sha(glints.ROOT/'review02.json'), movement=motion)
    (STORE/'window.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print('VERIFIED', len(FRAMES), '海面と室内の連続比較', dest)


if __name__ == '__main__':
    main()
