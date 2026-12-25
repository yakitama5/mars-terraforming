"""原画または復号画で煙から地面への露出、旗の影、飛砂、天体とバイザーの分離を見る。"""
import json
import sys
import subprocess
import numpy as np
from release import read,lunar_checks
from encode import OUT,command,digest


def bounds(pts,row):
    p=np.array(row['camera_world'])
    xyz=(np.array(pts)-p[:3,3])@p[:3,:3]
    unit=xyz[:,:2]*[1.,-16./9.]*(row['lens_mm']/36.)/(-xyz[:,2,None])+.5
    return np.array([unit.min(axis=0),unit.max(axis=0)])


def local_cloud(transform,centre,radius):
    xy=np.linspace(0.,np.pi*2.,33)
    z=np.linspace(-1.,1.,17)
    q=np.sqrt(np.maximum(0.,1.-z[:,None]**2))
    x,y=q*np.cos(xy),q*np.sin(xy)
    p=np.stack([x,y,z[:,None]+0.*x],axis=2).reshape(-1,3)*radius+centre
    m=np.asarray(transform)
    return p@m[:3,:3].T+m[:3,3]


def region(box,w,h):
    ((x,y),(r,b))=np.round(np.clip(box,0.,1.)*[w,h]).astype(int)
    return slice(y,b),slice(x,r)


def fixed_stars(movie,w,h,rows):
    # F219からカメラは並進だけとなる。地球や機体から離れた背景の明点を測る。
    indices=[r['frame'] for r in rows if r['frame']>=219]
    n=len(rows)-len(indices)
    data=subprocess.check_output(command('-i',movie,'-vf',f"select='gte(n,{n})'",
                    '-fps_mode','passthrough','-pix_fmt','gray','-f','rawvideo','-'))
    a=np.frombuffer(data,'u1').reshape(-1,h,w)
    top=a[:,:int(.094*h)]
    roi=np.concatenate((top[:,:,:int(w*.116)],top[:,:,int(.663*w):]),axis=2).astype(float)
    stars=roi.mean(0)>24.
    if not stars.any() or len(indices)!=len(roi) or len(indices)<11:
        raise ValueError('星空の追尾に欠測')
    samples=roi[:,stars]
    return dict(from_frame=219,through_frame=max(indices),rects=[[0.,0.,.116,.094],[.663,0.,1.,.094]],
                threshold=24.,count=len(indices),pixels=int(stars.sum()),
                temporal_std=float(samples.std(0).mean()),
                variation_abs_q50_95_99_100=np.percentile(np.abs(np.diff(samples,axis=0)),[50,95,99,100]).tolist())


def analyze(rgb,row,touch,earth,pane):
    h,w=rgb.shape[:2]
    y=rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722
    n=row['frame']
    d=dict(frame=n,mean=y.mean(),white=(y>=250.).mean(),dark=(y<=3.).mean(),
           percentiles=np.percentile(y,[2,10,50,90,98]).tolist())
    if 29<=n<99:
        a=y[h//3:2*h//3,w//4:3*w//4]
        d['ground']=[a.mean(),a.std(),np.mean(np.abs(np.diff(a,axis=1)))]
    if 96<=n<=128:
        f=touch[n]['flag']
        d.update(tip_xy=f,margin=touch[n]['leg_margin_px'])
        if str(n) in touch['shadow']:
            q=touch['shadow'][str(n)]
            d['pole_shadow']=[p['xy'] for p in q[:2]]
    if n>=190:
        box=bounds(earth,row)
        area=region(box,w,h)
        globe=rgb[area].astype(float)
        d['earth_xy']=box.tolist()
        if globe.size:
            d['earth_mean']=float(y[area].mean())
            d['earth_blue']=float((globe[:,:,2]-globe[:,:,0]).mean())
        if n>=226:
            box=bounds(pane,row)
            area=region(box,w,h)
            pix=rgb[area].astype(float)
            d['visor_xy']=box.tolist()
            d['gold']=float(np.mean((pix[:,:,0]>pix[:,:,2]*1.52)&(pix[:,:,0]>37.)))
            d['reflection']=np.percentile(y[area],[8,50,92]).tolist()
    return d


def check(folder):
    q=read(folder/'touch.json')
    lunar_checks(q)
    mode=read(folder/'settings.json')['mode']
    movie=mode in ('preview','final')
    rows=read(folder/'camera.json')['rows']
    w,h=read(folder/'settings.json')['size']
    bodies=read(folder/'end_state.json')['moon']['bodies']
    earth=local_cloud(bodies['Distant Earth'],(0.,0.,0.),7.)
    pane=local_cloud(bodies['Gold visor'],(.167,0.,-.014),(.059,.121,.097))
    track={r['frame']:r for r in q['track']}
    track['shadow']=q['shadow']
    images=sorted(folder.glob('[0-9][0-9][0-9][0-9].png'))
    images=[p for p in images if int(p.stem)>0]
    if movie:
        args=command('-i',folder.with_suffix('.mp4'))
        if [int(p.stem) for p in images]!=list(range(1,241,2 if mode=='preview' else 1)):
            raise ValueError('不足原画')
    else:
        table=folder/'luminance.txt'
        table.write_text(''.join("file '"+p.name+"'\n" for p in images))
        args=command('-f','concat','-safe','1','-i',table,'-vf','setpts=N/(25*TB)')
    result=[]
    errors=[]
    with subprocess.Popen([*args,'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'],
                          stdout=subprocess.PIPE) as ff:
        for p in images:
            n=int(p.stem)
            data=ff.stdout.read(w*h*3)
            rgb=np.frombuffer(data,'u1').reshape(h,w,3)
            rec=analyze(rgb,rows[n-1],track,earth,pane)
            info=read(p.with_suffix('.json'))['hidden']
            e=info['particles']
            rec['grains']=[e['flying'],e['landed']]
            rec['off']=info['excluded']
            rec['area_ratio']=info['excluded']/info['samples']
            if ((n<105 and sum(rec['grains'])) or n>=180 and rec['grains']!=[0,q['dust']['total']]
                    or n>=29 and (info['veil']['active'] or info['veil']['fire']!=0.)
                    or rec['white']>.06 or rec['mean']<15. or n>=29 and rec['mean']>206.):
                errors.append(['露光または粒数',n])
            if n>=226:
                xy=np.asarray(rec['earth_xy'])
                if (xy.min()<0. or xy.max()>1. or rec['earth_blue']<3. or rec['gold']<.027
                        or xy[1,1]>=rec['visor_xy'][0][1]):
                    errors.append(['地球または金面',n])
            result.append(rec)
        if ff.stdout.read(1) or ff.wait():
            raise ValueError('原画と復号数が異なる')
    fixed=fixed_stars(folder.with_suffix('.mp4'),w,h,result) if movie else None
    if fixed and fixed['variation_abs_q50_95_99_100'][2]>5.:
        errors.append(['星のちらつき',219])
    report=dict(mode=mode,decoded=movie,frames=len(result),end_png=digest(images[-1]),stars=fixed,
             errors=errors,verdict='FAIL' if errors else 'PASS',rows=result,
             mean=[min(t['mean'] for t in result),max(t['mean'] for t in result)],
             white=max(t['white'] for t in result),gold=min(t['gold'] for t in result if 'gold' in t))
    (folder/'lunar_motion.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
    if errors:
        raise ValueError(errors[:6])
    return report


if __name__=='__main__':
    q=check(OUT/sys.argv[1])
    print({k:v for k,v in q.items() if k!='rows'})
