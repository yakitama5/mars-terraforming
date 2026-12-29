"""WebKitの再生用に、検証済みファイルを原位置から参照するローカルページを準備する。"""
from timeline import *
from gates import book
import os
from html import escape
from urllib.parse import quote

def screen(stage,index):
    assert stage in ('B','C','D')
    label=f'{stage}{int(index):02}'
    root=book(stage,index)
    if stage=='D':
        video=SOUND
        golden=read(OUT/'rescore/mux.json')
    else:
        golden=read(root/'encoded.json')
        video=BASE/golden['file']
    assert sha(video)==golden['sha256']
    base=OUT/'master_tests/webkit'/label
    base.mkdir(exist_ok=True,parents=True)
    relative=escape(quote(os.path.relpath(video,base)))
    source=base/'index.html'
    source.write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><title>通し再生の検査</title>'
        '<style>body{margin:0;background:black}</style><video playsinline muted preload="auto" '
        f'src="{relative}"></video></html>')
    dump(base/'input.json',dict(source=video,sha=sha(video),page=sha(source),test=sha(HERE/'fullview.js'),
         player=sha(HERE/'room_native.swift')))
    print(label,video.name)

if __name__=='__main__':screen(*sys.argv[1:])
