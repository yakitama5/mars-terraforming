"""試写一式を空白と日本語を含む場所に実際に展開し、相対参照と操作を再確認。"""
from tempfile import TemporaryDirectory
from bundle import *


def restored(index):
    wd=book('E',index)
    assert not (wd/'submission.json').exists()
    report=read(wd/'archive.json')
    assert report['approvals']==before('E') and sha(PACKAGE)==report['sha256']
    expected={PACKAGE.stem+'/'+p.relative_to(MASTER).as_posix() for p in (
        HTML, SOUND, SILENT, CREDITS, PRIOR, CROSS, *SHEETS)}
    assert set(report['files'])==expected
    result={}
    with TemporaryDirectory(prefix='Dear Mars 試写 ') as tmp:
        with zipfile.ZipFile(PACKAGE) as archive:
            assert sorted(archive.namelist())==sorted(expected)
            for name in archive.namelist():
                path=Path(archive.extract(name,path=tmp))
                assert path.is_file() and path.stat().st_size==report['files'][name]['size']
                result[name]=sha(path)
                assert result[name]==report['files'][name]['sha256']
        root=Path(tmp)/PACKAGE.stem
        subprocess.run(['node',HERE/'room_test.cjs',index,root],check=True)
        check=read(wd/'unpacked/browser.json')
        assert check['archive'] and not check['errors'] and check['tests'][-1]['name']=='complete'
        assert check['html']==sha(root/HTML.name)
    save(wd/'unpacked/result.json',dict(zip_sha256=report['sha256'],files=result,html=check['html'],
         test=sha(HERE/'room_test.cjs'),source=sha(Path(__file__))))
    print('試写一式の展開と再生',len(result),report['sha256'])


if __name__=='__main__':restored(sys.argv[1])
