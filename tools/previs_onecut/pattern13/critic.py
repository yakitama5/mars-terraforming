"""試写MP4と独立レビューで提示したページを照合。採否と聴音は別に判断する。"""
from pathlib import Path
import argparse
import re

from movie_review import Reel, receipts, repeat
from clock9 import check, sha, load
from schedule import OUT, FIRST, NEXT, START, intervals, once, inside

MODEL='claude-opus-5-6'


def report(reel,label):
    directory=receipts(label).parent
    review=inside(directory,'review.json')
    response=load(review)
    check(not response.get('is_error',True) and response.get('subtype')=='success','レビュー実行')
    check(MODEL in response.get('modelUsage',{}), '指定モデルの実行情報なし')
    check(not response.get('permission_denials',[]), '独立レビューに未許可の操作あり')
    body=response['result']
    check('VERDICT' in body and 'BLOCKED' not in body.split('VERDICT')[0],'評価未了')
    # 原文は本人用の検品記録だけに入れる。呼出し履歴、設定、会話ID、課金情報を含めない。
    text=body.split('VERDICT',1)[0].strip()+'\nVERDICT'+body.split('VERDICT',1)[1].splitlines()[0]
    check(not re.search('://|/Users/|secret|token|signature|password|authorization',text,re.I),
          'レビュー原文の共有範囲を要確認')
    records=repeat(reel,label)
    pages=[]
    numbers=set()
    mentioned=set()
    for record in records:
        line={k:record[k] for k in ('g','count','step','jpeg')}
        line['cited']=line['jpeg'][:12] in body
        frames=set(range(line['g'],line['g']+line['count']*line['step'],line['step']))
        numbers.update(frames)
        if line['cited']:
            mentioned.update(frames)
        pages.append(line)
    check(mentioned, 'レビュー本文と照合できるページなし')
    return dict(movie=reel.signature,first=reel.first,last=reel.last,reviewer=MODEL,
                name=label,response=sha(review),pages=pages,presented=intervals(sorted(numbers)),
                cited=intervals(sorted(mentioned)),presented_count=len(numbers),cited_count=len(mentioned),
                scope='MP4から抽出した画像と左右の波形。ページに含まれる範囲であり、聴音・等速試写を含まない。',
                judgement=text)


def coverage(reel,labels):
    """部分試写と全編を混ぜず、同一上映物に対する読取範囲の和を返す。"""
    check(labels and len(labels)==len(set(labels)), '検査名の重複')
    reports=[report(reel,label) for label in labels]
    shown,cited=set(),set()
    for row in reports:
        for page in row['pages']:
            g,step,count=(page[k] for k in ('g','step','count'))
            frames=range(g,g+step*count,step)
            shown.update(frames)
            if page['cited']:
                cited.update(frames)

    def window(a,b):
        subset=set(range(max(a,reel.first),min(b,reel.last)+1))
        return dict(frames=len(subset),presented=len(subset&shown),cited=len(subset&cited),
                    unshown=intervals(sorted(subset-shown)),uncited=intervals(sorted(subset-cited)))
    parts=[window(a,b-1) for a,b in zip(START,(*START[1:],NEXT))]
    return dict(movie=reel.signature,first=reel.first,last=reel.last,reviewer=MODEL,
                screening=window(reel.first,reel.last),pattern13=window(FIRST,NEXT-1),
                cuts=parts,reviews=reports,
                scope='同一映像の提示と回答内の参照を重複せず集計した。動作の判断、聴音、監督の採否は別に記す。')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('movie',type=Path)
    p.add_argument('first',type=int)
    p.add_argument('name')
    p.add_argument('output',type=Path)
    p.add_argument('--also',nargs='+',help='同一の試写を調べた別の検査名も加え、参照した範囲を集計する')
    a=p.parse_args()
    root=(OUT/'Check').resolve(strict=True)
    check(a.output.suffix=='.json' and a.output.resolve().is_relative_to(root),'検品先')
    reel=Reel(a.movie,a.first,motion_preview=True)
    if a.also:
        union=coverage(reel,[a.name,*a.also])
        once(a.output,union)
        print('パターン13',union['pattern13'])
        raise SystemExit
    decision=report(reel,a.name)
    once(a.output,decision)
    print(a.name,len(decision['pages']),'ページ',decision['presented_count'],'コマ提示',
          decision['cited_count'],'コマを回答と照合')
