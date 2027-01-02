"""画面を占める領域だけ、既存の高低差を保って表面格子を半分に刻む。"""
import numpy as np


def detail(co,loops,start,x0,x1,y0,y1):
    """四角形と輪の境の五角形を同じ規則で分割する。折り返し、重複辺、T字の穴を防ぐ。"""
    n=len(co)
    euler=2*(n+len(start))-len(loops)
    x,y=co[:,0],co[:,1]
    def region(delta):
        return ((x>x0-delta)&(x<x1+delta)&(y>y0-delta)&(y<y1+delta))[loops[start]]
    local=region(1.76)
    split=region(.0)[local]
    sides=np.empty_like(start)
    sides[:-1]=start[1:]-start[:-1]
    sides[-1]=len(loops)-start[-1]
    row=sides[local]
    offset=row.cumsum(dtype='i')-row
    # まず外側をそのままコピー。局所の閉じた辺の両側で同じ中点を使う。
    v=loops[np.repeat(local,sides)]
    nxt=np.arange(1,len(v)+1,dtype="i")
    nxt[offset+row-1]=offset
    neighbor=v[nxt]
    mask=np.repeat(split,row)
    lo=np.minimum(v,neighbor).astype('int64')
    hi=np.maximum(v,neighbor)
    edges=lo*n+hi
    keys,indices=np.unique(edges[mask],return_inverse=True)
    indices=indices.astype("i")
    mid=.5*(co[keys//n]+co[keys%n])
    link=np.searchsorted(keys,edges)
    linked=keys[np.minimum(link,len(keys)-1)]==edges
    # 沿岸の面では頂点列の途中に中点だけを挿し込む。開口を生じさせない。
    preserve=~mask
    cut=linked[preserve]
    points=v[preserve]
    begin=np.cumsum(cut,dtype='i')+np.arange(len(cut),dtype='i')-cut
    seam=np.empty(len(points)+cut.sum(),dtype='i')
    seam[begin]=points
    seam[begin[cut]+1]=n+link[preserve][cut]
    seam_n=np.add.reduceat(linked,offset,dtype='i')[~split]+row[~split]
    # 選択した各面は、元の頂点→次辺の中点→面心→前辺の中点の四辺に解く。
    centers=np.add.reduceat(co[v],offset,axis=0)[split]/row[split,None].astype('f')
    corner=v[mask]
    prev=np.arange(-1,len(corner)-1,dtype='i')
    end=row[split].cumsum(dtype='i')
    prev[end-row[split]]=end-1
    center_id=np.repeat(n+len(mid)+np.arange(len(centers),dtype="i"),row[split])
    interior=np.column_stack((corner,n+indices,center_id,n+indices[prev])).ravel()
    coords=np.concatenate((co,mid,centers))
    new=np.concatenate((loops[np.repeat(~local,sides)],seam,interior))
    counts=np.concatenate((sides[~local],seam_n,np.full(len(corner),4,dtype='i')))
    begins=counts.cumsum(dtype='i')-counts
    assert len(new)==begins[-1]+counts[-1]
    assert 2*(len(coords)+len(counts))-len(new)==euler
    return coords,new,begins


def construction(summit,sc,draft):
    original=summit.indexed
    if draft:
        return summit.build(sc,True)

    def precise(surfaces):
        mesh=original(surfaces)
        # 末端で解像度が落ちると火口の左右で壁の階調が違って見える。境を火口の外へ逃がす。
        mesh=detail(*mesh,12.,201.,-133.,44.)
        mesh=detail(*mesh,114.,187.,-46.,22.)
        mesh=detail(*mesh,53.,113.,-109.,-28.)
        mesh=detail(*mesh,113.,162.,-108.,-46.)
        # 低い視点を通過する高地の南縁。近い地面でだけ三角形の大きさが一段戻るのを防ぐ。
        mesh=detail(*mesh,108.,137.,-113.,-88.)
        return detail(*mesh,113.,130.,-111.,-97.)
    try:
        summit.indexed=precise
        return summit.build(sc,False)
    finally:
        summit.indexed=original
