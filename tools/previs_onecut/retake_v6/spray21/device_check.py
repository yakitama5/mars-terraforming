"""追加撮影の各ログを一度ずつ集計。照合中の差し替えも検出する。"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'master'))
import metal
from timeline import *
from gates import book

def run(stage,index):
    assert stage=='C'
    root=book(stage,index)
    prior=metal.inspect
    seen={}
    def once(folder,s,expected):
        # master/metal は再撮影の採用コマごとに同じ全件検査を呼ぶ。
        # 数百枚の同じロールを読み直す代わりに、検査の終了時に全体を再照合。
        key=folder,s,tuple(expected)
        if key not in seen:seen[key]=prior(*key)
        return seen[key]
    metal.inspect=once
    try:metal.run(stage,index)
    finally:metal.inspect=prior
    listing=read(root/'order.json')
    checked=0
    for (folder,s,expected),record in seen.items():
        if folder.name.startswith('stockSpray'):
            replay=prior(folder,s,expected)
            assert replay==record and s==5
            for item in replay['measured']:
                f=item['frame']
                t=listing[number(s,f)-1]
                assert t['input_hash']==item['hash'] and t['receipt']==item['receipt']
                assert BASE/t['input']==folder/f'frames/{f:04}.png'
                assert t['water_proof'] and t['water_vote']
                checked+=1
    assert checked==321
    print('WATER DEVICES',checked)

if __name__=='__main__':run(*sys.argv[1:])
