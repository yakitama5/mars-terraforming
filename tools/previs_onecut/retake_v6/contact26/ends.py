"""各細流の初回接触断面まで伸ばす。各側面の対角線2通りを再検査。"""
from surfaces import *
import filter26

def bind():
    lib,t=compile_lib()
    fan=torrent(facet.make_fan())
    hits=np.array(json.loads((OUT/'torrent.json').read_text()))
    present=hits[hits[:,5]==0]
    records=[]
    for f in np.unique(present[:,0]).astype(int):
        rings=present[present[:,0]==f,2].astype(int)//28
        strands,loc=np.unique(rings//52,return_index=True)
        row=rings[loc]%52
        origin=(strands*53+row)*7
        n=f+97.
        p=fan.mesh(n)
        v=30.*(fan.mesh(n+.5)-fan.mesh(n-.5))
        ix=origin[:,None]+np.arange(14)
        a=p[ix];b=v[ix]
        ids=np.arange(len(strands)*14).reshape(-1,14)[:,:7]
        nextid=np.roll(ids,-1,axis=1)
        quad=np.stack([ids,nextid,nextid+7,ids+7],axis=-1)
        tri=np.ascontiguousarray(quad[:,: ,[[0,1,2],[0,2,3],[0,1,3],[1,2,3]]].reshape(-1,3),dtype='i')
        def touch(x):
            def shorten(y):
                z=y.copy()
                z[:,7:]=y[:,:7]+(y[:,7:]-y[:,:7])*x[:,None,None]
                return z.reshape(-1,3)
            pos=shorten(a);vel=shorten(b)
            start=pos.astype('f').astype('d')
            speed=(pos+vel/30.).astype('f').astype('d')-start
            out=facet.check(lib,f,tri,start,speed,np.ones(len(pos)))[:,0,0]
            return np.any(out.reshape(-1,28)!=0,axis=1)
        lo=np.zeros(len(strands));hi=np.ones(len(strands))
        for _ in range(13):
            x=(lo+hi)*.5
            test=touch(x)
            hi=np.where(test,x,hi)
            lo=np.where(test,lo,x)
        assert not (touch(lo)&(lo>0)).any()
        records.extend([int(f),int(j),int(k),float(x)] for j,k,x in zip(strands,row,lo))
    print('tips',len(records), 'min',min(x[3] for x in records))
    np.save(OUT/'tips.npy',np.array(records))
if __name__=='__main__':bind()
