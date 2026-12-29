"""再表示直後の補助メモと撮影直前の評価済み依存グラフを分けて比較する。"""
from shoot05 import *
def evaluated(shot):
    graph=shot.dawn.depsgraph
    return {o.name:array_hash(np.asarray(o.evaluated_get(graph).matrix_world))
            for o in shot.eclipse.upper if not o.hide_render}
def probe(shot,folder):
    rows={}
    for group,keys in [('main',[235,*range(245,264)]),('jump',[235,261,263]),('backward',[263,261,235])]:
        out=[]
        for f in keys:
            rec=update(shot,'frames',f)
            # updateの最終段witness内で camera_trace.sample がframe_setを実施。
            active=evaluated(shot)
            shot.sc.frame_set(f)
            shot.dawn.update()
            check=evaluated(shot)
            before=rec['vfx']['flow']
            a=dict(f=f,pre=before,evaluated=active,repeat=check,
                  moved=[k for k,v in before.items() if active.get(k)!=v],changed_on_second_set=active!=check)
            if f>=247:
                surface=read(HERE/f'layer01/survey_b/{f:04}.json')['state']
                world={r['name']:array_hash(np.asarray(r['matrix'],'f'))for r in surface['components'] if r['visible']}
                a['transfer']={k:active.get(k)==v for k,v in world.items()}
            out.append(a)
            print('STEP graph',group,f,a['moved'],flush=True)
        rows[group]=out
    dump(folder/'post_visibility.json',dict(orders=rows,proof=sha(Path(__file__))))
    assert all(not r['changed_on_second_set']for seq in rows.values()for r in seq)
    for key in ('jump','backward'):
        for r in rows[key]:
            q=next(t for t in rows['main'] if t['f']==r['f'])
            assert r['evaluated']==q['evaluated']
