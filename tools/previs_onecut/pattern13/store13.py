"""改訂1に重ねる本人用の差分。原本・旧書庫には一切書き込まない。"""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

from schedule import ROOT, OUT, BASELINE, UNITS, FIRST, NEXT, folder, name, inside, once, baseline, check, sha, load
sys.path.insert(0,str(ROOT/'current'))
import kit
from people.origin import receipts

REPO=ROOT.parents[1]
OLD=ROOT/'assets/current/publish'
REPLACE={'screening','quality','engine','model_ledger','pattern_13'}
BUNDLE='Dear_Mars_'
ROLES=('navigator','astronomer')


def rel(path):
    text=path.relative_to(REPO).as_posix()
    kit.safe(text)
    return text


def specs(files):
    entries={}
    for value in files:
        path,digest=value if isinstance(value,tuple) else (value,None)
        key=rel(path)
        check(key not in entries and path.resolve()==path and path.is_file(),key)
        entries[key]=(path,digest)
    check(entries,'空の書庫')
    return entries


def archive(home,key,group,files):
    """新規書庫だけを作成。再実行時は中身と原本の一致を調べる。"""
    check(re.fullmatch(r'r2_[a-z][a-z0-9_]*',key) and 1<=group<=5,key)
    sources=specs(files)
    label=kit.FOLDERS[group-1]
    target=home/label/(BUNDLE+key+'.zip')
    check(target.resolve()==target,target)
    if target.exists():
        entries=kit.manifest(target)
        check(entries.keys()==sources.keys(),f'登録済みの項目が異なる {key}')
        for k,(path,digest) in sources.items():
            check(entries[k]==sha(path) and (digest is None or entries[k]==digest),f'別テイクが必要 {k}')
        info=dict(file=target.name,bytes=target.stat().st_size,entries=len(entries),sha256=sha(target))
    else:
        info=kit.make(target,sources)
        entries=kit.manifest(target)
    info.update(raw=sum(p.stat().st_size for p,_ in sources.values()),edit=group==2,folder=label)
    # 圧縮ストリームを一度通して、全項目の実データと書庫内目録も照合。
    with zipfile.ZipFile(target) as data:
        for path,digest in entries.items():
            with data.open(path) as part:
                check(kit.fingerprint(part)==digest,path)
    once(home/'logs'/(key+'.json'),info)
    print(label,key,info['entries'],info['bytes'],info['sha256'],flush=True)
    return info,dict(key=key,group=group,entries=[dict(file=k,sha256=v) for k,v in sorted(entries.items())])


def figures():
    """生成入力、工程と8K原本、骨を得た派生。接続先や署名付きURLは含めない。"""
    stage=OUT/'Tripo'
    sheet=load(stage/'inputs.json')
    yield stage/'inputs.json'
    for role in ROLES:
        entry=sheet[role]
        here=stage/role
        check(sha(inside(REPO,entry['source']))==entry['source_sha256'],role)
        check(set(entry['views'])=={'front','back','left','right'},role)
        for view,ref in entry['views'].items():
            file=here/'inputs'/(view+'.png')
            check(rel(file)==ref['path'],file)
            yield file,ref['sha256']
        for step,record in receipts(here).items():
            receipt=here/(step+'.json')
            if step in ('04_export','08_rig_export'):
                ref=record['file']
                rig='_rigged' if step=='08_rig_export' else ''
                original=ROOT/f'assets/tripo_blender/voyage_p13_{role}_8k{rig}.fbx'
                check(rel(original)==ref['path'] and original.stat().st_size==ref['bytes'],original)
                yield original,ref['sha256']
            else:
                yield here/(step+'_preview.png')
            yield receipt
    for path in [stage/'inputs.json',*(q for q in stage.glob('*/*.json') if q.name[:2] in ('01','02','03','04','06','07','08'))]:
        check(not re.search(r'://|/Users/|secret|token|signature|password|authorization',path.read_text(),re.I),path)


