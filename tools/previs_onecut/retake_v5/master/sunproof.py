"""消失点、題字・火星の投影、両方のカメラと同時刻原画を一緒に調べる。"""
import importlib.util
from continuity import *

sys.path.insert(0,str(BASE/'retake_v4/scene02'))
spec=importlib.util.spec_from_file_location('v4_projection',BASE/'retake_v4/scene02/evidence.py')
project=importlib.util.module_from_spec(spec)
spec.loader.exec_module(project)


def file(s,f,variant='frames'):
    home=VAULT/'scene01'/SKY[s]
    path=home/variant/f'{f:04}.png'
    receipt=read(path.with_suffix('.json'))
    assert receipt['sha256']==sha(path) and receipt['rail']==sha(home/'rail.json')
    assert receipt['settings']==sha(home/'settings.json')
    assert receipt['frame']==f and receipt['scene']==s and receipt['group']==variant
    if s==1:
        assert receipt['area']['sha256']==sha(path.with_suffix('.exr'))
        assert receipt['area']['scale']==16
    return path


def metrics(run):
    folder=book('A',run)/'01'
    folder.mkdir(exist_ok=True,parents=True)
    data=make(1,folder)
    proof=[]
    cells=[]
    for f in range(sun.START,361):
        a=file(1,f)
        p=read(a.with_suffix('.json'))
        primary(a,1,f)
        b=file(1,f,'control')
        q=read(b.with_suffix('.json'))
        assert p['camera']==q['camera'] and p['ship_world']==q['ship_world']
        assert p['area']['bounds']==q['area']['bounds']
        ref=read(previous(1,f).with_suffix('.json'))
        x,y,w,h=p['area']['crop_xywh_bottom']
        roi=x-30,720-y-h-18,w+60,h+36
        src=picture(a)
        ctrl=picture(b)
        tile,other,prev=[crop(im,roi)for im in (src,ctrl,picture(previous(1,f)))]
        difference=cv2.absdiff(tile,other)
        proof.append(dict(frame=f,box=roi,sha256=p['sha256'],control=q['sha256'],v4=ref['sha256'],
            diff_y=float(abs(film.luminance(tile.astype('f'))-film.luminance(other.astype('f'))).sum()),
            max_rgb=int(difference.max()),mean_rgb=float(difference.mean()),above8=int((difference.max(2)>8).sum())))
        cells.append((f'F{f}     最大差 {int(difference.max())}',np.hstack([prev,tile,other,cv2.convertScaleAbs(difference,alpha=6.)])))
    grid(folder/'glint.png','01   消失点の等時刻対照   ×2',cells,2,800,'各枠で左から v4、v5、船を非表示、船の有無の差分×6。露光はすべて同じ中心時刻。')
    for f in range(0,sun.END+1):
        primary(file(2,f),2,f)
    a=picture(file(1,360))
    b=picture(file(2,0))
    c=picture(file(2,1))
    for key,v in [('shared',b),('step',c)]:
        child=folder/key
        child.mkdir(exist_ok=True)
        project.match_cut(child,a[:,:,::-1].astype(float),v[:,:,::-1].astype(float))
    nums=list(range(343,376))
    def pick(g):
        if g<=343:return picture(previous(1,g))
        if g>360+SKY_END:return picture(previous(2,g-360))
        return picture(file(1,g)if g<=360 else file(2,g-360))
    tiles=[(f'G{g}   {timecode(g)}',pick(g))for g in nums]
    grid(folder/'sequence.png','01 → 02   火星と題字   連続33コマ',tiles,5,390)
    out=[]
    diff=[]
    for g in [343,344,350,356,360,361,365,370,372,373]:
        s,f=(1,g) if g<=360 else (2,g-360)
        o=picture(previous(s,f))
        n=pick(g)
        out.extend([(f'v4  G{g}',o),(f'v5  G{g}',n)])
        delta=cv2.absdiff(o,n)
        diff.append(dict(G=g,mae=float(delta.mean()),maximum=int(delta.max())))
    grid(folder/'comparison.png','01 → 02   左がv4、右がv5   露光前後を含む',out,4,554)
    focus=[]
    for g in [359,360,361,362]:
        im=pick(g)
        focus.extend([(f'G{g}   題字と火星',crop(im,(280,142,726,486))),(f'G{g}   天の川と明暗境界',crop(im,(0,117,726,486)))])
    grid(folder/'details.png','01 → 02   星と明暗境界   原寸',focus,2,726)
    origins=[OLD/'scene02/final01/qa/shared/match.json',folder/'shared/match.json',folder/'step/match.json']
    records=[]
    for source in origins:
        item=read(source)
        records.append(dict(path=str(source.relative_to(BASE)),delta=item['delta_luma'],diameter=item['diameter_change'],
               pair=[{k:v for k,v in r.items() if k!='terminator_row_392'}for r in item['rows']]))
    result=dict(c1=data['checks']['delta'],minimum=data['summary']['v'],projections=data['checks']['v4_differences'],
        timing=data['checks']['same_time'],differences=diff,controls=proof,assessments=records)
    save(folder/'evidence.json',result)
    print('MEASURED',result['minimum'],[r['delta']for r in records],result['projections'],max(x['max_rgb']for x in proof))


if __name__=='__main__':metrics(*sys.argv[1:])
