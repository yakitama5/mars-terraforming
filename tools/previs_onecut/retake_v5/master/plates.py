"""撮影済みの同一露光を一度だけ使う。入力の証跡は撮影したテイクに残す。"""
from clockwork import *
import numpy as np
import os

MOON=VAULT/'scene06'
BASE_ARC=MOON/'native03'
ORBIT=MOON/'native04'
REDESIGN={'05':'crescent','06':'sweep','07':'canopy','08':'left_arc','09':'atrium'}


def ranges(number):
    if number=='03':return []
    first=[(BASE_ARC,ORBIT,166,266,[(165,BASE_ARC),(270,BASE_ARC)],'reframe')]
    if number=='04':return first
    if number=='09':return first+[(ORBIT,MOON/f'native{number}',101,344,[(100,BASE_ARC),(345,BASE_ARC)],REDESIGN[number])]
    end=236 if number=='08' else 218
    witness=241 if end==236 else 219
    return first+[(ORBIT,MOON/f'native{number}',101,end,[(100,BASE_ARC),(witness,ORBIT)],REDESIGN[number])]


def cameras(number):
    return [BASE_ARC]+[r[1] for r in ranges(number)]


def exposed(number,f):
    """変更部分の両端は共通キーを使うが、露光の半分が新曲線のため旧原画を除外。"""
    take=BASE_ARC
    for prev,dest,left,right,_,_ in ranges(number):
        if left<=f<=right:take=dest
    src=take/f'frames/{f:04}.png'
    if src.with_suffix('.json').is_file():return src
    return MOON/f'native{number}/frames/{f:04}.png'


def compare_arms(earlier,later,start,end,witness,prop):
    from panels import picture,cv2
    a,b=[read(d/'camera.json')for d in (earlier,later)]
    sans=lambda d,keys:{k:v for k,v in d.items()if k not in keys}
    assert sans(a,['sources','handles'])==sans(b,['sources','handles'])
    assert a['handles']==sha(earlier/'handles.json') and b['handles']==sha(later/'handles.json')
    one,two=[read(d/'handles.json')for d in (earlier,later)]
    assert sans(one,['unchanged'])==sans(two,['unchanged'])
    assert one['unchanged']!=two['unchanged']
    assert a['sources'].items()<=b['sources'].items()
    assert b['sources'][f'retake_v5/scene06/{prop}.py']==sha(SRC/f'scene06/{prop}.py')
    for key in ('fixed','contact','track'):
        assert read(earlier/(key+'.json'))==read(later/(key+'.json'))
    m,n=[np.array(read(d/'orbit.json')['actual']['rows'])for d in (earlier,later)]
    sy=(m[:,0]<=start)|(m[:,0]>=end)
    assert np.array_equal(m[sy],n[sy]) and not np.array_equal(m[~sy],n[~sy])
    controls=[]
    for f,control in witness:
        a,b=[read(d/f'frames/{f:04}.json')for d in (control,later)]
        assert a['camera']==b['camera'] and a['body']==b['body'] and a['optics']==b['optics']
        x,y=[picture(d/f'frames/{f:04}.png')for d in (control,later)]
        delta=cv2.absdiff(x,y)
        assert delta.max()<=1 and delta.mean()<.02
        controls.append(dict(frame=f,origin=control.name,match=a['sha256']==b['sha256'],png=[a['sha256'],b['sha256']],
            max_rgb=int(delta.max()),mae=float(delta.mean())))
    return dict(earlier=earlier.name,later=later.name,unchanged=int(sy.sum()),changed=int((~sy).sum()),
                controls=controls,interval=[start,end])