def inherited():
    """改訂1の共通書庫をそのまま使う。変更する組だけを一覧から外す。"""
    index,directory=OLD/'catalog.json',OLD/'inventory.json'
    catalog,book=load(index),load(directory)
    check(sha(directory)==catalog['inventory'] and catalog['film']==book['film']==BASELINE,
          '改訂1の本人用一覧')
    check(sum(1 for _ in kit.inventory(index,directory,'all'))==catalog['files'],'改訂1の入力数')
    removed={}
    for group in book['bundles']:
        if group['key'] in REPLACE:
            if group['key']=='pattern_13':
                # 監督原稿と画像の差し替えを説明書の更新に紛れ込ませない。
                for item in group['entries']:
                    p=inside(REPO,item['file'])
                    if p.name!='README.md':
                        check(sha(p)==item['sha256'],'監督原稿と参照画像 '+item['file'])
            removed[group['key']]=[inside(REPO,item['file']) for item in group['entries']]
    check(removed.keys()==REPLACE,'差し替える書庫')
    shared=[g for g in book['bundles'] if g['key'] not in REPLACE]
    return catalog,shared,removed


def programs(removed):
    """編集だけ行うPCにも上映表を組み直すプログラムを渡す。"""
    here=ROOT/'pattern13'
    edit={here/(key+'.py') for key in ('film','schedule','concert','excerpt','sound13','acoustics')}
    edit.add(ROOT/'retake_v9/foley.py')
    engine=set(removed['engine'])
    engine.update(p for p in here.rglob('*') if p.suffix in ('.py','.md','.swift','.cpp','.js','.sh'))
    engine-=edit
    docs={p for p in removed['quality'] if p.is_relative_to(REPO/'docs')}
    # 改訂1の対照表は制作指示待ちのまま保管する。改訂2側は現在の対照表と照合する。
    board=removed['pattern_13']
    from index13 import storyboard
    entries=[dict(file=rel(p),sha256=sha(p)) for p in board]
    storyboard([dict(key='r2_pattern_13',group=5,entries=entries)])
    return dict(r2_editor=(2,sorted(edit)),r2_engine=(3,sorted(engine)),
                r2_pattern_13=(5,board),
                r2_ledger=(3,removed['model_ledger']),r2_notes=(5,sorted(docs)))


def packages(show):
    """上映表から新規に必要な原画・音・二重露光・撮影票を逆引きする。"""
    from concert import MASTER,MUTE,LIGHT
    from excerpt import CLIP
    from produce import codebook,record
    from schedule import scope
    home=folder('Show',show)
    checks=folder('Check',show)
    edit=inside(home,'edit.json')
    plan=load(edit)
    audit=load(inside(checks,'reel.json'))
    clip=load(inside(checks,'excerpt.json'))
    check(plan['reference']==BASELINE and plan['revision']==2 and plan['edition']==baseline()
          and plan['movie']==audit['movie']==clip['master']==plan['movies'][MASTER],
          '全編と44秒の検品票')
    check(set(plan['movies'])=={MASTER,MUTE,LIGHT} and clip['file']==CLIP,'試写の種類')
    films=[(inside(home,k),h) for k,h in {**plan['movies'],CLIP:clip['sha256']}.items()]
    audio=folder('Sound',plan['sound'])
    mix=[(audio/'master.wav',plan['pcm']),(audio/'cues.json',plan['cues']),
         (audio/'insert.wav',clip['pcm']),audio/'credits.txt',audio/'rights.json']
    source=folder('Print',plan['images'])
    prints={source}
    for g,row in enumerate(plan['order'],1):
        check(g==row['G'],g)
        if FIRST<=g<NEXT:
            root=inside(ROOT,row['image']).parent.parent
            check(root==folder('Print',root.name),g)
            prints.add(root)
    frames,stamps,sets={},set(),{}
    indices={e['sha256'] for e in plan['indices']}
    for root in sorted(prints):
        index=inside(root,'index.json')
        digest=sha(index)
        check(digest in indices,'未登録の上映表')
        indices.remove(digest)
        table=load(index)
        check(table['development']==codebook() and table['edition']==plan['edition'],'現像コード')
        frames[index]=digest
        for row in table['frames']:
            g=row['G']
            check(row==record(root,g,1280,sets,True),g)
            frames[inside(root,f'plates/{g}.png')]=row['sha256']
            stamps.add((inside(root,f'camera/{g}.json'),row['receipt']))
    check(not indices,'未収録の差し替え')
    shots={unit.key:{} for unit in UNITS}
    for ticket,_ in stamps:
        item=load(ticket)
        g=item['G']
        for unit in scope(g):
            data=item['sources'][unit.key]
            base=inside(OUT,data['take'])
            check(base in sets and base.parent.name==unit.folder,'セット照合')
            files=shots[unit.key]
            files[base/'take.json']=None
            files[base/'set.blend']=load(inside(base,'set.json'))['sha256']
            files[base/'set.json']=None
            files[base/f'camera/{g}.json']=data['camera']
            files[base/f'raw/{g}.png']=data['raw']
    tests=[p for p in checks.rglob('*') if p.is_file() and
           p.suffix in ('.md','.txt','.csv','.json','.jpg','.html','.png','.tsv')]
    check(tests and len(plan['order'])==4504,'全編の検証記録')
    groups=dict(r2_screening=(1,films),r2_audio=(2,mix),
                r2_edit=(2,[edit,home/'chapters.ffmeta',*frames.items()]),
                r2_camera=(3,sorted(stamps)),r2_checks=(5,sorted(tests)))
    for key,files in shots.items():
        groups['r2_'+key]=(3,list(sorted(files.items())))
    return plan,groups


