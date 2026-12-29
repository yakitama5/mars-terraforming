"""反射の中心から見える光源と発光体を、実測で復元したカメラから求める。"""
from pathlib import Path
import sys,math,json
sys.dont_write_bytecode=True
import numpy as np
from mathutils import Vector,Matrix
here=Path(__file__).resolve().parent
base=here.parent
bench=base/'bench29'
sys.path[:0]=[str(here),str(base),str(base/'opal43')]
from glass58 import links
original=bench/'validate.py'
def probe(sh,ob,out):
    rec=json.loads((out.parent/'scene04/opal43B/frames/0120.json').read_text())['camera']
    cam=Matrix(rec['camera_world'])
    o=cam.translation
    inv=ob.matrix_world.inverted()
    def normal(x,y):
        ray=(Matrix(rec['projection']).inverted()@Vector([(x+.5)/640.-1.,1.-(y+.5)/360.,-1.,1.])).to_3d()
        line=cam.to_3x3()@ray.normalized()
        hit,loc,n,fid=ob.ray_cast(inv@o,inv.to_3x3()@line)
        assert hit
        n=(inv.transposed().to_3x3()@n).normalized()
        return ob.matrix_world@loc,line.reflect(n),line,n
    def triple(vec):
        return [round(v,5) for v in vec]
    results=[]
    for x,y in [(277,372),(275,368),(279,376),(277,380),(289,376),(268,365),(292,366),(252,374)]:
        p,r,incident,n=normal(x,y)
        sources=[]
        for ob0 in sh.sc.objects:
            if ob0.type!='LIGHT':continue
            d=ob0.matrix_world.translation-p
            theta=math.degrees(d.angle(r))
            emitter=ob0.data
            width=getattr(emitter,'size',0)*.5 or getattr(emitter,'shadow_soft_size',0.)
            phi=math.degrees(math.atan2(width,d.length)) if emitter.type=='AREA' else math.degrees(math.asin(min(1.,width/d.length)))
            sources.append((round(theta-phi,2),ob0.name,round(theta,2),round(phi,2),bool(ob0.visible_glossy),emitter.type,emitter.energy,round(d.length,3),triple(d.normalized())))
        sources.sort()
        b,q,t,i,obj,mw=sh.sc.ray_cast(sh.office.depsgraph,p+n*.00025,r)
        name=obj.name if b else 'sky'
        print('POINT',x,y,name,[a[:6]for a in sources[:3]],flush=True)
        results.append(dict(x=x,y=y,material=name,cell=triple(p),reflection=triple(r),sources=sources))
    (out/'projected.json').write_text(json.dumps(results,ensure_ascii=False,indent=1)+'\n')
    links.install(sh)
    raise ctx['Done']()

script=original.read_text().replace("OUT=check.OUT/'bench29'","OUT=check.OUT/'glass58'\nOUT.mkdir(exist_ok=True)")
script=script.replace('stats=finish29.install(sh)','stats=finish29.install(sh)\n    import emerald\n    emerald.install(sh)\n    snapshot(120)\n    probe(sh,ob,OUT)')
ctx=dict(__file__=str(original),__name__='__main__',probe=probe)
exec(compile(script,str(original),'exec'),ctx)
