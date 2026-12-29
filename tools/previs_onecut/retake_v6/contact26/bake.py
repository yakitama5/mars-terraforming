from audit import *
import filter26

def summarize(f,hit,keep):
    return dict(total=len(f),contacts=int(hit.sum()),masked=int((~keep).sum()),
                residual=int((hit&keep).sum()),frames=np.unique(f[hit]).astype(int).tolist())

def original():
    table=np.memmap(STEEL/'exposures.bin',mode='r',dtype='f').reshape(-1,10)
    hit=np.load(OUT/'hits.npy')
    q=np.load(STEEL/'tracks.npy')
    times=np.load(OUT/'times.npy')
    data={}
    checks={}
    for k,name in enumerate(('primary','secondary','rebound')):
        m=(table[:,0]>=195)&(table[:,1]==k)
        f=table[m,0].astype(float)
        ids=table[m,2].astype(float)
        direct=hit[m]>0
        ix=np.flatnonzero(q[:,2]==k)
        keys=q[ix,0]*1024+q[ix,1]
        order=np.argsort(keys)
        selected=ix[order[np.searchsorted(keys[order],ids*1024+f+.00001)-1]]
        assert (q[selected,0]==ids).all()
        born=q[selected,1]
        assert (f-born<=q[selected,4]*30+1.e-4).all()
        np.minimum.at(times,selected[direct],f[direct]-.25)
        use=((q[:,2]==k)|((k==2)&(q[:,2]==3)))&np.isfinite(times)
        keys=q[use,0]*1024+q[use,1]
        order=np.lexsort((times[use],keys.round(5)))
        first=order[np.r_[True,np.diff(keys[order])>1.e-5]]
        data[name]=np.array([np.r_[keys[first],np.inf],np.r_[times[use][first],np.inf]])
        filter26.table=lambda:data
        keep=filter26.keep(name,f,ids,(f-born)/30.)
        checks[name]=summarize(f,direct,keep)
        print(name,{k:v for k,v in checks[name].items() if k!='frames'})
    return data,checks

def tails(lib):
    masked=None
    frames=[];allhits=[];visible=[];masks=[]
    for f in range(105,411):
        d=flow.drops(f)
        age=d['age']
        width=clearance.radii(f,d)*d['ratio']
        p,v=d['p'],d['v']
        if masked is None:
            masked=np.zeros(len(p),bool)
            prev,last,old=p,width,age+1
        new=age<old
        masked[new]=False
        a=np.where(new[:,None],d['origin'],prev)
        split=(age>=d['time'])&(age<d['time']+1/30.)
        b=np.where(split[:,None],d['landing_point'],p)
        def segments(a,b,w):
            r=np.ascontiguousarray(np.column_stack([a,b,w]),dtype='d')
            hit=np.zeros(len(r),'i')
            lib.segments(len(r),r.ctypes.data,hit.ctypes.data)
            return hit>0
        radius=np.maximum(width,np.where(new,width,last))+.005
        direct=segments(p-v/120.,p+v/120.,width)
        masked |= direct|segments(a,b,radius)
        masked[split]|=segments(b[split],p[split],radius[split])
        if f>=195:
            active=width>0
            frames.extend([f]*int(active.sum()))
            allhits.append(direct[active])
            visible.append(~masked[active])
            masks.append(np.packbits(~masked))
        prev,last,old=p,width,age
    return np.array(masks),summarize(np.array(frames),np.concatenate(allhits),np.concatenate(visible))

if __name__=='__main__':
    data,checks=original()
    data['tails'],checks['tails']=tails(build())
    print(checks['tails'])
    np.savez_compressed(OUT/'mask.npz',**data)
    (OUT/'report.json').write_text(json.dumps(checks,indent=1))
