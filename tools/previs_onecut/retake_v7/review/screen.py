"""実速度で配布用の映像・音声を復号し、連続再生時の欠落を全編検査。"""
import argparse
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'room'))
from media import FILM,OUT,PREVIEW,PAIR,clk,tl,watch


def play(take,version):
    source=OUT/'prints'/take
    if version=='film':
        name=FILM
        expected=tl.read(source/'encoded.json')['sha256']
    else:
        name=PREVIEW if version=='preview' else PAIR
        record=tl.read((source/name).with_suffix('.json'))
        expected=record['sha256' if version=='preview' else 'video_sha']
    path=source/name
    assert expected==tl.sha(path)
    result=watch.timed(path,clk.N)
    result['command'][0]='ffmpeg'
    result['command']=[name if s==str(path) else s for s in result['command']]
    assert result['sha256']==expected and result['drop_dup']==0
    tl.dump(OUT/'review'/take/f'speed-{version}.json',result)
    print('等速復号',name,result['frames'],round(result['seconds'],3),result['drop_dup'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('take')
    p.add_argument('version',nargs='?',choices=['film','preview','pair'],default='film')
    args=p.parse_args()
    assert args.take.isidentifier()
    play(args.take,args.version)
