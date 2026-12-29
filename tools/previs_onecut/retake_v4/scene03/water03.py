"""水面と雲の継承検査。波格子を通し座標へ戻し、風・視差・光軸を分ける。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *
from night03 import *
from camera_path import previous_set,enable
import swell,sea_link

def audit(sc,take):
    metal(sc)
    oldland=previous_set(sc,[sc.camera])
    enable(oldland,False)
    water=sea(sc)
    sky=Sky(sc)
    assert not water.mesh.validate(verbose=False)
    index=np.empty(len(water.mesh.loops),'i')
    water.mesh.loops.foreach_get('edge_index',index)
    edges=np.bincount(index,minlength=len(water.mesh.edges))
    assert np.all(edges==2)
    settings=read(CACHE/'survey01/trace.json')
    cameras={q['frame']:q for q in settings['rows']}
    def geometry(f):
        clock(sc,f)
        graph=bpy.context.evaluated_depsgraph_get()
        obj=water.obj.evaluated_get(graph)
        v=np.empty((len(obj.data.vertices),3),'f')
        obj.data.vertices.foreach_get('co',v.ravel())
        return v[:water.limit].reshape(water.wave.rest.shape)
    def encode(v):
        return hashlib.sha256(v.tobytes()).hexdigest()
    checks=[]
    initial=None
    for f in (300,162,192,194,195,240,270,285,299,300,301,315):
        n=f+420-N
        water.update(n,OFFSET+f,True)
        t=swell.seconds(n)
        p,v,foam,jac=water.wave.solve(t)
        start=geometry(f-.25)
        end=geometry(f+.25)
        now=geometry(f)
        if f==N:
            if initial is not None:assert np.array_equal(now,initial)
            initial=now
        near=water.wave.y<130
        dx=float(np.abs(now-p).max())
        dv=float(np.quantile(np.abs(60.*(end-start)-v)[near],.999))
        profile=water.wave.profile(t)
        assert dx<.00012 and dv<.006 and not profile['inverted']
        matrix=np.asarray(water.obj.matrix_world)
        converted=now[::100,::60]@matrix[:3,:3].T+matrix[:3,3]
        ori=np.asarray(Matrix.Rotation(-math.radians(ocean.AZ),3,'Z'))
        legacy=now[::100,::60]@ori.T+np.array(ocean.ORIGIN)
        current=(legacy-np.asarray(old.HOME))@np.asarray(TURN.to_matrix()).T+np.asarray(H)
        transform_error=float(np.linalg.norm(current-converted,axis=-1).max())
        bounds=projected(cameras[f],now[-1]@matrix[:3,:3].T+matrix[:3,3])
        record=dict(frame=f,n=n,error_m=dx,speed_error_p999=dv,shape=profile,
              position=encode(p),velocity=encode(v),foam=encode(foam),jacobian=encode(jac),world_error_m=transform_error,
              world=matrix.tolist(),far_edge_px=[bounds.min(axis=0).tolist(),bounds.max(axis=0).tolist()])
        checks.append(record)
        print('PROGRESS water',f,dx,dv,transform_error,bounds[:,1].min(),flush=True)
    link=sea_link.summary(water,sky,420)
    link.update(sky=sky.state(N),sky_next=sky.state(N+1))
    save(take/'water.json',dict(rows=checks,source=link,edges=len(edges),bad_edges=int((edges!=2).sum()),
           rotation=ANGLE,origin=list(H),legacy_origin=list(old.HOME),seed=swell.SEED))
    weather=[]
    for f in range(1,N+17):
        sky.update(f,'frames')
        clock(sc,f)
        row=cameras[f]
        ctr=np.array(sky.orb.matrix_world.translation)
        moon=projected(row,ctr)
        unit=np.asarray(sky.lamp.matrix_world.to_quaternion()@U)
        assert np.linalg.norm(unit-np.array(moon_dir(f)))<1e-5
        clouds=[]
        for i,((obj,_),bank_spec) in enumerate(zip(sky.banks,BANKS)):
            p=np.asarray(obj.matrix_world.translation)
            x=projected(row,p)
            reference=np.asarray(drift(f,bank_spec)[0])
            prev=np.asarray(drift(f-1,bank_spec)[0])
            dx=30*(x-projected(row,prev))
            velocity=(p-prev)*30
            camera_motion=30*(projected(row,prev)-projected(cameras[f-1],prev))
            lunar=30*(moon-projected(cameras[f-1],np.asarray(center(f-1))))
            corners=np.array([obj.matrix_world@Vector(c)for c in obj.bound_box])
            clouds.append(dict(name=obj.name,center=p.tolist(),matrix=np.asarray(obj.matrix_world).tolist(),
                position_error_m=np.linalg.norm(p-reference),speed_m_s=np.linalg.norm(velocity),
                wind_px_s=dx.tolist(),camera_px_s=camera_motion.tolist(),relative_moon_px_s=(dx+camera_motion-lunar).tolist(),
                center_px=x.tolist(),low_bbox_z=corners[:,2].min()))
        weather.append(dict(frame=f,moon=ctr.tolist(),moon_px=moon.tolist(),clouds=clouds))
    save(take/'clouds.json',dict(rows=weather,files={str(p.relative_to(BASE)):sha(p)for p in sky.files},
         input=BANKS,reference=sky.state(300),next=sky.state(301)))
    print('VERIFIED surface',len(checks),len(weather),flush=True)
if __name__=='__main__':audit(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
