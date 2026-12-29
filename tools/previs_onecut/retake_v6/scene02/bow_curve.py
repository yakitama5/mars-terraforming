"""上映側、側面、実空間で稈の中心線と曲がり角を比較する。"""
from bow_model import *
import json

def angles(points):
    v=unit(np.diff(points,axis=0))
    return np.degrees(np.arccos(np.clip((v[1:]*v[:-1]).sum(1),-1.,1.)))

def project(p,f,side):
    path=BASE/'oat13'/('side'if side else'frames')/f'{int(round(f)):04}.json'
    camera=json.loads(path.read_text())
    m=np.array(camera['camera']if side else camera['camera']['camera_world'])
    q=(p-m[:3,3])@m[:3,:3]
    scale=854/camera['width'] if side else 854*camera['camera']['lens_mm']/36/-q[:,2:]
    return [427,240]+q[:,:2]*scale*[1,-1]

def metrics(p,t):
    axis=p[:288].reshape(48,6,3).mean(1)
    out={}
    for name,v in [('world',axis),('frame',project(axis,t,False)),('side',None if t<536 else project(axis,t,True))]:
        if v is None:continue
        a=angles(v)
        # 隣接2本の線分を結ぶ弦と、中央の節との距離。連続する輪郭の折れが1画素に及ぶか測る。
        edge=v[1:-1]-v[:-2]
        chord=unit(v[2:]-v[:-2])
        gap=np.linalg.norm(edge-(edge*chord).sum(1,keepdims=True)*chord,axis=1)
        out[name]=dict(chord_max=float(gap[15:37].max()),angles=a.tolist(),selected=a[[19,23,28,34]].tolist(),peak=float(a[15:37].max()),line=v.tolist())
    return out

if __name__=='__main__':
    src=np.load(SOURCE/'grains.npz')
    dst=np.load(OUT/'grains.npz')
    for t,p,q in zip(src['frames'],src['targets'],dst['targets']):
        if t not in [391,451,538,543,544,545]:continue
        for v in [p,q]:
            v=v+ROOT
            v[:288]+=wind(t)
            m=metrics(v,t)
            print(t,'\n',np.round(m['world']['angles'][10:37],1))
            print('proj',np.round(m['frame']['selected'],2),'floor',np.round(1000*clearance(v[:288]).reshape(48,6).min(1)[[20,29]],2))
        print('move',np.round((q[288]-p[288])*1000,2))

def compare(times,p):
    old=[np.load(SOURCE/file)for file in ('wind.npz','actual.npz')]
    assert np.array_equal(times,np.concatenate([a['frames']for a in old]))
    ref=np.concatenate([a['positions'][:,:288]for a in old]).astype('d')
    def size(x):
        axis=x[:,:288].reshape(-1,48,6,3).mean(2)
        return np.linalg.norm(np.diff(axis,axis=1),axis=2)*1000
    delta=size(p)-size(ref)
    rows=[]
    for t,x,y in zip(times,ref,p):
        if t not in [451.,*np.arange(542.75,545.26,.125)]:continue
        row=dict(frame=float(t))
        for name,u in [('before',x),('after',y)]:
            a=metrics(u,t)
            a['gaps']=list(1000*clearance(u[:288]).reshape(48,6).min(1)[[20,29]])
            sample=np.array(a['world']['line'])*1000
            length=np.linalg.norm(np.diff(sample,axis=0),axis=1)
            bend=2*np.sin(np.radians(a['world']['angles'])/2)/(.5*(length[:-1]+length[1:]))
            a['curvature_per_m']=(bend*1000).tolist()
            row[name]=a
        rows.append(row)
    for r in rows:
        if r['frame']%1:continue
        print(r['frame'])
        for label in ['world','frame','side']:
            if label not in r['after']:continue
            print(label,*[np.round(r[name][label]['selected'],2)for name in ['before','after']])
        print('per m',*[round(max(r[name]['curvature_per_m'][15:37]),2)for name in ['before','after']])
    summary=dict(max_link_mm=float(abs(delta).max()),max_total_mm=float(abs(delta.sum(1)).max()))
    print('length',summary)
    assert all(r['after']['world']['peak']<7.2 for r in rows)
    return dict(rows=rows,**summary)
