"""第4章の上映番号で選んだ原画を収集し、同じ人物・図面の動きで比較する。"""
from collections import Counter
import shutil
import sys
import time
import cv2
import numpy as np

sys.dont_write_bytecode = True
from library8 import BASE, OUT, NEGATIVE, FIRST, LAST, ENTRY, EXIT, PULL, RETURN, ref, load, write, sha
from lift8 import START, STOP, RIBS, BOUNCE
from closing8 import STAY, END
from lining8 import LINING, selected as hem_frames
from reveal8 import RISE, FIRST_RIB, LAST_RIB
from graphite8 import MARK, START_PEN, END_PEN
from fibre8 import FIBRE
from review8 import original, candidate
from measure8 import room, wire, luma

sys.path.insert(0,str(BASE/'retake_v8'))
from landscape import coast
import clock8

# Paper01 の線材が最初に減衰する時刻。G1887〜1889の再露光は比較用。
PICKUP = 506


def receipt(row):
    state = row['knuckle40']
    hits = state['contacts']
    assert not any(hits[k]['hits_after'] for k in ('pen','rule','band','chin'))
    assert hits['hem']['hits_before']==hits['hem']['hits_after']
    return dict(chin=hits['chin']['after'],pen=hits['pen']['after'],rule=hits['rule']['after'],
                band=hits['band']['after'],seam_intersections=hits['hem']['hits_after'],
                graphite=row['graphite'])


def check(path):
    index = load(path/'order.json')
    assert [r['G'] for r in index]==list(range(FIRST,LAST+1))
    assert len({r['source'] for r in index})==len(index)
    hold = any(r['take']==STAY for r in index)
    assert sorted(p.name for p in (path/'plates').glob('*.png'))==[f'{i:04}.png' for i in range(FIRST,LAST+1)]
    for r in index:
        name = f"{r['G']:04}.png"
        assert r['source']==sha(path/'plates'/name)
        assert r['from_sha']==sha(NEGATIVE/name)
        f = r['G']-FIRST+1
        if hold and f>=PICKUP:
            assert r['take']==STAY
        elif f>STOP:
            assert r['source']==r['from_sha']
        else:
            assert r['take']!=STAY
    return index


def chapter(desk, lift, hem=None, early=None, ink=None, hold=None):
    assert desk in (PULL,RETURN) and lift in (RIBS,BOUNCE)
    assert hem is None or (desk==RETURN and hem==LINING)
    altered = hem_frames() if hem else set()
    assert early is None or (lift==BOUNCE and early==RISE)
    bright = set(range(FIRST_RIB+1,LAST_RIB)) if early else set()
    assert ink is None or (hem==LINING and ink in (MARK,FIBRE))
    lines = set(range(START_PEN+1,END_PEN)) if ink else set()
    assert hold is None or (hold==STAY and lift==BOUNCE)
    end = END if hold else STOP
    assert (FIRST,LAST)==(1+clock8.HEAD[3],clock8.HEAD[4]) and clock8.CALLS[0]==1857
    control = load(OUT/'control.json')
    assert control['original']==sha(NEGATIVE.parent/'order.json')
    signatures = dict(control=sha(OUT/'control.json'))
    if hold:
        extra = OUT/'control_close.json'
        extension = load(extra)
        assert [r['F'] for r in extension]==list(range(STOP+1,END+1))
        for r in extension:
            prior = control['frames'][r['F']-1]
            assert dict(prior,difference=0)==r
            prior.update(r)
        signatures.update(control_close=sha(extra))
    start = time.monotonic()
    rows, probes = [],[]
    measured = Counter()
    old_prev = new_prev = region_prev = None
    target = OUT/'plates'
    target.mkdir(exist_ok=True)
    for f,g in enumerate(range(FIRST,LAST+1),1):
        old = original(g)
        prior = control['frames'][f-1]
        assert prior['G']==g and prior['F']==f
        name = f'{g:04}.png'
        record = dict(F=f,G=g)
        if ENTRY<=f<=EXIT or START<=f<=end:
            assert prior['difference']==0
            source = desk if f<=EXIT else lift
            if f in altered:
                source = hem
            if f in lines:
                source = ink
            if f in bright:
                source = early
            if hold and f>=PICKUP:
                source = hold
            new,raw = candidate(source,g)
            source_path = OUT/source/'prints'/name
            record['seconds'] = raw['seconds']
            if f<=EXIT:
                record['contact'] = receipt(raw)
                record['regions'],region_prev = room(f,old,new,raw,region_prev)
                if source in (MARK,FIBRE):
                    record['graphite8'] = raw['graphite8']
                if source==FIBRE:
                    record['fibre8'] = raw['fibre8']
            else:
                record['ribs'] = wire(f,old,new,raw)
                record['tilt'] = raw['launch']['degrees']
                record['paper_plane'] = raw['lift8']['planes']
        elif g<=coast.END:
            source = 'coast'
            new = coast.after(g,old)
            source_path = coast.HANDOFF/name
        else:
            source = 'V7'
            source_path = NEGATIVE/name
            new = old
        measured[source] += 1
        assert new.shape==(720,1280,3) and new.dtype==np.uint8
        digest = sha(source_path)
        if not (target/name).is_file() or sha(target/name)!=digest:
            temp = target/(name+'.writing')
            shutil.copyfile(source_path,temp)
            temp.replace(target/name)
        rows.append(dict(G=g,source=digest,from_sha=prior['source'],take=source))
        low,high = luma(old),luma(new)
        delta = cv2.absdiff(old,new)
        # 白飛び・黒つぶれは3チャンネルが同時に端に張り付いた画素として数える。
        for key,level in (('white',255),('black',0)):
            a,b = ((img==level).all(axis=2) for img in (old,new))
            distance = np.abs(low[b&~a]-level)
            record[key] = dict(before=int(a.sum()),after=int(b.sum()),new=len(distance),
                               beyond_five=int((distance>5.).sum()),max_delta=float(distance.max(initial=0.)))
        record.update(take=source,mae=float(delta.mean()),peak=int(delta.max()),
                      Y=[float(low.mean()),float(high.mean())])
        if old_prev is not None:
            record['step'] = [float(cv2.absdiff(a,b).mean()) for a,b in
                              ((low,old_prev),(high,new_prev))]
            assert record['step'][1] > 0
        old_prev,new_prev = low,high
        probes.append(record)
        if f%30==0:
            print('VERIFIED pickup',g,round(time.monotonic()-start,2),flush=True)
    assert measured[desk]==EXIT-ENTRY+1-len(altered|lines)
    assert measured[lift]==(PICKUP if hold else STOP+1)-START-len(bright)
    if hold:
        assert measured[hold]==END-PICKUP+1
    assert measured[LINING]==len(altered-lines) and measured[RISE]==len(bright)
    if ink:
        assert measured[ink]==len(lines)
    write(OUT/'checks.json',dict(probes=probes,takes=dict(measured),
          seconds=time.monotonic()-start,**signatures))
    write(OUT/'order.json',rows)
    check(OUT)
    print('VERIFIED chapter',len(rows),dict(measured),flush=True)


if __name__=='__main__':
    if sys.argv[1:]==['check']:
        print('VERIFIED',len(check(OUT)))
    else:
        chapter(*sys.argv[1:])
