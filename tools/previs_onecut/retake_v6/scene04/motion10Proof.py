"""I07g 眼と首の位相、指先の高さ、尺沿いの接触、速度を旧版と照合する。"""
from motion10Ready import BASE as ROOT,manifest,await_input
from motion10Pressure import profile
from motion10Stroke import lengths,study
from performance_review import stats
from fitting import Patches,OLD
from PIL import Image,ImageDraw
import numpy as np,json,sys
FOLDER=ROOT/'motion10'
def span(a):
    v=list(a)
    return [round(float(min(v)),6),round(float(max(v)),6)]
def angle(a,b):
    return np.rad2deg(2*np.arccos(np.clip(abs(np.dot(a,b))/(np.linalg.norm(a)*np.linalg.norm(b)),0,1)))
def read(name):
    return {r['f']:r for r in json.loads((ROOT/name/'report.json').read_text())}
old=read('motion09')
new=read('motion10')
def height(r):return r['floor']['paper/pencil'][0]
def pinky(r):return r['tips09']['R_Pinky3']
def gap(r):return pinky(r)-height(r)
def head(r):return r['arms']['Head'][1]
def analyse(data,common):
    lift=[data[f]for f in common if 307.5<=f<=312.]
    neck=[data[f]for f in common if 130<=f<=138]
    draw=[data[f]for f in common if 269<=f<=307.5]
    def flex(key):
        return [round(float(np.ptp([r['angles']['R_'+key+str(i)][0]for r in lift])),5)for i in (1,2,3)]
    def shift(k):return (1000*(np.array(data[138]['arms'][k][0])-np.array(data[130]['arms'][k][0]))).tolist()
    return dict(rise_mm={k:shift(k)for k in ['Head','L_Upperarm','R_Upperarm']},head_rotation_deg=angle(head(data[130]),head(data[138])),
       maximum_split_mm=max(abs(gap(r))for r in lift),lift_samples=len(lift),flexion_xyz_joint={k:flex(k)for k in ['Index','Thumb','Pinky','Ring']},
       paper_samples=len(draw),guide_mm=span(r['guide_mm']for r in draw),paper_mm=span(height(r)for r in draw),
       nearest_index_mm=span(r['d']['LIndex/face']for r in neck),
       cuff_at325_mm=data[325]['d']['band/RArm'])
def regression():
    assert set(old)<=set(new)
    assert len(new)==1968 and not any(r['issues']or any(r['inside'].values())for r in new.values())
    keys=sorted(old)
    info={n:analyse(rows,keys)for n,rows in [('motion09',old),('motion10',new)]}
    prev=json.loads((OLD/'gaze.json').read_text())['data']
    gaze={r['f']:r for r in prev}
    frame=[f for f in new if 125<=f<=150]
    def fraction(y):return (y+.15)/.90
    headmove=lambda f:angle(head(new[f]),head(new[125]))
    first=lambda fn:next(f for f in frame if fn(f))
    def measure(key):return lambda f:1000*(new[f]['arms'][key][0][2]-new[125]['arms'][key][0][2])
    phase=dict(eye_10pct=first(lambda f:fraction(new[f]['gaze']['S04_GazeY'])>.10),
        old_eye_10pct=next(t for t,r in gaze.items()if 125<=t<=150 and fraction(r['S04_GazeY'])>.1),
        eye_90pct=first(lambda f:fraction(new[f]['gaze']['S04_GazeY'])>.9),
        head_025deg=first(lambda f:headmove(f)>.25),shoulder_025mm=first(lambda f:measure('R_Upperarm')(f)>.25))
    info['phase']=phase
    lift=[r for f,r in new.items()if 303<=f<=318]
    info['contact']={k:span(r['d']['R'+k+'/pencil']for r in lift)for k in ['Index','Thumb','Mid']}
    info['first_above_half_mm']={k:next(f for f in new if f>=307.5 and fn(new[f])>.5)for k,fn in [('pinky',pinky),('pencil',height)]}
    info['unchanged']={k:max(float(np.max(abs(np.subtract(old[f][k],new[f][k])))) for f in keys)for k in ['tip','length','lateral']}
    info['unchanged']['ruler']=max(np.linalg.norm(np.subtract(old[f]['ruler'][0],new[f]['ruler'][0]))for f in keys)
    info['unchanged']['Lfinger_deg']=max(float(np.max(np.abs(np.subtract(old[f]['angles'][k],new[f]['angles'][k]))))for f in keys for k in old[130]['angles']if k.startswith('L_'))
    info['rotated_pencil_deg']=max(angle(old[f]['q'],new[f]['q'])for f in keys if 303<=f<=318)
    info['rise_mm_by_frame']={f:dict(head_deg=headmove(f),height_mm=measure('Head')(f),shoulder_mm=measure('R_Upperarm')(f),
        gaze=new[f]['gaze'],chin_mm=new[f]['d'].get('LIndex/face'))for f in frame}
    info['release']={r['f']:dict(pinky=pinky(r),tip=height(r),index_pip=r['angles']['R_Index2'][0],pink_pip=r['angles']['R_Pinky2'][0],
        length=r['length'],pressure=float(profile(lengths(r['f']))[1]))for r in lift}
    info['speed_per_s']={}
    for label,fn,t0,t1 in [('head_deg',head,125,161),('pinky_mm',pinky,307.5,315),('tip_mm',height,307.5,315),
                           ('index_pip_deg',lambda r:r['angles']['R_Index2'][0],303,318)]:
        pts=[(f,fn(new[f]))for f in new if t0<=f<=t1]
        info['speed_per_s'][label]=span(30.*(angle(u,v)if label=='head_deg'else v-u)/(b-a)for (a,u),(b,v)in zip(pts,pts[1:]))
    info['pairs']=sum(n for f in new if 247<=f<=325 for n,d in new[f]['free09'].values())
    info['all']=stats(new)
    info['cuff_self_mm']={}
    for path in sorted(FOLDER.glob('0*.npz')):
        mesh=np.load(path)
        t=mesh['band_tri']
        g=Patches(t,np.arange(len(t)))
        g.update(mesh['band'].astype(float))
        info['cuff_self_mm'][path.stem]=g.gap(g,True)
    assert min(info['cuff_self_mm'].values())>=0.
    assert not info['pairs'] and max(info['unchanged'].values())<.0001
    assert phase['eye_10pct']<phase['head_025deg']<phase['shoulder_025mm']
    (FOLDER/'regression.json').write_text(json.dumps(info,indent=2))
    for k in ['motion09','motion10','phase','contact','first_above_half_mm','unchanged','rotated_pencil_deg','speed_per_s']:print(k,info[k])
    draw(info,gaze)
    data=manifest()
    path=FOLDER/'input.json'
    if path.exists():assert json.loads(path.read_text())==data
    else:path.write_text(json.dumps(data,indent=2))
    await_input()

