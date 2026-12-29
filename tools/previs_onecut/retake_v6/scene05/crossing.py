"""タワーから約77cmの離隔を保つか、離床から煙で隠れるまでの評価姿勢で検証。"""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from ascent import height,RELEASE,END
ROOT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene05'

def read(p):return json.loads(p.read_text())

def section(p,t,level=.15):
    tri=p[t]
    v=tri[:,:,1]
    tri=tri[(v.min(1)<level)&(v.max(1)>=level)]
    other=np.roll(tri,1,axis=1)
    crossing=(tri[:,:,1]<level)!=(other[:,:,1]<level)
    a,b=tri[crossing],other[crossing]
    pts=a+(b-a)*((level-a[:,1])/(b[:,1]-a[:,1]))[:,None]
    return pts[:,::2].reshape(-1,2,2)

def compare(old,new):
    sheet=Image.new('RGB',(1452,704),'#101923')
    for i,name in enumerate([old,new]):
        pic=Image.new('RGB',(708,680),'#152233')
        dr=ImageDraw.Draw(pic)
        root=ROOT/name
        support=read(root/'support.json')
        def screen(p):
            return (p-np.array([5.6,109.5]))*np.array([68,-68])+[24,70]
        for x in range(6,16):
            u,v=screen([x,101])
            dr.line((u,70,u,620),fill='#344355')
            dr.text((u-7,639),str(x),font_size=14)
        for z in np.arange(102,110):
            u,v=screen([6,z])
            dr.line((24,v,691,v),fill='#344355')
            dr.text((4,v-9),str(z),fill='#ccd2d6',font_size=13)
        with np.load(root/'passage.npz')as d:
            for a,b,offset,color in [('steel','plates',0.,'#ee8661'),('fairing','fins',height(656),'#64d9f5')]:
                for line in section(d[a],d[b]):
                    q=screen(line+[0.,offset])
                    if q[:,1].min()>620 or q[:,1].max()<70 or q[:,0].max()<24 or q[:,0].min()>691:continue
                    dr.line(tuple(q.ravel()),fill=color,width=2)
        for key,color in [('steel_limit','#ee8661'),('body_limit','#64d9f5')]:
            u,v=screen([support[key],109.25])
            for y in range(92,606,10):dr.line((u,y,u,y+5),fill=color)
        dr.text((24,13),name+'   F656    Y = 0.15 m    |    XZ section',font_size=18)
        dr.text((24,38),'Steel    /    fin            X  separation  of  bounds   %+.4f m'%support['plane_difference'],font_size=18)
        sheet.paste(pic,(12+i*720,12))
    sheet.save(ROOT/new/'qa/clearance.png')

def certify(name,prior):
    d=ROOT/name
    (d/'qa').mkdir(exist_ok=True)
    compare(prior,name)
    support=read(d/'support.json')
    dist=read(d/'passage.json')
    assert dist['gap_m']>=support['plane_difference']>0.
    rows=[]
    for p in sorted((d/'frames').glob('*.json')):
        f=int(p.stem)
        if f<RELEASE:continue
        v=read(p)['vfx']
        t=v['passage']
        drift=t['tower_horizontal']
        err=t['fin_residual']
        delta=abs(t['height']-height(f))
        assert delta<.0001 and max(drift,err)<1.e-5,(f,delta,drift,err)
        rows.append([f,t['height'],delta,drift,err])
    if name.startswith(('previewV6_','masterV6_')):
        assert [r[0] for r in rows]==list(range(RELEASE,END+1))
    assert {345,355,405,656,689}<=set(r[0]for r in rows)
    brief=dict(fields=['F','height_m','height_error_m','tower_xy_max_component','fin_max_component'],
             samples=rows,minimum_xy_m=dist['gap_m'],axis_gap_m=support['plane_difference'],
             height_error=max(row[2] for row in rows),lateral_component=max(row[3]for row in rows),
             rigid_component=max(row[4]for row in rows))
    (d/'qa/sweep.json').write_text(json.dumps(brief,indent=1)+'\n')
    print('VERIFIED passage',len(rows),brief['height_error'],brief['lateral_component'],brief['rigid_component'])

if __name__=='__main__':certify(*sys.argv[1:])
