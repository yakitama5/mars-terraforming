"""板目の座標から素地濃淡・粗さ・凹凸を合成し、線形データを3チャンネルに格納。"""
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene04'
OUT.mkdir(exist_ok=True)
W,H=4275,2790
rng=np.random.default_rng(916)
def noise(w,h):
    return np.asarray(Image.fromarray(rng.standard_normal((h,w)).astype('f')).resize((W,H),Image.Resampling.BICUBIC))
def metal_marks():
    marks=[]
    for cx,cy,radius,n in [(-.524,.361,.155,28),(-.327,.716,.19,22),(-.729,.292,.151,26),(-.331,.136,.119,16)]:
        for i in range(n):
            x,y=rng.uniform(-radius,radius,2)+(cx,cy)
            a=rng.normal(.15,.49)
            length=.006+.092*rng.random()**2
            marks.append([x,y,x+length*np.cos(a),y+length*np.sin(a),rng.uniform(.00025,.00125)])
    return [m for m in marks if min(m[1],m[3])>.018]
def main():
    marks=metal_marks()
    (OUT/'marks.json').write_text(json.dumps(marks))
    scratches=Image.new('L',(W,H))
    d=ImageDraw.Draw(scratches)
    def pix(x,y):return (int((x+1.38)*2250),int((1.24-y)*2250))
    for x,y,x1,y1,r in marks:
        d.line([pix(x,y),pix(x1,y1)],int(195*rng.random()+60),max(1,round(r*2250)))
    # 用材ごとに木取りと年輪の幅を変える。節の周囲だけ繊維が迂回。
    x=np.linspace(-1.38,.52,W,dtype='f')[None,:]
    y=np.linspace(1.24,0,H,dtype='f')[:,None]
    field=noise(8,18)
    fines=noise(230,2000)
    height=noise(115,1480)
    gain=noise(14,154)
    broad=noise(6,25)
    phase=field*.004+noise(28,58)*.00071
    dark=0.
    for u,v in [(-.436,.495),(-.779,.89),(-.973,.125),(-.192,.268)]:
        knot=np.hypot((x-u)/.046,(y-v)/.013)
        phase-=(y-v)*np.exp(-knot*.88)*1.42
        dark+=np.exp(-knot**2*3.2)*.38
    y0=0.
    ring=np.zeros_like(field)
    seams=np.zeros_like(field)
    for y1 in [.186,.442,.648,.901,1.094,1.25]:
        a=y0+(y1-y0)*rng.uniform(.21,.78)
        mask=(y>=y0)&(y<y1)
        dist=np.hypot(y+phase-a,.033+field*.0055+(x+.25)*rng.uniform(-.024,.024))
        ring+=mask*(dist*rng.uniform(185,310)+gain*.076)
        seams+=np.exp(-((y-y1)/.00081)**2)*rng.uniform(.17,.34)
        y0=y1
    band=.5+.5*np.sin(ring*6.2831853)
    pores=np.clip((height+fines*.45-1.06)*.88,0,1)
    freckle=noise(W,H)
    score=np.asarray(scratches,dtype='f')/255
    cup=np.abs(np.hypot(x+.659,y-.343)-.048)
    stain=np.exp(-(cup/.0028)**2)*np.clip(field+.44,0,1)
    wear=np.exp(-((y-.069)/.084)**2)+.61*np.exp(-((x+.32)/.18)**2)
    pigment=.535+.067*broad+.074*gain+.036*height+.055*fines+.027*freckle-.147*band**4-.176*pores-seams-.162*stain+.29*score-dark+.039*wear
    rough=.552-.065*wear+.057*noise(27,18)+.044*field+.029*fines+.147*pores+.189*score+.05*stain
    relief=.612+.041*height+.041*fines+.021*freckle-.32*pores-.091*band**3-.67*seams-.45*score
    packed=np.stack([pigment,np.clip(rough,.32,.82),relief],axis=-1)
    Image.fromarray((np.clip(packed,0,1)*255).astype('uint8')).save(OUT/'walnut.png',compress_level=2)
    print('roughness',np.percentile(rough,[5,50,95]),'marks',len(marks))
if __name__=='__main__':main()
