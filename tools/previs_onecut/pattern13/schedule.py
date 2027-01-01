"""パターン13の上映時計。撮影と現像は同じG、複数の露光も1コマに数える。"""
from bisect import bisect_right
from dataclasses import dataclass
from itertools import groupby
import json
from pathlib import Path
import re

from film import OUT, ROOT
from clock9 import check, frames, load, save, sha

START=(1291,1381,1501,1621,1711,1771,1891,2011,2131,2221,2281,2326)
FIRST, NEXT=START[0],2371
DISSOLVE, OBJECTIVE=2266,2313
TABLE=ROOT/'assets/current/edit.json'
BASELINE="b3f4383edd0ede92791faa9a679b98170f2a61ad1febf8cc2fbe0f0982b10ee2"


@dataclass(frozen=True)
class Unit:
    key: str
    folder: str
    scene: str
    first: int
    last: int
    samples: int

    def includes(self,g):
        return self.first<=g<=self.last


UNITS=(Unit('sea','Sea','sea.orbit',FIRST,1710,128),
       Unit('bench','Bench','bench.workshop',1711,2010,160),
       Unit('window','Window','window.observation',2011,OBJECTIVE,128),
       Unit('moon','Camera','optics.moon',DISSOLVE,NEXT-1,256))


def scope(g):
    check(FIRST<=g<NEXT,f"パターン13の範囲外 G{g}")
    return tuple(u for u in UNITS if u.includes(g))


def scene_number(g):
    check(FIRST<=g<NEXT,f"絵コンテ外 G{g}")
    n=bisect_right(START,g)
    return n,g-START[n-1]+1


def picks(spec):
    check(re.fullmatch(r"all|\d+(?:\.\.\d+)?(?:,\d+(?:\.\.\d+)?)*",spec),spec)
    return sorted(frames(spec,FIRST,NEXT-1))


def intervals(numbers):
    pieces=[]
    for _,pairs in groupby(enumerate(numbers),lambda pair:pair[1]-pair[0]):
        seq=[p[1] for p in pairs]
        pieces.append(f"{seq[0]}..{seq[-1]}" if len(seq)>1 else str(seq[0]))
    return ",".join(pieces)


def name(value):
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",value),f"テイク名 {value}")
    return value


def inside(home,relative):
    # 別PCでも相対パスを保持し、元のファイルと別名のリンクを区別する。
    rel=Path(relative)
    check(rel.parts and not rel.is_absolute() and '..' not in rel.parts,relative)
    result=home/rel
    check(home==home.resolve() and result.resolve()==result,result)
    return result


def folder(group,take):
    return inside(OUT,Path(name(group))/name(take))


def once(file,data):
    if file.exists():
        # 再検査では (値,G) が配列へ、G の整数キーは文字列へ変わる。
        # 保存時と同じ JSON 表現に揃え、値の変化だけを拒む。
        core=json.loads(json.dumps(data,ensure_ascii=False,allow_nan=False))
        check(load(file)==core,f"登録済みの内容が違います。別名を指定 {file}")
    else:
        save(file,data)


def baseline():
    identity=sha(TABLE)
    check(load(TABLE)['movie']==BASELINE and sha(TABLE)==identity,'改訂1の上映表')
    return identity