def draw(info,gaze):
    img=Image.new('RGB',(1520,1200),'#101924')
    d=ImageDraw.Draw(img)
    colors=['#6edecd','#ffb366','#e17ead']
    def panel(j,title,ts,series,lo,hi):
        x=90+752*(j%2)
        y=70+396*(j//2)
        def xy(t,v):
            return x+610*(t-ts[0])/(ts[-1]-ts[0]),y+245*(hi-v)/(hi-lo)
        d.text((x-8,y-43),title,font_size=21)
        for t in np.linspace(ts[0],ts[-1],6):
            u,v=xy(t,lo)
            d.line((u,v,u,y),fill='#354356')
            d.text((u-12,v+10),f'{t:g}',font_size=15)
        for v in np.linspace(lo,hi,6):
            u,w=xy(ts[0],v)
            d.line((u,w,u+610,w),fill='#354356')
            d.text((u-60,w-9),f'{v:.2f}',font_size=15)
        for z,(label,fn)in enumerate(series):
            d.text((x+207*z,y+294),label,fill=colors[z],font_size=16)
            points=[xy(t,fn(t))for t in ts]
            d.line(points,fill=colors[z],width=3)
    face=[i/8 for i in range(125*8,145*8+1)]
    lift=[f for f in new if 307.5<=f<=312.5]
    bend=[f for f in new if 303<=f<=318]
    panel(0,'Gaze shift and blink    /    frame',face,[('Current Y',lambda f:new[f]['gaze']['S04_GazeY']),('Previous Y',lambda f:gaze[f]['S04_GazeY']),('Eyelid',lambda f:new[f]['gaze']['S04_Lid'])],-.2,1.)
    panel(1,'Rise from F125    /    mm',face,[('Head',lambda f:info['rise_mm_by_frame'][f]['height_mm']),('Right shoulder',lambda f:info['rise_mm_by_frame'][f]['shoulder_mm'])],-.25,18)
    panel(2,'Height over drawing    /    mm',lift,[('Little finger',lambda f:pinky(new[f])),('Graphite',lambda f:height(new[f]))],0,12)
    panel(3,'PIP flexion change since F303    /    deg',bend,[(k,lambda f,k=k:new[f]['angles']['R_'+k+'2'][0]-new[303]['angles']['R_'+k+'2'][0])for k in ('Index','Pinky','Ring')],-12,3)
    for j,ts in enumerate([np.linspace(0.,5.,120),np.linspace(148.2,158.2,200)]):
        panel(4+j,['Start','End'][j]+' of stroke    /    distance along line, mm',ts,[('Nominal width, mm',lambda f:profile(f)[0]),('Relative density',lambda f:profile(f)[1])],0.,1.1)
    img.save(FOLDER/'response.png')
    img.resize((760,600)).save(FOLDER/'response-small.png')
if __name__=='__main__':
    regression()
    report=study('motion10')['motion10']
    assert min(v['visible_area_ratio']for v in report['cuts'].values())>.5
