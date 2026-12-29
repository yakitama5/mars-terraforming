"""離床後の縦縞と白熱域。旧版の指摘座標を解像度に応じて換算し、評価領域を固定。"""
from row_structure import row_structure
from spot_contrast import spot_contrast
from prepare import *
import cut

FRAMES=(419,442,460,481,503,527)

# 露光の改訂で調べた場所（720p原画、左右上下の両端を含む）。
# 等倍と縮小後を混ぜて合否を採点せず、前後の動きを見る位置を記録する。
WITNESSES={265:(789,510,803,526),381:(865,425,924,457),442:(1135,325,1225,355),503:(483,434,505,458),
           527:(684,412,709,436),595:(680,406,696,420)}

def inspect_spots(frame,radius):
    tests={}
    for f,(l,t,r,b) in WITNESSES.items():
        strip=[]
        for j in range(f-radius,f+radius+1):
            g=cut.frame(5,j-cut.SHIFT)
            pic=frame(g)
            h,w=pic.shape[:2]
            x,y=round(l*w/1280),round(t*h/720)
            xx,yy=round((r+1)*w/1280),round((b+1)*h/720)
            gray=cv2.cvtColor(pic[y-2:yy+2,x-2:xx+2],cv2.COLOR_BGR2GRAY)
            diff=spot_contrast(gray,np.ones_like(gray,dtype=bool))
            for val in diff.values():
                if val['xy'] is not None:
                    val['xy'][0]+=x-2
                    val['xy'][1]+=y-2
            strip.append(dict(G=g,physical=j,x=x,y=y,w=xx-x,h=yy-y,**diff))
        tests[str(f)]=strip
    return tests

def sample(image):
    y,x=image.shape[:2]
    def roi(x0,y0,x1,y1):
        return image[round(y0*y/720):round(y1*y/720),round(x0*x/1280):round(x1*x/1280)]
    near=roi(489,432,678,527)
    lower=roi(495,550,695,720)
    result={}
    lum=cv2.cvtColor(near,cv2.COLOR_BGR2GRAY)
    for lag in (15,30,60):
        raw,fine=row_structure(lum,round(lag*y/720.),7*x/1280.)
        result[str(lag)]=dict(full=raw,high=fine)
    patch=cv2.cvtColor(lower,cv2.COLOR_BGR2GRAY)
    return dict(near=result,contrast=float(patch.std()),hot=float((np.min(lower,axis=2)>=248).mean()),
                upper_rgb=np.round(near.mean(axis=(0,1))[::-1],3).tolist(),height=y,width=x)

def assess(frame):
    rows={}
    for f in FRAMES:
        g=cut.frame(5,f-cut.SHIFT)
        reading=sample(frame(g))
        rows[str(f)]=dict(physical=f,G=g,**reading)
        if f in (481,527):print('噴流',g,reading['near']['60'],reading['hot'],flush=True)
    return rows

def proof(version):
    folder=HOME/version
    assert version.isidentifier() and version.startswith('plume')
    assert read(folder/'light.json')['scene']==5
    def plate(g):return get(folder/f'after/{g+cut.SHIFT:04}.png')
    readings=assess(plate)
    radius=3 if read(folder/'light.json').get('mode')=='full' else 0
    spots=inspect_spots(plate,radius)
    dump(folder/'heat.json',dict(frames=readings,artifacts=spots,estimator=sha(SRC/'director/spot_contrast.py'),light=sha(folder/'light.json'),
                                 source=sha(Path(__file__)),test=sha(SRC/'director/row_structure.py')))
if __name__=='__main__':proof(sys.argv[1])
