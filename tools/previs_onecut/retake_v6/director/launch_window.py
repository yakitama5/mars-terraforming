"""発射台のカメラ時刻を合わせ、初回の原板と、光学処理まで済んだ新版を見比べる。"""
import cut
from director.launch import *
from window import deliver
from frame_plan import frame_plan
from preview import dub

def plan():
    k=HEAD[4]
    rows=frame_plan(FIRST_NEW,LIMIT,30,cut.LENGTHS[4],k,cut.camera)
    assert rows[0][:2]==(21,1954) and rows[-1][1]==cut.BOUNDARIES[5]
    assert all(a+k==g==cut.frame(5,a) and 1<=z<=747 for a,g,z in rows)
    return {g:(a,z)for a,g,z in rows}

def run(version):
    assert version.startswith('plume')and version.isidentifier()
    folder=HOME/version
    light=read(folder/'light.json')
    assert light['mode']=='full' and light['scene']==5 and light['clock']==sha(HOME/'times.json')
    records={r['screen_G']:r for r in light['captures']}
    rows=plan()
    start,end=min(rows),max(rows)
    t=lambda a:cut.frame(5,a)
    assert sorted(records)==list(range(t(FIRST_NEW),t(LIMIT)+1))
    images={}
    for g,(a,k) in rows.items():
        path,raw=reference(k)
        assert number(5,k)==raw['G']
        images[g,'before']=path
        if g in records:
            r=records[g]
            assert r['prior_G']==raw['G'] and r['screen_frame']==a
            used=folder/f"after/{r['G']:04}.png"
            assert r['G']==g+cut.SHIFT and r['source']==sha(used)
            images[g,'after']=used
        else:
            assert k==a+(cut.SHIFT if a>LIMIT else 0)
            images[g,'after']=path
    def screen(g,side):
        return get(images[g,side])
    points=[51,72,75,120,201,221,458,482,544,554,578,LIMIT]
    deliver(version,5,screen,start,end,list(map(t,points)),clock=sha(HOME/'times.json'),
            matched=list(rows.items()),plan=sha(SRC/'director/frame_plan.py'),mode='screen')
    clips=read(folder/'joins.json')['clips']
    table=[]
    for clip in clips:
        if clip['name']=='before':continue
        movie=BASE/clip['file']
        assert sha(movie)==clip['sha256']
        table.append(dub(movie,movie.with_name(clip['name']+'_480p30_sfx.mp4'),start-1,end-start+1))
    dump(folder/'sound.json',table)
    print('旋回から煙幕まで',len(rows),start,end,table[0]['sample'])

if __name__=='__main__':
    if len(sys.argv)==1: print(len(plan()))
    else:run(sys.argv[1])
