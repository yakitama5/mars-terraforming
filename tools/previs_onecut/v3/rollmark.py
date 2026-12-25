"""サターンの外周に沿って塗るステンシル。投影座標は外板の旋回と一緒に動く。"""
import math
import numpy as np
import bpy

# 桁の上下をそろえた工業用切り文字。角は面取り、2本目の横線は独立。
SHAPES={
    'N':['08005850'],
    'I':['0050','2028','0858'],
    'T':['0050','2028'],
    'E':['50000858','0444'],
    'D':['00405157480800'],
}
GLYPHS={
    'U':[[(0,0),(0,6.7),(1.1,8),(3.9,8),(5,6.7),(5,0)]],
    'S':[[(5,1.48),(4.2,0),(1.,0),(0,1.),(0,3.),(.8,3.8),(4.2,4.35),
          (5,5.1),(5,7.1),(4.,8.),(1.,8.),(0.,7.)]],
    'A':[[(0,8),(1.8,0),(3.2,0),(5,8)],[(.78,5.2),(4.22,5.2)]]
}


def glyph(k):
    if k in GLYPHS:
        return GLYPHS[k]
    return [list(zip(map(int,v[::2]),map(int,v[1::2]))) for v in SHAPES[k]]


def labels():
    height,width=8192,512
    img=bpy.data.images.new('Vertical identification',width=width,height=height,alpha=False)
    img.colorspace_settings.name='Non-Color'
    plate=np.zeros((height,width,4),'f')
    plate[:,:,3]=1.
    x=np.linspace(-2.74,2.74,width).reshape(1,-1)
    z=np.linspace(0.,80.,height)
    def paint(legend,high,step,size):
        for char in legend:
            if char!=' ':
                region=slice(int((high-step-.3)/80*height),int((high+.3)/80*height))
                y=(high-z[region,None])/size
                u=x/(size*1.13)+2.5
                mask=plate[region,:,0]
                for stroke in glyph(char):
                    for (a,b),(c,d) in zip(stroke,stroke[1:]):
                        t=np.clip(((u-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2),0.,1.)
                        r=np.hypot(u-a-t*(c-a),y-b-t*(d-b))
                        np.maximum(mask,np.clip((.66-r)*11.,0.,1.),out=mask)
            high-=step
    paint('USA',74.,3.69,.343)
    paint('UNITED STATES',40.47,1.465,.134)
    region=(z>=19.63)&(z<=21.35)
    stripe=(21.35-z[region,None])/1.72
    local=(x+1.633)/3.266
    for c,test in enumerate([np.mod(stripe*13.,2.)<1.,stripe<0.,stripe>=0.]):
        plate[region,:,c]=test*(np.abs(x)<1.633)
    area=(stripe<7./13.)&(local>=0.)&(local<.4)
    rows=(stripe*13./7.*10.)
    dx=local*27.5-(np.mod(np.floor(rows),2)*.5)
    star=(np.hypot(dx-np.round(dx),rows-np.floor(rows)-.5)<.205)&(rows>=1)&(dx>=.5)&(dx<=10.5)
    plate[region,:,0]=np.where(area,0.,plate[region,:,0])
    plate[region,:,1]=area&~star
    img.pixels.foreach_set(plate.ravel())
    img.update()
    return img


def apply(s,angle,z,paint):
    # 灯と塔に面する4面で同一の円周方向を保つ。
    a=s.calc('ARCTAN2',s.calc('SINE',angle),s.mul(-1.,s.calc('COSINE',angle)))
    az=s.calc('SUBTRACT',s.calc('FLOORED_MODULO',s.add(a,math.pi/4.),math.pi/2.),math.pi/4.)
    u=s.add(.5,s.mul(az,6.59/5.48))
    uv=s.node('CombineXYZ',u,s.mul(z,1./80.),0.).outputs[0]
    ink=s.node('TexImage',uv,image=labels(),extension='CLIP',interpolation='Linear').outputs[0]
    red,navy,white=s.node('SeparateColor',ink).outputs[:3]
    base=s.mix(white,paint,(.77,.755,.697))
    return s.mix(navy,s.mix(red,base,(.504,.026,.016)),(.014,.022,.085))
