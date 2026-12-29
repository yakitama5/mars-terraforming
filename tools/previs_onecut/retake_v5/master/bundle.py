"""ローカル試写の相対パスを保って、HTMLから必要なファイルだけを無圧縮で収める。"""
import zipfile
from room import *
from publish import approved

PACKAGE=VAULT/'Dear_Mars_review_v5.zip'


def gather(index):
    refs=before('E')
    path=book('E',index)
    ui=read(path/'room.json')
    pair=read(path/'comparison.json')
    d,report=approved('D')
    tested=read(d/'masters.json')
    files=[HTML,SOUND,SILENT,CREDITS,PRIOR,CROSS,*SHEETS]
    assert ui['sheets']=={p.name:sha(p)for p in SHEETS}
    assert sha(HTML)==ui['html'] and sha(CREDITS)==ui['credits']
    assert sha(SOUND)==ui['movies']['sfx']==tested['sfx']['sha256']
    assert sha(SILENT)==ui['movies']['silent']==tested['silent']['sha256']
    assert sha(PRIOR)==ui['movies']['old']==ORIGINAL_SHA
    assert sha(CROSS)==ui['movies']['pair']==pair['sha256']
    html=HTML.read_text()
    catalog={}
    folder=PACKAGE.stem
    tmp=PACKAGE.with_suffix('.pending.zip')
    with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED,allowZip64=True)as bundle:
        for file in files:
            name=file.relative_to(MASTER).as_posix()
            assert file==HTML or name in html
            entry=folder+'/'+name
            bundle.write(file,entry)
            catalog[entry]=dict(size=file.stat().st_size,sha256=sha(file))
    with zipfile.ZipFile(tmp,'r')as check:
        assert check.namelist()==list(catalog)
        for entry,info in catalog.items():
            meta=check.getinfo(entry)
            assert meta.file_size==meta.compress_size==info['size']
            with check.open(entry)as data:
                assert hashlib.file_digest(data,'sha256').hexdigest()==info['sha256']
            info['crc32']='%08x'%meta.CRC
    tmp.replace(PACKAGE)
    data=dict(approvals=refs,files=catalog,bytes=PACKAGE.stat().st_size,name=PACKAGE.name,sha256=sha(PACKAGE))
    save(path/'archive.json',data)
    print(PACKAGE.name,data['bytes'],data['sha256'])


if __name__=='__main__':gather(*sys.argv[1:])
