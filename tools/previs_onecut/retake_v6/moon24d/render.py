"""差替え分の露光だけ保存。すべての出力名は1始まり通しコマ。"""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from pathlib import Path
import cv2
import anchor as a
from timeline import dump, read, sha, number


def develop(f):
    g=number(3,f)
    src=a.PLATES/f'{g}.png'
    log=read(src.parents[1]/'log'/f'{g}.json')
    assert log['G']==g and log['source']==sha(src)
    before=a.plate(g)
    t=monotonic()
    image=a.apply(before,3,f)
    elapsed=monotonic()-t
    dst=a.ROOT/'plates'/src.name
    assert cv2.imwrite(str(dst),image)
    return dict(G=g,f=f,original=log['source'],output=sha(dst),seconds=elapsed)


def main():
    cv2.setNumThreads(1)
    (a.ROOT/'plates').mkdir(exist_ok=True,parents=True)
    assert sha(a.STILL)=='7dfbbef3d8755ecdd8ade1404fdb12323c8c4d137ce6e3744e85484a0124e069'
    code=sha(a.__file__)
    t=monotonic()
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(develop,range(32,278),buffersize=4))
    assert sha(a.__file__)==code and len({p['output'] for p in rows})==246
    elapsed=monotonic()-t
    dump(a.ROOT/'exposures.json',dict(code=code,renderer=sha(Path(__file__)),grid=sha(a.valley.PATH),volume=sha(a.valley.__file__),still=sha(a.STILL),
        sky_reference=sha(a.PLATES/'1359.png'),wall_seconds=elapsed,frames=rows))
    print(len(rows),elapsed)


if __name__=='__main__':
    main()
