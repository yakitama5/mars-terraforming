"""各シーンの判定と原画実測をまとめ、解像度比例の参考時間を分けて示す。"""
import json
from pathlib import Path
from run import HERE, OUT


def collect():
    rows = []
    for review in sorted(HERE.glob('scene0?/review.json')):
        d = json.loads(review.read_text())
        row = dict(scene=d['scene'], stills=len(d['stills']), motion=len(d['motion']))
        if d.get('master'):
            name = d['master']
            report = json.loads((OUT/name/'motion_metrics.json').read_text())
            row.update(frames=report['frames'],fps=report['fps'],mean_s=report['mean_s'],
                       render_s=report['total_render_s'],estimate_1440_s=report['total_render_s']*4,
                       sha256=report['sha256'])
        rows.append(row)
    return dict(scenes=rows, note='1440pは画素数比4倍の単純試算。固定費、適応サンプリング、メモリ負荷を含む実測ではない。')


if __name__=='__main__':
    print(json.dumps(collect(),ensure_ascii=False,indent=2))
