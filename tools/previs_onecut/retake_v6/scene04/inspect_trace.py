"""定規と芯、紙に現れる線の位置を、撮影されたカメラと紙面座標から照合。"""
import sys
from compare import ROOT,np,Image,ImageDraw,json

def track(before,after):
    frames=[290,307,325]
    world=np.array([93.83320617675781,23.29601287841797,-14.437400817871094])
    heading=np.deg2rad(63)
    c,s=np.cos(heading),np.sin(heading)
    r=np.array([[c,s,0.],[-s,c,0.],[0.,0.,1.]])
    axis=np.array([-1.,.286,0.])
    axis=axis/np.linalg.norm(axis)@r
    across=np.array([-axis[1],axis[0],0.])
    board=Image.new('RGB',(1280,336*len(frames)),'#131f2c')
    draws=ImageDraw.Draw(board)
    table={}
    for i,f in enumerate(frames):
        target=ROOT/after/'trace'/f'{f:04}.json'
        data=json.loads(target.read_text())
        cam=data['camera']
        q=np.array(cam['camera_world'])
        points=np.linspace(.0,.1582,901)
        track=world+points[:,None]*axis
        xyz=(track-q[:3,3])@q[:3,:3]
        xy=xyz[:,:2]/(-xyz[:,2,None])*cam['lens_mm']*1280/36*[1,-1]+[640,360]
        a,b=[np.array(Image.open(ROOT/name/'trace'/f'{f:04}.png').convert('RGB')).astype(int) for name in (before,after)]
        x,y=np.clip(xy.round().astype(int),[0,0],[1279,719]).T
        lum=(a-b)[y,x]@[.2126,.7152,.0722]
        length=data['graphite']['millimetres']
        drawn=1000.*points<=length
        gap=data['graphite'].get('tip_error_mm')
        table[f]=dict(camera_origin=xy[0].tolist(),camera_end=xy[-1].tolist(),written=length,
                      projection_error_mm=gap,median_darkening=float(np.median(lum[drawn])),
                      over25=float((lum[drawn]>25).mean()))
        y0=i*336
        draws.text((19,y0+8),f'F{f}    /    {length:.2f} mm    /    sampled across the projected stroke, nearest pixel',font_size=19)
        start=track[0]
        for j,image in enumerate([a,b]):
            nx,ny=np.meshgrid(np.linspace(-.007,.165,1248),np.linspace(-.008,.008,122))
            p=start+axis*nx[...,None]+across*ny[...,None]
            z=(p-q[:3,3])@q[:3,:3]
            uv=z[:,:,:2]/(-z[:,:,2,None])*cam['lens_mm']*1280/36*[1,-1]+[640,360]
            u,v=np.clip(uv.round().astype(int),[0,0],[1279,719]).transpose(2,0,1)
            board.paste(Image.fromarray(image[v,u].astype('uint8')),(16,y0+40+j*133))
        u=16+(length+7.)/172.*1248
        draws.line((u,y0+299,u,y0+315),fill='#81f3ad',width=3)
    (ROOT/after/'trace.json').write_text(json.dumps(table,indent=2))
    board.save(ROOT/after/'trace.png')
    board.resize((768,605)).save(ROOT/after/'trace-small.png')
if __name__=='__main__':track(*sys.argv[1:])
