"""既知場の回帰で固定した画素集合と、旧試写式で再抽出した場合を分けて記録。"""
from stock07 import *
def run(folder):
    qa=folder/'qa';w,h=dims(folder)
    v,u=np.ogrid[-1:1:h*1j,-1:1:w*1j]
    fall=1.-.032*(u*u+.78*v*v)**2
    table=[];before=None
    for f in range(-15,561):
        stage=previous(folder)if f<=0 else folder
        t=360+f if f<=0 else f
        field,meta=film(360+f,w,h)
        noise=(field-fall)[::-1][1:-1,1:-1]
        res=dict(f=f,G=2675+f,hash=plane_hash(w,h,field[:,:,None]),horizontal=meta['horizontal'],sigma=meta['sigma'])
        check=read(stage/f'frames/{t:04}.json')
        assert res['hash']==(check['optics']if f<=0 else check['state']['sensor'])['film']['hash']
        if before is not None:res['adjacent']=(noise*before).mean()/noise.std()/before.std()
        before=noise
        for g in ['frames','decoded']:
            pic=get(stage,t,g);high=hp(pic);low=y(pic)[1:-1,1:-1]-high
            ok=(abs(high)<6)&(low>35)&(low<227)
            if g=='frames':mask=ok
            def value(valid):
                x=noise[valid];z=high[valid]
                result=dict(n=len(x))
                if len(x)>64:result['component']=(x*z).mean()/np.mean(x*x)*x.std()
                return result
            res[g]=dict(dynamic=value(ok),fixed=value(mask),hf=high.std())
        for label in ('dynamic','fixed'):
            a=res['frames'][label].get('component');b=res['decoded'][label].get('component')
            if a and b and abs(a)>.03:res[label]=b/a
        table.append(res)
    dump(qa/'sensitivity.json',table)
    for name,u,z in [('joint',-15,65),('key',440,460),('long',1,533)]:
        a=[r for r in table if u<=r['f']<=z]
        plots=[('ratio',{k:[r[k]for r in a]for k in ('fixed','dynamic')}),
               ('coefficient',{k:[r[k]['fixed']['component']for r in a]for k in ('frames','decoded')}),
               ('HF',{k:[r[k]['hf']for r in a]for k in ('frames','decoded')}),
               ('temporal',dict(corr=[r.get('adjacent',0.)for r in a]))]
        plot(qa/f'sensitivity_{name}.png','既知粒子の再抽出と同時刻固定集合｜f0はS6のt360、以降は実復号',np.array([r['f']for r in a]),plots,[0,1,16,60,97,160,301,451,533])
    for f in (0,1,451):print('SENSOR',f,table[15+f]['fixed'],table[15+f]['dynamic'])
if __name__=='__main__':run(CACHE/sys.argv[1])
