"""同じ画角・同じ時刻の2姿勢を並べて毎秒30コマの無音動画にする。CPU検査用。"""
from pathlib import Path
import json
import subprocess
import sys

import cv2
import numpy as np

from run import STORE, PROOF, HERE
sys.path.insert(0, str(HERE.parent))
from motion_sheet import front

SIZE = (1200, 740)
START, STOP = 60, 177


class Projection:
    def __init__(self, name, folder, color):
        self.name = name
        self.color = color
        with np.load(folder/'profile.npz') as obj:
            self.positions = obj['xyz']
            self.clock = {int(f): (j, focal) for j, (f, focal) in enumerate(obj['records'])}
            faces = obj['triangles']
            tags = obj['tags']
            region = np.isin(tags, ('Head', 'Neck')) | np.char.startswith(tags, 'L_')
            self.faces = faces[region[faces].all(1)]
        rows = [r for r in json.loads((folder/'contacts.json').read_text()) if 'orientation' in r]
        self.timeline = {int(r['frame']): r for r in rows}
        values = np.array([r['orientation']['Hand'] for r in rows])
        values /= np.linalg.norm(values, axis=1)[:, None]
        cosine = np.abs((values[:-1]*values[1:]).sum(1)).clip(0., 1.)
        self.speeds = dict(zip(sorted(self.timeline)[1:], np.degrees(2.*np.arccos(cosine)), strict=True))

    def panel(self, f):
        j, lens = self.clock[f]
        full = front.view(self.positions[j].astype(float), self.faces, lens, 1, box=(680, 120, 600, 600))
        view = np.full((SIZE[1], 600, 3), (28, 23, 20), dtype='u1')
        view[40:640] = cv2.cvtColor(full, cv2.COLOR_GRAY2BGR)
        cv2.putText(view, self.name, (14, 26), 0, .65, self.color, 1, cv2.LINE_AA)
        cv2.putText(view, f'G{f+1384}     F{f:03}     30 fps', (319, 26), 0, .55, (206, 208, 211), 1, cv2.LINE_AA)
        cv2.line(view, (0, 39), (599, 39), self.color, 1)
        def xy(t):
            return round(16+568*(t-START)/(STOP-START)), round(724-9.*self.speeds[t])
        for t in range(START+1, STOP+1):
            col = self.color if t <= f else (76, 70, 63)
            cv2.line(view, xy(t-1), xy(t), col, 1, cv2.LINE_AA)
        cv2.circle(view, xy(f), 4, self.color, -1, cv2.LINE_AA)
        cv2.putText(view, f"L_Hand    {self.speeds[f]:.2f} deg / frame",
                    (14, 669), 0, .5, self.color, 1, cv2.LINE_AA)
        return view


def main():
    a = Projection('Support02', STORE.parent/'proof02', (192, 198, 201))
    b = Projection('Cradle01', PROOF, (152, 202, 252))
    assert a.clock == b.clock and np.array_equal(a.faces, b.faces)
    dest = STORE/'motion.mp4'
    command = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'bgr24',
               '-video_size', f'{SIZE[0]}x{SIZE[1]}', '-framerate', '30', '-i', 'pipe:0',
               '-an', '-c:v', 'libx264', '-threads', '3', '-preset', 'fast', '-crf', '14',
               '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(dest)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for f in range(START, STOP+1):
            frame = np.hstack([a.panel(f), b.panel(f)])
            frame[:, 599:601] = (25, 22, 19)
            encoder.stdin.write(frame.tobytes())
            if f in (67, 87, 135, 148, 158):
                assert cv2.imwrite(str(PROOF/f'pose{f}.png'), frame)
        encoder.stdin.close()
        assert encoder.wait() == 0
    media = cv2.VideoCapture(str(dest))
    assert media.isOpened() and media.get(cv2.CAP_PROP_FPS) == 30
    for f in range(START, STOP+1):
        ok, frame = media.read()
        assert ok and frame.shape == (SIZE[1], SIZE[0], 3), f
    assert not media.read()[0]
    media.release()
    print('VERIFIED', STOP-START+1, dest)


if __name__ == '__main__':
    main()
