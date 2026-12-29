"""画面全体で埋もれやすい素材の細部。採用原板と復号画像を原寸で同じ範囲に切る。"""
from prepare import *
import cut, watch
from edge_fidelity import edge_fidelity

# 720pでの左上座標。時間は上映時計。第5章は点火後の物理時計から144引く。
SPOTS = (
    (1,90,444,469,'船体と巻き帯'), (1,90,680,215,'太陽電池'), (1,231,511,97,'火星の起伏'),
    *((1,f,306,350,'翼の遠景') for f in range(229,234)),
    (2,481,449,89,'穂と芒'), (2,620,899,109,'背と耳の毛'), (2,655,201,12,'逆手と槍'),
    (2,655,168,325,'狩人の肩と衣装'), (3,177,493,138,'月の海'),
    (3,177,100,53,'雲の縁と奥行き'), (4,120,80,80,'模型と窓'), (4,120,68,305,'笠と支柱'),
    (4,120,859,303,'顎と親指'), (4,307,3,281,'書斎の天板'), (4,307,551,298,'鉛筆と指'),
    (4,370,377,298,'引出線と図面'), (5,237,52,123,'桁と注水'),
    (5,237,350,418,'配管とノズル'), (5,237,839,427,'蒸気と濡れた床'),
    (5,298,446,212,'下部の金属と継ぎ目'), (5,337,359,306,'排気と橙の反射'),
    (6,85,679,265,'足跡の周縁'), (6,212,12,96,'着陸船の支柱と金箔'),
    (6,212,513,316,'腕の蛇腹とホース'), (7,56,151,106,'面体の縁と継手'),
    (7,56,399,322,'金バイザーの映り込み'), (7,405,53,376,'船体と噴射口'),
    (7,405,833,182,'火星の斜面'),
)

def collect(stage,idx,spots=SPOTS):
    root=book(stage,idx)
    rec=read(root/'encoded.json')
    assert sha(BASE/rec['file'])==rec['sha256']
    home=root/'show'
    rows=read(home/'frames.json')
    assert len(rows)==cut.N
    out=home/'materials'
    out.mkdir(exist_ok=True)
    views=[]
    keys=[]
    for n,(s,f,x,y,label) in enumerate(spots):
        g=cut.frame(s,f)
        row=rows[g-1]
        assert (row['G'],row['scene'],row['frame'])==(g,s,f)
        src=home/f'plates/{g:04}.png'
        assert sha(src)==row['source']
        before=get(src)
        after=get(home/f'decoded/{g:04}.png')
        assert after.shape==before.shape and watch.digest(after.tobytes())==row['rgb']
        h,w=before.shape[:2]
        a,b=round(x*w/1280),round(y*h/720)
        width,height=round(316*w/1280),round(202*h/720)
        assert 0<=a<=w-width and 0<=b<=h-height
        pair=[m[b:b+height,a:a+width] for m in (before,after)]
        y709=np.array([[.0722,.7152,.2126]],'f')
        q=edge_fidelity(*(cv2.transform(m,y709) for m in pair))
        result=dict(scene=s,frame=f,G=g,title=label,box=[a,b,width,height],source=row['source'],rgb=row['rgb'],**q)
        print('S%d F%03d'%(s,f),label,q['n'],*[round(v,4) if v is not None else '-' for v in (q['gain'],q['cosine'],q['mae'])])
        title=np.full((28,width*2+1,3),22,np.uint8)
        for text,x0 in [('S%d F%d   G%d'%(s,f,g),4),('DECODED %dp'%h,width+5)]:
            cv2.putText(title,text,(x0,19),cv2.FONT_HERSHEY_SIMPLEX,.47,(227,227,227),1,cv2.LINE_AA)
        views.append(np.vstack((title,np.hstack((pair[0],np.zeros((height,1,3),np.uint8),pair[1])))))
        path=out/('plate_%02d.png'%(n//4+1))
        result.update(plate=path,index=n%4)
        keys.append(result)
        if len(views)==4 or n==len(spots)-1:
            assert cv2.imwrite(str(path),np.vstack(views))
            views.clear()
    dump(out/'result.json',dict(file=rec['sha256'],ledger=sha(home/'frames.json'),
        code=sha(Path(__file__)),operator=sha(SRC/'director/edge_fidelity.py'),patches=keys,
        sheets=[dict(plate=r['plate'],sha=sha(r['plate']))for r in keys[::4]]))

if __name__=='__main__':collect(*sys.argv[1:])
