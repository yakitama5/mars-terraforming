"""露光中9時点の毛束の有効幅と、毛根から見た毛先の運動。"""
from mane_jprofile import *
def series():
    result=[]
    for f in [612,639,655]:
        npz=np.load(out/f'live{f}.npz')
        p=npz['path']
        ids=npz['active']
        point=p.mean(3)
        initial=npz['roots']
        length=np.linalg.norm(point[:,ids,-1]-initial[:,ids],axis=2)
        lag=np.linalg.norm(np.diff(point[:,ids,-1]-initial[:,ids],axis=0),axis=2)
        root=np.linalg.norm(point[:,:,0]-initial,axis=2)
        old=profile(f,ref,'earFinal')
        widths=np.array([profile(f,out,'live',v) for v in p])
        def blur(v):return np.convolve(np.pad(v,3,mode='edge'),[.04,.1,.2,.32,.2,.1,.04],mode='valid')
        averaged=blur(widths.mean(0))
        row=dict(f=f,root_max_mm=root.max()*1000,tip_step_mm=lag.max()*1000,span_mm=np.percentile(length,[0,50,100]).tolist(),
                 old_sd=blur(old).std(),new_center_sd=blur(widths[4]).std(),new_sd=averaged.std(),average=averaged.tolist(),widths=widths.tolist())
        print(f,'sd',row['old_sd'],row['new_sd'],np.round(averaged,1))
        result.append(row)
    (out/'exposure.json').write_text(json.dumps(result,default=lambda x:x.item()))
if __name__=='__main__':series()
