"""7本すべての検証済みストリームを再圧縮せず連結する。"""
import json
import subprocess
from run import OUT,HERE
from encode import command,digest,decode
from report import collect
from validate import verify


def main():
    stats = collect()
    total = 0
    paths = []
    md5 = []
    for i in range(1,8):
        d = json.loads((HERE/f'scene{i:02d}/review.json').read_text())
        verify(d)
        name = d['master']
        if i>1 and d.get('boundary')!='PASS':
            raise ValueError(i)
        source = OUT/(name+'.mp4')
        report = json.loads((OUT/name/'motion_metrics.json').read_text())
        if digest(source)!=report['sha256'] or report['size']!=[1280,720] or report['fps']!=30:
            raise ValueError(name)
        paths.append(source)
        total += report['frames']
        md5.extend(line.split(',')[-1].strip() for line in (OUT/name/'decode.framemd5').read_text().splitlines() if line and not line.startswith('#'))
    folder = OUT/'master'
    folder.mkdir(exist_ok=True)
    listing = folder/'sources.txt'
    listing.write_text(''.join(f"file '{p}'\nduration {item['frames']/30:.9f}\n" for p,item in zip(paths,stats['scenes'])))
    dest = OUT/'Dear_Mars_720p30_mb_v3.mp4'
    subprocess.run(command('-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',dest),check=True)
    unique,luma = decode(dest,1280,720,30,total,folder)
    merged = [line.split(',')[-1].strip() for line in (folder/'decode.framemd5').read_text().splitlines() if line and not line.startswith('#')]
    if merged!=md5:
        raise RuntimeError('結合後の復号画が原版と異なる')
    stats.update(frames=total,unique=unique,sha256=digest(dest),max_white=max(x['white'] for x in luma))
    (folder/'master_check.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main()
