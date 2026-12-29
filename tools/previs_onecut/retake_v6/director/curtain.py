"""発射塔の最上部を通過した後、煙が目の前を横切るときの透過と光源を検査。"""
from launch import *
from window import deliver
from preview import dub

def run(version):
    assert version.isidentifier() and version.startswith('curtain')
    root=HOME/version
    make(root)
    more=np.load(OUT/'tripo26/manifolds.npy',mmap_mode='r')
    r=[]
    obs=[]
    old=OUT/'plume27/high1'
    checks=[BANK/'final.log',SRC/'opacity36/extract.py',SRC/'opacity36/run.py',
            SRC/'plume27/transport.cpp',SRC/'plume27/volume.py',SRC/'plume27/screen_radiance.py',
            Path(__file__),SRC/'director/launch.py']
    checks+=optical_files()+[SRC/'plume27/mantle.py']
    overlap=[np.load(p/'0730.npy',allow_pickle=False)for p in (BANK,EXTEND)]
    assert np.max(abs(overlap[0]-overlap[1]))<.0001
    for a in range(513,LIMIT+1):
        f=a+cut.SHIFT
        g=number(5,f)
        before,start,picture,stamp,stats=process(None,None,a,True,True,more)
        assert stamp['prior_G']==g and stamp['screen_G']==cut.frame(5,a)
        row=dict(**stamp,transport=stats,original=sha(before))
        key=f'{g:04}.png'
        link(before,root/'before'/key)
        # 以前の試験で見た塔頂通過も保存。露光の比較自体は同じ実写時刻のC原板と行う。
        first=old/f'{a:04}.png'
        if first.exists():
            raw=get(first)
            row['previous']=dict(file=first,sha=sha(first),difference=float(cv2.absdiff(raw,picture).mean()))
        if f>=CURTAIN:
            path=bank(f)/f'{f:04}.npy'
            rec=read(path.with_suffix('.json'))
            assert rec['sha256']==sha(path)
            assert rec['input']['record']==sha(ANCHOR/f'frames/{f:04}.json')
            checks.extend((path,path.with_suffix('.json')))
            row['mask']=rec['stats']
        write(root/'after'/key,picture)
        row.update(source=sha(root/'after'/key),mean_change=float(cv2.absdiff(picture,start).mean()))
        if a in {519,525,534,539,543,544,545,546,549,552,553}or f>=CURTAIN:
            obs.append(pair(root,start,picture,row,f))
        r.append(row)
    assert r[-1]['mean_change']==0.
    record(root,r,obs,scene=5,take=ANCHOR.name,base='C',source=source(checks),clock=sha(HOME/'times.json'))
    first,last=513,603
    def screen(g,side):
        f=g-HEAD[4]+cut.SHIFT
        key=f'{number(5,f):04}.png'
        return get(root/side/key if f<=LIMIT+cut.SHIFT else FIRST/'plates'/key)
    t=lambda a:cut.frame(5,a)
    deliver(version,5,screen,t(first),t(last),[t(a)for a in (544,554,559,570,578,LIMIT)],clock='screen')
    table=[]
    for name in ['after','both']:
        movie=root/f'{name}_480p30.mp4'
        table.append(dub(movie,movie.with_name(f'{name}_480p30_sfx.mp4'),t(first)-1,last-first+1))
    dump(root/'sound.json',table)

if __name__=='__main__':run(*sys.argv[1:])
