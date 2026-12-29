"""配布ファイルを明示して収録。原本とZIPから書き戻したファイルの全バイトを検証する。"""
from pathlib import Path, PurePosixPath
import hashlib
import shutil
import zipfile

SUMS='SHA256SUMS.txt'
DATE=(2026,12,29,0,0,0)


def stream_hash(src):
    h=hashlib.sha256()
    for block in iter(lambda: src.read(2**20),b''):
        h.update(block)
    return h.hexdigest()


def digest(path):
    with path.open('rb') as src:
        return stream_hash(src)


def relative(name):
    path=PurePosixPath(name)
    if (not path.parts or path.is_absolute() or name!=path.as_posix() or
            any(p.startswith('.') for p in path.parts) or any(c in name for c in '\n\r\\:')):
        raise ValueError(name)
    return name


def bytes_hash(b):
    return hashlib.sha256(b).hexdigest()


class Collection:
    def __init__(self):
        self.files={}
        self.sums={}

    def add(self,name,source,expected=None):
        relative(name)
        if name in self.files or name==SUMS:
            raise ValueError(name)
        if isinstance(source,Path):
            assert source.is_file() and not source.is_symlink(),source
            check=digest(source)
        else:
            if isinstance(source,str):
                source=source.encode()
            assert isinstance(source,bytes)
            check=bytes_hash(source)
        if expected is not None and expected!=check:
            raise ValueError(f'原本が不一致 {name}')
        self.sums[name]=check
        self.files[name]=source

    def content(self):
        lines=''.join(f'{v}  {k}\n' for k,v in sorted(self.sums.items()))
        return {**self.files,SUMS:lines.encode()}

    def table(self):
        return {**self.sums,SUMS:bytes_hash(self.content()[SUMS])}

    def local(self,folder):
        folder.mkdir(parents=True,exist_ok=True)
        table=self.table()
        for name,source in self.content().items():
            path=folder/name
            path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists():
                if digest(path)!=table[name]:
                    raise ValueError(f'作成済みのファイルが相違 {name}')
                continue
            temp=path.with_suffix('.incomplete')
            if isinstance(source,Path):
                shutil.copyfile(source,temp)
            else:
                temp.write_bytes(source)
            assert digest(temp)==table[name]
            temp.replace(path)

    def pack(self,dest):
        assert dest.suffix=='.zip'
        root=relative(dest.stem)
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists():
            self.check(dest)
            return dest
        work=dest.with_suffix('.part')
        with zipfile.ZipFile(work,'w',allowZip64=True) as z:
            for name,source in sorted(self.content().items()):
                info=zipfile.ZipInfo(f'{root}/{name}',date_time=DATE)
                info.external_attr=0o100644<<16
                if Path(name).suffix in ('.json','.txt','.md','.csv','.yaml','.html','.sha256','.py','.cpp'):
                    info.compress_type=zipfile.ZIP_DEFLATED
                if isinstance(source,Path):
                    info.file_size=source.stat().st_size
                    with source.open('rb') as src, z.open(info,'w') as out:
                        shutil.copyfileobj(src,out,length=2**21)
                else:
                    z.writestr(info,source)
        work.replace(dest)
        return dest

    def check(self,dest,output=None):
        root=dest.stem
        expected={f'{root}/{k}':v for k,v in self.table().items()}
        with zipfile.ZipFile(dest) as z:
            names=z.namelist()
            assert len(names)==len(set(names)) and sorted(expected)==sorted(names)
            for name in names:
                relative(name)
                if output is None:
                    with z.open(name) as src:
                        value=stream_hash(src)
                else:
                    path=output/name
                    path.parent.mkdir(exist_ok=True,parents=True)
                    if path.exists():
                        assert digest(path)==expected[name],name
                    part=path.with_suffix('.writing')
                    with z.open(name) as src,part.open('wb') as dst:
                        shutil.copyfileobj(src,dst,length=2**21)
                    value=digest(part)
                    assert expected[name]==value,name
                    part.replace(path)
                assert expected[name]==value,name
        return dict(file=dest.name,sha256=digest(dest),bytes=dest.stat().st_size,files=len(expected),
                    extracted=output is not None,manifest=self.table()[SUMS])
