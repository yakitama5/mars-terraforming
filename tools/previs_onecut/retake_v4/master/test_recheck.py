"""合格記録をメモリで複製し、実ファイルを書き換えずに誤りの検出を試す。"""
import unittest
import recheck as rc


class Detection(unittest.TestCase):
    def test_wrong_digest(self):
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            rc.verify(rc.HERE/'review.json', '0'*64)

    def test_missing_cut(self):
        review = rc.read(rc.HERE/'review.json')
        del review['cuts'][16]
        with self.assertRaisesRegex(ValueError, 'カット数'):
            rc.gates(review)

    def test_unapproved(self):
        review = rc.read(rc.HERE/'review.json')
        review['boundaries']['56']['verdict'] = 'FAIL'
        with self.assertRaisesRegex(ValueError, '未承認'):
            rc.gates(review)

    def test_duplicate_pts(self):
        frames = [{'k': k, 'G': k+1, 'global_pts': f'{k}/30'} for k in range(3235)]
        shown = [{'g': k+1, 'pts': k/30} for k in range(3235)]
        shown[-1]['pts'] = shown[-2]['pts']
        with self.assertRaisesRegex(ValueError, 'G3235'):
            rc.timing(frames, shown)


if __name__ == '__main__':
    unittest.main()
