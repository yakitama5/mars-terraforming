"""開いたゲートごとに未撮影のコマだけの撮影引数を返す。実行は serial.py から。"""
from printing import *
from plates import intervals,todo


def pending(stage,scene):
    before(stage)
    assert stage in ('B','C') and scene in (1,4,6)
    if scene==1:
        take=SKY[2]
        folder=VAULT/'scene01'/take
        config=read(folder/'settings.json')
        assert config['limit']=='8192' and config['samples']==96
        assert all(sha(BASE/path)==v for path,v in config['scripts'].items())
        first=[]
        for f in range(1,SKY_END+1):
            if not (folder/f'frames/{f:04}.json').exists():first.append(f)
        if first:return ['entry',take,'native','frames:'+intervals(first),'stars']
        return []
    take=PROXY[scene] if stage=='B' else ('native'+S6 if scene==6 else S4)
    frames=todo(scene,stage,S6,PROXY[scene])
    if not frames:return []
    args=[f'scene{scene:02}',take,'proxy' if stage=='B'else 'native','frames:'+intervals(frames)]
    if scene==6:args.append({'03':'base','04':'orbit','05':'circle','06':'passage','07':'skyline','08':'parallax','09':'crescendo'}[S6])
    return args


if __name__=='__main__':print(json.dumps(pending(sys.argv[1],int(sys.argv[2]))))
