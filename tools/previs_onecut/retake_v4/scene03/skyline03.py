"""露光内の稜線・木・毛・土煙の投影を、同時刻のセット有無の画と別に調べる。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *

def sky(sc,folder):
    field,grain,patch=mount(sc)
    graph=bpy.context.evaluated_depsgraph_get()
    ridge=set(sc.objects['Cliff faces • east light'].light_linking.receiver_collection.all_objects)
    def group(o):
        if o in ridge:return 'ridge'
        if o.name.startswith('Acacia '):return 'tree'
        if o.name==FUR:return 'hair'
        if o.name.startswith('Ankle wool'):return 'ankle'
        if o==sc.objects[FUR].parent:return 'animal'
        if o.type=='VOLUME' and 'ust' in (o.name+o.data.name):return 'dust_bounds'
    objects=[(o,group(o))for o in sc.objects if o.type in ('MESH','VOLUME','CURVE','CURVES') and group(o)]
    rows=[]
    static={}
    for f in [55,70,78,82,85,92,*np.arange(94.75,102.26,.25)]:
        clock(sc,f)
        rec=frame(sc,f)
        view=np.asarray(rec['camera_world'])
        lens=1280/36*rec['lens_mm']
        groups=defaultdict(list)
        for o,k in objects:
            if o.hide_render:continue
            ob=o.evaluated_get(graph)
            if ob.type=='MESH':
                if o not in static:
                    local=np.empty((len(ob.data.vertices),3),'f')
                    ob.data.vertices.foreach_get('co',local.ravel())
                    if k in ('tree','ridge'):static[o]=local
                else:local=static[o]
                source='mesh'
            else:
                local=np.array(ob.bound_box)
                source='bounds'
            m=np.array(ob.matrix_world)
            p=local@(m[:3,:3].T@view[:3,:3])+(m[:3,3]-view[:3,3])@view[:3,:3]
            z=-p[:,2]
            visible=(z>.035)&(abs(p[:,0])*lens<=z*647.)
            if not visible.any():continue
            y=360.-lens*p[visible,1]/z[visible]
            groups[k].append(dict(object=o.name,kind=source,top=float(y.min()),bottom=float(y.max()),samples=len(y)))
        highest={k:min(items,key=lambda r:r['top'])for k,items in groups.items()}
        rows.append(dict(frame=f,highest=highest))
        print('PROGRESS SKYLINE',f,{k:round(v['top'],3)for k,v in highest.items()},flush=True)
    save(folder/'skyline.json',dict(rows=rows,objects={o.name:k for o,k in objects},patch=patch['sha256']))
if __name__=='__main__':sky(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
