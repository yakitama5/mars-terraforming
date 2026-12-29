"""主カメラから実際に見える金蒸着面を選び、平滑法線の鏡面方向を実シーンへ戻す。"""
from pathlib import Path
import sys,time
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movement06 import *
from surface06 import Mare
from collections import Counter
def classify(ob,stage):
    if ob is None:return 'stars'
    item=ob.original
    if item==stage.earth:return 'earth'
    if item==stage.flag:return 'flag'
    if item in (stage.shell,stage.glass):return 'rim'
    if item==stage.body:return 'suit'
    if item.name.startswith(('Lunar surface','Compressed','Basalt','Ballistic')):return 'soil'
    if item in stage.lm.children_recursive:return 'LM'
    return item.name
def evaluate(sc,stage,t,extra):
    state=stage.update(t,'main')
    cam=camera_trace.sample(sc,t,N,G0)
    dg=bpy.context.evaluated_depsgraph_get()
    current=stage.glass.evaluated_get(dg)
    p=eva.located(current.data,current.matrix_world)
    tr=topology(current.data)
    tree=exact_bvh(p,tr)
    normals=np.array([tuple(v.normal)for v in current.data.vertices])@np.linalg.inv(np.array(current.matrix_world)[:3,:3])
    screen=project(p/S,cam)
    origin=np.asarray(cam['position_m'])
    rot=np.array(cam['camera_world'])[:3,:3]
    a,b=box(screen)
    count=Counter();result=[]
    for y in np.arange(a[1],b[1]+.01,extra):
        for x in np.arange(a[0],b[0]+.01,extra):
            d=unit(rot@np.array([x-640,360-y,-cam['lens_mm']*1280/36]))
            pos,n,j,_=tree.ray_cast(origin.tolist(),d.tolist())
            if pos is None:continue
            front=sc.ray_cast(dg,origin.tolist(),d.tolist())
            if not front[0]or front[4].original!=stage.glass:continue
            q=np.array(pos)
            a1,b1,c1=p[tr[j]]
            u,v=np.linalg.lstsq(np.array([b1-a1,c1-a1]).T,q-a1,rcond=None)[0]
            normal=unit(np.array([1-u-v,u,v])@normals[tr[j]])
            r=d-2*(normal@d)*normal
            bounce=sc.ray_cast(dg,(q+.00025*r).tolist(),r.tolist())
            k=classify(bounce[4]if bounce[0]else None,stage)
            sunangle=degrees(r,-sun())
            count[k]+=1
            result.append([float(x),float(y),k,*r.tolist(),sunangle])
    assert result
    print('STEP reflect',t,len(result),dict(count),min(r[-1]for r in result),flush=True)
    return dict(t=t,counts=dict(count),data=result,glass=state['geometry'][eva.GLASS],minimum_angle=min(r[-1]for r in result))
def sight(sc,stage,folder,source):
    # 変形後の金面と殻を頭部の局所座標に取り込む。頭部の中心と左右32mmの視線。
    stage.update(212,'main')
    dg=bpy.context.evaluated_depsgraph_get()
    inv=stage.head.matrix_world.inverted()
    def local(ob):
        obj=ob.evaluated_get(dg)
        return exact_bvh(eva.located(obj.data,inv@obj.matrix_world),topology(obj.data))
    shell,pane=map(local,[stage.shell,stage.glass])
    rows=[]
    center=np.array(stage.earth.matrix_world.translation)/S
    for r in read(source/'data.json'):
        h=np.asarray(r['head']);t=r['t']
        target=np.linalg.solve(h[:3,:3],center*S-h[:3,3])
        heading=unit(h[:3,0])
        u=unit(center-h[:3,3]/S)
        P,D,M=pose(t)
        chest=(D['Spine2']@rz(rest_yaw))[:,0]
        rays=[]
        for y in [-.032,0,.032]:
            origin=np.array([0.,y,-.014])
            d=unit(target-origin)
            rays.append([tree.ray_cast(origin.tolist(),d.tolist())[3]for tree in (pane,shell)])
        rows.append(dict(t=t,heading=heading.tolist(),angle=degrees(heading,u),inclination=degrees(heading,Z)-90.,upper_angle=degrees(chest,heading),rays=rays))
    dump(folder/'gaze.json',rows)
    print('STEP target',center,min(v['angle']for v in rows),sum(any(a!=None and b==None for a,b in v['rays'])for v in rows),flush=True)
if __name__=='__main__':
    folder,args=start()
    sc=lunar_stage.prepare(bpy.context.scene)
    shoot06.configure(sc)
    stage=Mare(sc,read(DIR/'geometry.json')['z'])
    camera06.bake(sc,folder)
    sight(sc,stage,folder,HOME/'measure06')
    for t in map(int,args):
        dump(folder/f'{t:04}.json',evaluate(sc,stage,t,4 if t in [212,360,345,181]else 5))
