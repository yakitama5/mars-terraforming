"""書斎だけを組み、既撮影カメラに向け筆線と引出線から遮蔽を照合。"""
from pathlib import Path
import sys,json
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'scene04')]
import assemblycheck as check, motion12Film, nail_bed, dimension, leader, vellum
from mathutils import Vector
import numpy as np
from frame04 import BODY,LOCATION,ROTATION
from basis04 import dump
from timing04 import source
OUT=check.OUT/'scene04'
folder=OUT/'drawing25qa'/sys.argv[-1]
assert folder.parent==OUT/'drawing25qa'
folder.mkdir(exist_ok=False)
dump(folder/'motion08.json',dict())
old=check.night
def night(sh,folder):
    vellum.mount(sh)
    old(sh,folder)
check.night=night
def start(sh):
    motion12Film.performance(sh)
    sc=sh.sc
    nail_bed.dress(sc)
    dimension.install(sc)
    leader.install(sh)
    paper=sc.objects['WS_Blueprint_Sheet']
    sheet=paper.data
    for loop in sheet.polygons[0].loop_indices:
        pt=paper.matrix_basis@sheet.vertices[sheet.loops[loop].vertex_index].co
        uv=sheet.uv_layers.active.data[loop].uv
        print('VERIFIED corner',list(pt),list(uv),flush=True)
        assert abs(uv.x-pt.y+.04)<1e-5 and abs(uv.y-(.41725-pt.x)/.5625)<1e-5
    a,b,c=leader.layout(paper)
    tree=paper.active_material.node_tree
    src=next(n.image for n in tree.nodes if n.type=='TEX_IMAGE' and n.image and 'blueprint_clean' in n.image.name)
    import bpy,hashlib
    path=Path(bpy.path.abspath(src.filepath))
    print('VERIFIED blueprint',path,flush=True)
    dump(folder/'map.json',dict(start=a,end=b,tip=c,source=str(path),code=hashlib.sha256((HERE/'leader.py').read_bytes()).hexdigest()))
    pix=lambda u,v:np.array([u/1664-.5,.28125-v/1664,0.])
    label=[pix(b[0]+dx,b[1]+dy)for dx in range(11,55,6)for dy in (-30,-20,-11)]
    points={'type':label,'arrow':np.linspace(pix(*c),pix(*a),12),'stem':np.linspace(pix(*a),pix(*b),66),'bar':np.linspace(pix(*b),pix(b[0]+64,b[1]),16)}
    names={BODY:'body','Sleeve turnback':'cuff'}
    for key,obname in [('ruler','WS_Forma_BrassRuler'),('pen','WS_Tripo_Pencil4K')]:
        ob=sc.objects[obname]
        for obj in [ob,*ob.children_recursive]:
            if obj.type=='MESH':names[obj.name]=key
    print('VERIFIED casting',names,flush=True)
    result={}
    for f in range(17,471):
        r=json.loads((OUT/f'masterV6_01/frames/{f:04}.json').read_text())
        if f>=424 and r['graphite']['opacity']==0:break

        k=f+87 if f>423 else f
        sh.study.update(sh.office,max(36,source(f)))
        sc.frame_set(k)
        sh.office.update()
        cfg=r['camera']
        cam=np.array(cfg['camera_world'])
        eye=cam[:3,3]
        size=cfg['lens_mm']*1280/36
        ref=sh.office.depsgraph
        masks=[]
        for name,tag in names.items():
            if name not in sh.office.objects:continue
            ob=sc.objects[name].evaluated_get(ref)
            if ob.hide_render or not ob.visible_camera:continue
            inv=ob.matrix_world.inverted()
            masks.append((tag,ob,inv,inv@Vector(eye)))
        grade={}
        for key,pts in points.items():
            m=np.array(paper.matrix_world)
            world=pts@m[:3,:3].T+m[:3,3]
            view=(world-eye)@cam[:3,:3]
            xy=view[:,:2]/view[:,2:]*[-size,size]+[640,360]
            count={}
            for point,(x,y),z in zip(world,xy,view[:,2]):
                flag='off'
                if z<0 and 0<=x<1280 and 0<=y<720:
                    flag='open'
                    for tag,ob,inv,o in masks:
                        d=inv@Vector(point)-o
                        if ob.ray_cast(o,d.normalized(),distance=d.length)[0]:
                            flag=tag
                            break
                count[flag]=count.get(flag,0)+1
            grade[key]=dict(count=count,box=np.round([xy.min(0),xy.max(0)],2).tolist())
        grade['mark']=check.current(sh,k)
        result[f]=grade
        if f%10==0:
            dump(folder/'projection.json',result)
            print('VERIFIED visibility',f,[grade[x]['count'] for x in points],flush=True)
    dump(folder/'projection.json',result)
    raise SystemExit(0)
check.performance=start
check.inspect(folder)