def unique(shared,groups):
    """別OSで同じ綴りになる名前と、別書庫から同じ場所への上書きを防ぐ。"""
    import unicodedata
    names={}
    def include(path,key):
        norm=unicodedata.normalize('NFC',kit.safe(path).as_posix()).casefold()
        check(norm not in names,f'重複 {path} {names.get(norm)} {key}')
        names[norm]=key
    for bundle in shared:
        for item in bundle['entries']:
            include(item['file'],bundle['key'])
    for key,(_,files) in groups.items():
        for path in specs(files):
            include(path,key)
    return len(names)


def require_sources(shared,groups,required):
    """撮影・現像で読んだファイルが、再撮影に渡す書庫にも同じ内容で存在するか。"""
    expected={rel(inside(ROOT,path)):digest for path,digest in required.items()}
    found={}
    for bundle in shared:
        if bundle['group'] in (2,3,4):
            for row in bundle['entries']:
                if row['file'] in expected:
                    found[row['file']]=row['sha256']
    for group,files in groups.values():
        if group not in (2,3,4):
            continue
        for item in files:
            path,digest=item if isinstance(item,tuple) else (item,None)
            key=rel(path)
            if key in expected:
                found[key]=digest or sha(path)
    for path,want in expected.items():
        check(path in found,'再撮影用の書庫にない '+path)
        check(want==found[path],'再撮影用の書庫と撮影時の内容が異なる '+path)
    return len(expected)


def source_list(groups):
    """上映表で参照するモデル、原板と、各撮影票が記録した読み込み済みコードを合わせる。"""
    from index13 import scene_files
    from produce import codebook
    from schedule import scope
    paths={p for g in range(FIRST,NEXT) for section in scene_files(scope(g),g) for p in section}
    expected={p:sha(inside(ROOT,p)) for p in sorted(paths)}
    expected.update(codebook())
    for unit in UNITS:
        bundle=groups.get('r2_'+unit.key)
        if not bundle:
            continue
        for path,_ in bundle[1]:
            if path.name=='take.json':
                for key,digest in load(path)['recipe'].items():
                    check(key not in expected or digest==expected[key],'撮影時の版が不一致 '+key)
                    expected[key]=digest
    return expected


def text_once(path,content):
    """同じ版の再開を許し、異なるファイルを置換しない。"""
    check(path.resolve()==path,path)
    if path.exists():
        check(path.is_file() and path.read_bytes()==content,path)
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(content)


