"""厚手の示指パッドと既存の胸部ダイヤルを同時刻の面で接触させる。"""
from touch06 import *
def axial(hand,unit):
    # 胸の法線(X)と直交する平面上に投影し、三角形どうしの共通多角形の頂点を全て比較。
    hi=hand.max(1);lo=hand.min(1)
    mask=(hi[:,1:]>=unit.min(1)[:,None,1:]).all(2)&(lo[:,1:]<=unit.max(1)[:,None,1:]).all(2)
    best=[-1.]
    for j,i in zip(*np.where(mask)):
        q=np.roll(unit[j],-1,axis=1)
        n=np.cross(q[1]-q[0],q[2]-q[0])
        if abs(n[2])<1.e-14:continue
        if n[2]<0:q=q[::-1]
        uv=list(np.roll(hand[i],-1,axis=1))
        for k in range(3):uv=clip(uv,q[k-1],q[k])
        for p in uv:
            gap=(q[0]-p)@n/n[2]
            if gap>best[0]:best=[gap,*np.roll(p,1),i,j]
    return best
def pad(folder):
    raw=np.load(folder/'body.npz')
    p=raw['points'];tri=raw['tri']
    ch=(p-B['Spine2'])@rz(-65)
    ids=raw['Rightids']
    h=remap(ids,tri,len(p))
    front=tri[((ch[:,0]>.205)&(abs(ch[:,1]+.062)<.079)&(abs(ch[:,2]-.119)<.083))[tri].all(1)]
    rows=[]
    for t in [208,212,219]:
        P,D,M=pose(t)
        x=(np.load(folder/f'{t}.npy')-P['Spine2'])@(D['Spine2']@rz(-65))
        q=x[ids]
        patch=q[h[(q[h,0].min(1)<.234)]]
        result=axial(patch,x[front])
        rows.append([t,*result])
        print('STEP seat',t,len(patch),len(front),result)
    dump(folder/'seat.json',rows)
if __name__=='__main__':pad(HOME/sys.argv[1])
