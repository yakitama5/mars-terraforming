"""鋲のすぐ下の明暗を機体三角形に戻す。シェーダーの地金が出る位置と比較する。"""
import ast
from timeline import *
import numpy as np
from glass import view,signed
from front_faces import front_faces
sys.path.insert(0,str(SRC/'scene07'))
import fasteners


def inspect(name,frames):
    src=SRC/'scene07/laminate07.py'
    marks=np.array(ast.literal_eval(next(a.value.args[0]for a in ast.parse(src.read_text()).body if isinstance(a,ast.Assign)and a.targets[0].id=='STUDS')))
    with np.load(OUT/'scene07/chartPort06/tripo_node_01a28cea.npz')as z:
        p,w,_,parts=fasteners.machinist(z['xyz'],marks)
        tri=z['tri']
    normals,blend,seat,plate=fasteners.highlight(p,tri,marks)
    base,mid=fasteners.rails(marks)
    components={s['i']:s for s in parts}
    root=OUT/'scene07'/name
    for f in frames:
        path=root/f'frames/{f:04}.png'
        I=get(path)@np.array([.0722,.7152,.2126])
        state=signed(path)['state']['view']
        cam=state['camera']
        X=view(state)
        local=np.eye(4)
        A=np.linalg.inv(np.array(cam['camera_world']))@np.array(state['actual']['AURORA_ROOT']['matrix'])
        points=(p@A[:3,:3].T+A[:3,3])*[1.,-1.,-1.]
        focal=cam['lens_mm']*1280./cam['sensor_mm']
        targets=components[5],components[22]
        windows=[]
        for target in targets:
            center=np.array(target['centre'])
            axis=np.array([center,center+target['r']*base[1]])
            a,b=X(dict(points=axis,local=local))
            r=np.linalg.norm(b-a)
            y,x=np.mgrid[0:I.shape[0],0:I.shape[1]]
            dx,dy=(x+.5-a[0])/r,(y+.5-a[1])/r
            mask=(np.abs(dx)<1.05)&(dy>.75)&(dy<1.84)&(np.hypot(dx,dy)>1.115)
            windows.append(np.c_[x[mask],y[mask]])
        pixel=np.vstack(windows)
        fi,bary,depth=front_faces(points,tri,pixel+.5,focal,[640,360])
        assert np.min(fi)>=0
        q=np.einsum('ijk,ij->ik',p[tri[fi]],bary)
        residual=X(dict(points=q,local=local))-pixel-.5
        assert abs(residual).max()<.00003
        coords=(q-mid)@base.T
        Y=I[pixel[:,1],pixel[:,0]]
        a,b,c=p[tri[fi]].transpose(1,0,2)
        xyz=fasteners.unit(np.cross(b-a,c-a))@base.T
        columns=['x','y','Y','face','u','v','z','Nx','Ny','Nz','blend','seat','plate']
        values=np.c_[pixel,Y,fi,coords*1000,xyz,blend[fi],seat[fi],plate[fi]]
        directory=OUT/'master_tests/washer'/name
        directory.mkdir(parents=True,exist_ok=True)
        np.savetxt(directory/f'trace-{f}.csv',values,fmt='%.5f',delimiter=',',header=','.join(columns),comments='')
        for row in np.split(values,[len(windows[0])]):
            print(f,'dark',row[row[:,2].argmin()].round(3).tolist(),'median',round(float(np.median(row[:,2])),1))


if __name__=='__main__':inspect(sys.argv[1],list(map(int,sys.argv[2:])))
