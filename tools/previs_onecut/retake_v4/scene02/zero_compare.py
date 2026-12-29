"""前作試写末尾と本作の試写専用F0・F1を854×480原寸で照合。"""
from replay import *
from score import capture
import shutil


def inspect(im):
    rgb=np.array(im,dtype=float)
    y=luma(im)
    assert im.size==(854,480)
    part=rgb[156:240,218:626]
    mask=(part[...,2]>140)&(part[...,0]>186)&(part[...,1]>170)&(abs(part[...,0]-part[...,2])<60)
    y0,x0=np.where(mask)
    rows=[]
    for i,r in enumerate(rgb[23:399]):
        x=np.where((r[:,0]>66)&(r[:,0]>r[:,2]+15))[0]
        x=x[(x>434)&(x<662)]
        if len(x):rows.append([x.max(),i+23])
    pts=np.array(rows)
    v=np.linalg.lstsq(np.c_[2*pts,np.ones(len(pts))],(pts*pts).sum(axis=1),rcond=None)[0]
    return dict(center=v[:2].tolist(),diameter=float(2*np.sqrt(v[2]+v[:2]@v[:2])),
        title=[int(x0.min()+218),int(y0.min()+156),int(x0.max()+218),int(y0.max()+156)],
        title_y=float(y[156:240,218:626][mask].mean()),sky_y=float(np.r_[y[:,:165],y[:,-165:]].mean()),
        rgb=rgb.mean(axis=(0,1)).tolist())


def main(take):
    folder=take/'zero'
    raw=capture(folder)
    assert len(raw['frames'])==1 and raw['frames'][0]['frame']==0
    previous_take=previous(take)
    zero=read(folder/'keys/0000.json')
    assert zero['settings']==digest(take/'settings.json')
    assert zero['samples']==20 and zero['oidn_gpu'] and not zero['persistent'] and not zero['light_tree']
    ref=read(S1/'handoff.json')['terminal']
    target=zero['camera']
    assert ref['global_time_s']==target['global_time_s']
    errors={k:float(np.max(abs(np.subtract(ref[k],target[k])))) for k in
             ['camera_world','projection','lens_mm','focus_m','fstop','fov_x_rad','fov_y_rad','sun_direction','title_alpha','title_bounds_px','mars_center_px','mars_diameter_px','terminator_px']}
    rows={}
    panels=[]
    for key,name,after in [('zero','S2 F0',image(folder/'keys',0)),('raw','S2 F1',captured(take,1,False)),('decoded','S2 F1',captured(take,1))]:
        before=captured(previous_take,360,key=='decoded')
        a,b=inspect(before),inspect(after)
        delta=abs(np.array(after,float)-np.array(before,float))
        rows[key]=dict(prior=a,current=b,delta_y=float(abs(luma(before)-luma(after)).mean()),
            delta_rgb=delta.mean(axis=(0,1)).tolist(),diameter_change=b['diameter']-a['diameter'],
            center_distance=float(np.linalg.norm(np.subtract(a['center'],b['center']))))
        panels.extend([('S1 F360  '+key,before),(name+'  '+key,after),('abs RGB x6',Image.fromarray(np.clip(delta*6,0,255).astype('uint8')))])
    montage(folder/'native.png','同時刻F0 ／ 実原画F1 ／ 復号F1。いずれも試写854×480を原寸で比較。',panels,854,480,3)
    hashes={}
    for p in [HERE/'zero480.py',HERE/'zero_compare.py']:
        dest=folder/p.name
        if not dest.exists():shutil.copyfile(p,dest)
        assert digest(dest)==digest(p)
    for p in [*folder.glob('*.py'),folder/'cycles.log',folder/'native.png',folder/'keys/0000.png',folder/'keys/0000.json',
              previous_take/'frames/0360.png',previous_take/'movie.json',take/'movie.json',take/'qa/validation.json']:
        hashes[str(p.relative_to(HOME))]=digest(p)
    save(folder/'native.json',dict(sha=hashes,capture=raw,delta=rows,trace_difference_720px=errors))
    print({k:[d['delta_y'],d['diameter_change'],d['center_distance'],d['current']['title']]for k,d in rows.items()})


if __name__=='__main__':main(OUT/sys.argv[1])
