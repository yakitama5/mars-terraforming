"""I01の再検査。全体の遮蔽、実近面、遊脚によるたわみ、踏圧を個別に記録。"""
import math
import sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from board import DEST,read


def summary(name):
    take=DEST/name
    out=take/'qa'
    out.mkdir(exist_ok=True)
    rail=read(take/'rail.json')
    winner=next(v for v in rail['records'] if v['pose']==rail['chosen'])
    reference=rail['records'][0]
    masks=read(take/'nearplane.json')
    hits=sum(obj['hits'] for r in masks for obj in r['surfaces'].values())
    assert len(masks)==15
    reed=read(take/'reed.json')
    stem=read(take/'stalk.json')
    foot=read(take/'foot.json')
    before=[r for r in foot['rows'] if r['frame']<=541]
    advance=sum(s['fallen'] for r in before for s in r['layers'])
    unforced=[r for r in reed if r['contact_increment_deg']>0 and not r['before']]
    early=[r for r in reed if r['frame']<=541 and r['pressure']]
    assert advance==0 and not early and not unforced
    path=read(take/'trajectory.json')['rows']
    cam={q['frame']:q for q in path if 545<=q['frame']<=558}
    def lens(r):return math.degrees(2*math.atan(18/r['lens']))
    rise=[]
    for f in range(545,558):
        p,q=cam[f],cam[f+1]
        # 符号を揃えた単位クォータニオンの弦から角度を算出する。
        degrees=math.degrees(4*math.asin(.5*np.linalg.norm(np.subtract(p['quaternion'],q['quaternion']))))
        rise.append(dict(frame=f,rotation=degrees,fov=lens(q)-lens(p)))
    stats=dict(choices=len(rail['records']),pose=winner['pose'],closest_m=winner['minimum'],
         coverage_before=reference['occlusion'],coverage_after=winner['occlusion'],
         exposure_checks=len(masks),near_intersections=hits,
         first_stem_contact=next((r['frame'] for r in reed if r['before']),None),
         no_contact_yield=len(unforced),early_pressure=len(early),premature_steppe_stems=advance,
         last_root_mm=stem['rows'][-1]['root_mm'],post_height_m=stem['rows'][-1]['tip_z'],
         stem_contacts_after_solve=[r for r in reed if r['hits']],
         peak_rotation=max(rise,key=lambda r:r['rotation']),peak_fov=max(rise,key=lambda r:r['fov']),rise=rise)
    (out/'impact.json').write_text(json.dumps(stats,indent=2))
    print({k:v for k,v in stats.items() if not isinstance(v,list)},'unresolved',len(stats['stem_contacts_after_solve']))
    if (take/'side/0542.png').exists():
        last=545 if (take/'side/0545.png').exists() else 542
        page=Image.new('RGB',(1712,516*((last-535)//2)),'#111923')
        pen=ImageDraw.Draw(page)
        for n in range(537,last+1):
            x,y=((n-537)%2)*856,((n-537)//2)*516
            page.paste(Image.open(take/f'side/{n:04}.png'),(x,y+34))
            sample=next(r for r in reed if r['frame']==n)
            text=f"F{n}    /    side    /    contact {sample['branch_deg']:.1f} deg    /    pressure {sample['pressure']:.2f}"
            pen.text((x+6,y+6),text,font=ImageFont.load_default(size=17),fill='#edd6a0')
        page.save(out/'side.png')


if __name__=='__main__':summary(sys.argv[1])
