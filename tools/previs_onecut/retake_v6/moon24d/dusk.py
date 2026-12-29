"""雲の出現、月の接写、同程度の画角での雲の見比べ。"""
from pathlib import Path
import cv2
import numpy as np
from correlation import OUT
PREV=OUT.parent/'moon24c'
from anchor import plate
from timeline import read,sha,dump

def tag(a,g):
    a=cv2.resize(a,(240,135),interpolation=cv2.INTER_AREA)
    cv2.putText(a,str(g),(196,128),0,.4,(0,218,255),1,cv2.LINE_AA)
    return a

def new(g):
    return cv2.imread(str(OUT/'plates'/f'{g}.png'))

def main():
    cv2.setNumThreads(1)
    matches=[(1181,1312),(1184,1303),(1187,1294),(1188,1288)]
    repeated=np.vstack([np.hstack([tag(new(g),g),tag(new(h),h)]) for g,h in matches])
    assert cv2.imwrite(str(OUT/'repeated.png'),repeated)
    times=[1116,1119,1123,1129,1138,1148,1155,1164,1176,1180,1185,1187,1191,1197,1200,1204]
    pairs=[np.hstack([tag(plate(g),g),tag(new(g),g)]) for g in times]
    assert cv2.imwrite(str(OUT/'dusk.png'),np.vstack([np.hstack(pairs[i:i+2]) for i in range(0,len(pairs),2)]))
    early=[]
    for g in range(1116,1196,5):
        early.append(np.hstack([tag(new(j),j) for j in range(g,g+5)]))
    for i in (0,8):
        assert cv2.imwrite(str(OUT/f'enter{i//8}.png'),np.vstack(early[i:i+8]))
    before=read(PREV/'exposures.json')['frames']
    same=[p['G'] for p in before if sha(OUT/'plates'/f"{p['G']}.png")==p['output']]
    changed=[p['G'] for p in before if p['G'] not in same]
    print('last change',max(changed),'same',len(same))
    dump(OUT/'identity.json',dict(same=same,changed=changed))
    assert max(changed)<1261

if __name__=='__main__':
    main()
