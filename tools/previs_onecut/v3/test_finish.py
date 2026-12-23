"""度数を丸めた後では見落とす時刻や色の継ぎ目を、原画を使わずに検出する。"""
import unittest
from finish import TAGS,timestamps


class Presentation(unittest.TestCase):
    def setUp(self):
        self.log='config in time_base: 1/15360, frame_rate: 30/1\n'
        for i in range(3):
            self.log+=f'n: {i} pts: {i*512} pts_time:{i/30.} duration: 512 duration_time:0.0333333 '
            self.log+=f'fmt:yuv420p cl:left sar:1/1 s:1280x720 i:P iskey:1 type:I\n{TAGS}\n'

    def test_clock(self):
        self.assertEqual(timestamps(self.log,3)['last'],1024)

    def test_one_tick(self):
        for key in ('pts: 512','duration: 512'):
            self.assertRaises(ValueError,timestamps,self.log.replace(key,key[:-1]+'3',1),3)

    def test_transfer(self):
        self.assertRaises(ValueError,timestamps,self.log.replace('iec61966-2-1','bt709',1),3)

    def test_interlace(self):
        self.assertRaises(ValueError,timestamps,self.log.replace('i:P','i:T',1),3)

    def test_gap(self):
        self.assertRaises(ValueError,timestamps,self.log,4)

    def test_upscale(self):
        output=self.log.replace('1280x720','2560x1440')
        size=(2560,1440)
        self.assertEqual(timestamps(output,3,size)['step'],512)
        self.assertRaises(ValueError,timestamps,output,3)
        self.assertRaises(ValueError,timestamps,self.log,3,size)


if __name__=='__main__':
    unittest.main()
