"""元のv5、監督初回のv6と同構図の原板、新しい採用露光を順に並べる。"""
from show import *
from watch import panels
import room
from rounds import lensfilm,nanokit
from director.launch import FIRST_NEW,LIMIT
from journal import all_tests

PICKS=[
 ('星と火星',1,[27,79,80,83,90,99,106,115,140,198,235,254,255,299,345,360]),
 ('穂と接近',2,[1,198,371,397,421,451,481,498,536,541,543,555]),
 ('投擲と草原',2,[564,595,620,639,655,675,681,685,687,688,689,691,695,706,720,724]),
 ('夕暮れと月',3,[1,7,14,22,28,31,32,60,97,103,104,124,148,177,205,239,277,300]),
 ('窓辺の光と手',4,[1,80,106,110,120,138,156,173,194,215,230,249,265,267]),
 ('設計図と機構',4,[270,290,307,318,325,327,330,350,358,361,363,370,400,423,424,452,469,521]),
 ('旋回と発射台',5,[1,51,75,81,87,94,102,111,121,132,144,151,165,181,192,201]),
 ('上昇と煙幕',5,[210,220,237,256,275,298,316,337,347,359,371,372,373,383,421,451,468,495,544,559,564,570,578,584,592,603]),
 ('月の土と飛行士',6,[1,30,66,90,94,104,110,128,170,183,206,212,226,239,289,331,360]),
 ('金面と船内',7,[1,32,40,56,64,80,95,115,130,156,179,190,212,232,240]),
 ('AURORAと火星',7,[265,271,285,296,307,331,373,405,445,489,510,530,545,559,560])]
KEYS=(1,2,3,4,5,6,7)

def clocks(s,a):
    new=cut.frame(s,a)
    old=int(round(np.interp(new-1,*np.asarray(room.POINTS).T)))+1
    assert OLD[s-1]<old<=OLD[s],(s,a,old)
    if s!=5:assert old==OLD[s-1]+a
    original=number(s,round(cut.camera(a))if s==5 else a)
    return new,old,original

def frames():
    seen=set()
    for j,(name,s,picks)in enumerate(PICKS,1):
        for f in picks:
            k=clocks(s,f)
            assert k[0]not in seen
            seen.add(k[0])
            yield j,s,f,k
    assert seen.issubset(set(range(1,cut.N+1)))

def inspect(still,layers,s,a,g,old_g,earlier):
    record=exposure(listing[g-1],still,layers)
    path=record['native']
    assert g==record['G']
    t=earlier-HEAD[s-1]
    v=old(s,old_g-OLD[s-1])
    initial=FIRST/f'plates/{earlier:04}.png'
    assert sha(initial)==still[earlier-1]['source']
    u,m,n=map(get,(v,initial,path))
    checks=[lensfilm.compare(i[:,:,::-1],n[:,:,::-1])for i in (u,m)]
    top=f'第{s}章   {room.EDIT[s-1][0]}'
    note=dict(scene=s,frame=a,G=g,time=(g-1)/30,from_v5=old_g,earlier=earlier,
              view=path,from_initial=initial,source=v,origin=record['origin'],
              checks=checks,sha256=[sha(i)for i in (v,initial,path)])
    return note,[(f'v5　F{old_g-OLD[s-1]}',u),(f'初回原板　F{t}',m),(f'監督修正　F{a}   G{g}   {(g-1)/30:.3f}秒',n)]

listing=list(cut.reel())

def proof(index):
    root=book('A',index)/'comparison'
    sheets=[]
    proof=[]
    layers=selection()
    still=read(FIRST/'order.json')
    for n,(title,s,seq)in enumerate(PICKS,1):
        records=[]
        for f in seq:
            row,pics=inspect(still,layers,s,f,*clocks(s,f))
            records.append(pics)
            proof.append(row)
        for j in range(0,len(seq),5):
            path=root/f'{n:02}-{j//5+1}.png'
            cells=sum(records[j:j+5],[])
            panels.grid(path,f'第{s}章　{title}',cells,3,470,
                   '左から v5、初回の v6 と同じ画角の原板、再試写用 v6。発射台では左は出来事、中央は画角を基準に照合。')
            sheets.append(dict(file=path,hash=sha(path),scene=s,frames=seq[j:j+5]))
        print('比較',n,title,len(seq),flush=True)
    assert len(proof)==len(list(frames()))
    assert set(r['scene']for r in proof)==set(KEYS)
    assert {v for v,_ in layers.values()}.issubset({r['origin']for r in proof})
    dump(root/'index.json',dict(kit=nanokit.PIN,selected=sha(COMMIT),script=sha(Path(__file__)),rows=proof,panels=sheets))
    print(len(proof),'コマ',len(sheets),'シート')

if __name__=='__main__':
    if len(sys.argv)>1:proof(*sys.argv[1:])
    else:print('比較候補',len(list(frames())))
