"""対物に見える満月を、実際の明暗で測れるか。"""
import unittest

from disc import np, rim, sustain, entrance, glint


class FullDisc(unittest.TestCase):
    def test_axis_target(self):
        y,x=np.indices((185,315))
        r=np.hypot(x+.5-177.,y+.5-89.)
        image=np.where(r<8.,148,41)
        # 軸の外にある金具のハイライトを数えない。
        image[64:78,122:139]=253
        point=glint(image,(177.,89.),33.)
        self.assertEqual(point,dict(core=148.,surround=41.))
        rows={g:point for g in range(2256,2281)}
        self.assertEqual(entrance(rows)['max_fall'],0.)
        for value in [dict(core=93.,surround=12.),dict(core=146.,surround=115.),
                      dict(core=134.,surround=41.)]:
            with self.assertRaisesRegex(ValueError,'G2268'):
                entrance({**rows,2268:value})
        del rows[2258]
        with self.assertRaisesRegex(ValueError,'区間'):
            entrance(rows)

    def world(self):
        y,x=np.indices((720,1280))
        r=np.hypot(x+.5-640.,y+.5-360.)
        # 縁と外側に明るい点が写り、その先に金属の環がある。
        image=np.where(r<=192.,176,19)
        image[352:368,800:866]=241
        image[(r>240)&(r<260)]=182
        return image.astype('u1')

    def track(self):
        return {g:dict(radius=151.*1.085**(g-2297),support=245,contrast=84.,
                       margin=33.,p95_px=1.,inside=.715) for g in range(2285,2307)}

    def test_reflection(self):
        q=rim(self.world(),(640.,360.),242.)
        self.assertAlmostEqual(q['radius'],192.,delta=.55)
        self.assertGreater(q['support'],239)
        self.assertEqual(sustain(self.track())['frames'],10)

    def test_covered(self):
        image=self.world()
        image[365:,:635]=15
        d=self.track()
        d[2301]=rim(image,(640.,360.),242.)
        self.assertRaisesRegex(ValueError,'輪郭',sustain,d)

    def test_scale(self):
        for size in (0.,1.,-3.,67.,190.):
            d=self.track()
            d[2301]['radius']=d[2300]['radius']+size
            self.assertRaisesRegex(ValueError,'拡大',sustain,d)

    def test_brief(self):
        d=self.track()
        for v in d.values():
            v['radius']*=.69
        self.assertRaisesRegex(ValueError,'時間',sustain,d)


if __name__=='__main__':
    unittest.main()
