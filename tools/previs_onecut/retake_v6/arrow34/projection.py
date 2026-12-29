"""紙面UVを既撮影のカメラ行列に投影する。照明・遮蔽・周囲の物体を含まない。"""
from pathlib import Path
import json,hashlib,sys
import numpy as np
from PIL import Image, ImageDraw
import leader34 as line

def read(path):
    return json.loads(path.read_text())

here=Path(__file__).resolve().parent
assets=here.parents[1]/'assets'
root=assets/'v6_retake_assets'
out=root/'arrow34'/sys.argv[1]
base=root/'scene04/drawing25qa/test3'
info=read(out/'map.json')
old=read(base/'map.json')
rows=read(out/'projection.json')
original=read(base/'projection.json')
assert info['code']==hashlib.sha256((here/'leader34.py').read_bytes()).hexdigest()
assert all(old[k]==info[k] for k in ('start','end'))
a,b=info['start'],info['end']
tip=line.TIP
corner=line.elbow(a,b)
tri=np.array(line.triangle())
src=np.array(Image.open(assets/'textures_v4/tex_saturn_v_blueprint_clean.png').convert('L'))
assert src.shape==(936,1664)
level=int(src[int(tip[1]),int(tip[0])])
assert level<32

def project(frame):
    cam=read(root/f'scene04/masterV6_01/frames/{frame:04}.json')['camera']
    camera=np.array(cam['camera_world'])
    paper=np.array(rows[str(frame)]['paper'])
    z=cam['lens_mm']*1280/36.
    p=camera[:3,:3].T @ np.column_stack([paper[:3,0],paper[:3,1],paper[:3,3]-camera[:3,3]])
    return np.array([[-z,0,640],[0,z,360],[0,0,1]]) @ p @ np.array([[1/1664,0,-.5],[0,-1/1664,.28125],[0,0,1]])

def xy(m,points):
    q=np.column_stack([points,np.ones(len(points))]) @ m.T
    return q[:,:2]/q[:,2:]

def draw(m,previous=False,w=122,h=94):
    # 画素中心を基準に投影。各画素内で8×8点を平均。
    mid=xy(m,[(538,611)])[0].round()
    grid=np.indices((8*h,8*w),dtype=float)
    v,u=(grid+.5)/8
    inv=np.linalg.inv(m)
    proj=inv@np.stack([(u+mid[0]-w/2).ravel(),(v+mid[1]-h/2).ravel(),np.ones(u.size)])
    x,y=(proj[:2]/proj[2]).reshape(2,*u.shape)
    pix=src[y.astype(int),x.astype(int)].astype(float)
    def stroke(p,q,radius=.93):
        unit=np.subtract(q,p)
        length=np.linalg.norm(unit)
        i,j=unit/length
        t=(x-p[0])*i+(y-p[1])*j
        d=abs((x-p[0])*j-(y-p[1])*i)
        return np.hypot(d,t-t.clip(0,length))<radius,t,d
    ink=stroke(a,b)[0]
    if previous:
        mark,t,d=stroke(old['tip'],a)
        length,slope=18.,.276
    else:
        ink |= stroke(corner,a)[0]
        mark,t,d=stroke(tip,corner)
        length,slope=line.LENGTH,line.HALF/line.LENGTH
    ink |= mark | ((t>=0)&(t<=length)&(d<=t*slope))
    pix[ink]*=.026
    return Image.fromarray(pix.reshape(h,8,w,8).mean(axis=(1,3)).astype('uint8'))

# 最寄りの外枠の暗い画素中心から三角の各辺までの最小距離。
yy,xx=np.where(src<190)
sel=(yy>=605)&(yy<=646)&(xx>=551+.48*(yy-612))&(xx<=581)
rim=np.stack([xx[sel]+.5,yy[sel]+.5],axis=1)
def separation(verts,pts):
    def edge(p,q):
        d=q-p
        foot=p+(((pts-p)@d/(d@d)).clip(0,1))[:,None]*d
        return np.linalg.norm(pts-foot,axis=1).min()
    return min(edge(verts[i-1],verts[i])for i in range(3))
gap=separation(tri,rim)
assert gap>4,gap
frames=[330,350,370,400,423,424]
board=Image.new('L',(2*122*4,6*(94*3+22)),30)
caption=ImageDraw.Draw(board)
stats={}
for i,f in enumerate(frames):
    matrix=project(f)
    screen=xy(matrix,tri)
    assert np.allclose([screen.min(0),screen.max(0)],rows[str(f)]['head']['box'],atol=.006)
    m=np.diag([854/1280,480/720,1.])@matrix
    verts=xy(m,tri)
    stats[f]=dict(head=rows[str(f)]['head']['count'],gap480=round(float(separation(verts,xy(m,rim))),2),
        width480=round(float(np.linalg.norm(verts[1]-verts[2])),2),tip720=screen[0].round(2).tolist())
    y=i*(94*3+22)
    for j,matrix in enumerate([matrix,m]):
        for k,label in enumerate(('drawing25B','arrow34A')):
            x=(j*2+k)*244
            caption.text((x+4,y+4),f'F{f}   {label}   {720 if j==0 else 480}p   2x',fill=246)
            crop=draw(matrix,k==0)
            board.paste(crop.resize((244,188),Image.Resampling.NEAREST),(x,y+22))
            board.paste(crop,(x+61,y+210))
board.save(out/'projection.png')
def ranges(condition):
    ids=[int(f)for f,v in rows.items() if condition(v)]
    return [[int(a.min()),int(a.max())] for a in np.split(ids,np.where(np.diff(ids)>1)[0]+1) if a.size]
assert rows.keys()==original.keys()
for f,r in rows.items():
    for name in ('mark','type','bar','stem'):
        assert r[name]==original[f][name],(f,name,r[name],original[f][name])
open_all=lambda row:all(list(row[k]['count'])==['open']for k in ('head','arrow','bar','stem','type'))
report=dict(tip=tip,luminance=level,triangle=tri.tolist(),corner=corner,gapUV=float(gap),frames=stats,
            visible=ranges(lambda v:open_all(v)and v['mark']['opacity']==1 and v['mark']['millimetres']>158))
(out/'report.json').write_text(json.dumps(report,indent=2))
print(report)
