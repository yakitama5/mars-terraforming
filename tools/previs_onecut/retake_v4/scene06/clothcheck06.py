"""両手の自己交差と開口、硬い殻と襟の縫合を独立に調べる。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movement06 import *
def segment(q,r):
    # 貫通線分。縫い目・頂点だけを共用する対は開集合の外なので数えない。
    e=np.roll(q,-1,axis=1)-q
    u=r[:,1]-r[:,0];v=r[:,2]-r[:,0]
    w=np.cross(e,v[:,None,:])
    den=(w*u[:,None,:]).sum(2)
    a=q-r[:,None,0,:]
    b=np.cross(a,u[:,None,:])
    t=(v[:,None,:]*b).sum(2)
    du=(a*w).sum(2);dv=(b*e).sum(2)
    ok=np.abs(den)>1.e-15
    den=np.where(ok,den,1.)
    t/=den;du/=den;dv/=den
    valid=ok&(t>1.e-5)&(t<.99999)&(du>1.e-5)&(dv>1.e-5)&(du+dv<.99999)
    return valid.any(1),q+e*t[:,:,None],valid
def selfcheck(q,tags,tri):
    bvh=exact_bvh(q,tri)
    pairs=np.array(bvh.overlap(bvh),'i')
    if not len(pairs):return dict(count=0)
    ij=pairs[pairs[:,0]<pairs[:,1]];a,b=tri[ij].transpose(1,0,2)
    open_pair=(a[:,:,None]!=b[:,None,:]).all((1,2))
    a=a[open_pair];b=b[open_pair]
    aa=q[a];bb=q[b]
    v,points,mask=segment(aa,bb);w,pts,weights=segment(bb,aa)
    j=v|w
    edges=np.c_[a[j],b[j]]
    if not len(edges):return dict(count=0)
    from collections import Counter
    notable=Counter(tags[edges].ravel().tolist()).most_common()
    cross=np.concatenate([points[mask],pts[weights]])
    return dict(count=len(edges),groups=notable,bounds=box(cross).tolist(),sites=cross[::max(1,len(cross)//30)].tolist())
def dossier(sc,folder,source):
    shoot06.configure(sc)
    from collections import Counter
    flag,paths=pennant.load(sc,S)
    ray=eva.equipment(sc,S)
    sc.view_layers[0].update()
    head=sc.objects[eva.HEAD];shell=sc.objects[eva.SHELL]
    T=np.array(head.matrix_world.inverted()@shell.matrix_world)
    outer=eva.raw(shell.data)@T[:3,:3].T+T[:3,3]
    faces=topology(shell.data)
    bv=exact_bvh(outer,faces)
    data=np.load(source/'body.npz')
    tri=data['tri'];labels=np.array(raw['groups'])[data['weights'].argmax(1)]
    rows={r['t']:r for r in read(source/'data.json')}
    ps=data['points'];chest=(ps-B['Spine2'])@rz(-65)
    neck=(ps[:,2]>1.18)&(abs(chest[:,1])<.253)
    ids,topo=submesh(neck,tri)
    element={}
    for s in SIDES:
        selected=data[s+'ids'];local=remap(selected,tri,len(ps))
        ij=np.sort(np.vstack([local[:,sel]for sel in [[0,1],[1,2],[0,2]]]),axis=1)
        unique,freq=np.unique(ij,axis=0,return_counts=True)
        element[s]=dict(indices=selected,tri=local,edges=unique,open_edges=unique[freq==1])
    allresults={}
    for path in sorted(source.glob('*.npy')):
        f=int(path.stem)
        if f not in rows:continue
        p=np.load(path)
        d=allresults[f]={}
        for s in SIDES:
            item=element[s]
            q=p[item['indices']]
            result=selfcheck(q,labels[item['indices']],item['tri'])
            edge=item['edges']
            orig=ps[item['indices']]
            stretch=np.linalg.norm(q[edge[:,1]]-q[edge[:,0]],axis=1)/np.maximum(.00001,np.linalg.norm(orig[edge[:,1]]-orig[edge[:,0]],axis=1))
            result.update(open_edges=len(item['open_edges']),strain=np.percentile(stretch,[0,1,50,90,99,100]).tolist())
            d[s]=result
        h=np.array(rows[f]['head'])
        local=(p[ids]-h[:3,3]/S)@(h[:3,:3]/S)
        pairs=bv.overlap(exact_bvh(local,topo))
        info=d['collar']=dict(count=len(pairs))
        if pairs:
            codes=np.array(topo)[np.array(pairs)[:,1]]
            pos=local[codes.ravel()]
            info['extent']=box(pos).tolist()
            info['labels']=Counter(labels[ids[codes.ravel()]].tolist())
            info['above']=int((pos[:,2]>-.04).sum())
        print('STEP fabric',f,d[L]['count'],d[R]['count'],len(pairs),info.get('above',0),flush=True)
    dump(folder/'cloth.json',allresults)
if __name__=='__main__':
    folder,args=start()
    dossier(lunar_stage.prepare(bpy.context.scene),folder,HOME/args[0])
