"""試写5枚の現像と撮影設定を確認し、同じカメラで残る128枚を撮影する。"""
import json
from run import SHOTS, STORE, capture, receipt, sha


def main():
    pilot = json.loads((STORE/'comparison.json').read_text())
    assert [r['frame'] for r in pilot] == list(SHOTS)
    assert json.loads((STORE/'rig.json').read_text()) == receipt()
    for row in pilot:
        f = row['frame']
        assert sha(STORE/f'frames/{f:04}.json') == row['capture_sha256']
        assert sha(STORE/f'mattes/{f:04}.npz') == row['matte_sha256']
        assert sha(STORE/f'plates/{f:04}.png') == row['plate']
    frames = tuple(f for f in range(45, 178) if f not in SHOTS)
    assert len(frames) == 128
    capture(frames)


if __name__ == '__main__':
    main()
