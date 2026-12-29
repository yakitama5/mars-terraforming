"""同一視点での記録フィルム処理と、旧原画との比較を分ける。"""
from clockwork import *
from panels import *


def original(t,home):
    if t<=0:return previous(5,263+t)
    if t>360:return previous(7,t-360)
    return home/f'frames/{t:04}.png'


def inspect(output,home,film_times):
    output.mkdir(exist_ok=True,parents=True)
    details=output/'film'
    details.mkdir(exist_ok=True)
    log={}
    for t in film_times:
        src=original(t,home)
        info=read(src.with_suffix('.json'))
        assert info['sha256']==sha(src)
        a=picture(src)
        metrics={}
        b=film.develop(a,t,metrics)
        # 混合量が1階調未満の端点は丸めで原板と同一のままになりうる。
        if film.opacity(t)==0:assert metrics['identical']
        if film.opacity(t)>.02:assert not metrics['identical'],(t,metrics)
        if 24<=t<=318:
            assert metrics['sigma']>3.5 and metrics['corner_loss']>.09
        if t in (45,212,360,419):
            assert np.array_equal(b,film.develop(a,t))
        dst=details/f'{t:04}.png'
        png(dst,b)
        log[str(t)]={**metrics,'source':info['sha256'],'developed':sha(dst)}
    inp=lambda t:picture(original(t,home))
    mat=lambda t:picture(details/f'{t:04}.png')
    for k,times in enumerate([[45,98,136,212],[265,289,345,360]]):
        cells=[]
        for t in times:
            cells.extend([(f'v4   F{t}',picture(previous(6,t))),(f'v5   F{t}   現像前',inp(t)),
                    (f'v5   F{t}   記録フィルム  {film.opacity(t):.1%}',mat(t))])
        grid(output/f'film-full{k+1}.png','06   記録フィルム   構図と光学の比較',cells,3,560,
            '左は旧原画。中央と右は同じ原板。レンズや画面中心を動かす処理は入れない。')
    for k,areas in enumerate([[(45,645,233),(94,260,284),(98,272,310),(136,370,55)],
                              [(212,345,125),(265,462,162),(289,301,13),(360,384,88)]]):
        cells=[]
        for t,x,y in areas:
            raw=inp(t)
            clean=film.develop(raw,t,noisy=False)
            field=mat(t)
            for name,a in [('原板',raw),('粒状以外の処理',clean),('記録フィルム',field)]:
                cells.append((f'F{t}   {name}',crop(a,(x,y,520,338))))
        grid(output/f'film-1to1-{k+1}.png','06   等倍   表面と光のにじみ、輝度に応じた粒状性',cells,3,520,
            '追加粒子は同一時刻なら処理順序を変えても一致。輝度、粒子、周辺光量の記録は film.json に収録。')
    for key,times in [('entry',[-21,-20,-18,-13,-7,-1,0,1,9,14,20,24,29,30,45]),
                      ('exit',[289,315,319,330,340,345,355,359,360,361,365,375,390,405,415,419,420,421,437,461])]:
        times=[t for t in times if t in film_times]
        cells=[]
        for t in times:
            s=5 if t<=0 else 7 if t>360 else 6
            f=t+263 if s==5 else t-360 if s==7 else t
            cells.append((f'S{s}   F{f}    {film.opacity(t):.3%}',mat(t)))
        grid(output/f'film-{key}.png','05 → 06   煙から粉へ' if key=='entry' else '06 → 07   記録フィルムから船内へ',cells,4,400,
             '数値は新しい効果全体の混合率。元の光学と露光は維持。')
    ts=list(range(-25,427))
    alpha=[film.opacity(t) for t in ts]
    assert max(abs(np.diff(alpha)))<.045
    assert [t for t in ts if film.opacity(t)>0]==list(range(-19,420))
    assert all(film.opacity(t)==1 for t in range(24,319))
    mid=log['45']['sigma']
    curves(output/'envelope.png','05 → 06 → 07   煙の入りと金面でのフェード',ts,
        [('追加効果   0–1',{'乳剤の混合率':alpha}),
         ('中間調の輝度標準偏差  8 bit',{'F45の実測を基準とした追加層':[mid*u for u in alpha]})],
         [-20,0,24,94,143,212,289,318,360,390,420],'横軸は月面の章内コマ。0 は射場の最後、360 は月面の最後、420 は次章の60コマ目。')
    data=dict(algorithm=sha(SRC/'scene06/film.py'),frames=log,
              fade_in=[-20,24],fade_out=[318,420],max_alpha_step=float(max(abs(np.diff(alpha)))),
              register='screen center fixed',mix=alpha,start=ts[0])
    save(output/'film.json',data)
    return data


TESTS=[-21,-20,-18,-13,-7,-1,0,1,9,14,20,24,29,30,45,94,98,136,212,265,289,315,319,
       330,340,345,355,359,360,361,365,375,390,405,415,419,420,421,437,461]


if __name__=='__main__':
    out=VAULT/'A'/sys.argv[1]/'06'
    base=VAULT/'scene06'/sys.argv[2]
    inspect(out,base,[t for t in TESTS if original(t,base).exists()])
