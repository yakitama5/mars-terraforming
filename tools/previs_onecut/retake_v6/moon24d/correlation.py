"""moon02の検品と同じ領域・平行移動・61倍率で2候補を照合する。"""
import cv2 as cv
import numpy as np
from pathlib import Path
import json

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/moon24d'
PREV=OUT.parent/'moon24b'


def compare(root):
    b=cv.imread(str(root/'plates/1187.png'),0)[399:596,138:529]
    imgs=[]
    scores=[]
    for g in [1288,1294,1300,1306,1320,1336,1344]:
        c=cv.imread(str(root/'plates'/f'{g}.png'),0)[:330,:550]
        score,x,y,S=max((cv.minMaxLoc(t)[1],*cv.minMaxLoc(t)[3],s)
                        for s in np.arange(.55,1.151,.01)
                        if (t:=cv.matchTemplate(c,cv.resize(b,None,fx=s,fy=s),cv.TM_CCOEFF_NORMED)) is not None)
        scores.append(dict(G=g,score=score,x=x,y=y,scale=round(S,2)))
        if g in (1294,1306,1344):
            img=cv.resize(c[y:y+round(S*b.shape[0]),x:x+round(S*b.shape[1])],b.shape[::-1])
            imgs.append(np.hstack([b,img,cv.multiply(cv.absdiff(img,b),3)]))
    cv.imwrite(str(OUT/(root.name+'-comparison.png')),np.vstack(imgs))
    return scores


if __name__=='__main__':
    cv.setNumThreads(1)
    rows={root.name:compare(root) for root in (PREV,OUT)}
    (OUT/'correlation.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(rows)
