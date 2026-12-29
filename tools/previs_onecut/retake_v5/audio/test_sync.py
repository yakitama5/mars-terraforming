"""v4実台帳とv5本番で検算する。出力は保存しない。"""
import unittest
from sync import MASTER,Clock, OLD, V5, load, anchors, table


class Timing(unittest.TestCase):
    def test_old(self):
        rows = load(OLD/'master/01/frames.json')
        g = Clock(rows)
        self.assertEqual((g(1, 1), g(7, 560)), (1, 3235))
        for key in ('frame', 'G', 'k', 'global_pts'):
            with self.assertRaises(ValueError):
                Clock([rows[0], dict(rows[1], **{key: 0}), *rows[2:]])

    def test_new(self):
        rows = []
        s2 = table(V5/'scene02/timing.py')
        s4 = table(V5/'scene04/timing04.py')
        for s,n in enumerate((360, s2.END, 300, s4.END, 263, 360, 560), 1):
            for f in range(1,n+1):
                rows.append(dict(scene=s, frame=f, G=len(rows)+1, k=len(rows)))
        g = Clock(load(MASTER))
        self.assertEqual(g.frames,Clock(rows).frames)
        a = anchors(g, load(MASTER.parents[1]/'scene06/native09/contact.json'))
        self.assertEqual(a['outside'], g(7,134))
        self.assertEqual(a['steps'][0][0], a['strike'])
        self.assertEqual(a['release'], g(2, s2.output(s2.RELEASE)))
        self.assertEqual(a['land'], g(3,3))
        self.assertEqual(a['draw'], g(4,270))
        self.assertEqual(a['lift_pencil'], g(4,308))
        self.assertEqual(a['ruler'][0], (g(4,191), g(4,219)))
        self.assertEqual(a['countdown'][0], g(4,s4.END-6))
        self.assertEqual(a['ignition']-a['countdown'][0], 150)
        for name,s,f in [('water',5,67), ('ignition',5,144), ('cutoff',6,1),
                         ('impact',6,94), ('radio',6,212), ('cabin',7,116),
                         ('title',7,459), ('fade',7,534)]:
            self.assertEqual(a[name],g(s,f))


if __name__ == '__main__':
    unittest.main()
