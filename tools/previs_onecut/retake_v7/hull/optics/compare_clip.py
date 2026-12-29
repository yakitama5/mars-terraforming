"""上映速度の左右比較。上段は全画面、下段は機体と恒星を含む同じ窓を2倍表示。"""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import cv2
import numpy as np

from proof import OUT, SELECTED, stock_frame, dump, read, sha, write, get, rect
from develop import clock7 as clk
import encode
import clockcheck
import watch

START, LAST = 209, 272
WAV = OUT.parents[1] / 'sound/master.wav'


def tile(image, header):
    frame = cv2.resize(image, (640,360), interpolation=cv2.INTER_AREA)
    stripe = np.full((40,640,3), (30,26,18), 'B')
    cv2.putText(stripe, header, (18,26), cv2.FONT_HERSHEY_SIMPLEX, .63, (216,225,234), 1, cv2.LINE_AA)
    patch = cv2.resize(image[rect([428,448],160,80)], (640,320), interpolation=cv2.INTER_NEAREST)
    return np.vstack((frame,stripe,patch))


def compare(take):
    root = OUT/take
    assert root.parent == OUT
    output = root/'qa'
    new = {row['G']:row for row in read(root/'print/index.json')}
    assert sorted(new) == list(range(221,255))
    n = LAST-START+1
    begin, end = clk.sample(START), clk.sample(LAST+1)
    master = sha(WAV)
    assert master == read(WAV.with_name('mix.json'))['master_sha']
    assert begin % 1024 == end % 1024 == 0
    with TemporaryDirectory(dir=output) as directory:
        temp = Path(directory)
        records = []
        for f in range(START, LAST+1):
            a = stock_frame(f)
            b = root/f'print/plates/{f:04}.png' if f in new else a
            if f in new:
                assert sha(b) == new[f]['sha256'] and sha(a) == new[f]['parent']
            composition = np.hstack((tile(get(a), f'G{f}     Selected       2x'),
                                     tile(get(b), f'G{f}     {take}       2x')))
            write(temp / f'{f:04}.png', composition)
            records.append(dict(G=f, before=sha(a), after=sha(b)))
        silent, movie = temp/'silent.mp4', temp/'sound.mp4'
        render = encode.render(temp, START, n, False, silent)
        subprocess.run([*encode.VIDEO, '-i', str(silent), '-i', str(WAV),
                        '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                        '-af', f'atrim=start_sample={begin}:end_sample={end},asetpts=PTS-STARTPTS',
                        '-c:a','aac','-b:a','320k','-map_metadata','-1','-movflags','+faststart',
                        *encode.TIMESCALE,str(movie)], check=True)
        inspect = encode.inspect(movie, n, False, True)
        assert master == sha(WAV) and inspect['video_payload'] == render['video_payload']
        ticks = temp/'clock.json'
        clockcheck.run(movie, n, ticks)
        clock = read(ticks)
        assert clock['checks']['audio']['padding'] == 0
        for frame, buf in zip(records, watch.frames(movie,1280,720,n,'bgr24'), strict=True):
            decoded = np.frombuffer(buf, dtype='B').reshape(720,1280,3)
            frame['decoded'] = watch.digest(buf)
            for label, x in [('before', 0), ('after',640)]:
                crop = decoded[400:720:2, x:x+640:2]
                frame[label+'_edge'] = float(cv2.Laplacian(cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY),
                                                         cv2.CV_32F).std())
        assert len({row['decoded'] for row in records}) == len(records)
        target = output / 'comparison.mp4'
        if target.exists():
            assert sha(target) == inspect['sha256']
        else:
            movie.replace(target)
        dump(output/'comparison.json', dict(sha256=sha(target), pcm=master, samples=[begin,end],
             frames=records, clock=clock, source=sha(SELECTED/'index.json')))
        print('VERIFIED', n, target)


if __name__ == '__main__':
    compare(sys.argv[1])
