"""承認した静止の撮影器を使い、全フレームの最終評価済み変換を記録。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base05 import *
from approve05 import STILL,MEASURE,LAB
def run(folder,mode,spec):
    sys.path.insert(0,str(SRC))
    import bpy,numpy as np,shoot05 as camera
    from post05 import evaluated
    assert Path(camera.__file__).parent==SRC
    shot=camera.rig(bpy.context.scene,folder,mode)
    assert shot.preview and folder.name=='preview01'
    rd=shot.sc.render
    assert (rd.resolution_x,rd.resolution_y)==(854,480)
    assert abs(rd.pixel_aspect_x/rd.pixel_aspect_y-1280/1281)<1.e-6
    for key,allowed in [('settings',{'resolution','pixel','preview','atmosphere'}),('entrance',{'basis'}),('registration',{'entrance'})]:
        a,b=[read(root/f'{key}.json')for root in (folder,STILL)]
        assert a.keys()==b.keys()and {k for k in a if a[k]!=b[k]}==allowed
    assert sha(folder/'entrance.json')==read(folder/'registration.json')['entrance']
    assert sha(folder/'settings.json')==read(folder/'entrance.json')['basis']
    for key in ('keys','approach','track','incoming'):
        assert sha(folder/f'{key}.json')==sha(STILL/f'{key}.json'),key
    original=read(STILL/f'{mode}_source.json')
    assert original['scripts']==shot.scripts
    if mode=='entry':
        assert original['order']==sha(STILL/'registration.json') and shot.order_launch==sha(folder/'registration.json')
    else:assert original['order']==shot.order_launch
    assert original['inputs']==shot.input
    approved=sha(folder/'approved.json')
    def refresh(driver,path,row):
        flow=evaluated(driver) if mode=='launch'else {}
        f=row['frame']
        if f>=247:
            state=read(LAB/f'survey_b/{f:04}.json')['state']
            check={o['name']:camera.array_hash(np.array(o['matrix'],'f'))for o in state['components']if o['visible']}
            assert all(flow.get(k)==v for k,v in check.items()),f
        return dict(approved=approved,evaluated=flow,exposure_clock=(2051+f)/30)
    original_update=camera.update
    def render_state(driver,group,f):
        row=original_update(driver,group,f)
        assert row['samples']==(16 if mode=='entry'else 14)
        row.update(refresh(driver,None,row))
        return row
    camera.update=render_state
    camera.shoot(shot,folder,spec)
def launch():
    import launch04,fcntl
    folder=HERE/'preview01'
    assert not (folder/'movie.json').exists()
    assert sha(LAND)==read(folder/'approved.json')['land']
    assert sha(Path(__file__))==read(folder/'approved.json')['scripts']['reel05.py']
    specs=dict(entry=('entry','frames:0..16'),launch=('launch','frames:17..263'),
        restart_a=('entry','frames:0,1,16;restart:16,0'),restart_b=('launch','frames:17,235,263;restart:263,261,241,235,151,144,123,84,45,17'))
    with (HERE/'render.lock').open('a')as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        launch04.LOCAL=SRC
        for task in sys.argv[1:]:launch04.work('reel05',LAND,folder,specs[task])
if __name__=='__main__':
    if '--' in sys.argv:
        i=sys.argv.index('--')
        run(Path(sys.argv[i+1]),*sys.argv[i+2:i+4])
    else:launch()

