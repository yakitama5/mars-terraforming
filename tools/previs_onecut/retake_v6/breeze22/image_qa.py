"""光軸と画面の四隅を独立に再投影し、特定の草だけに出た偶奇のぼけも分けて測る。"""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'director'),str(HERE)]
from prepare import *
from alternating import alternating
from flicker import flicker
from breeze import shake
BOXES=[[330,115,445,235],[334,310,460,450],[570,264,720,388],[735,264,813,400],[12,243,149,331]]
def detail(folder,g):
    x=cv2.imread(str(folder/f'{g:04}.png'),0)
    areas=np.rint(1.5*np.array(BOXES)).astype(int)
    return ([float(cv2.Laplacian(x[y:t,a:b],cv2.CV_32F).std()) for a,y,b,t in areas],
        cv2.resize(x,(426,240),interpolation=cv2.INTER_AREA))
def wind(folder):
    seq=range(821,868)
    rows,imgs=zip(*(detail(folder,g)for g in seq))
    gray=np.stack(imgs)
    record=dict(start=seq.start,end=seq.stop-1,sharpness=rows,
      at={str(g):rows[g-seq.start]for g in [840,841,842,850,851,852]},rois=BOXES,
      periods=flicker(gray))
    fits=[]
    for x in np.array(rows).T:
        obs=alternating(x,start=seq.start,size=9)
        band=[v for v in obs if 837<=v['center']<=849]
        fits.append(dict(median=float(np.median([v['dip']for v in band])),
                         largest=max(band,key=lambda v:v['dip']),windows=obs))
    return dict(**record,fits=fits)
def view(scene,f):
    return read(scene/f'frames/{f:04}.json')['camera']

def solve(folder):
    old=OUT/'scene02/masterV6_01'
    steps=read(folder/'steps.json')
    change=read(folder/'shake22.json')
    assert change['base']==sha(folder/'tripod.json') and sha(folder/'breeze.json')==change['wind']
    events=steps['frames']
    assert events==change['events']==[397,437,470,498,522,541]
    cx,cy=640.,360.
    anchors=np.array([[0.,0.],[-618.,-335.],[-618.,335.],[618.,-335.],[618.,335.]])
    records=[]
    source=view(old,416)
    for f in range(397,557):
        before,after=view(old,f),view(folder,f)
        assert after['position_m']==before['position_m']
        assert after['lens_mm']==before['lens_mm']
        if f<=545:
            assert source['position_m'][:2]==after['position_m'][:2]
            assert source['lens_mm']==after['lens_mm']
        look=lambda c:np.asarray(c['camera_world'])[:3,:3]
        m=look(after).T@look(before)
        mm=after['lens_mm']
        focus=mm*1280/after['sensor_mm']
        rays=np.c_[anchors[:,0]/focus,-anchors[:,1]/focus,-np.ones(len(anchors))]
        p=rays@m.T
        projection=p[:,:2]/p[:,2:3]*[-focus,focus]
        d=projection-anchors
        t=after['frame']
        want=shake(t,events)
        assert abs(d[0,1]-want)<.005,(f,t,d[0],want)
        assert abs(d[0,0])<.002
        if abs(want)>.05:assert np.all(d[:,1]*want>0),(f,d)
        records.append(dict(F=f,G=number(2,f),target=want,origin=after['position_m'],projected=d.tolist(),
                 shift_error_px=abs(d[0,1]-want),lens=mm))
    pulses=[records[f+1-397]for f in events]
    return dict(tracking=records,positions=anchors.tolist(),strikes=pulses,steps=steps,
                max_error=max(x['shift_error_px']for x in records),
                input=sha(folder/'shake22.json'),profiles=read(folder/'breeze.json')['profiles'])

def run(version):
    root=HOME/version
    values=read(root/'light.json')
    folder=OUT/'scene02'/values['take']
    before,after=[wind(root/path)for path in ('before','after')]
    rig=solve(folder)
    dump(root/'anchors.json',dict(light=sha(root/'light.json'),rig=rig,before=before,after=after))
    print('CAMERA',rig['max_error'],[round(x['projected'][0][1],3)for x in rig['strikes']])
    for report in before,after:
        print('ALTERNATING',[round(t['median'],4)for t in report['fits']])
        print('FREQ',[(k,str(r['worst'])[:90])for k,r in report['periods'].items()if k in ['period2','period3']])

if __name__=='__main__':run(*sys.argv[1:])
