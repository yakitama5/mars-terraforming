"""Blender なしで撮影 API の呼び出し順、単独再開・別順・二重登録を検査。"""
from types import SimpleNamespace as Box
import sys
from surfaces import *
import deluge

def run():
    before=deluge.absorb
    animate=lambda obj,f,p,v:(p,v)
    spray=Box(animate=animate)
    sys.modules['spray']=spray
    import filter26
    assert spray.animate is animate and deluge.absorb is before
    target=object()
    shot=Box(deluge=Box(sheet=Box(obj=target)))
    filter26.install(shot)
    hooks=(spray.animate,deluge.absorb)
    filter26.install(shot)
    assert hooks==(spray.animate,deluge.absorb)
    fan=torrent(facet.make_fan())
    times=sorted(filter26.tips())
    seen={}
    for f in [times[-1],times[0],*times,698,195,times[0]]:
        raw=fan.mesh(f+97.)
        v=30.*(fan.mesh(f+97.5)-fan.mesh(f+96.5))
        assert spray.animate(object(),f,raw,v)[0] is raw
        result=spray.animate(target,f,raw,v)
        key=hashlib.sha256(np.stack(result).tobytes()).hexdigest()
        assert seen.setdefault(f,key)==key
        for p,q in zip((raw,v),result):
            for j,k,x in filter26.tips().get(f,[]):
                src=p.reshape(320,53,7,3)[j]
                dst=q.reshape(320,53,7,3)[j]
                assert np.array_equal(src[:k+1],dst[:k+1])
                assert (dst[k+1:]==dst[k+1]).all()
    print('OK',len(times),len(seen))
if __name__=='__main__':run()
