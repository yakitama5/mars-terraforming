"""CPUで母指の関節と頭部への接触、顎の陰に投影される指先を測る。描画は行わない。"""
from pathlib import Path
import sys
base=Path(__file__).resolve().parents[1]
path=base/'thought64/test.py'
prefix,rest=path.read_text().split('    def inspect(f):')
body="""
    import math
    keys=[rig.pose.bones['L_Thumb'+str(i)]for i in (1,2,3)]
    keep=[b.rotation_quaternion.copy() for b in keys]
    gesture.install(sh)
    at(120)
    print('LIMITS',[(b.name,[(c.type,c.name,c.influence) for c in b.constraints],list(b.rotation_quaternion.to_euler('XYZ')))for b in keys],flush=True)
    image=OUT.parent/'scene04/still67A3/frames/0120.json'
    camera=json.loads(image.read_text())['camera']
    view=np.linalg.inv(np.array(camera['camera_world']))
    def proj(x):
        p=x@view[:3,:3].T+1000.*view[:3,3]
        return p[:,:2]/-p[:,2,None]*[1.,-1.]*640*camera['projection'][0][0]+[640,360]
    def trial(angles):
        if angles:
            a,b,c,s,t,*swivel=angles
            for k,(bone,value)in enumerate(zip(keys,(a,b,c))):
                e=keep[k].to_euler('XYZ')
                e.x+=math.radians(value)
                if k==0:
                    e.y+=math.radians(t)
                    e.z+=math.radians(s)
                if k and len(swivel)>=k:e.z+=math.radians(swivel[k-1])
                q=e.to_quaternion()
                if q.dot(keep[k])<0:q.negate()
                for channel in curves(rig.animation_data.action):
                    if channel.data_path!=bone.path_from_id('rotation_quaternion'):continue
                    pts=np.empty((len(channel.keyframe_points),2),'f')
                    channel.keyframe_points.foreach_get('co',pts.ravel())
                    pts[abs(pts[:,0]-120)<1.,1]=q[channel.array_index]
                    channel.keyframe_points.foreach_set('co',pts.ravel())
                    channel.update()
            rig.animation_data.action.update_tag()
            at(120)
        x,_,gaps,trees=sample(body,sh,fingers,groups,parts,Matrix.Identity(4))
        hits=gaps_check(x,parts,trees)
        p=proj(x)
        data=screen(x,tag,parts,trees,image)
        centres=np.array([p[tag=='L_Thumb'+str(k)].mean(0) for k in (1,2,3)])
        mat=rig.matrix_world
        joints=proj(np.array([mat@k.head for k in keys]+[mat@keys[-1].tail])*1000)
        slopes=np.rad2deg(np.arctan2(*np.diff(joints,axis=0).T[::-1]))
        row=dict(pose=angles,min_mm=gaps['Thumb'][0],hits=hits,centres=centres.tolist(),joints=joints.tolist(),slopes=slopes.tolist(),screen=data)
        print('POSE77',angles,round(row['min_mm'],2),sum(hits.values()),round(data['gap_px'],2),np.round(slopes,1).tolist(),np.round(centres,1).tolist(),flush=True)
        return row
    initial=np.array([-12,-9,27,10,4])
    cases=[None,initial.tolist()]
    for j in range(5):
        for mult in [-1,1]:
            test=initial.copy()
            test[j]+=7*mult
            cases.append(test.tolist())
    if '--'in sys.argv:
        arg=sys.argv[sys.argv.index('--')+1]
        cases=[None]+json.loads((OUT/(arg+'.json')).read_text())
    else:arg='bends'
    rows=[trial(c) for c in cases]
    dump(OUT/(arg+'-report.json'),rows)
"""
modified=prefix.replace('OUT=check.OUT/"thought64"','OUT=check.OUT/"opposition77"')+body+rest[rest.index('    raise Done()'):]
exec(compile(modified,str(path),'exec'),dict(__file__=str(path),__name__='__main__'))
