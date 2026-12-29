"""右窓と中央窓を、画面に固定した箱ではなく実際の三角面から追い掛ける。"""
from match import *

PORT=OUT/'scene07/port/ship.json'
ORDER=('AUR_glass_center_1','AUR_glass_fwd_flank_1','AUR_glass_aft_flank_1')

def view(r):
    camera=r['camera']
    A=np.array(camera['camera_world'])
    B=np.array(r['actual']['AURORA_ROOT']['matrix'])
    x=np.linalg.inv(A)@B
    assert camera['shift']==[0.,0.]
    def project(o):
        p=np.array(o['points'])
        M=x@np.array(o['local'])
        px=p@M[:3,:3].T+M[:3,3]
        assert np.all(px[:,2]<-.0001)
        return np.array([640,360])+camera['lens_mm']*1280./camera['sensor_mm']*px[:,:2]*[-1.,1.]/px[:,2:3]
    return project

def analyze(name,ref):
    base=OUT/'scene07'
    src=base/ref
    dst=base/name
    target=dst/('vs'+ref[-2:])
    target.mkdir(exist_ok=True)
    pairs=[(f'same F{int(p.stem)}',src/'frames'/p.name,p)for p in sorted((dst/'frames').glob('*.png')) if (src/'frames'/p.name).exists()]
    card(target,pairs)
    glass=read(PORT)['objects']
    stages=[]
    listing=[]
    for p in sorted((dst/'frames').glob('*.png')):
        f=int(p.stem)
        if not 156<=f<=219:continue
        a=src/'frames'/p.name
        if a.exists():
            left_label=ref
        else:
            a=BASE/'assets/v4_retake_assets/scene07/final01/frames'/p.name
            left_label='v5'
        im=get(p)
        h,w=im.shape[:2]
        assert (w,h)==(1280,720)
        raw=get(a)
        r=signed(p)['state']['view']
        old=signed(a)['state']['view']
        assert old['camera']['camera_world']==r['camera']['camera_world']
        X=view(r)
        masks=[]
        rec=dict(f=f,before=a,after=p,mask={})
        for label in ORDER:
            o=glass[label]
            pt=X(o)
            m=np.zeros((h,w),np.uint8)
            for facet in o['faces']:
                contour=np.rint(pt[facet]*16.).astype('i')
                cv2.fillConvexPoly(m,contour,255,shift=4)
            sel=cv2.erode(m,np.ones((5,5),np.uint8))>0
            if not sel.any():continue
            def lum(q):
                patch=q[sel,::-1]
                v=patch@[.2126,.7152,.0722]
                return dict(luma=np.percentile(v,[5,50,90,98,100]).tolist(),rms=float(v.std()),
                     blue=float(np.mean(patch[:,2].astype('f')-patch[:,0])),bright=int((v>100).sum()))
            rec['mask'][label]=dict(vertices=pt.tolist(),n=int(sel.sum()),before=lum(raw),after=lum(im))
            masks.append(m)
        if not masks:continue
        mask=np.maximum.reduce(masks)
        u,v,w0,h0=cv2.boundingRect(mask)
        rec['box']=[u,v,w0,h0]
        listing.append(rec)
        right=rec['mask'].get(ORDER[1])
        if not right:continue
        patch=np.array(right['vertices'])
        u,v=(patch.min(0)+patch.max(0))*.5
        x=round(np.clip(u-304,0.,672))
        y=round(np.clip(v-224,0.,272))
        join=np.hstack([m[y:y+448,x:x+608]for m in [raw,im]])
        join=cv2.copyMakeBorder(join,30,0,1,1,cv2.BORDER_CONSTANT,value=(21,21,22))
        for l,z in [(left_label,0),(name,608)]:
            cv2.putText(join,f'F{f}   {l}',(z+12,21),cv2.FONT_HERSHEY_SIMPLEX,.54,(240,240,240),1,cv2.LINE_AA)
        stages.append(join)
    for i in range(0,len(stages),3):
        assert cv2.imwrite(str(target/f'glass{i//3+1:02}.png'),np.vstack(stages[i:i+3]))
    dump(target/'glass.json',dict(geometry=sha(PORT),roll=listing))
    for row in listing:
        box=row['mask'].get(ORDER[1])
        if box:print(row['f'],box['n'],[(round(box[k]['luma'][1],1),round(box[k]['luma'][3],1))for k in ['before','after']])

if __name__=='__main__':analyze(*sys.argv[1:])
