"""月の輪郭と海の反射を復号した画素で測る。月本体以外の平均、銀片と暗部を別々に記録。"""
import sys
import json
from pathlib import Path
import subprocess
import numpy as np
from encode import command,OUT,digest


def distribution(v):
    if len(v)==0:
        return None
    return [round(float(q),4) for q in (np.mean(v),*np.quantile(v,[.01,.1,.5,.9,.99,.999]),np.std(v))]


def coat_meter(root,config):
    """リグで測った背と前脚に測光枠を追従。重なる草と影を含むので合否は画像で照合する。"""
    paths=[(Path(p),h) for p,h in config['dependencies'].items() if p.endswith('/limbs.json')]
    (path,expected),=paths
    source=OUT/path.parent.name/path.name
    if digest(source)!=expected:
        raise ValueError('追跡対象のモーションが不一致')
    poses={p['frame']-718:p for p in json.loads(source.read_text()) if p['frame']%1==0}
    cameras=json.loads((root/'camera.json').read_text())['rows']

    def sample(index,raw):
        if not 1<=index<=89:
            return None
        cam=cameras[index-1]
        pose=poses[index]
        skin=pose['action']['skin']
        h,w=raw.shape[:2]
        origin=np.asarray(cam['camera_world'])

        def region(p,half):
            x,y,z=origin[:3,:3].T@(p-origin[:3,3])
            k=-cam['lens_mm']*w/(36.*z)
            u,v=round(.5*w+k*x),round(.5*h-k*y)
            a,b=map(round,k*np.array(half))
            if min(u-a,v-b,w-u-a,h-v-b)<0:
                return None
            patch=raw[v-b:v+b,u-a:u+a].astype('f')@np.array([.2126,.7152,.0722])
            return dict(rect=[u-a,v-b,2*a,2*b],Y=distribution(patch),below2=round(float((patch<2.).mean()),5))

        spine=np.mean([skin[k]['xyz'] for k in ('withers','sacrum')],axis=0)
        leg=np.mean(pose['legs'][1]['joint_world'][1:3],axis=0)
        return dict(flank=region(spine-[0.,0.,1.18],[.58,.48]),
                    foreleg=region(leg,[.13,.19]))
    return sample


def image(raw,xx,yy,orb):
    y=(raw[:,:,0]*.2126+raw[:,:,1]*.7152+raw[:,:,2]*.0722).astype('f')
    cx,cy,d=orb
    h,w=raw.shape[:2]
    slant=((xx-cx)*(w/h))**2+(yy-cy)**2
    inner=slant<(.44*d)**2
    outer=slant>(.6*d)**2
    surf=yy>.706
    inside=np.abs(xx-.5)<.097
    flank=np.abs(xx-.5)>.194
    sides=surf&flank&outer
    lane=surf&inside&outer
    weight=np.where(surf&outer,np.maximum(0.,y-90.),0.)
    center=float(np.sum(weight*xx)/np.sum(weight)) if weight.sum()>1. else None
    return dict(mean=round(float(y.mean()),3),peak=round(float(np.mean(y>=250)),7),
                black=round(float(np.mean(y<4)),5),moon=distribution(y[inner]),
                highlight_x=center,
                sky=distribution(y[(yy<.34)&outer]),
                lower=distribution(y[(yy>.616)&outer]),
                glitter=distribution(y[lane]),flanks=distribution(y[sides]),
                deep_black=float(np.mean(y[sides]<10.)) if sides.any() else None,
                glitter_area=float(np.mean(y[lane]>112.)) if lane.any() else None,
                flank_area=float(np.mean(y[sides]>64.)) if sides.any() else None)


def scan(take):
    root=OUT/take
    mp4=root.with_suffix('.mp4')
    config=json.loads((root/'settings.json').read_text())
    meter=coat_meter(root,config) if config['source_scene']==3 else None
    w,h=config['size']
    yy,xx=np.ogrid[.5:h:1.,.5:w:1.]
    yy/=h
    xx/=w
    rows=[]
    def collect(i,buf):
        rgb=np.frombuffer(buf,dtype='uint8').reshape(h,w,3)
        sample=json.loads((root/f'{i:04}.json').read_text())
        parts=sample['hidden']
        orb=parts['orb']
        rows.append(dict(frame=i,orb=orb,coat=meter(i,rgb) if meter else None,**image(rgb,xx,yy,orb)))
    if mp4.exists():
        details=json.loads((root/'motion_metrics.json').read_text())
        if digest(mp4)!=details['sha256']:
            raise ValueError('検証後にファイルが変化')
        with subprocess.Popen(command('-i',mp4,'-f','rawvideo','-pix_fmt','rgb24','-'),stdout=subprocess.PIPE) as proc:
            for frame in details['luma']:
                collect(frame['source'],proc.stdout.read(w*h*3))
            if proc.stdout.read(1) or proc.wait():
                raise ValueError('復号数が異なる')
    else:
        for path in sorted(root.glob('[0-9][0-9][0-9][0-9].png')):
            collect(int(path.stem),subprocess.check_output(command('-i',path,'-pix_fmt','rgb24','-f','rawvideo','-')))
    high=max(rows,key=lambda x:x['peak'])
    result=dict(rows=rows,units='復号Rec.709係数のY 0～255。平均、p1・10・50・90・99・99.9、標準偏差。',
                clipped_max=high['peak'],clipped_frame=high['frame'])
    for part in ('flank','foreleg'):
        measurements=[(r['frame'],r['coat'][part]) for r in rows if r['frame']>=48
                      and r['coat'] and r['coat'][part]]
        if measurements:
            result[part]=dict(n=len(measurements),min_p50=min((s['Y'][3],i) for i,s in measurements),
                              max_p50=max((s['Y'][3],i) for i,s in measurements),
                              max_below2=max((s['below2'],i) for i,s in measurements))
    path=[r['highlight_x']-r['orb'][0] for r in rows if r['frame']>=350 and r['highlight_x'] is not None]
    if path:
        n=min(15,len(path))
        result['reflection_offset']=dict(samples=len(path),window=n,peak=float(np.max(np.abs(path))),
              average=float(np.max(np.abs(np.convolve(path,np.ones(n)/n,mode='valid')))))
    for name in ('mean','glitter','flanks','glitter_area','flank_area'):
        values=[(r['frame'],r[name][0] if isinstance(r[name],list) else r[name]) for r in rows
                if r['frame']>=360 and r[name] is not None]
        if len(values)>1:
            result[name]=dict(min=min(y for x,y in values),max=max(y for x,y in values),
                    jump=max((abs(t-y),u) for (x,y),(u,t) in zip(values,values[1:])))
    (root/'skyline.json').write_text(json.dumps(result,ensure_ascii=False))
    return {k:v for k,v in result.items() if k!='rows'}


if __name__=='__main__':
    print(scan(sys.argv[1]))
