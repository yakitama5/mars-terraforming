"""Scene 1。例 python3 -B tools/previs_onecut/retake_v4/scene01/run.py preview01"""
import sys
import re
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from capture import ROOT, run
from hashlib import sha256


if __name__=='__main__':
    take = sys.argv[1]
    if not re.fullmatch(r'(still|preview|final)(0[1-9]|[1-4][0-9]|50)',take):
        raise ValueError(take)
    if take.startswith(('preview','final')):
        review = json.loads((HERE/'review.json').read_text())['stills'][-1]
        if review['verdict']!='PASS' or review['cuts']!=['PASS']*4:
            raise ValueError('静止画の全カット合格が必要')
    if take.startswith('final'):
        motion = json.loads((HERE/'review.json').read_text())['motion'][-1]
        if motion['verdict']!='PASS' or motion['cuts']!=['PASS']*4:
            raise ValueError('試写の全カット合格が必要')
        movie = ROOT/'scene01'/motion['movie']
        if sha256(movie.read_bytes()).hexdigest()!=motion['sha256']:
            raise ValueError('審査済み試写と不一致')
    run('scene01',take,HERE/'shoot.py')