def moon_view(number,folder):
    """カメラの実評価と両端の対照画像で再使用範囲を確認した上で、閲覧用の参照だけを束ねる。"""
    home=MOON/f'native{number}'
    if number=='03':return home
    verified=[compare_arms(*r)for r in ranges(number)]
    dst=folder/'plates'
    dst.mkdir(parents=True,exist_ok=True)
    def bind(name,origin):
        dest=dst/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        if not dest.is_symlink():dest.symlink_to(os.path.relpath(origin,dest.parent))
        assert dest.resolve()==origin
    for fn in ['camera','fixed','contact','orbit','handles','track']:
        bind(fn+'.json',home/(fn+'.json'))
    count={}
    for take in cameras(number):
        scripts(6,take.name)
        for src in sorted(take.glob('*/*.png')):
            name=src.relative_to(take)
            f=int(src.stem)
            main=name.parts[0]=='frames'
            if main and src!=exposed(number,f):continue
            if not main:
                dust=name.parts[0]=='nodust'
                target=exposed(number,f).parents[1] if dust else BASE_ARC
                if take!=target:continue
            info=read(src.with_suffix('.json'))
            assert info['identity']==sha(take/'camera.json') and info['sha256']==sha(src)
            bind(name,src)
            bind(name.with_suffix('.json'),src.with_suffix('.json'))
            count[take.name]=count.get(take.name,0)+1
    save(folder/'camera_split.json',dict(sources=count,checks=verified))
    return dst


def additional(number):
    old=book('A','01')/'06/plates/frames'
    files={int(s.stem) for s in old.glob('*.png')}
    files.update(range(130,197))
    files.update([100,101,104,109,116,120,121,123,127,198,199,200,201,202,219])
    return sorted(f for f in files if 100<=f<=219)


def book(phase,index):
    assert phase in ('A','B','C','D','E') and 1<=int(index)<=50 and f'{int(index):02}'==index
    return VAULT/phase/index


def missing(folder,scene,span):
    ret=[]
    for f in span:
        src=folder/f'frames/{f:04}.png'
        if src.exists() and src.with_suffix('.json').exists():
            assert read(src.with_suffix('.json'))['sha256']==sha(src)
        else:ret.append(f)
    return ret


def intervals(seq):
    out=[]
    for f in sorted(set(seq)):
        if not out or out[-1][-1]!=f-1:out.append([f])
        else:out[-1].append(f)
    return ','.join(str(run[0])if len(run)==1 else f'{run[0]}..{run[-1]}'for run in out)


def scripts(scene,take):
    folder=VAULT/f'scene{scene:02}'/take
    if scene==2:
        settings=read(folder/'settings.json')
        assert all(sha(SRC/'scene02'/fn)==h for fn,h in settings['scripts'].items())
        assert settings['source']==sha(OLD/'scene02/motion01/stage.blend')
        assert settings['shutter']==.5
    elif scene==4:
        settings=read(folder/'settings.json')
        arc=read(folder/'arc.json')
        assert arc['script']==sha(SRC/'scene04/expose.py') and arc['timing']==sha(SRC/'scene04/timing04.py')
        assert settings['shutter']==.5 and settings['center']=='CENTER'
    else:
        settings=read(folder/'camera.json')
        assert settings['shutter']==[True,.5,'CENTER']
        assert all(sha(BASE/k)==h for k,h in settings['sources'].items())
    assert settings['blender']=='5.3.1' and settings['device']=='GPU' and settings['oidn_gpu']
    assert settings.get('denoiser',settings.get('denoise'))=='OPENIMAGEDENOISE' and settings['fps']==30
    return settings


def todo(scene,stage,number='09',preview='preview01'):
    assert scene in (4,6) and stage in ('B','C')
    home=VAULT/f'scene{scene:02}'
    native='native01' if scene==4 else 'native'+number
    required=[f for f in range(1,LENGTHS[scene-1]+1) if reshoot(scene,f)]
    shots=[native] if scene==4 else [p.name for p in cameras(number)]
    for take in shots:scripts(scene,take)
    # 同じ区間に720pの縮小と480pの実露光を混ぜると紙面の線や砂の密度が変動する。
    if stage=='B':
        if (home/preview/'frames').is_dir():scripts(scene,preview)
        return missing(home/preview,scene,required)
    assert stage=='C'
    if scene==4:required=missing(home/native,scene,required)
    else:
        unsaved=[]
        for f in required:
            path=exposed(number,f)
            if path.with_suffix('.json').is_file():
                assert sha(path)==read(path.with_suffix('.json'))['sha256']
            else:unsaved.append(f)
        required=unsaved
    return required


if __name__=='__main__':
    frames=todo(int(sys.argv[1]),*sys.argv[2:])
    print(len(frames),intervals(frames))
