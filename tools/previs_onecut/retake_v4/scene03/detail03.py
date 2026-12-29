"""入口の実原画・投げ手の右手・稜線と海面の遮蔽判定。"""
from sheets03 import *
from lab import plot
from retreat03 import tangent

def extract(take):
    qa=take/'qa'
    rows={r['f']:r for r in read(BANK/'contacts.json')['rows']}
    sides=[]
    for i,k in enumerate('ABC'):
        items=[]
        for f in [0,1,2,3,4,5,6,10,15,22,34,55]:
            c=T[f]
            q=rows[f]['crew'][i]
            matrix=np.asarray(c['camera_world'])
            point=(np.array(q['hand'])-matrix[:3,3])@matrix[:3,:3]
            hand=[640,360]+np.array([1,-1])*(1280/36*c['lens_mm'])*point[:2]/-point[2]
            im=crop(photo(take,f),hand,100,68)
            items.append((f'F{f}    x{round(hand[0])}   y{round(hand[1])}',im))
            sides.append(dict(f=f,actor=k,hand=hand.tolist(),held=q['held'],drift_mm=q['locked_shift_mm'],intersections=q['intersections']))
        tile(qa/f'hand_{k}.png',k+'右手　'+('投げた後の振り'if i==1 else '槍の保持')+'　手の骨位置を中心に4倍　遮蔽は実画のまま',items,4,400,272)
    dump(qa/'hands.json',sides)
    a=Image.open(PAST/'frames/0756.png').convert('RGB')
    b=photo(take,0)
    diff=Image.fromarray(np.clip(abs(np.asarray(a,int)-np.asarray(b,int))*16,0,255).astype('uint8'))
    tile(qa/'entry.png','G1116　旧終端と新F0の同時刻　差16倍とF1',list(zip(('Scene 2  F756','Scene 3  F0','difference x16','Scene 3  F1'),[a,b,diff,photo(take,1)])),2,800,450)
    for index in (0,1):
        seq=[]
        for f in range(15):
            n=f+1 if index else f-14
            if not index:
                im=Image.open(PAST/f'frames/{n+756:04}.png')
                label=f'S2   F{n+756}'
            else:
                im=photo(take,n)
                label=f'S3   F{n}'
            seq.append((label+f'    G{1116+n}',im))
        tile(qa/f'boundary_{index+1}.png','境界前後の本編時刻　前半は直前の本番、後半は静止原画　F0は入れない',seq,3,512,288)
    frames=[]
    for p in sorted((take/'frames').glob('*.json')):
        f=int(p.stem)
        if f<45:continue
        h,v=tangent(read(p))
        frames.append(dict(f=f,edges=[*h,*v],diameter=h[1]-h[0]))
    peak=max(frames,key=lambda q:q['diameter'])
    cluster=[q['f'] for q in frames if q['diameter']>=peak['diameter']*.99]
    assert len(cluster)<=6 and peak['f']==124
    selected=next(q for q in frames if q['f']==55)
    feet=[T[55]['cast'][i][j][1]for i in 'ABC'for j in 'LR']
    assert max(feet)<.95*720 and selected['edges'][2]>.05*720
    results=read(qa/'differences.json')
    times={}
    for g,name,order in [('no_ground','ridge',-1),('no_sea','ocean',1)]:
        table=[r for r in results if r['group']==g]
        samples=sorted([r['frame']for r in table if r['bottom_over5']>=32])
        times[name]=samples[0 if order==1 else -1]
        items=[]
        for row in sorted(table,key=lambda r:r['frame']):
            f=row['frame']
            a,b=[photo(take,f,group).crop((0,680,1280,720))for group in ('frames',g)]
            d=Image.fromarray(np.clip(abs(np.asarray(a,int)-np.asarray(b,int))*8,0,255).astype('uint8'))
            items.extend([(f'F{f}    original',a),(f'F{f}    difference x8   Y>5   bottom 32 rows    {row["bottom_over5"]} px',d)])
        tile(qa/f'{name}.png','同時刻のセットありと、外した画像との差　画面下40px等倍',items,1,1280,40)
    report=dict(first_last=times,peak=peak,after_ground=124-times['ridge'],within_one_percent=cluster,moon=frames,feet_f55=feet)
    dump(qa/'tangent.json',report)
    print('VISIBLE',times,peak,cluster,max(feet),selected)

if __name__=='__main__':extract(CACHE/sys.argv[1])
