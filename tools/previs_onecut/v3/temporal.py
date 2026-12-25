"""試写と原版で一瞬だけ明るさが跳ねる場所と画の停止候補を絞る。合否は画で判定。"""
import json
import subprocess
import sys
import numpy as np
from encode import OUT, command


def extrema(values, frames, radius, limit=5):
    found = []
    for i in np.argsort(-np.asarray(values)):
        frame = int(frames[i])
        if all(abs(frame-x['frame']) > radius for x in found):
            found.append(dict(frame=frame, value=float(values[i])))
        if len(found) >= limit:
            break
    return found


def characterize(tiles, frames, changes):
    left, center, right = tiles[:-2], tiles[1:-1], tiles[2:]
    excursion = np.maximum(0, np.maximum(center-np.maximum(left,right), np.minimum(left,right)-center))
    peak = excursion.max(axis=(1,2))
    # 一瞬の明暗差。カメラ移動や炎の通過は、全画面で同期する点滅と分けて確認。
    isolated = extrema(excursion.mean(axis=(1,2)), frames[1:-1], 10)
    local = extrema(peak, frames[1:-1], 10)
    for point in local:
        i = int(np.searchsorted(frames, point['frame']))-1
        y,x = np.unravel_index(np.argmax(excursion[i]), excursion[i].shape)
        point.update(tile_xy=[int(x),int(y)])
    # 前後約0.4秒と比較。全体に動きが少ない区間をコマ落ちと判定しない。
    stride = int(frames[1]-frames[0])
    half = max(2,12//stride)
    delta = np.asarray(changes)
    baseline = np.array([np.median(delta[max(0,i-half):i+half+1]) for i in range(len(delta))])
    high = (delta+.7)/(baseline+.7)
    return dict(whole_flash=isolated, local_flash=local, jump=extrema(high,frames[1:],10),
                slowdown=extrema(1/high,frames[1:],10), worst_change=extrema(delta,frames[1:],10))


def scan(name):
    path = OUT/name
    d = json.loads((path/'motion_metrics.json').read_text())
    frames = np.array([row['source'] for row in d['luma']])
    delta = [row['delta'] for row in d['luma'][1:]]
    source = OUT/d['mp4']
    raw = subprocess.check_output(command('-i',source,'-vf','scale=16:9:flags=area',
            '-pix_fmt','gray','-fps_mode','passthrough','-f','rawvideo','-'))
    samples = np.frombuffer(raw,dtype='uint8').reshape(len(frames),9,16).astype('f')
    result = characterize(samples, frames, delta)
    indices = []
    for score in ('whole_flash','local_flash','jump','slowdown'):
        for row in result[score]:
            i = int(np.searchsorted(frames, row['frame']))
            if 1 <= i < len(frames)-2 and all(abs(i-other)>3 for other in indices):
                indices.append(i)
                break
    for event in result['worst_change']:
        if len(indices)>=4:
            break
        i = int(np.searchsorted(frames, event['frame']))
        if 1 <= i < len(frames)-2 and all(abs(i-other)>3 for other in indices):
            indices.append(i)
    if indices:
        indices.sort()
        result['inspection_rows'] = [frames[i-1:i+3].tolist() for i in indices]
        selected = '+'.join(f'between(n,{i-1},{i+2})' for i in indices)
        subprocess.run(command('-i',source,'-vf',
            f"select='{selected}',scale=480:270,tile=4x{len(indices)}:padding=2",
            '-frames:v','1',path/'outliers.png'),check=True)
    (path/'outliers.json').write_text(json.dumps(result,indent=2))
    print({key:value[0] for key,value in result.items()})


if __name__ == '__main__':
    scan(sys.argv[1])
