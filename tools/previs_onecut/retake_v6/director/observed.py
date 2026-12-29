"""圧縮後も監督の指摘箇所が読めるか。位置、移動方向、周辺のコントラストを再測定。"""
from prepare import *
import cut,math
from row_shift import row_shift
sys.path.insert(0,str(SRC/'moon24d'))
from proof import circle,star
import anchor
from flicker import flicker

from common_motion import decompose

PULSE=(757,797,830,858,882,901)
POINTS=((142,61,100,82),(390,48,135,84),(320,111,125,140),(710,205,100,196),(6,8,132,86))
ARROW=(330,350,370,400,423,424)

def elevation(g,image):
    f=g-1084
    data=anchor.source(3,f)
    cam,lens,_,_,x,y,r=data
    rot=cam[:3,:3]
    if g<=1361:rot,lens,_,x,y,r,_=anchor.camera(f)
    gray=cv2.cvtColor(cv2.resize(image,(1280,720),interpolation=cv2.INTER_CUBIC),cv2.COLOR_BGR2GRAY)
    fit=circle(gray,x,y,r)
    assert fit is not None,g
    ray=rot@np.array([(fit['x']-640)/lens,(360-fit['y'])/lens,-1.])
    alt=math.degrees(math.asin(ray[2]/np.linalg.norm(ray)))
    return dict(G=g,fit=fit,deg=alt,star=star(gray,rot,lens))

def sky(frame):
    rows=[elevation(g,frame(g))for g in range(1261,1385)]
    y=np.array([r['fit']['y']for r in rows])
    heights=np.array([r['deg'] for r in rows])
    stars=[r['star']for r in rows if r['star'] is not None]
    return dict(data=rows,range=[heights.min(),heights.max()],largest_drop=float(np.diff(y).max()),
                star_samples=len(stars),down=sum(bool(x>0) for x in np.diff(y)),
                star_deviation_px=np.percentile(np.linalg.norm(stars,axis=1),[50,95,100]).tolist()if stars else [])

def shared_vertical_path(parts,ignored):
    # 先頭の衝撃と戻りを分けて読む。穂や葉の風は並進の推定に使わない。
    def tracks(points):
        return [[float(r[0])for r in parts[i]] for i in points if i not in ignored]
    return decompose(tracks((0,1,4)),tracks((2,3)))

def impact(frame):
    measured=[]
    for g in PULSE:
        images=[cv2.cvtColor(frame(k),cv2.COLOR_BGR2GRAY)for k in range(g,g+5)]
        scale=images[0].shape[0]/480
        parts=[]
        for region in POINTS:
            box=tuple(int(round(v*scale))for v in region)
            parts.append([row_shift(images[0],img,box,round(24*scale))for img in images[1:]])
        # 最後の衝撃では、中央の山や草の前をマンモスが横切る。数値は保存し、背景の評価からは外す。
        ignored=[1,2,3] if g==901 else []
        measured.append(dict(G=g,parts=parts,occluded=ignored,shared=shared_vertical_path(parts,ignored)))
    seq=[cv2.cvtColor(cv2.resize(frame(g),(320,180),interpolation=cv2.INTER_AREA),
                      cv2.COLOR_BGR2GRAY) for g in range(821,868)]
    pulse=flicker(np.asarray(seq)[:,50:172,59:246])
    return dict(frames=measured,boxes=POINTS,subjects=['木','中央奥の山','中央の穂','右の草','左端の稜線'],band=[821,867],pulse=pulse)

def ink(frame,out):
    points=read(OUT/'arrow34/test1/projection.json')
    proof=read(OUT/'arrow34/test1/report.json')
    rows=[]
    cuts=[]
    for f in ARROW:
        k=str(f)
        scene=points[k]
        assert scene['head']['count']=={'open':3}
        tile=frame(cut.frame(4,f))
        w=tile.shape[1]
        h=tile.shape[0]
        p=np.array(proof['frames'][k]['tip720'])*[w/1280,h/720]
        x,y=np.floor(p).astype(int)
        zoom=tile[y-22:y+22,x-42:x+42]
        assert zoom.shape==(44,84,3)
        close=cv2.resize(zoom,(84*6,44*6),interpolation=cv2.INTER_NEAREST)
        crop=cv2.resize(tile,(1280,720),interpolation=cv2.INTER_CUBIC)
        low,high=np.asarray([scene[key]['box'] for key in ('type','arrow','stem','bar','head')]).transpose(1,0,2)
        center=((low.min(0)+high.max(0))/2).astype(int)
        cx=max(252,min(1280-252,center[0]))
        cy=max(132,min(720-132,center[1]))
        view=crop[cy-132:cy+132,cx-252:cx+252]
        cuts.append(cv2.hconcat([view,close]))
        check=cv2.cvtColor(zoom,cv2.COLOR_BGR2GRAY)
        region=check[15:30,34:51]
        rows.append(dict(f=f,tip=p.tolist(),contrast=np.percentile(region,[5,50,95]).tolist()))
    panel=out/'engines.png'
    sheet=cv2.vconcat(cuts)
    if panel.exists():assert np.array_equal(cv2.imread(str(panel)),sheet)
    else:write(panel,sheet)
    return dict(frames=rows,projection=sha(OUT/'arrow34/test1/projection.json'),tiles=sha(panel))

def observe(frame,out,body=True):
    out.mkdir(parents=True,exist_ok=True)
    ground=impact(frame)
    print('足音の直後　左の木',np.round([r['parts'][0][0][0] for r in ground['frames']],3))
    for n in (2,3):print('草の交互成分',n,ground['pulse'][f'period{n}']['worst'])
    moon=sky(frame)
    print('月　仰角と下降区間',moon['range'],moon['down'],moon['largest_drop'])
    data=dict(moon=moon,grass=ground)
    if body:data['drawing']=ink(frame,out)
    dump(out/'measures.json',data)

def examine(stage,idx):
    import watch
    root=book(stage,idx)
    path=root/'show'
    rec=read(root/'encoded.json')
    rows=read(path/'frames.json')
    assert len(rows)==cut.N and sha(BASE/rec['file'])==rec['sha256']
    def decode(g):
        img=get(path/f'decoded/{g:04}.png')
        assert watch.digest(img.tobytes())==rows[g-1]['rgb']
        return img
    out=path/'observed'
    observe(decode,out)
    dump(out/'queries.json',dict(code=sha(Path(__file__)),measure=sha(out/'measures.json'),film=rec['sha256'],
           frames=sha(path/'frames.json'),projection=sha(SRC/'moon24d/proof.py'),registration=sha(SRC/'director/row_shift.py')))

if __name__=='__main__':examine(*sys.argv[1:])
