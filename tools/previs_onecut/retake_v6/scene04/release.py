"""鎖骨からの支持、指節と離紙の加減速。30fpsで比較、角度は姿勢骨の局所X。"""
import sys
from sections import ROOT,json,np
from PIL import Image,ImageDraw

def release(name):
    sets=['motion02',name]
    records={}
    samples={}
    for take in sets:
        rows={r['f']:r for r in json.loads((ROOT/take/'report.json').read_text())}
        samples[take]=rows
        heights=[(t,(r['tip'][2]-.7825)*1000)for t,r in rows.items()if 307.5<=t<=327]
        frame,level=np.array(heights).T
        x=[t for t in rows if 269<=t<=307.5]
        angles={k:np.array([rows[t]['angles'][k][0]for t in x])for k in rows[270]['angles']if k.startswith('R_')}
        angle_ranges={k:[float(v.min()),float(v.max())]for k,v in angles.items()}
        grip={k:[min(rows[t]['d'][k+'/pencil']for t in x),max(rows[t]['d'][k+'/pencil']for t in x)]for k in ['RIndex','RMid','RThumb']}
        span={key:float(np.ptp([rows[t]['grip'][key][2]for t in x]))for key in rows[270]['grip']}
        record=dict(at312_mm=(rows[312]['tip'][2]-.7825)*1000.,rise_mm_s=float(np.max(np.diff(level)/np.diff(frame))*30),
                    fingers_deg=angle_ranges,grip_mm=grip,contact_travel_mm=span,timeline_mm=heights)
        records[take]=record
        print(take,record['at312_mm'],record['rise_mm_s'],span)
    folder=ROOT/name
    (folder/'release.json').write_text(json.dumps(records,indent=2))
    board=Image.new('RGB',(1440,910),'#0d1822')
    d=ImageDraw.Draw(board)
    colors=['#eca377','#7ae1cb']
    d.text((40,19),'Grip and lift    /    30 fps',font_size=25)
    for i,take in enumerate(sets):d.text((941+i*203,20),take,fill=colors[i],font_size=21)
    plots=[('Index DIP    deg',250,340,'R_Index3',13.,23.),('Middle PIP    deg',250,340,'R_Mid2',45.,50.),
           ('Thumb IP    deg',250,340,'R_Thumb3',-3.,3.),('Index PIP    deg',250,340,'R_Index2',29.,35.),
           ('Graphite above paper    mm',307.5,327,None,0.,70.),('Graphite rise    mm/s',307.5,327,'v',0.,800.)]
    for k,(label,a,b,key,low,high)in enumerate(plots):
        x,y=76+(k%2)*708,104+(k//2)*279
        d.text((x,y-31),label,font_size=19)
        for j in range(5):
            yc=y+184-184*j/4
            d.line((x,yc,x+602,yc),fill='#314757')
            d.text((x-63,yc-7),f'{low+(high-low)*j/4:.2f}',font_size=15,fill='#a9c3d2')
            d.text((x+602*j/4-15,y+194),f'{a+(b-a)*j/4:.1f}',font_size=15,fill='#a9c3d2')
        for take,color in zip(sets,colors):
            rows=samples[take]
            t=np.array([v for v in rows if a<=v<=b])
            g=np.array([(rows[v]['tip'][2]-.7825)*1000 if key in (None,'v') else rows[v]['angles'][key][0]for v in t])
            if key=='v':
                g=30*np.diff(g)/np.diff(t)
                t=(t[1:]+t[:-1])*.5
            d.line([(x+602*i,y+184*(1.-z))for i,z in zip((t-a)/(b-a),(g-low)/(high-low))],fill=color,width=3)
    board.save(folder/'release.png')
if __name__=='__main__':release(sys.argv[1])
