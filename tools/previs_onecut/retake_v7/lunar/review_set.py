"""比較撮影に採用区間がある場合だけ、月面12秒の原画試写と再検査を行う。"""
from pathlib import Path
import argparse
import json
import tempfile
import cv2
from quality import ASSETS,read,view,sha,cast,gold,stamp,tip
import numpy as np
from preview import preview
import sequence_metrics

HOME = ASSETS/'scene06'
MAIN = HOME/'Landing01'
CHOICES = {'Slide':(1,87),'Retreat':(97,178),'Traverse':(180,343)}


def select(takes):
    """試料だけのフォルダや採用区間の重複を棄却。"""
    chosen = [None]+[MAIN]*360
    for take in takes:
        assert take.isidentifier()
        folder = HOME/take
        key, = [k for k in CHOICES if take.startswith(k)]
        lo,hi = CHOICES[key]
        report = read(folder/'qc/review.json')
        assert not report['trial'] and report['changed']==[lo,hi]
        shots = {s['frame']:s['sha'] for s in report['records']}
        for f in range(lo,hi+1):
            assert chosen[f]==MAIN
            assert sha(folder/'frames'/f'{f:04}.png')==shots[f]
            chosen[f] = folder
    return chosen


def sheet(chosen,marks,path):
    panels = []
    for f in marks:
        tiles = []
        start = min(f-2,357)
        for j in range(start,start+4):
            image = cv2.imread(str(chosen[j]/'frames'/f'{j:04}.png'))
            tile = cv2.resize(image,(384,216),interpolation=cv2.INTER_AREA)
            stamp(tile,f'{chosen[j].name}  F{j:03}',9,23)
            tiles.append(tile)
        panels.append(cv2.hconcat(tiles))
    assert cv2.imwrite(str(path),cv2.vconcat(panels),[cv2.IMWRITE_JPEG_QUALITY,96])


def entry_crop(chosen,first,dest):
    # 寄りから引く間のブレを原寸で比べる。再投影、拡大縮小はしない。
    parts = []
    for f in range(first,first+8):
        src = chosen[f]/'frames'/f'{f:04}.png'
        rec = read(src.with_suffix('.json'))
        x,y = np.rint(tip(rec,[.65,0.,1.975])).astype(int)
        frame = cv2.imread(str(src))
        top = max(0,y-87)
        patch = frame[top:top+176,x-112:x+112].copy()
        stamp(patch,f'F{f}',4,20)
        parts.append(patch)
    result = np.vstack((np.hstack(parts[:4]),np.hstack(parts[4:])))
    assert cv2.imwrite(str(dest/'gold_entry.jpg'),result,[cv2.IMWRITE_JPEG_QUALITY,97])


