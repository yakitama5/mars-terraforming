"""Cloth02の顔・髪・衣装を、採用中の演技とCloth01の材質に対して比較する。"""
import sys
sys.dont_write_bytecode = True
from soft_config import FIRST, STORE, ORIGINAL, SHOTS, read, write, sha
from soft_run import verify
import trial
import zones
import cv2
import numpy as np


def inspect():
    assert read(STORE/'rig.json') == verify()
    trial.STORE = zones.STORE = STORE
    trial.assess(STORE, STORE)
    check = read(STORE/'comparison.json')
    assert [r['frame'] for r in check]==list(SHOTS)
    tests = []
    tiles = []
    for r in check:
        f = r['frame']
        frames = [cv2.imread(str(home/f'plates/{f:04}.png')) for home in (ORIGINAL,STORE,FIRST)]
        diffs = trial.region_metrics(f,frames[-1],frames[1])
        shift = r['regions']['face']['Y_shift']
        base = cv2.addWeighted(frames[0],.43,frames[2],.57,0.)
        face = zones.project(f)['face']
        target_mae = float(cv2.absdiff(base,frames[1])[face].mean())
        passes = (-8. <= shift <= -4. and r['projection']['identical'] and r['foreground']
                  and not r['projection']['missing'] and not any(r['ocean']['protected'].values())
                  and r['ocean']['new_clip']==0)
        tests.append(dict(F=f, G=f+1384, face_Y=shift, old_cloth=diffs, target_mae=target_mae, passed=passes))
        print('RESULT',f,round(shift,2), round(target_mae,2),round(diffs['arm']['Y_mae'],3),
              round(diffs['hand']['Y_mae'],3),passes,flush=True)
        if f not in (67,87,149):
            continue
        x,y = {67:(960,211),87:(900,180),149:(817,106)}[f]
        labels = ('Cradle01','Cloth02','Cloth01')
        cards = [trial.label(cv2.resize(im[y:y+263,x:x+320],(480,395), interpolation=cv2.INTER_LINEAR),
                             f'{name}   G{f+1384}',name==STORE.name)
                 for im,name in zip(frames,labels)]
        tiles.append(np.hstack(cards))
    assert cv2.imwrite(str(STORE/'face.png'),np.vstack(tiles))
    write(STORE/'approval.json', dict(accepted=all(t['passed'] for t in tests),
          frames=tests,rig=sha(STORE/'rig.json'),comparison=sha(STORE/'comparison.json')))


if __name__ == '__main__':
    inspect()
