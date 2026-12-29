"""S2 F0 の同時刻照合専用。試写本体には追加しない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shoot import *
import shoot
import numpy as np
from camera_trace import matrix,sample


def measure(sc,f):
    row=sample(sc,f,END,360)
    row['relative_frame']=f
    clip=np.asarray(row['projection'])@np.linalg.inv(row['camera_world'])
    def project(pts):
        uv=np.c_[pts,np.ones(len(pts))]@clip.T
        return [640,360]+uv[:,:2]/uv[:,3:]*[640,-360]
    mars=sc.objects['Mars']
    title=sc.objects['title']
    source=sc.objects['Sun_Mars']
    center=np.array(mars.matrix_world.translation)
    normal=source.matrix_world.to_quaternion()@Vector((0,0,1))
    radius=17400
    ray=center-row['position_m']
    length=np.linalg.norm(ray)
    ray/=length
    x=np.cross(ray,[0,0,1])
    x/=np.linalg.norm(x)
    y=np.cross(ray,x)
    offset=center-ray*radius**2/length
    circle=radius*math.sqrt(1-(radius/length)**2)
    a=np.linspace(0,math.tau,720,endpoint=False)
    points=offset+circle*(np.outer(np.cos(a),x)+np.outer(np.sin(a),y))
    box=project(np.asarray([title.matrix_world@Vector(p)for p in title.bound_box]))
    alpha=next(n for n in title.data.materials[0].node_tree.nodes if n.type=='VALUE').outputs[0].default_value
    row.update(mars_center_px=project([center])[0].tolist(),mars_diameter_px=np.ptp(project(points),axis=0).tolist(),
               mars_world=matrix(mars.matrix_world),sun_direction=list(normal),title_alpha=alpha,
               title_world=matrix(title.matrix_world),title_bounds_px=[box.min(0).tolist(),box.max(0).tolist()])
    if f in (0,1):
        axis=normal.cross(Vector((0,0,1))).normalized()
        other=normal.cross(axis)
        arc=[]
        for ang in np.linspace(0,math.tau,96,endpoint=False):
            n=axis*math.cos(ang)+other*math.sin(ang)
            p=mars.matrix_world.translation+radius*n
            if n.dot(sc.camera.matrix_world.translation-p)>0:arc.append(p)
        row['terminator_px']=project(np.asarray(arc)).tolist()
    return row


if __name__=='__main__':
    folder=Path(sys.argv[sys.argv.index('--')+1])
    assert folder.name.startswith('shared') and sys.argv[sys.argv.index('--')+2]=='0,34,35,36,37,38,55,56,57,58'
    shoot.main(folder)
    sc=bpy.context.scene
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE') and o.name not in ('Mars','title'):o.hide_viewport=True
    trace=[measure(sc,t/8)for t in range(-8,126)]
    data=camera_trace.measure(trace,0)
    data['sampler_sha256']=digest(Path(__file__))
    data['sample_png_sha256']=digest(folder/'keys/0000.png')
    data['previous_sha256']=digest(OUT.parent/'scene01/final01/handoff.json')
    save(folder/'match.json',data)
