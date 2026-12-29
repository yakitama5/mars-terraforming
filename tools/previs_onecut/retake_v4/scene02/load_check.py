"""1/8原画の評価後の全足底点と地形、関節と質量中心を照合。"""
from mammoth import *
from v4.s02_terrain import STAGE_ROTATION,ORIGIN


def surface(pts):
    x,y,z=np.moveaxis((pts-np.array(ORIGIN))@np.array(STAGE_ROTATION),-1,0)
    radius=np.hypot(x,y*.78)
    assert np.max(radius)<43.
    slope=np.clip((radius-13)/44,0,1)
    waves=.98*np.sin(x*.064+y*.054+.75*np.sin(y*.018))+.76*np.cos(y*.088-x*.048)
    return z-(.038*np.sin(x*.33+y*.21)+.031*np.cos(y*.48-x*.19)+waves*slope**2*(3-2*slope))


def pads(m):
    body=m.body
    xyz=np.empty((len(body.data.vertices),3),'f')
    body.data.shape_keys.key_blocks['Shared ankle surface'].data.foreach_get('co',xyz.ravel())
    records=[]
    for leg,(x,y,*_) in zip(LEGS,column.SHAPES):
        group=body.vertex_groups[leg+'2'].index
        indices=np.flatnonzero((np.abs(xyz[:,2]-column.BOTTOM)<1e-6)&(np.linalg.norm(xyz[:,:2]-[x,y],axis=1)<.095))
        assert all(any(g.group==group and g.weight==1 for g in body.data.vertices[int(i)].groups)for i in indices)
        records.append((indices,xyz[indices].astype(float)))
    return records


def check(sc,m):
    rows=[]
    a=m.a
    skin=pads(m)
    print('PADS',[len(ix) for ix,p in skin],flush=True)
    bind=[a.data.bones[n+'2'].matrix_local.inverted() for n in LEGS]
    previous={}
    drift=[0.]*4
    peak_height=-100
    minimum=10
    lengths=np.zeros((4,3))
    solids=[]
    for track in m.tracks:
        f=track['frame']
        sc.frame_set(int(f),subframe=f%1.)
        world=a.matrix_world
        def pt(name):
            return world@a.pose.bones[name].head
        body=[pt('tripo::'+name) for name in ('Spine_0','Spine_4','Head_1')]+[pt('bone_18')]
        center=(body[0]*.36+body[1]*.34+body[2]*.19+body[3]*.025)
        measures=[]
        for i,n in enumerate(LEGS):
            active=track['limbs'][i]['support']
            mat=np.array(world@a.pose.bones[n+'2'].matrix@bind[i])
            points=skin[i][1]@mat[:3,:3].T+mat[:3,3]
            height=surface(points)
            limb=np.array([pt(n+str(j)) for j in range(4)])
            center+=Vector(limb[1])*(.085/4)
            delta=np.diff(limb,axis=0)
            distances=np.linalg.norm(delta,axis=1)
            expected=np.array([a.data.bones[n+str(j)].length*m.scale for j in range(3)])
            lengths[i]=np.maximum(lengths[i],abs(distances-expected))
            angles=np.arctan2(delta@np.array(D),-delta[:,2])
            knee=angles[1]-angles[0]
            slip=0.
            if active:
                peak_height=max(peak_height,float(height.min()))
                if i not in previous:previous[i]=points
                slip=float(np.linalg.norm(points[:,:2]-previous[i][:,:2],axis=1).max())
                drift[i]=max(drift[i],slip)
            else: previous.pop(i,None)
            minimum=min(minimum,float(height.min()))
            measures.append(dict(leg=ORDER[i],stance=active,angles_rad=angles.tolist(),knee_rad=knee,
                                 shoulder=limb[0].tolist(),knee=limb[1].tolist(),ankle=limb[2].tolist(),foot=limb[3].tolist(),
                                 clearance_m=height.min(),slip_mm=slip*1000))
        rows.append(dict(frame=f,support=sum(int(leg['stance']) for leg in measures),limbs=measures,
                         estimated_com=list(center),hip=list(body[0]),chest=list(body[1]),
                         head=list(body[2]),tip=list(body[3])))
    for i in range(4):
        feet=np.array([r['limbs'][i]['foot'] for r in rows])
        for row,v in zip(rows,np.gradient(feet,axis=0)*240):
            row['limbs'][i]['velocity_m_s']=v.tolist()
    report=dict(sole_points=sum(len(ids) for ids,p in skin),samples=len(rows),support_min=min(r['support'] for r in rows),
         max_slip_mm=[v*1000 for v in drift],max_bone_drift_mm=(lengths*1000).tolist(),min_height_mm=minimum*1000,
         max_contact_gap_mm=peak_height*1000,
         inverted=sum(1 for r in rows for i,leg in enumerate(r['limbs']) if leg['knee_rad']*(1 if i%2 else -1)<0))
    print('REPORT',report,flush=True)
    save(m.folder/'load.json',report)
    save(m.folder/'footprints.json',rows)
    return rows
