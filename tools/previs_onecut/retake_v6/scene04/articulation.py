"""筆線長と肩・肘・手首の移動量、支える面の切り替わりを30fpsの均一標本で比較。"""
from sections import ROOT,np,json,OLD
from PIL import Image,ImageDraw
import sys

def report(rows):
    times=np.arange(269.,307.5001,.5)
    draw=[rows[t]for t in times]
    result={}
    for joint in ('R_Upperarm','R_Forearm','R_Hand','Head','tip'):
        p=np.array([r['tip']if joint=='tip'else r['arms'][joint][0]for r in draw])*1000.
        v=np.diff(p,axis=0)*60
        a=np.diff(v,axis=0)*60
        speed=np.linalg.norm(v,axis=1)
        result[joint]=dict(path_mm=float(speed.sum()/60.),net_mm=float(np.linalg.norm(p[-1]-p[0])),
            peak_mm_s=float(speed.max()),peak_mm_s2=float(np.linalg.norm(a,axis=1).max()),speed=speed.tolist())
    changes=[]
    near=[]
    for r in draw:
        loc,name=min((value,k)for k,value in r['floor'].items()if k.endswith(('/RElbow','/RArm','/band')))
        near.append(loc[0])
        if not changes or name!=changes[-1]['region']:changes.append(dict(frame=r['f'],region=name))
    result.update(near=near,support=changes,thinking={str(f):{
        k:rows[f]['angles'][k]for k in rows[f]['angles']if k.startswith('L_')}for f in (110,120,130)if f in rows})
    return result

def review(take):
    subject=ROOT/take
    records={'v5':report({r['f']:r for r in map(json.loads,(OLD/'complete.jsonl').open())})}
    for name in dict.fromkeys(['motion01',take]):
        records[name]=report({r['f']:r for r in json.loads((ROOT/name/'report.json').read_text())})
    (subject/'articulation.json').write_text(json.dumps(records,indent=2))
    board=Image.new('RGB',(1450,925),'#101921')
    d=ImageDraw.Draw(board)
    d.text((50,24),'30 fps   /   F269 to 307.5   /   samples every 1/60 s',font_size=23)
    colors=['#e6ae79','#92b2eb','#6ddcc5']
    for j,name in enumerate(records):d.text((908+174*j,24),name,fill=colors[j],font_size=20)
    for i,(key,title)in enumerate([('tip','Graphite'),('Head','Head'),('R_Upperarm','Shoulder'),('R_Forearm','Elbow'),('R_Hand','Wrist'),('near','Nearest arm or sleeve to table or paper')]):
        x,y=90+(i%2)*710,107+(i//2)*282
        series=[r[key]if key=='near' else r[key]['speed']for r in records.values()]
        top=max(max(s)for s in series)
        if key=='near':top=5.
        d.text((x,y-35),title+('   mm'if key=='near'else '   mm/s'),font_size=19)
        for j in range(5):
            v=top*j/4
            yy=y+198-198*j/4
            d.line((x,yy,x+585,yy),fill='#40505a')
            d.text((x-60,yy-7),f'{v:.2f}',font_size=15,fill='#aec5d7')
            xx=x+585*j/4
            d.text((xx-17,y+204),f'{269+38.5*j/4:.1f}',font_size=15,fill='#aec5d7')
        for s,color in zip(series,colors):
            d.line([(x+585*j/(len(s)-1),y+198-198*min(1.,v/top))for j,v in enumerate(s)],fill=color,width=3)
    board.save(subject/'articulation.png')
    for name,r in records.items():print(name,{k:round(v['path_mm'],2)for k,v in r.items()if 'path_mm'in v},r['support'])
if __name__=='__main__':review(sys.argv[1])
