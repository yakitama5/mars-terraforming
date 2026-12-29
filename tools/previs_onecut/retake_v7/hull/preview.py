"""材質の出入りを含む試写。上映時計で音を合わせ、圧縮後も銀箔の同一点を測る。"""
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np

from review import Review, TRACKS, track_grid, project, camera, periodic
from develop import clock7 as clk, OLD, STORE, original, read, dump, sha, get
import clockcheck
import encode
import watch

WAV = STORE.parent / 'sound/master.wav'
# AAC の 1024 標本境界に始端と終端を合わせる。S1前後12/18コマ、S7前後24/1コマを含む。
RANGES = ((1, 49, 272), (7, 161, 560))


def inspect(path, rows, root, scene):
    _, start, end = next(t for t in TRACKS if t[0] == scene)
    grid = track_grid()
    patches = []
    luma = np.array([[.0722, .7152, .2126]], 'f')
    stream = watch.frames(path, 1280, 720, len(rows), 'bgr24')
    for row, data in zip(rows, stream, strict=True):
        a = get(root / f"{row['G']:04}.png")
        b = np.frombuffer(data, dtype=np.uint8).reshape(a.shape)
        row['decoded'] = watch.digest(data)
        row['psnr'] = cv2.PSNR(cv2.transform(a, luma), cv2.transform(b, luma))
        f = row['F']
        if start <= f <= end:
            uv = project(grid, camera(scene, f))
            patch = cv2.remap(b, uv, None, cv2.INTER_LINEAR)
            patches.append(cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY))
    assert len({r['decoded'] for r in rows}) == len(rows)
    assert len(patches) == end - start + 1
    return periodic(patches, start)


def preview(job, scene, first, last):
    head = clk.HEAD[scene-1]
    n = last-first+1
    begin, close = clk.sample(head+first), clk.sample(head+last+1)
    assert begin % 1024 == close % 1024 == 0
    master = sha(WAV)
    assert master == read(WAV.with_name('mix.json'))['master_sha']
    stem = f'flight-{scene}'
    target = job.work / (stem + '.mp4')
    job.work.mkdir(parents=True, exist_ok=True)
    rows = []
    with TemporaryDirectory(dir=job.work) as name:
        temp = Path(name)
        for f in range(first, last+1):
            g = head + f
            num = clk.v6(g)
            prior = original()[num-1]
            assert (prior['scene'], prior['frame']) == (scene, f)
            new = job.rows.get(g)
            if not job.control:
                assert (new is not None) == (61 <= g <= 254 or 2825 <= g <= 3199)
            src = job.dest / f'plates/{g:04}.png' if new else OLD / f'plates/{num:04}.png'
            assert sha(src) == (new['sha256'] if new else prior['source'])
            rows.append(dict(F=f, G=g, source=src, sha256=sha(src)))
            (temp / f'{g:04}.png').symlink_to(src)
        record = target.with_suffix('.json')
        if target.exists():
            prior = read(record)
            assert prior['sha256'] == sha(target)
            assert [r['sha256'] for r in rows] == [r['sha256'] for r in prior['frames']]
            # 音の再編集後は前の映像パケットをそのまま使う。旧試写も音源の版ごとに保管する。
            silent = target
            video = dict(video_payload=prior['payload'], ffmpeg=prior['ffmpeg'])
        else:
            silent = temp / 'silent.mp4'
            video = encode.render(temp, head+first, n, False, silent)
        movie = temp / 'mix.mp4'
        subprocess.run([*encode.VIDEO, '-i', str(silent), '-i', str(WAV),
                        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                        '-af', f'atrim=start_sample={begin}:end_sample={close},asetpts=PTS-STARTPTS',
                        '-c:a', 'aac', '-b:a', '320k', '-map_metadata', '-1', '-movflags', '+faststart',
                        *encode.TIMESCALE, str(movie)], check=True)
        sound = encode.inspect(movie, n, False, True)
        assert sound['video_payload'] == video['video_payload']
        pts = temp / 'clock.json'
        clockcheck.run(movie, n, pts)
        tick = read(pts)
        assert tick['checks']['audio']['padding'] == 0
        tracking = inspect(movie, rows, temp, scene)
        lowest = min(row['psnr'] for row in rows)
        assert lowest >= 40.
        assert sha(WAV) == master
        if target.exists() and prior['master'] != master:
            archive = job.work / prior['master'][:12]
            archive.mkdir(exist_ok=True)
            for p in (target, record):
                if (archive / p.name).exists():
                    assert sha(archive / p.name) == sha(p)
                else:
                    shutil.copyfile(p, archive / p.name)
            movie.replace(target)
        elif target.exists():
            assert sha(target) == sha(movie)
        else:
            movie.replace(target)
        dump(record, dict(sha256=sha(target), master=master,
             samples=[begin, close], clock=tick, ffmpeg=video['ffmpeg'], frames=rows,
             min_psnr=lowest, motion=tracking, payload=sound['video_payload']))
        print('VERIFIED', target.name, len(rows), lowest, flush=True)


if __name__ == '__main__':
    clk.verify()
    task = Review(sys.argv[1])
    assert task.control or task.final
    for segment in RANGES:
        preview(task, *segment)
