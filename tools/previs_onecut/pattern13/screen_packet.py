"""本人が指定した試写区間の縮小連続画と音量波形の提示。--send の時だけ Claude Code で審査。"""
import argparse
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import film  # 撮影と同じ上映時計を参照
from clock9 import check


def roster(first,last,step):
    # 最後の一枚を原寸で出さない。末尾に余りが出ても最低二枚一組とする。
    check(1<=first<last and 1<=step<=90 and first+step<=last,'試写の抽出区間')
    n=1+(last-first)//step
    check(n<=24*10,'一度の提示は240コマ以内')
    while n:
        count=min(n,23 if n==25 else 24)
        yield dict(g=first,count=count,step=step)
        first+=step*count
        n-=count


def packet(reel,task,first,last,step):
    check(reel.first<=first<last<=reel.last,'試写の上映範囲')
    check(1<=len(task)<=2100 and not any(s in task.lower() for s in
          ('://','/users/','file:','token','authorization','password','secret','@','\\')),
          '審査文の内容を確認')
    from movie_review import proof
    content=[dict(type='text',text=task)]
    records=[]
    for ask in roster(first,last,step):
        page=reel.page(**ask)
        records.append(proof(reel,ask,page))
        content.append(page[0])
        content.append(dict(type='image',source=dict(type='base64',media_type='image/jpeg',
                                                     data=page[1]['data'])))
    return dict(type='user',message=dict(role='user',content=content)),records


def cross(args):
    from critic import MODEL
    from movie_review import Reel, receipts
    journal=receipts(args.label)
    prompt=journal.parent/'prompt.txt'
    check(prompt.is_file() and not prompt.is_symlink(),'審査文')
    result=journal.parent/'review.json'
    check(not result.exists() and not journal.exists(),'既存の審査記録')
    reel=Reel(args.movie,args.origin,motion_preview=True)
    message,rows=packet(reel,prompt.read_text(),args.first,args.last,args.step)
    wire=(json.dumps(message,ensure_ascii=False)+'\n').encode()
    # プロジェクトから切り離した空の作業場所。外部ツール、Read、MCPの権限を与えない。
    cmd=['claude','-p','--model',MODEL,'--input-format','stream-json',
         '--output-format','stream-json','--verbose','--tools','','--strict-mcp-config',
         '--disable-slash-commands','--no-session-persistence','--permission-mode','dontAsk',
         '--setting-sources','user']
    print('指定区間 G',args.first,args.last,'間隔',args.step,'縮小ページ',len(rows),flush=True)
    if not args.send:
        print('未送信')
        return
    with TemporaryDirectory() as empty:
        run=subprocess.run(cmd,cwd=empty,input=wire,capture_output=True,timeout=600)
    outputs=[json.loads(row) for row in run.stdout.splitlines() if row.strip()]
    if not outputs and run.returncode:
        raise ValueError('Claude Code 起動不可 '+str(run.returncode))
    replies=[row for row in outputs if row.get('type')=='result']
    check(len(replies)==1,'Claude Code 応答なし')
    reply=replies[0]
    check(run.returncode==0 and not reply.get('is_error',True),'審査未完了')
    check(MODEL in reply.get('modelUsage',{}),'モデル')
    check(not reply.get('permission_denials',[]),'権限')
    check(not any(item.get('type')=='tool_use' for row in outputs
              if row.get('type')=='assistant' for item in row['message']['content']),'ツール使用')
    # 受け取った返答に列挙されたページと、送ったJPEGの指紋を critic.py で再比較する。
    with journal.open('x') as log:
        for row in rows:
            print(json.dumps(row),file=log)
    with result.open('x') as target:
        json.dump(reply,target,ensure_ascii=False)
    print('回答保存',args.label,sum(x['count'] for x in rows))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('movie',type=Path)
    cli.add_argument('origin',type=int)
    cli.add_argument('label')
    cli.add_argument('first',type=int)
    cli.add_argument('last',type=int)
    cli.add_argument('step',type=int)
    cli.add_argument('--send',action='store_true')
    cross(cli.parse_args())
