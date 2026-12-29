"""I27d。局所の暗点、輝度と色、シャッター処理時間を同条件で比較。"""
from probe import root,get,cv2,np,read,sys,dump
areas={527:(684,412,709,436),503:(483,434,505,458),595:(680,406,696,420),442:(1135,325,1225,355)}
def report(tag):
    target=root/tag
    records={}
    for f,(x,y,x2,y2) in areas.items():
        if not (target/f'{f}.json').exists():continue
        tiles=[]
        records[f]={}
        for key in ('old',tag):
            folder=root/key
            a=get(folder/f'{f}.png')
            data=read(folder/f'{f}.json')
            im=a.astype('f')@np.array([.0722,.7152,.2126],'f')
            d=(cv2.medianBlur(im,5)-im)[y:y2+1,x:x2+1]
            strip=a[290:480,450:800] if f!=442 else a[250:440,930:1280]
            tiles.append(strip)
            stats=dict(seconds=data['seconds'],max_dark=float(d.max()),rms=float(np.mean(d*d)**.5),
                rgb=strip.mean(axis=(0,1))[::-1].tolist(),contrast=float(cv2.cvtColor(strip,cv2.COLOR_BGR2GRAY).std()))
            if f==595:
                stats.update(dark686=float(d[6,6]),dark689=float(d[7,9]))
            if f==527:
                stats.update(dark703=float(d[421-y,703-x]))
                stats['samples']=[dict(rgbt=m[7,7,:4].tolist(),median=np.median(m[5:10,5:10,:4],axis=(0,1)).tolist())for m in np.array(data['traces'])]
            records[f][key]=stats
            print(key,f,*(round(stats[k],2) for k in ['seconds','max_dark','rms','contrast']),stats.get('dark703'))
        assert cv2.imwrite(str(target/f'pair{f}.png'),np.hstack(tiles))
    dump(target/'measure.json',records)
if __name__=='__main__':report(sys.argv[1])
