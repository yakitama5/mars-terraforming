"""終端補修。露光範囲と評価データが変わらないScene 2原画だけを出所つきで引き継ぐ。"""
import json
import shutil
import sys
import numpy as np

from encode import digest
from pickup import logs
from run import OUT, HERE
from rail import verify


BASE_RENDERER='3ff8ad22aeb8d5c2596716b35b16bc24770a10d44b04bfd9f5887457783dd22d'


def read(path):
    return json.loads(path.read_text())


def check_settings(src,dst):
    before,after=[read(p/'settings.json') for p in (src,dst)]
    a,b=[cfg.pop('scripts') for cfg in (before,after)]
    if before!=after or before['mode'] not in ('keys','preview') or before['shutter']!=.5:
        raise ValueError('異なる撮影条件')
    if a.pop('render.py')!=BASE_RENDERER or b.pop('render.py')!=digest(HERE/'render.py'):
        raise ValueError('旧版または現行レンダラのSHAが不一致')
    if b.pop('rail.py')!=digest(HERE/'rail.py') or a!=b:
        raise ValueError('変更はカメラ補正のみに限る')
    return before['mode']


def compare_track(old,new):
    if len(old)!=len(new):
        raise ValueError('計測時刻の数が異なる')
    same=0
    for a,b in zip(old,new,strict=True):
        if a['frame']<=717.25:
            if a!=b:
                raise ValueError(('補正前の記録が異なる',a['frame'],[k for k in a if a[k]!=b[k]]))
            same+=1
            continue
        # F0718中心の姿勢は丸め誤差まで照合。4分の1刻みの両端のみ外挿による変更を許す。
        if a['frame']==718 and np.max(np.abs(np.subtract(a['camera_world'],b['camera_world'])))>1.e-5:
            raise ValueError('終端カメラ中心が移動している')
        excluded={'camera_world','position_m','rotation_quaternion_wxyz','velocity_world_m_s',
                  'angular_velocity_world_rad_s','pan_deg_s'}
        if a.keys()!=b.keys() or any(a[k]!=b[k] for k in a if k not in excluded):
            raise ValueError(('カメラ以外に差がある',a['frame'],[k for k in a if k not in excluded and a[k]!=b[k]]))
    return same


def copy(src,dst):
    if (src==dst or src.parent!=OUT or dst.parent!=OUT or (dst/'pickup.json').exists()
            or (dst/'motion_metrics.json').exists() or (src/'pickup.json').exists()):
        raise ValueError('原画の出所を確認')
    mode=check_settings(src,dst)
    verify(dst)
    def rows(d):
        return read(d/'camera.json')['rows']+read(d/'subframes.json')
    n=compare_track(rows(src),rows(dst))
    if n<1010:
        raise ValueError(n)
    for file in ('column_check','soil_contacts','acting_samples'):
        if digest(src/(file+'.json'))!=digest(dst/(file+'.json')):
            raise ValueError(file)
    files=sorted(src.glob('0???.png'))
    if mode=='preview' and [int(x.stem) for x in files]!=list(range(1,719,2)):
        raise ValueError('試写が欠けている')
    new=sorted(dst.glob('0???.png'))
    existing={int(p.stem) for p in new}
    if 717 not in existing or (mode=='keys' and 718 not in existing):
        raise ValueError('終端の再撮影が必要')
    logs(src,files)
    logs(dst,new)
    frozen=[]
    for p in files:
        if int(p.stem) in existing:
            continue
        if int(p.stem)>=717 or digest(p)!=read(p.with_suffix('.json'))['sha256']:
            raise ValueError(p)
        frozen.append(p)
    manifest=dict(origin={p.stem:src.name for p in frozen},source_settings=digest(src/'settings.json'),
        identical_samples=n,rephotographed=sorted(existing),previous=src.name,
        reason='F0717.25の露光終了後のみにカメラ補正。F0717以降を再撮影。F0716以前は各時刻と撮影設定の一致を検査。')
    (dst/'pickup.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    for p in frozen:
        for f in (p,p.with_suffix('.json')):
            shutil.copyfile(f,dst/f.name)
    logs(dst,sorted(dst.glob('0???.png')))
    print('再撮影',len(new),'継続使用',len(frozen),'時刻照合',n)


if __name__=='__main__':
    copy(OUT/sys.argv[1],OUT/sys.argv[2])
