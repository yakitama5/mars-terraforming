"""薬指から小指にかけての緩みをリグの実効角から算出。"""
import sys
from sections import ROOT,np,json
from PIL import Image,ImageDraw

def evaluate(name):
    folder=ROOT/name
    records=[('motion03','#cc9766'),(name,'#8ed8c7')]
    image=Image.new('RGB',(1460,920),'#121921')
    draw=ImageDraw.Draw(image)
    draw.text((26,14),'PIP flexion   /   degrees   /   30 fps',font_size=24)
    output={}
    for i,(take,color)in enumerate(records):
        draw.text((1060+190*i,14),take,fill=color,font_size=22)
        rows=json.loads((ROOT/take/'report.json').read_text())
        result=output[take]={}
        for k,key in enumerate(['R_Ring','R_Pinky','L_Ring','L_Pinky']):
            right=key[0]=='R'
            t0,t1=(307.5,325.)if right else(269.,307.5)
            window=[r for r in rows if t0<=r['f']<=t1]
            ts=np.array([r['f']for r in window])
            record=result[key]={}
            for j,joint in enumerate(('MCP','PIP','DIP')):
                angles=np.array([r['angles'][key+str(j+1)]for r in window])
                delta=np.abs(angles-angles[0])
                hit=ts[delta[:,0]>.25]
                speed=np.diff(angles[:,0])*30/np.diff(ts)
                record[joint]=dict(first_025=float(hit.min())if len(hit)else None,
                   range_xyz=np.ptp(angles,axis=0).round(5).tolist(),peak_deg_s=float(np.max(np.abs(speed))))
            a,b=(305.,337.)if right else(244.,329.)
            base,top=(41.,60.)if right else ((5.,31.) if name=='motion08' else (5.,13.))
            u,v=75+713*(k%2),116+414*(k//2)
            def xy(t,val):return u+592*(t-a)/(b-a),v+274*(top-val)/(top-base)
            if not i:
                draw.text((u,v-48),key,font_size=21)
                for val in np.linspace(base,top,5):
                    x,y=xy(a,val)
                    draw.line((x,y,x+592,y),fill='#334250')
                    draw.text((x-51,y-9),f'{val:4.1f}',font_size=15)
                for t in ([307.5,310,314,318,322,326,330,334]if right else [249,258,269,280,290,300,307.5,317,326]):
                    x,y=xy(t,base)
                    draw.line((x,y,x,y-274),fill='#537681' if t in (269,307.5) else '#253142')
                    draw.text((x-13,y+8),str(t),font_size=14)
            vals=[xy(r['f'],abs(r['angles'][key+'2'][0]))for r in rows if a<=r['f']<=b]
            draw.line(vals,fill=color,width=5 if i==0 else 3)
    image.save(folder/'easing.png')
    image.resize((730,460)).save(folder/'easing-small.png')
    (folder/'easing.json').write_text(json.dumps(output,indent=2))
    for key,r in output[name].items():print(key,r['PIP'])
if __name__=='__main__':evaluate(sys.argv[1])
