"""閲覧02の必要ファイルだけを確定して単一フォルダにまとめ、ZIPを実展開して照合する。"""
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import zipfile
from assemble import A, FINAL, ROOT, read, sha, save
from level02 import OUT, QA, MOVIE, MASTER, FILM

PAGE = 'Dear_Mars_review_v4.html'
CREDIT = 'Dear_Mars_credits_v4.txt'
TOP = 'Dear_Mars_review_v4'
ZIP = A/(TOP+'.zip')
PREV = A/'master/screening01/proof.json'
EXPECTED = 'c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f'
ORIGINAL_HTML = '330f68ab44623b8ee562576b8b28d7306511a0b16c264873bf3745ca63747e3c'
PLANET = '''天体の既存素材
火星の色　NASA Viking Merged Color Mosaic
NASA/JPL/USGS, Arizona State University Mars Space Flight Facility
分割画像を統合、縮小して使用。
https://www.mars.asu.edu/data/mdim_color/
火星の法線　NASA/MGS/MOLA Science Team, NASA Planetary Data System
MOLA MEGDR の標高から算出。
https://pds-geosciences.wustl.edu/missions/mgs/megdr.html

地球の昼　NASA Earth Observatory, Reto Stöckli, NASA Goddard Space Flight Center
Blue Marble: Next Generation、2004年7月の地図を縮小。
https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-map/
雲　NASA Goddard Space Flight Center, Reto Stöckli, enhancements by Robert Simmon
Blue Marble: Clouds を輝度画像に変換し、昼の地図と合成。
https://visibleearth.nasa.gov/images/57747/blue-marble-clouds/77558l

月　NASA / Johnson Space Center, AS11-44-6665 (21 July 1969)
Apollo 11 View of the Moon を月の表面に使用。
https://science.nasa.gov/3d-resources/apollo-11-view-of-the-moon/
NASA の画像利用条件
https://www.nasa.gov/nasa-brand-center/images-and-media/

'''


def planets():
    refs = (ROOT.parents[1]/'docs/game/title/title-assets.md').read_text()
    photos = {p.name:sha(p)for p in (ROOT/'assets/planets').iterdir()if p.suffix in ('.jpg','.png')}
    assert len(photos)==6
    for name,digest in photos.items():
        if name=='moon.jpg':
            assert digest=='1318334a5089fb186d39996f60677b5f5b42cde74158ceff97b3e2283bfd41d4'
        else:
            assert f'| {name} | `{digest}` |' in refs
    return photos


def payload(text):
    return json.JSONDecoder().raw_decode(text.split('const data=',1)[1])[0]


def media(info):
    files = {info['poster'],info['film'],CREDIT}
    for item in info['panels']:
        files.add(item['thumb'])
        if item['extra']:
            files.add(item['extra'])
        files.update(x['path']for x in item['details'])
    for item in info['cuts']:
        files.update(item[k]for k in ('v3','v4','sheet','thumb'))
    return files


def target_name(name):
    if name in (CREDIT,FINAL.name):
        return name
    path = PurePosixPath(name)
    assert 'study_only' not in name and not path.is_absolute() and '..' not in path.parts
    assert path.suffix in ('.jpg','.png','.mp4')
    if name.startswith('master/screening01/'):
        return 'media/thumb/'+path.name
    if name.startswith('master/01/'):
        rel = path.relative_to('master/01')
        return 'media/'+('compare/' if len(rel.parts)==1 else 'edges/')+str(rel)
    return 'media/'+name


