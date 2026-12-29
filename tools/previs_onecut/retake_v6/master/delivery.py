"""審査済みの映像だけを配布フォルダに置き、両版の映像ストリームと試写室を照合する。"""
from timeline import *
import gates
from director import cut
import encode
from checksums import make_list
from decoded_match import compare_decoded
from watch import frames
import subprocess


def silent_master():
    gates.approvals('D')
    root = gates.book('C', len(gates.history('C')))
    receipt = read(root/'encoded.json')
    src = BASE / receipt['file']
    assert src == root/SILENT.name
    assert receipt['sha256'] == sha(src)
    MASTER.mkdir(exist_ok=True)
    if not SILENT.exists():
        SILENT.hardlink_to(src)
    assert not SILENT.is_symlink() and sha(SILENT) == receipt['sha256']
    print(SILENT, receipt['sha256'])


def films():
    approvals = gates.approvals('E')
    golden = read(gates.book('C',len(gates.history('C')))/'encoded.json')
    silent = encode.inspect(SILENT,n=cut.N)
    sound = encode.inspect(SOUND, n=cut.N, audio=True)
    assert golden['sha256'] == silent['sha256']
    assert read(OUT/'rescore/mux.json')['sha256'] == sound['sha256']
    assert silent['video_payload'] == sound['video_payload'] == golden['video_payload']
    assert silent['decoded'] == sound['decoded'] and len(silent['decoded']) == cut.N
    # 映像パケットと時刻に加えて、復号後の輝度と色差をバイト単位で全数検査する。
    log = gates.book('C',len(gates.history('C')))/'show/frames.json'
    pixels = compare_decoded(frames(SILENT,1280,720,cut.N), frames(SOUND,1280,720,cut.N),
                             (r['yuv'] for r in read(log)), 1280*720*3//2)
    assert pixels['frames'] == cut.N
    assert sha(OLD_SFX) == OLD_SHA
    info = dict(approvals=approvals, frames=cut.N, video=silent['video_payload'], pixels=pixels, reference=sha(log),
                files={s.name:t['sha256'] for s,t in [(SILENT,silent),(SOUND,sound)]})
    print('VERIFIED', info['frames'], info['video'])
    return info


def deliver(mode, index=None):
    if mode=='silent':
        return silent_master()
    if mode=='films':
        return dump(gates.book('E',index)/'films.json',films())
    assert mode=='final'
    evidence = gates.approvals()
    info = films()
    assert info==read(gates.book('E',len(gates.history('E')))/'films.json')
    files = [SILENT,SOUND,ROOM,MASTER/'Dear_Mars_v6_review.zip']
    content = make_list(files)
    target = MASTER/'SHA256SUMS.txt'
    if target.exists():
        assert target.read_text()==content
    else:
        target.write_text(content)
    subprocess.run(['shasum','-a','256','-c',target.name], cwd=MASTER, check=True)
    dump(MASTER/'delivery.json',dict(approvals=evidence,checksum=sha(target),
         frames=cut.N,stream=info['video'],bytes={path.name:path.stat().st_size for path in files}))


if __name__=='__main__':
    deliver(*sys.argv[1:])
