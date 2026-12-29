"""変更しない原板、同じ時刻の追加光学、撮り直しを切り分ける。"""
from panels import *
from encoder import *
from plates import intervals

STILLS={1:[60,120,205,306,326,343],2:[218,226,325,370,706,724],
        3:[5,55,124,178,264,300],4:[133,193,299,424,461,521],
        5:[38,93,140,184,212,243],7:[66,120,212,322,433,501]}


def overview(index):
    out=book('A',index)/'continuation'
    out.mkdir(exist_ok=True,parents=True)
    assert sha(ORIGINAL)==ORIGINAL_SHA
    sequence=list(records())
    old=reference()
    groups=[]
    for s in range(1,8):
        entries=[r for r in sequence if r['scene']==s]
        exact=[]
        optics=[]
        fresh=[]
        unchanged=hashlib.sha256()
        for r in entries:
            f=r['frame']
            if r['shoot']:
                fresh.append(f)
                continue
            k=r['old_frame']
            path=ingest(r,False)
            assert path==previous(s,k)
            v4=old[int(r['old_G'])-1]
            assert v4['source']==sha(path)==r['input_hash']
            if r['emulsion']>0:
                optics.append(f)
            else:
                exact.append(f)
            unchanged.update(bytes.fromhex(v4['source']))
        groups.append(dict(scene=s,frames=len(entries),intact=intervals(exact),unchanged=len(exact),
                optical=intervals(optics),additional=len(optics),shot=intervals(fresh),capture=len(fresh),
                originals_sha256=unchanged.hexdigest()))
        if s in STILLS:
            assert set(STILLS[s])<=set(exact)
            tiles=[]
            for f in STILLS[s]:
                r=sequence[global_frame(s,f)-1]
                k=int(r['old_frame'])
                tiles.append((f'v4   K{k}     v5   F{f}   G{r["G"]}',picture(BASE/r['input'])))
            grid(out/f'{s:02}.png',f'0{s}   同じ原画を使う範囲',tiles,2,721,
                 '原画の照合。完成版のH.264の復号結果は本番工程で別に確認する。')
    parts=spans(sequence)
    save(out/'source.json',dict(script=sha(Path(__file__)),v4=ORIGINAL_SHA,original=sha(OLD/'master/01/frames.json'),
         identity=sum(d['unchanged']for d in groups),optics=sum(d['additional']for d in groups),
         reshoot=sum(d['capture']for d in groups),preservable=sum(b-a for a,b,g in parts if g),
         groups=groups))
    print(read(out/'source.json')['identity'],read(out/'source.json')['optics'],read(out/'source.json')['reshoot'])


if __name__=='__main__':overview(*sys.argv[1:])
