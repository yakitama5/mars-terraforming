"""本番の移動光路を新規の検査シーンに復元するための契約。月面演技や次のカメラは作らない。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from final05 import *
def verify_master(take=TAKE,approved=True):
    h=read(take/'handoff.json')
    if approved:
        review=read(SRC/'review.json')['finals'][-1]
        assert review['take']==take.name and review['verdict']=='PASS' and review['cuts']==['PASS']*4
        assert sha(take/'handoff.json') in (list(review.values())+list(review.get('evidence',{}).values()))
    assert h['mp4_sha256']==sha(take/h['mp4']) and h['end_png_sha256']==sha(take/'frames/0263.png')
    assert h['decoded_end_sha256']==sha(take/'decoded/0262.png') and h['global_last_index']==2314
    for k,v in {**h['inputs'],**h['trajectory']}.items():assert sha(BASE/k)==v,k
    assert h['actual_one_sided']['left']==h['actual_one_sided']['right']==h['actual']
    assert not any(h['actual_delta'].values()) and h['lunar']['max_mm']==h['lunar']['max_px']==0
    assert h['smoke']['camera']==h['terminal'] and h['terminal']['global_time_s']==h['lunar']['camera']['global_time_s']
    return h
def restore_guard(sc,folder,h):
    # layer05.restore は既定の1280×720で投影を照合する。縮小する場合も照合の後にだけ設定を変える。
    import layer05
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    cam,terminal=layer05.restore(sc,folder)
    assert read(folder/'guard.json')['rates']==h['actual_one_sided']
    assert sha(folder/'guard.json')==h['smoke']['guard_sha256']
    return cam,terminal
def front(sc,h):
    from types import SimpleNamespace
    import backlight,look
    if sc.compositing_node_group is None:look.optics(sc)
    assert any(n.type=="GLARE" for n in sc.compositing_node_group.nodes)
    ash=backlight.Veil(sc,offset=360)
    assert not ash.root.parent
    ash.root.location=h['terminal']['position_m']
    ash.root.rotation_quaternion=h['terminal']['rotation_quaternion_wxyz']
    sc.view_layers[0].update()
    return SimpleNamespace(ash=ash)
def step(sc,holder,t):
    from layer05 import shifted
    sc.frame_set(math.floor(t),subframe=t%1)
    info=shifted(holder,t)
    sc.view_layers[0].update()
    assert info['t']==t
    return info
def grain(t,width,height):
    from smoke05 import grain as field
    assert t==int(t)
    return field(2315+int(t),width,height)
def combine(F,T,L):
    import numpy as np
    assert F.shape==T.shape==L.shape and F.shape[-1]==3
    assert all(np.isfinite(a).all()for a in [F,T,L])
    assert T.min()>=0. and T.max()<=1.
    return F+T*L
