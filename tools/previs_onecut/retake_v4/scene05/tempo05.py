"""時刻をそろえた実三角形の投影和。画面手前の遮蔽、溶接材のアルファは画像で別に判定。"""
from proof05 import *
def beats(take,source,qa):
    rows=read(source/'beats.json')
    mechanics={r['f']:r for r in read(HERE/'motion02/mechanics.json')['rows']}
    results=[]
    for idx,key in enumerate([-6,24,54,84,114,144]):
        block=[];items=[]
        for r in rows:
            if r['beat']!=key:continue
            f=r['f']
            raw=image(take,f,'previous' if f<0 else 'frames')
            src=source/'gauges'/f'{f}.npy'
            assert sha(src)==r['sha']
            triangles=np.load(src).astype(float)
            # 2倍で実面の重複を消去し、画素換算に戻す。
            mask=Image.new('L',(2560,1440),0)
            cut=ImageDraw.Draw(mask)
            valid=(np.min(triangles,axis=1)<[1280.,720.]).all(1)&(np.max(triangles,axis=1)>[0.,0.]).all(1)
            coords=2*triangles[valid]
            for tri in coords.reshape(-1,6).tolist():cut.polygon(tri,255)
            m=np.array(mask,dtype=bool)
            yy,xx=np.where(m)
            lamp=y(raw)
            m1=np.asarray(mask.resize(raw.size,Image.Resampling.BOX),'f')/255
            if m.any():
                center=[float(xx.mean())/2,float(yy.mean())/2]
                value=float((lamp*m1).sum()/m1.sum())
            else:center=None;value=None
            block.append(dict(r,area=m.sum()/4,position_px=center,patch_Y=value,screen_Y=lamp.mean(),maximum_Y=lamp.max(),
                shell=None if f<0 else mechanics[f]['panels']))
            panel=Image.new('RGB',raw.size,'#17d9de')
            blend=Image.composite(panel,raw,mask.resize(raw.size).point(lambda v:v*.39))
            items.extend([(f'f{f}   G{r["G"]}',raw),(f'{m.sum()/4:8.1f} px2',blend)])
        sheet(qa/f'count_{5-idx}.png',f'カウント{5-idx}　同時刻の投影面　遮蔽・材質の透過は別',items,4,(430,242))
        results.extend(block)
    dump(qa/'countdown.json',results)
    axes=np.arange(len(results))
    def channel(k):return np.array([r[k]for r in results])
    plot(qa/'beats.png','5、4、3、2、1、点火の各前後3コマを抜粋　縦線が各拍　時間軸は抜粋番号',axes,[
       ('f',dict(scene=channel('f'))),('m',dict(left=channel('wall_x'))),('rad',dict(top_arm=channel('arm_z'),jaw=channel('turn'))),
       ('power',dict(water=channel('water'),fire=channel('thrust'))),('px^2',dict(surface=channel('area'))),
       ('Y',dict(full=channel('screen_Y'),peak=channel('maximum_Y')))],list(range(3,42,7)))
    return results