def programme(home,films):
    """書庫を展開せずに試写する人にも、全編と抜粋の同じコマを案内する。"""
    from clock9 import CUT, LAST, timecode
    from concert import MASTER, MUTE, LIGHT
    from excerpt import CLIP
    from index13 import storyboard
    from schedule import START
    titles={CLIP:'第3章の前後を含む44秒',MASTER:'音付き本編',LIGHT:'7章を頭出しできる軽量版',MUTE:'無音の全編'}
    expected={p.name:h for p,h in films}
    check(len(films)==len(expected)==4 and expected.keys()==titles.keys(),'試写の4本')
    check(all(re.fullmatch('[0-9a-f]{64}',h) for h in expected.values()),'試写の照合値')
    cuts=storyboard(include_images=False)['cuts']
    check(tuple(c['first'] for c in cuts)==START and cuts[-1]['last']==NEXT-1,'試写の目印')
    marks=[(CUT+1,'改訂1の帆に寄る'),*((r['first'],r['n']+'　'+r['title']) for r in cuts),
           (NEXT,'改訂1の月面の引きへ'),(LAST,'44秒版の最終コマ')]
    lines=['『Dear Mars』V9 改訂2　試写案内　本人用','',
           'まず音付きで全編を等速再生してください。監督の通し確認前です。',
           '1280×720　30 fps　全4,504コマ　2分30秒04コマ','']
    lines.extend(f'{kind}　{file}' for file,kind in titles.items())
    lines+=['','全編　　　 44秒版　　 上映G　　絵コンテの目印（分・秒・コマ）']
    lines.extend(f'{timecode(g)}　{timecode(g-CUT)}　G{g}　{label}' for g,label in marks)
    lines+=['','12の番号はワンカット内で演出を照合する目印です。',
            '修正メモには上映Gか、どの試写を使ったかと時刻を添えてください。',
            '05 検品と手順の改訂2の編集索引で撮影票や音をたどれます。',
            '映像4本をまとめた書庫は Dear_Mars_r2_screening.zip です。']
    base=home/kit.FOLDERS[0]
    text_once(base/'V9_R2_guide.txt',('\n'.join(lines)+'\n').encode())
    text_once(base/'V9_R2_SHA256SUMS.txt',''.join(f'{expected[k]}  {k}\n' for k in titles).encode())


