from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))

"""肩の取り付け部に最も近い面を検査。頂点に加え実交線で測る。"""
from socket07 import *
from movement06 import project
def test(shot):
    out=[]
    for f in np.arange(130*8,151*8+1)/8:
        shot.settle(f,True)
        cam=camera_trace.sample(shot.sc,float(f),0,F0)
        inv=M.Scale(1./S,4)
        dg=bpy.context.evaluated_depsgraph_get()
        xyz,faces=oc.geometry(shot.ship.cabin,dg,inv)
        body=tree(xyz,faces)
        p,tri0=oc.geometry([shot.stage.glass],dg,inv)
        lens=tree(p,tri0)
        seal0=tree(*oc.geometry([shot.stage.shell],dg,inv))
        pairs=lens.overlap(body)
        i,j=np.array(pairs).T
        A=p[tri0[i]].astype(float);B=xyz[faces[j]].astype(float)
        a,pt,u=segment(A,B);b,ps,v=segment(B,A)
        n=np.concatenate([pt[u],ps[v]])
        eye=np.array(cam['position_m'])/S
        points={'vertices':xyz[np.unique(faces[j])],'edge':n}
        row={'f':f}
        for k,x in points.items():
            rays=x-eye
            d=np.linalg.norm(rays,axis=1)
            visible=[]
            for r,l in zip(rays,d):
                flags=[b.ray_cast(eye,r,l-.00005)[0]is None for b in (seal0,lens,body)]
                visible.append(flags)
            ok=np.array(visible)
            row[k]=dict(vertices=len(x),exposed_to_shell=int(ok[:,0].sum()),visible=int(ok.all(1).sum()),
                bounds=box0(project(x,cam)),exposed_px=project(x[ok.all(1)],cam).tolist())
        out.append(row)
    print('VERIFIED seat rim',[(k,sum(p[k]['visible'] for p in out))for k in points],flush=True)
    seal(shot.folder/'rim.json',out)
if __name__=='__main__':
    folder,args=start();test(Stage(folder,True));seal(folder/'scripts.json',code())

