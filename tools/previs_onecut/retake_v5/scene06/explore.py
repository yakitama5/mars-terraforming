"""投影した立体の前後関係を調べる。点群は候補の棄却用。採否には原寸の実撮影を使用する。"""
from pathlib import Path
import sys
import numpy as np
import cv2
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'master'))
from panels import grid,png
import ground
ground.use()
import orbit,reframe,camera06
reframe.install()
PREVIOUS=orbit.TRACK
BLOCKS=ground.OUT/'space02'
CABIN=BLOCKS/'actors.npz'
MODULE=BLOCKS/'lm.npz'
W,H=1280,720


def scene():
    lm=np.load(MODULE)
    actors=np.load(CABIN)
    return dict(lm=np.vstack(list(lm.values())),**{k:actors[k]for k in actors.files})


def view(model,t,stride=2):
    a=orbit.track(t)
    cam,angles,lens=a[:3],a[3:5],a[5]
    R=camera06.rotation(*angles)
    depth=np.ones((H*W,),dtype='f')*1.e4
    parts={}
    image={}
    labels=['lm','suit','visor','helmet','left','right','flag','earth']
    colors=[(164,134,89),(222,214,198),(203,131,19),(129,196,220),(200,91,49),(63,138,122),(106,96,176),(77,155,250)]
    for name in labels:
        if name=='earth':
            y,x=np.mgrid[-7:7.001:.08,-7:7.001:.08]
            ring=x*x+y*y<=49.
            y,x=y[ring],x[ring]
            p=np.column_stack([x,0*y,y])+[24.,300.,48.5]
        else:
            p=model[name]
            if name!='lm':p=p[t-103]
            p=p[::1 if name in ('left','right','flag') else stride]
        local=(p-cam)@R
        distance=-local[:,2]
        uv=np.rint([640,360]+local[:,:2]/distance[:,None]*[1,-1]*lens*(1280/36)).astype('i')
        parts[name]=np.array([uv.min(0),uv.max(0)])
        valid=(uv>=0).all(1)&(uv<[W,H]).all(1)&(distance>0)
        u,v=uv[valid].T
        canvas=np.full((H*W,),1.e4,dtype='f')
        np.minimum.at(canvas,v*W+u,distance[valid])
        k=7 if name in ('left','right','suit') else 5 if name!='earth' else 2
        image[name]=cv2.erode(canvas.reshape(H,W),np.ones((k,k),'uint8'))
    stack=np.stack([image[name] for name in labels],axis=-1)
    z=stack.min(2)
    pix=np.zeros((H,W,3),dtype='uint8')+21
    for i,key in enumerate(labels):pix[(image[key]<=z+.005)&(z<1.e4)]=colors[i][::-1]
    for key in ['left','right','visor','earth']:
        use=image[key]<1.e4
        parts[key+'_read']=((image[key]<=z+.005)&use).sum()/max(1,use.sum())
    parts['hands']=np.logical_or(image['left']<1.e4,image['right']<1.e4)
    parts['lm_vs_hands']=int(np.sum(parts['hands']&(image['lm']<1.e4)))
    parts['earth_vs_flag']=int(np.sum((image['earth']<1.e4)&(image['flag']<1.e4)))
    return pix,parts


def design(mode):
    base=PREVIOUS
    rows=np.c_[base.x,base.y].copy()
    if mode=='left':
        rows[1:6,1]=[-3,-14,-25,-33,-13]
        rows[1:6,2]=[1,1.06,1.12,1.05,.88]
        rows[1:6,3]=[0,.02,.21,.42,.38]
        rows[1:6,4]=[0,0,.016,.074,.158]
        rows[1:6,5]=[0,-.03,-.08,-.11,-.065]
        rows[1:6,6]=[0,-1,-1.5,-1,-1]
    elif mode=='low':
        rows[1:6,1]=[1,7,5,1,-5]
        rows[1:6,3]=[0,-.05,-.12,.03,.18]
    elif mode=='lift':
        rows[1:6,1]=[-4,-16,-24,-18,-8]
        rows[1:6,3]=[0,.085,.53,.6,.38]
        rows[1:6,5]=[0,-.11,-.18,-.19,-.095]
    elif mode=='sweep':
        from sweep import design as target
        return target(base)
    elif mode=='dynamic':
        from crescent import design as target
        return target(base)
    else:assert mode=='reference'
    return orbit.Curve(rows,{205:base.v[6],218:base.v[7]})


def trial(mode,model,ts):
    orbit.TRACK=design(mode)
    cells=[]
    for t in ts:
        im,r=view(model,t,3)
        msg=f"{mode}   F{t}   手 {r['left_read']:.0%} {r['right_read']:.0%}   地球 {r['earth_read']:.0%}"
        cells.append((msg,im))
        print(t,*[f'{r[k+"_read"]:.0%}'for k in ('visor','left','right','earth')],r['lm_vs_hands'],r['earth'].mean(0).astype('i'),r['lm'][:,0],flush=True)
    grid(BLOCKS/(mode+'.png'),'投影による軌道の候補調査',cells,3,490)


if __name__=='__main__':
    models=scene()
    for mode in sys.argv[1:]:trial(mode,models,[116,122,130,136,143,149,153,159,166,174,180,185,191,197,205])