def volume_index(home,plan,shared,catalog,archives,bundles):
    """別PC用の一組の索引。改訂1の書庫を再圧縮したり開き直したりしない。"""
    from index13 import edition
    from current_link import html
    from tempfile import TemporaryDirectory
    show=home.name
    kept={BUNDLE+g['key']+'.zip' for g in shared}
    inherited=[row for row in catalog['archives'] if row['file'] in kept]
    check({row['file'] for row in inherited}==kept,'共有書庫の不一致')
    records=sorted([*inherited,*archives],key=lambda row:(row['folder'],row['file']))
    base=home/'Guides'
    index=base/'catalog.json'
    items=base/'inventory.json'
    movie=plan['movie']
    book=dict(film=movie,bundles=[*shared,*bundles])
    text_once(items,(json.dumps(book,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    data=edition(show,verify=True,inventory=items,movies=True)
    check(data['video']==movie and data['pcm']==plan['pcm'],'索引の識別')
    with TemporaryDirectory(dir=base) as work:
        tmp=Path(work)/'timeline.html'
        html(data,tmp)
        text_once(base/tmp.name,tmp.read_bytes())
    text_once(base/'kit.py',Path(kit.__file__).read_bytes())
    readme=(ROOT/'pattern13/transfer.md').read_text()
    # 登録した上映表を順序通りに並べる。先頭の全長と再修正の差分を区別。
    tables={sha(p/'index.json'):p for p in
            {inside(ROOT,r['image']).parent.parent for r in plan['order'][FIRST-1:NEXT-1]}}
    body=folder('Print',plan['images'])
    tables[sha(body/'index.json')]=body
    options=[]
    for record in plan['indices'][1:]:
        check(record['replace'],'追加書庫にはパターン13の差し替えだけを含める')
        p=tables[record['sha256']]/'index.json'
        options.append('--replace '+str(p.relative_to(ROOT)))
    command='python3 pattern13/concert.py NextShow '+plan['images']+' '+plan['sound']
    if options:
        command+=' '+' '.join(options)
    readme+='\n## この試写の上映表\n\n'
    readme+=f"試写名 `{show}`。次の2行は保管した原画と音で同じ上映順を組む。編集だけならPython標準ライブラリとFFmpeg、FFprobeを使う。G2300を直した場合は両行に `--replace assets/v9_retake_assets/Pattern13/Print/DetailA/index.json` を加える。既に差し替えがある箇所は同じGが二重にならないように表を作り直す。\n\n"
    readme+='\x60\x60\x60sh\n'+command+'\n'+command+' --run\n\x60\x60\x60\n\n'
    readme+=f"上映映像のSHA-256 `{movie}`\n\n全編PCMのSHA-256 `{plan['pcm']}`\n"
    text_once(base/'README.md',readme.encode())
    notes={f:sha(base/f) for f in ('README.md','timeline.html','kit.py')}
    result={k:catalog[k] for k in ('format','fps','size','frames','rate','samples')}
    result.update(film=movie,pcm=plan['pcm'],archives=records,files=sum(r['entries'] for r in records),
                  inventory=sha(items),guides=notes)
    once(index,result)
    kit.check_guides(index)
    for purpose in ('review','edit','reshoot','all'):
        count=sum(1 for _ in kit.inventory(index,items,purpose))
        size=sum(item['raw'] for item in kit.selection(index,purpose))
        print(purpose,count,size,flush=True)
        if purpose=='all':
            check(count==result['files'],'総数')
    start=('『Dear Mars』V9 改訂2　再開手順　本人用\n\n'
           '監督の通し確認前。1280×720、30 fps、2分30秒04コマ。\n'
           '01 試写の Dear_Mars_r2_screening.zip に本編、無音版、章付き版、44秒版。\n'
           '05 検品と手順の Dear_Mars_r2_guides.zip を空の場所に展開し、README.md を開く。\n'
           '改訂2の timeline.html で上映番号から変更したいコマを探す。\n'
           'catalog.json にある共通書庫と追補を使う。改訂1とV8の書庫は保持する。\n'
           '制作機に原本があれば一括で転送し直す必要はない。\n\n'
           f'上映本編 SHA-256　{movie}\n書庫一覧 SHA-256　{sha(index)}\n')
    text_once(base/'START_HERE_R2.txt',start.encode())
    dest=home/kit.FOLDERS[4]/'Dear_Mars_r2_guides.zip'
    src={f:(base/f,sha(base/f)) for f in (*notes,'START_HERE_R2.txt','catalog.json','inventory.json')}
    if not dest.exists():
        kit.make(dest,src)
    check(kit.manifest(dest)=={p:v[1] for p,v in src.items()},'手順の書庫')
    with zipfile.ZipFile(dest) as data:
        for path,(_,digest) in src.items():
            with data.open(path) as part:
                check(kit.fingerprint(part)==digest,path)
    print(dest.name,dest.stat().st_size,sha(dest),flush=True)
    return index


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('release',type=name)
    how=cli.add_mutually_exclusive_group(required=True)
    how.add_argument('--figures',action='store_true')
    how.add_argument('--plan',action='store_true',help='試写作成前に共通の書庫と更新コードを照合')
    how.add_argument('--prepare',action='store_true',help='上映表から追加の書庫と容量を算出')
    how.add_argument('--run',action='store_true',help='追加書庫と索引を作る')
    a=cli.parse_args()
    home=folder('Publish',a.release)
    if a.figures:
        archive(home,'r2_figures',4,figures())
        return
    catalog,shared,removed=inherited()
    groups=programs(removed)
    groups['r2_figures']=(4,list(figures()))
    if a.plan:
        print('原板・モデルと現像コードの照合',require_sources(shared,groups,source_list(groups)))
        print('継続',len(shared),'新たに登録',list(groups),'ファイル数',unique(shared,groups))
        return
    plan,media=packages(a.release)
    groups.update(media)
    count=unique(shared,groups)
    print('原板・モデルと撮影・現像コードの照合',require_sources(shared,groups,source_list(groups)),flush=True)
    print('継続',len(shared),'追加',len(groups),'計',count,'ファイル',flush=True)
    archives,bundles=[],[]
    for key,(group,files) in sorted(groups.items()):
        if not a.run:
            print(key,len(files),sum(p.stat().st_size for p,_ in specs(files).values()))
            continue
        info,bundle=archive(home,key,group,files)
        archives.append(info)
        bundles.append(bundle)
    if a.run:
        index=volume_index(home,plan,shared,catalog,archives,bundles)
        check(load(index)['files']==count,'差分と総数')
        programme(home,groups['r2_screening'][1])


if __name__=='__main__':
    main()
