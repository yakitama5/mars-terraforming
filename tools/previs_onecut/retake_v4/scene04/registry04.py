"""登録順と再起動の対照。同じ標本上限、同じ光学姿勢、強度を保ったままの画像差。"""
from gallery04 import *
def inspect(take):
    baseline=CACHE/'still01'
    uncontrolled=CACHE/'still01b'
    poses={}
    entries=[]
    for f in (115,196,270,585,636):
        info={}
        stages=[('base',baseline,'frames'),('unordered',uncontrolled,'restart'),('reversed',uncontrolled,'cold'),
            ('repeated',uncontrolled,'warm'),('frozen',take,'frames'),('start',take,'restart'),('reverse',take,'reverse')]
        images={}
        reference=None
        for label,folder,group in stages:
            r=read(folder/group/(name(f)+'.json'))
            if reference is None:reference=r
            for k in ('settings','camera','room','sky','launch','channel','sea','lights','samples','grain','bounces','device','oidn_gpu','clamp','framing'):
                assert r[k]==reference[k],(f,label,k)
            images[label]=level(image(folder,f,group))
            info[label]=dict(lamps=list(r['lights']),path=str((folder/group/(name(f)+'.png')).relative_to(CACHE)),sha=r['sha256'])
        compare={}
        for a,b in (('base','unordered'),('unordered','reversed'),('reversed','repeated'),
                    ('base','frozen'),('frozen','start'),('start','reverse'),('frozen','reverse')):
            v=(images[a]-images[b])@np.array([.2126,.7152,.0722])
            result=error(images[a],images[b])
            result.update(bias=float(v.mean()),peak_block=float(np.abs(v.reshape(18,40,32,40).mean(axis=(1,3))).max()),
                          equal_order=info[a]['lamps']==info[b]['lamps'])
            compare[a+'-'+b]=result
            if b in ('frozen','start','reverse'):
                assert result['equal_order']
        poses[f]=dict(metadata=info,measurements=compare)
        entries.append(('F'+str(f)+'   ordered',Image.fromarray(images['frozen'].astype('uint8'))))
        for a,b in [('base','unordered'),('base','frozen'),('frozen','start')]:
            e=compare[a+'-'+b]
            label=f"{a} - {b}    MAE {e['mae']:.4f}"
            entries.append((label,Image.fromarray(np.minimum(255,np.abs(images[a]-images[b])*12).astype('uint8'))))
        print('ORDER',f,{k:round(v['mae'],5)for k,v in compare.items()})
    sheet(take/'qa/order.png','灯具の登録順を固定　左から採用光路、旧順の別起動差、固定後と基準との差、固定後の別起動差　差分は12倍',entries,4,(460,258))
    dump(take/'qa/order.json',poses)
if __name__=='__main__':inspect(CACHE/sys.argv[1])