def audit(chosen,dest=None,baseline=None):
    signatures = {p:sha(p/'camera.json') for p in sorted(set(chosen[1:]))}
    first = read(MAIN/'frames/0001.json')['camera']
    control,shots,camera = sequence_metrics.camera(chosen)
    errors = []
    stamps = {}
    rows = []
    edges = []
    dark = []
    plates = set()
    previous = None
    for f,folder in enumerate(chosen[1:],1):
        src = folder/'frames'/f'{f:04}.png'
        base = read(MAIN/'frames'/f'{f:04}.json')
        rgb,rec = view(src)
        assert rec['identity']==signatures[folder] and rec['frame']==f and rec['G']==2280+f
        assert rec['variant']=='main' and rec['samples']==36
        assert rec['body']==base['body'] and rec['optics']==base['optics']
        assert rec['sha256'] not in plates
        plates.add(rec['sha256'])
        cam = rec['camera']
        assert cam['shutter_frames']==.5 and cam['shutter_position']=='CENTER'
        assert cam['fps']==30 and abs(cam['global_time_s']-(rec['G']-1)/30.)<1e-5
        errors.append(sequence_metrics.optical(control[f],cam))
        if f<=94:
            for key in ('rotation_quaternion_wxyz','projection','lens_mm'):
                assert cam[key]==first[key]
            if folder==MAIN:
                assert cam['camera_world']==first['camera_world']
        if f<=145:
            dark.append([f,cast(rgb)])
        if stamps or (f>=122 and sequence_metrics.ready(rec)):
            stamps[f] = gold(rgb,rec)
        mae = None if previous is None else float(cv2.absdiff(rgb,previous).mean())
        if f>1 and folder!=chosen[f-1]:
            edges.append(f)
        rows.append(dict(F=f,G=2280+f,source=folder.name,sha256=rec['sha256'],mae=mae,
                         lens=cam['lens_mm'],focus=cam['focus_m'],position=cam['position_m'],
                         gold=stamps.get(f),left_component=dark[-1][1] if f<=145 else None))
        previous = rgb
    assert len(plates)==360 and max(v for f,v in dark if f<=94)<.001
    camera['max_error'] = dict(zip(('metres','rotation','lens','focus','fstop'),
                                   np.max(errors,axis=0).tolist()))
    joins = {str(f):[r['mae'] for r in rows[f-2:f+1]] for f in edges}
    for f in edges:
        assert joins[str(f)][1]<max(joins[str(f)][0],joins[str(f)][2])*1.5
    result = dict(test=False,frames=len(rows),unique_png=len(plates),shots=shots,camera=camera,
                  **sequence_metrics.emblem(stamps),**sequence_metrics.events(dark,chosen[1]),
                  joins=joins,signatures={p.name:v for p,v in signatures.items()},
                  peak_mae=max([r['mae'],r['F']]for r in rows[1:]))
    if dest:
        result['baseline'] = {k:baseline[k] for k in ('shots','camera','gold','gold_common','shadow','peak_mae')}
        sheet(chosen,edges,dest/'joins.jpg')
        marks = [result['shadow']['first_entry'],result['gold']['frames'][0],
                 result['gold']['max_area_step_at'],result['gold']['min_margin_at']]
        sheet(chosen,marks,dest/'marks.jpg')
        entry_crop(chosen,result['gold_frames'][0],dest)
        for name,report in [('frames',rows),('qc',result)]:
            (dest/(name+'.json')).write_text(json.dumps(report,indent=2,allow_nan=False))
    print('VERIFIED',result['frames'],result['gold'],result['gold_common'],result['shadow'],
          result['camera']['max_speed_mps'],result['joins'])
    return result


def inspect(takes,check_only):
    chosen = select(takes)
    if check_only:
        audit(chosen,None)
        return
    if not takes:
        raise ValueError('A単独の試写は preview.py Landing01 を実行')
    reel = HOME/('Review_'+'_'.join(sorted(takes)))
    # 一時的な相対リンクだけで連番を構成。原画や線形データを複製しない。
    with tempfile.TemporaryDirectory(prefix='Review_',dir=HOME) as scratch:
        tmp = Path(scratch)
        (tmp/'frames').mkdir()
        qc = tmp/'qc'
        qc.mkdir()
        audit(chosen,qc,audit(select([])))
        for f,folder in enumerate(chosen[1:],1):
            name = f'{f:04}.png'
            (tmp/'frames'/name).symlink_to(Path('../..')/folder.name/'frames'/name)
        dest = reel/'qc'
        if dest.exists():
            for filename in ('frames.json','qc.json'):
                assert sha(qc/filename)==sha(dest/filename)
            (qc/'lunar.mp4').symlink_to(dest/'lunar.mp4')
        preview(tmp.name)
        if dest.exists():
            assert read(qc/'preview.json')['sha256']==read(dest/'preview.json')['sha256']
        else:
            reel.mkdir(exist_ok=True)
            qc.rename(dest)
        print('VERIFIED',dest/'lunar.mp4')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('takes',nargs='*')
    parser.add_argument('--check-only',action='store_true')
    args = parser.parse_args()
    inspect(args.takes,args.check_only)
