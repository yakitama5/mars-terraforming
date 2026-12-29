"""serial.py の排他内で、AURORA 後部の本番原画だけを生成する。"""
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
FIRST, LAST = 271, 559


def frames(spec):
    result = []
    for token in spec.split(','):
        match = re.fullmatch(r'([0-9]+)(?:(?:\.\.|-)([0-9]+))?', token)
        if not match:
            raise ValueError(token)
        a, b = match.groups()
        if not FIRST <= int(a) <= int(b or a) <= LAST:
            raise ValueError(token)
        result.extend(range(int(a), int(b or a)+1))
    if len(result) != len(set(result)):
        raise ValueError('コマ重複')
    return result


def main(title, spec, quality):
    sys.path.insert(0, str(HERE.parent))
    from shoot import OUT, BASE, SOURCES, launch04
    assert os.environ['MARS_SERIAL_LOCK'] == str(OUT/'cycles.lock')
    assert re.fullmatch('aurora30[A-Z][0-9]*', title) and quality == 'final'
    sequence = ','.join(map(str, frames(spec)))
    launch04.LOCAL = HERE
    launch04.work('approach', BASE/'assets'/SOURCES[7], OUT/'scene07'/title,
                  ['native', 'frames:'+sequence])


if __name__ == '__main__':
    main(*sys.argv[1:])