def build():
    old = read(PREV)
    assert old['html']==sha(A/PAGE)==ORIGINAL_HTML
    assert sha(FINAL)==FILM and sha(MOVIE)==EXPECTED==read(QA/'level.json')['target']['sha256']
    assert sha(MASTER/'assembly.mp4')==FILM
    template = (A/PAGE).read_text()
    info = payload(template)
    files = media(info)
    assert files==set(old['assets']) and len(files)==163
    names={p:target_name(p) for p in sorted(files)}
    assert len(set(names.values()))==len(names)
    for p,dst in names.items():
        src=A/p
        assert src.is_file() and sha(src)==old['assets'][p]
        if p in (CREDIT,FINAL.name):
            continue
        dest=OUT/dst
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():
            shutil.copyfile(src,dest)
        assert not dest.samefile(src) and not dest.is_symlink() and sha(dest)==old['assets'][p]

    def remap(x):
        if isinstance(x,list):
            return [remap(t)for t in x]
        if isinstance(x,dict):
            return {k:remap(v)for k,v in x.items()}
        return names.get(x,x)
    current=remap(info)
    credit=info['credit'].replace('検証・設計の参考資料',PLANET+'検証・設計の参考資料')
    current['credit']=credit
    assert credit.count('https://')==15 and len(media(current))==163
    assert media(current)==set(names.values())
    text=template.replace(json.dumps(info,ensure_ascii=False),json.dumps(current,ensure_ascii=False))
    assert payload(text)==current
    text=text.replace('試写室 v4</title>','試写室 v4 閲覧02</title>')
    text=text.replace('撮影と検査の記録','閲覧02の変更点と検査記録')
    text=text.replace('承認済み7章の映像を無再圧縮で連結。','直結版01は承認済み7章の映像を無再圧縮で連結。')
    text=text.replace('SHA-256 <code>'+FILM,'直結版01の SHA-256 <code>'+FILM)
    text=text.replace('<p>1280 × 720',f'''<p>閲覧02は直結版01のH.264レベル宣言だけをHigh 3.1からHigh 5.0へ変更しました。avcCとSPSの計19バイトを変更し、再圧縮せず、時刻と全コマの画素を保持しています。元のレベル宣言では高レート部分の必要量を満たせないためです。</p>
  <p>平均約45.5 Mb/s。ローカルでの試写を想定しています。High 5.0を受け付けない旧機器では再生できない場合があります。全機器・規格の完全な適合性は未確認です。</p>
  <p>閲覧02の SHA-256 <code>{EXPECTED}</code></p>
  <p>1280 × 720''')
    assert text.count(FILM)==text.count(EXPECTED)==1
    assert 'study_only' not in text and 'file://' not in text
    for name,contents in [(PAGE,text),(CREDIT,credit)]:
        p=OUT/name
        assert not p.is_symlink() and (not p.exists() or not p.samefile(A/name))
        p.write_text(contents)
    checks = {p:sha(OUT/p)for p in sorted(media(current)|{PAGE})}
    assert len(checks)==164
    assert set(checks)=={str(p.relative_to(OUT))for p in OUT.rglob('*')if p.is_file()and p.name!='.DS_Store'}
    save(QA/'package.json',dict(source=PREV,source_proof=sha(PREV),source_page=ORIGINAL_HTML,source_film=FILM,
         directory=OUT,assets=checks,old_to_new=names,planets=planets(),external=credit.count('https://')))
    print('素材',len(checks),'HTML',checks[PAGE],'credits',checks[CREDIT],flush=True)


def pack():
    files=read(QA/'package.json')['assets']
    if not ZIP.exists():
        with zipfile.ZipFile(ZIP,'x',compression=zipfile.ZIP_STORED) as z:
            for name,h in files.items():
                path=OUT/name
                assert sha(path)==h and path.resolve().is_relative_to(OUT)
                z.write(path,TOP+'/'+name)
    base=QA/'unpacked'
    with zipfile.ZipFile(ZIP,'r') as z:
        assert z.namelist()==[TOP+'/'+name for name in files] and z.testzip()is None
        assert not any('..'in PurePosixPath(p).parts or p.startswith('/')for p in z.namelist())
        if not base.exists():
            z.extractall(base)
    targets={str(p.relative_to(base/TOP)):sha(p)for p in (base/TOP).rglob('*')if p.is_file()}
    assert targets==files
    assert media(payload((base/TOP/PAGE).read_text()))==set(targets)-{PAGE}
    save(QA/'archive.json',dict(path=ZIP,sha256=sha(ZIP),bytes=ZIP.stat().st_size,
        extracted=base/TOP,top=TOP,members=targets,package_sha=sha(QA/'package.json')))
    print('ZIP',len(targets),ZIP.stat().st_size,sha(ZIP),flush=True)


if __name__=='__main__':
    build()
    pack()
