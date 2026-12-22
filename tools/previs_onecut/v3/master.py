"""7本すべての検証済みストリームを再圧縮せず連結する。"""
import json
import subprocess
import sys
from run import OUT,HERE,dimensions
from encode import command,digest,decode
from report import collect
from validate import verify
from boundary import contact


def main(height='720'):
    size=dimensions('final',height)
    stats = collect(height)
    total = 0
    paths = []
    md5 = []
    for i in range(1,8):
        d = json.loads((HERE/f'scene{i:02d}/review.json').read_text())
        verify(d)
        name = d['master'].replace('_720p30_',f'_{height}p30_')
        if i>1 and d.get('boundary')!='PASS':
            raise ValueError(i)
        source = OUT/(name+'.mp4')
        report = json.loads((OUT/name/'motion_metrics.json').read_text())
        if (digest(source)!=report['sha256'] or report['size']!=list(size) or report['fps']!=30 or
            not report['pts_contiguous'] or report['frames']!=d['render']['frames'] or
            (height=='720' and d['render']['sha256']!=report['sha256'])):
            raise ValueError(name)
        settings=json.loads((OUT/name/'settings.json').read_text())
        if settings['shutter']!=.5 or settings['mode']!='final' or settings['fps']!=30:
            raise ValueError('シャッター、用途またはフレームレート不一致 '+name)
        paths.append(source)
        total += report['frames']
        md5.extend(line.split(',')[-1].strip() for line in (OUT/name/'decode.framemd5').read_text().splitlines() if line and not line.startswith('#'))
    folder = OUT/('master' if height=='720' else 'master_1440')
    folder.mkdir(exist_ok=True)
    pairs=list(zip([s.stem for s in paths[:-1]],[s.stem for s in paths[1:]]))
    boundaries=[]
    for a,b in pairs:
        pair=json.loads((OUT/f'{a}_{b}.json').read_text())
        if (pair['exact_hold'] or pair['pair']!=[a,b] or pair['fps']!=30 or
            pair['source_hashes']!=[digest(OUT/f'{s}.mp4') for s in (a,b)]):
            raise RuntimeError(f'境界の検証に失敗 {a} {b}')
        boundaries.append(pair)
    label='' if height=='720' else '_1440p'
    contact(pairs,OUT/f'Dear_Mars_boundaries{label}_v3.png')
    (folder/'boundaries.json').write_text(json.dumps(boundaries,ensure_ascii=False,indent=2))
    listing = folder/'sources.txt'
    listing.write_text(''.join(f"file '{p}'\nduration {item['frames']/30:.9f}\n" for p,item in zip(paths,stats['scenes'])))
    dest = OUT/f'Dear_Mars_{height}p30_mb_v3.mp4'
    subprocess.run(command('-f','concat','-safe','0','-i',listing,'-c','copy','-movflags','+faststart',dest),check=True)
    unique,luma = decode(dest,*size,30,total,folder)
    merged = [line.split(',')[-1].strip() for line in (folder/'decode.framemd5').read_text().splitlines() if line and not line.startswith('#')]
    if merged!=md5 or len(merged)!=total:
        raise RuntimeError('結合後の復号画が原版と異なる')
    stats.update(frames=total,unique=unique,sha256=digest(dest),max_white=max(x['white'] for x in luma))
    (folder/'master_check.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False))


if __name__=='__main__':
    main(*sys.argv[1:])
