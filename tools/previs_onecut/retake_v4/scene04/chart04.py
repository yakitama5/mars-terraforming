"""机を基準とする局所軸、把持点断面、見え方と接触の照合図。"""
from projection04 import *
from gallery04 import BG,INK,JP,FONT,SMALL,WHITE,ImageDraw,Image
def rotation(q):
    w,x,y,z=q/np.linalg.norm(q)
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def box(dr,x,y,w,h):
    dr.rectangle((x,y,x+w,y+h),fill=INK)
def graph(path):
    ticks=[115,145,176,198,270,307.5]
    data={a['f']:a for a in map(json.loads,(path/'complete.jsonl').open())if a['f']in ticks}
    ref=read(path/'animated.json')['palm']
    pose={a['frame']:a for a in read(CACHE/'survey01/trace.json')['rows']}
    out=Image.new('RGB',(1570,1260),BG)
    dr=ImageDraw.Draw(out)
    dr.text((22,12),'実カメラへ投影した手根の局所軸　前腕方向を灰色、Xを赤、Y（中指の付け根）を青、Zを緑で表示',fill=WHITE,font=JP)
    axes=[]
    for i,f in enumerate(ticks):
        r=data[f]
        for j,s in enumerate('LR'):
            Q=rotation(np.asarray(r['arms'][s+'_Hand'][1]))@rotation(np.asarray(ref[s]))
            w,e=[np.asarray(r['arms'][s+'_'+k][0])for k in ['Hand','Forearm']]
            v=w-e
            a=np.vstack([w,w+v,*[w+.075*h for h in Q.T]])
            a[1]=w+v/np.linalg.norm(v)*.084
            pp=project(pose[f],a)
            x,y=16+(i%3)*517+(j*248),55+600*(i//3)
            box(dr,x,y,240,360)
            center=np.array([x+120,y+153])
            px=(pp-pp[0])*110/np.linalg.norm(pp-pp[0],axis=1).max()+center
            dr.text((x+9,y+9),f'F{f}    {s}',fill=WHITE,font=FONT)
            for k,(text,color)in enumerate([('arm','#95a1aa'),('X','#ff667b'),('Y','#67c9ff'),('Z','#78f0ab')],1):
                p=px[k]
                if k==1:
                    dr.line((tuple(2*center-p),tuple(p)),fill=color,width=2)
                else:dr.line((tuple(center),tuple(p)),fill=color,width=4)
                dr.ellipse((*tuple(p-4),*tuple(p+4)),fill=color)
                dr.text(tuple(p+(5,-8)),text,fill=color,font=SMALL)
            u=r['wrist'][s]
            for k,text in enumerate([f"axis bend   {u['bend']:7.3f} deg",
                    'XYZ  '+' '.join(f'{n:+.1f}'for n in u['angles']),'distance to elbow',
                    f'{1000*np.linalg.norm(v):8.3f} mm']):
                dr.text((x+11,y+279+k*18),text,fill=WHITE,font=SMALL)
            axes.append(dict(f=f,hand=s,xyz=Q.T.tolist(),wrist=w.tolist(),elbow=e.tolist(),pixels=pp.tolist(),xyz_angles=u['angles']))
        x,y=16+(i%3)*517,429+600*(i//3)
        box(dr,x,y,488,206)
        if f<175:
            dr.text((x+14,y+16),'休止と離手　紙・左示指の最近距離',font=JP,fill=WHITE)
            for j,k in enumerate(['RHand','LElbow','pencil']):
                gap=r['floor'].get('paper/'+k)
                if gap:dr.text((x+14,y+56+27*j),f'{k:<13} {gap[0]:9.3f} mm',font=FONT,fill=WHITE)
            dr.text((x+14,y+153),f"jaw          {r['d']['LIndex/face']:9.3f} mm  (cap 5)",font=FONT,fill=WHITE)
        else:
            center=np.array([x+110,y+108])
            dr.text((x+208,y+10),'芯からの位置と面間距離',font=JP,fill=WHITE)
            for j,name in enumerate(['RIndex','RThumb','RMid']):
                col=['#93f8cb','#8cc9ff','#f8c765'][j]
                if name not in r['grip']:continue
                p=np.array(r['grip'][name])
                d=r['d'][name+'/pencil']
                pixel=center+p[:2]*[17,-17]
                if d<=.5:
                    dr.line((tuple(center),tuple(pixel)),width=2,fill=col)
                    dr.ellipse((*tuple(pixel-6),*tuple(pixel+6)),fill=col)
                dr.text((x+208,y+43+j*50),name,font=FONT,fill=col)
                dr.text((x+208,y+64+j*50),f'Z {p[2]:5.2f}  gap {d:6.3f} mm',font=FONT,fill=WHITE)
    out.save(path/'axes.png')
    dump(path/'axes.json',axes)
if __name__=='__main__':graph(HAND)
