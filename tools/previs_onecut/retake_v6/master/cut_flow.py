"""撮り直しの入りと抜けで、動きを除いた2コマの差と同位置の前作との差を保存する。"""
from timeline import *
from gates import book
from flow_residual import residual
import numpy as np
from finder import contact


def show(folder,s,f,a,b,tag):
    result=residual(a,b)
    out=folder/f'{s}-{f}-{tag}.png'
    # Yの符号は独立して保持、画像の色はRGB残差4〜48を濃紺〜黄で可視化。
    gain=np.clip((result['color']-4.)*255./44.,0.,255.).astype('uint8')
    error=cv2.applyColorMap(gain,cv2.COLORMAP_INFERNO)
    error[~result['visible']]=[64,64,64]
    assert cv2.imwrite(str(out),error)
    return out,result['summary']


def audit(stage,index=None):
    root=book(stage,index)if index else OUT/'scene02'/stage
    folder=root/'flow'
    folder.mkdir(parents=True,exist_ok=True)
    cuts=[(2,370),(2,705),(2,721),(4,16),(4,546),(5,16)]if index else [(2,370),(2,705)]
    if not index:
        cuts=[(s,f)for s,f in cuts if (root/f'frames/{371 if f==370 else f:04}.png').is_file()]
        assert cuts,root
    summary=[]
    for s,f in cuts:
        panel=[]
        def sample(k):
            original=old(s,k)
            if index: return root/f'plates/{number(s,k):04}.png'
            file=root/f'frames/{k:04}.png'
            return file if file.is_file()else original
        def decode(file):
            raw=get(file)
            if stage=='B' or (not index and draft):
                return cv2.resize(raw,(854,480),interpolation=cv2.INTER_AREA)
            return raw
        draft=not index and get(root/f'frames/{371 if f==370 else f:04}.png').shape[0]==480
        for k in range(f-1,f+2):
            pa,pb=sample(k),sample(k+1)
            a,b=map(decode,(pa,pb))
            aa,bb=map(decode,(old(s,k),old(s,k+1)))
            before,old_stats=show(folder,s,k,aa,bb,'old')
            after,stats=show(folder,s,k,a,b,'new')
            ratio=stats['color_top5_mean']/max(old_stats['color_top5_mean'],1e-6)
            same=abs(b.astype(np.float32)-bb).mean(axis=2)
            rec=dict(s=s,cut=f,k=k,previous=old_stats,current=stats,ratio=ratio,
                     change_mean=float(same.mean()),change_over12=float(np.mean(same>12.)),
                     sources=[pa,pb],digests=[sha(p)for p in (pa,pb,after,before)])
            summary.append(rec)
            panel.extend([(f'S{s} F{k}',pa),(f'S{s} F{k+1}',pb),
                          (f'v5 P95+ {old_stats["color_top5_mean"]:.2f}',before),
                          (f'v6 P95+ {stats["color_top5_mean"]:.2f}  x{ratio:.2f}',after)])
            if k==f:print(f'S{s} F{k} x{ratio:.2f} matched {stats["visible_ratio"]:.1%}')
        contact(folder/f'{s}-{f}.jpg',panel,4,390)
    dump(folder/'results.json',summary)


if __name__=='__main__':
    cv2.setNumThreads(2)
    audit(*sys.argv[1:])
