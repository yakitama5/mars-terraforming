"""バイザー開口と鏡面第1反射。面の粗さを含む実画の比較とは区別する。"""
from grade06 import *
from shots06 import VIEWS
def report(folder,mirror,group='main'):
    qa=folder/'qa'
    gaze=read(mirror/'gaze.json')
    t=np.array([r['t']for r in gaze])
    vision=np.array([sum(a!=None and b==None for a,b in r['rays'])for r in gaze])
    levels=np.array([r['angle']for r in gaze])
    rows=np.array([r['heading']for r in gaze])
    plot(qa/'gaze.png','頭部正面と地球、胸の向き　開口の左右と中央から地球へ',t,[
        ('unit',{k:rows[:,i]for i,k in enumerate('xyz')}),('deg',{k:[r[k]for r in gaze]for k in ('angle','inclination','upper_angle')}),
        ('rays',dict(through_aperture=vision))],[136,181,212,276,345,360])
    outcomes=dict(minimum=levels.min(),at=t[levels.argmin()],maximum_vision=vision.max(),visible=[r['t'] for r in gaze if any(a!=None and b==None for a,b in r['rays'])],images={})
    colors={'stars':(68,77,118),'soil':(223,197,145),'suit':(240,241,237),'rim':(200,73,107),'LM':(255,156,42),'flag':(59,235,195),'earth':(108,165,255)}
    match={'suit':'suit','soil':'ground','flag':'plain','LM':'nolander','earth':'sky'}
    entries=[]
    for t in VIEWS:
        decomp=read(mirror/f'{t:04}.json')
        assert decomp['glass']==read(folder/group/f'{t:04}.json')['body']['geometry']['Gold visor']
        image0=image(folder,t,group)
        im=image0.copy()
        overlay=ImageDraw.Draw(im)
        fig=np.array([r[:2]for r in decomp['data']])
        x,z=np.round(fig.mean(0)).astype(int)
        box=(int(x-97),int(z-64),int(x+97),int(z+64))
        hit={}
        for kind,n in decomp['counts'].items():
            rec=hit[kind]=dict(rays=n)
            name=match.get(kind)
            diffmap=None
            if name and (folder/name/f'{t:04}.png').exists():
                diffmap=np.abs(y(image0)-y(image(folder,t,name)))
            samples=[];near=[]
            for u,v,k,*_ in decomp['data']:
                if k!=kind:continue
                ink=colors.get(k,(255,61,205))
                overlay.rectangle((u-1,v-1,u+1,v+1),fill=ink)
                i,j=int(round(v)),int(round(u))
                if diffmap is not None:
                    samples.append(diffmap[i,j])
                    near.append(diffmap[max(i-2,0):i+3,max(j-2,0):j+3].max())
            if samples:rec.update(control=name,delta=ranges(np.asarray(samples)),near=ranges(np.asarray(near)))
        entries.extend([(f't{t}  original',image0.crop(box)),('first bounce',im.crop(box))])
        outcomes['images'][t]=dict(box=box,rays=hit,direction_error_deg=decomp['minimum_angle'],source=sha(mirror/f'{t:04}.json'))
    pages(qa,'mirror','金面の鏡面レイ　紺は空、黄土は地面、白は服、赤は縁、緑は旗、青は地球、橙はLM',entries,4,3,(428,283))
    dump(qa/'reflection.json',outcomes)
    print('VERIFIED mirror',outcomes['minimum'],outcomes['at'],outcomes['maximum_vision'])
if __name__=='__main__':report(HOME/sys.argv[1],HOME/sys.argv[2])
