"""鉛直移動する第1段・翼端と塔の部材を、接近方向で投影し最短距離を検査。"""
from pathlib import Path
import sys
import numpy as np
import json
from distance_triangles import distance_triangles

def report(name):
    d=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene05'/name
    with np.load(d/'passage.npz')as data:
        a=data['fairing'][data['fins']]
        b=data['steel'][data['plates']]
    assert a.shape[1:]==b.shape[1:]==(3,3)
    print('PROJECT',len(a),len(b),flush=True)
    # 高さの重なりを一切限定せず、鉛直平行移動の全行程に対する下限を取る。
    # 両者の既知の頂点対を距離上限に使って対象外の三角形を取り除く。
    tip=a.reshape(-1,3)[a[:,:,0].argmax(),:2]
    stop=float(np.linalg.norm(b.reshape(-1,3)[:,:2]-tip,axis=1).min())+1.e-6
    ia=np.flatnonzero(a[:,:,0].max(1)>=b[:,:,0].min()-stop)
    ib=np.flatnonzero(b[:,:,0].min(1)<=a[:,:,0].max()+stop)
    dist,l,r=distance_triangles(a[ia,:,:2],b[ib,:,:2])
    i,j=int(ia[l]),int(ib[r])
    row=dict(gap_m=dist,fin=int(i),tower=int(j),fin_positions=a[i].tolist(),tower_positions=b[j].tolist(),
             triangles=[len(a),len(b)])
    (d/'passage.json').write_text(json.dumps(row,indent=2)+'\n')
    print('GAP',row,flush=True)
    assert dist>0.

if __name__=='__main__':report(sys.argv[1])
