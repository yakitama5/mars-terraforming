"""Scene 2 の原画と復号画を順に検査し、閃光候補と可視範囲の切替時刻を列挙。"""
from score import *
from sheets import image,montage

BLOCKS=[1,250,306,354,551,620,665,723]


def luma(im):
    p=np.asarray(im,dtype='f')
    return p[...,0]*.2126+p[...,1]*.7152+p[...,2]*.0722


def tiles(y):
    # 画素比のわずかな差はバンドの平均値には影響しない。周辺も1タイルとして含める。
    cols=np.array_split(np.arange(y.shape[1]),32)
    rows=np.array_split(np.arange(y.shape[0]),18)
    xx=[a[0] for a in cols]
    yy=[a[0] for a in rows]
    return np.add.reduceat(np.add.reduceat(y,yy,axis=0),xx,axis=1)/np.outer(list(map(len,rows)),list(map(len,cols)))


def spike(left,current,right):
    # 左右の隣接画像より同じ方向に明滅した量のみ。物体の通過でも振れるので検出後に画を確認。
    a=current-left
    b=current-right
    k=np.where(a*b>0,np.sign(a)*np.minimum(abs(a),abs(b)),0)
    return k


def scan(take,start,end,decoded=False):
    folder=take/('decoded'if decoded else'frames')
    out=take/'qa'
    out.mkdir(exist_ok=True)
    result=[]
    last=None
    prior=None
    active=None
    for f in range(start,end+1):
        p=take/'frames'/f'{f:04}.json'
        meta=read(p)
        if not decoded:assert digest(p.with_suffix('.png'))==meta['sha256']
        im=image(folder,f-int(decoded))
        y=luma(im)
        bands=np.array_split(y,3)
        sums=tiles(y)
        names=set(meta['visible'])
        transitions={}if active is None else {'added':sorted(names-active),'removed':sorted(active-names)}
        assert meta['field_block']==max(i for i,v in enumerate(BLOCKS) if v<=f)
        row=dict(f=f,mean=float(y.mean()),bright=float((y>244).mean()),shadow=float((y<16).mean()),
                 bands=[float(x.mean())for x in bands],delta=None if active is None else float(abs(y-last).mean()),
                 block=meta['field_block'],layers=meta['layer_counts'],count=len(names),**transitions)
        if prior is not None:
            a=spike(prior,last,y)
            b=spike(result[-2]['tiles'],result[-1]['tiles'],sums)
            pos=np.unravel_index(np.argmax(abs(b)),b.shape)
            pulse=dict(whole=float(np.max(abs(b.mean()))),tile=float(b[pos]),location=list(map(int,pos)),
                 bright_fraction=float((a>32).mean()),dark_fraction=float((a< -32).mean()),
                 abs_mean=float(abs(a).mean()),same_direction=float(abs(a.mean())))
            result[-1]['pulse']=pulse
        row['tiles']=sums
        result.append(row)
        active=names
        prior,last=last,y
    for r in result:r.pop('tiles')
    return result


def summarize(rows):
    middle=rows[1:-1]
    peaks={}
    for key in ['whole','tile','bright_fraction','dark_fraction','abs_mean','same_direction']:
        best=sorted(middle,key=lambda r:abs(r['pulse'][key]),reverse=True)
        peaks[key]=[[r['f'],r['pulse'][key]]for r in best[:8]]
    peaks['step']=sorted([[r['f'],r['mean']-q['mean']]for q,r in zip(rows,rows[1:])],key=lambda a:abs(a[1]),reverse=True)[:8]
    peaks['cull']=[r['f']for r in middle if r['added'] or r['removed']]
    return peaks


def board(take,rows,decoded,start,end,tag):
    t=np.array([r['f']for r in rows])
    s=[r for r in rows if start<=r['f']<=end]
    t=np.array([r['f']for r in s])
    panels=[
        ('Y 0..255',dict(full=[r['mean']for r in s],**{k:[r['bands'][i]for r in s]for i,k in enumerate(['top','mid','bottom'])})),
        ('step',dict(signed=np.r_[0,np.diff([r['mean']for r in s])],abs=[r['delta'] or 0 for r in s])),
        ('pulse', {k:[abs(r.get('pulse',{}).get(k,0))for r in s]for k in ['whole','same_direction','abs_mean']}),
        ('tile',dict(pulse=[r.get('pulse',{}).get('tile',0)for r in s])),
        ('area %',{k:[100*r.get('pulse',{}).get(k,0)for r in s]for k in ['bright_fraction','dark_fraction']}),
        ('objects',dict(visible=[r['count']for r in s],in_view=[len(r.get('added',[]))for r in s],out=[len(r.get('removed',[]))for r in s])),
        ('tufts',dict(vertices=[sum(r['layers']) for r in s]))]
    title=('復号' if decoded else'原画')+' ／ 輝度と前後から突出した1コマの明滅、樹木・雲・前景・毛の出入り、草株数'
    plot(take/'qa'/f'luma_{tag}.png',title,t,panels,BLOCKS+[249,421,541,551,590,660,694,720,723])


def main(take,start,end,decoded=False):
    name=('decoded' if decoded else'source')+f'_{start}_{end}'
    rows=scan(take,start,end,decoded)
    summary=summarize(rows)
    qa=take/'qa'
    save(qa/f'light_{name}.json',dict(stats=summary,samples=rows))
    print('INTERVAL',start,end,{k:v[:3]for k,v in summary.items()},flush=True)
    if end==756:
        for lo,hi,k in [(1,756,'all'),(208,320,'sky'),(310,530,'grass'),(515,595,'contact'),(590,756,'cast')]:
            board(take,rows,decoded,lo,hi,name+'_'+k)
    else:board(take,rows,decoded,start,end,name)


if __name__=='__main__':main(OUT/sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),'decoded' in sys.argv)
