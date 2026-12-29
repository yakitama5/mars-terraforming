"""評価体表に対し5節の屈曲を解いた結果を原画と同じ1/8コマで適用する。"""


def choose(c,base):
    candidates=[]
    for azimuth in [39,42,45,48,51,54]:
        record=base/f'branch01/flex{azimuth}.json'
        rows=c.read(record)
        assert all(not r['contact_increment_deg'] or r['before'] for r in rows)
        assert all(not r['pressure'] for r in rows if r['frame']<=541)
        if any(r['hits'] for r in rows):continue
        lut={r['frame']:r for r in rows}
        # 脚と鼻の隙間。接触直後の跳ねの小ささと、主穂の先端が画内に残ること。
        score=0.
        for f,u,v in [(539,364,170),(540,340,213),(541,342,230)]:
            x,y=lut[f]['pixel']
            score+=((x-u)/45)**2+((y-v)/70)**2
            score+=max(0,323-x)*.07+max(0,lut[f]['bounds'][1][1]-450)*.06
        score+=max(r['contact_increment_deg'] for r in rows)*.02
        candidates.append((score,azimuth,record,rows))
    return min(candidates),[dict(azimuth=a,score=q)for q,a,_,_ in candidates]


def install(sc,seed,c,folder):
    (_,azimuth,record,rows),scores=choose(c,folder.parent)
    c.write(folder/'reed.json',rows)
    from tremor import press
    press(seed,rows,azimuth)
    return dict(file=str(record),sha256=c.digest(record),azimuth=azimuth,scores=scores)
