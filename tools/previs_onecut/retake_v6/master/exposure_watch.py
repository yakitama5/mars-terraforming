"""復号したフィルムで局所の明滅と広い領域が同時に明滅する候補を区別する。"""
from timeline import *
from gates import book
from tile_delta import synchronous
import numpy as np


def tiles(source):
    signal = cv2.cvtColor(source.astype(np.float32), cv2.COLOR_BGR2GRAY)
    return cv2.resize(signal, (16, 9), interpolation=cv2.INTER_AREA).ravel().tolist()


def measure(table, samples):
    out = []
    for event in synchronous(samples):
        i = event.pop('i')
        row = table[i]
        out.append(dict(G=row['G'], scene=row['scene'], frame=row['frame'],
                        share=max(event['up'], event['down']), **event))
    return out


def main(stage, index):
    cv2.setNumThreads(1)
    root = book(stage, index)
    source = root / 'frames.json'
    rows = read(source)
    assert [r['G'] for r in rows] == list(range(1, N + 1))
    samples = []
    for r in rows:
        frame = get(root / 'decoded' / ('%04d.png' % r['G']))
        assert hashlib.sha256(frame).hexdigest() == r['rgb']
        samples.append(tiles(frame))
    scored = measure(rows, samples)
    ranked = sorted(scored, key=lambda v:(v['share'], abs(v['signed'])), reverse=True)
    alerts = [v for v in ranked if v['share'] >= .25]
    strongest = [next(v for v in ranked if v['scene'] == s) for s in range(1, 8)]
    dump(root / 'exposure.json', dict(script=sha(Path(__file__)), algorithm=sha(HERE/'tile_delta.py'),
         source=sha(source), strongest=strongest, alerts=alerts, series=scored))
    print('EXPOSURE', stage, len(alerts), [v['G'] for v in strongest])


if __name__ == '__main__':
    main(*sys.argv[1:])
