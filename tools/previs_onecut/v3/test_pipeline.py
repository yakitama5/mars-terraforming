"""ファイルやGPUを変更しないゲート判定のテスト。"""
import unittest
from validate import verify


def gate(count, passed=True):
    result = [dict(iteration=i+1,verdict='FAIL',cuts=['FAIL']) for i in range(count)]
    if passed and count:
        result[-1].update(verdict='PASS',cuts=['PASS'])
    return result


class ReviewTest(unittest.TestCase):
    def test_both(self):
        verify(dict(stills=gate(3),motion=gate(2)))

    def test_one_missing(self):
        for result in ([],gate(1,False),[dict(iteration=1,verdict='BLOCKED')]):
            with self.assertRaises(ValueError):
                verify(dict(stills=gate(1),motion=result))

    def test_incomplete(self):
        items = gate(1)
        items[0]['cuts'].append('BLOCKED')
        with self.assertRaises(ValueError):
            verify(dict(stills=items,motion=gate(1)))

    def test_restart(self):
        items = gate(6)
        with self.assertRaises(ValueError):
            verify(dict(stills=items,motion=gate(1)))
        items[-1]['redesign']='手法変更'
        verify(dict(stills=items,motion=gate(1)))

    def test_bound(self):
        items = gate(51)
        for entry in items:
            entry['redesign']='手法変更'
        with self.assertRaises(ValueError):
            verify(dict(stills=items,motion=gate(1)))

    def test_gap(self):
        items = gate(2)
        items[-1]['iteration']=3
        with self.assertRaises(ValueError):
            verify(dict(stills=items,motion=gate(1)))


if __name__=='__main__':
    unittest.main()
