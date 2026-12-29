"""右前腕の中心を通る縦断面と、肘から51mmの直交断面を同じ縮尺で比較。"""
from sections import np,ROOT,OLD,json,regions,section
from PIL import Image,ImageDraw
import sys

def slice_mesh(p,t,index,level):
    tri=p[t]
    low=tri[:,:,index].min(1)
    high=tri[:,:,index].max(1)
    a=tri[(low<level)&(high>=level)]
    b=np.roll(a,1,axis=1)
    cross=(a[:,:,index]<level)!=(b[:,:,index]<level)
    a,b=a[cross],b[cross]
    u=(level-a[:,index])/(b[:,index]-a[:,index])
    pts=a+(b-a)*u[:,None]
    return np.delete(pts,index,1).reshape(-1,2,2)
def board(take):
    folder=ROOT/take
    frames=[190,230,270,290,307,326,350]
    after={r['f']:r for r in json.loads((folder/'report.json').read_text())}
    before={r['f']:r for r in map(json.loads,(OLD/'complete.jsonl').open())if r['f'] in frames}
    labels=np.load(OLD/'topology.npz')['labels']
    canvas=Image.new('RGB',(1660,len(frames)*378+94),'#101923')
    draw=ImageDraw.Draw(canvas)
    draw.text((20,15),'RIGHT ARM    /   longitudinal section through elbow   +   transverse section at 51 mm     /     grid = 20 mm',font_size=19)
    colors=['#ffc68f','#b7cbd7','#3cf4ce']
    for i,(k,c) in enumerate(zip(['Skin','Original sleeve','Turnback'],colors)):
        draw.text((20+240*i,52),k,fill=c,font_size=17)
    masks=None
    for j,f in enumerate(frames):
        for i,(table,source,caption)in enumerate([(before,OLD/'mesh','v5'),(after,folder,take)]):
            file=source/f'{32*f:07}.npz'
            if not file.exists()or f not in table:continue
            data=np.load(file)
            tri=data['tri']
            if masks is None:masks=regions(labels,tri)
            e,w,s=np.array([table[f]['arms'][k][0]for k in ['R_Forearm','R_Hand','R_Upperarm']])
            x,y=18+820*i,94+378*j
            draw.text((x,y),f'F{f}     {caption}',font_size=17)
            chunks=[(data['xyz'],tri[mask[tri[:,0]]])for mask in masks]
            if 'band' in data:chunks.append((data['band'],data['band_tri']))
            for k,(index,level)in enumerate([(2,.0),(0,51.)]):
                panel=Image.new('RGB',(412,322),'#172433')
                ink=ImageDraw.Draw(panel)
                offset=np.array([139 if k==0 else 207,161])
                for axis in range(2):
                    for g in range(-6,8):
                        a=offset[axis]+40*g
                        pt=(a,0,a,321)if axis==0 else(0,a,411,a)
                        ink.line(pt,fill='#405164'if g else '#8092a5')
                if not k:ink.line([241,0,241,322],fill='#708780')
                for (p,t),color in zip(chunks,colors):
                    q=np.array(section(p,e,w,s)).T
                    for a,b in slice_mesh(q,t,index,level)*[2,-2]+offset:
                        ink.line([tuple(a),tuple(b)],fill=color,width=2)
                canvas.paste(panel,(x+k*410,y+30))
    canvas.save(folder/'elbow.png')
if __name__=='__main__':board(sys.argv[1])
