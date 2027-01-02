"""窓に残る発光、黒い透明域、遮蔽された炎、普通の合成を区別。"""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import develop13
from window.firmament import wick_image
from window.wick import measure


class Shelf(unittest.TestCase):
    def test_highlight_by_face(self):
        from PIL import Image
        from window.review import shelf_light
        shot=dict(type='PERSP',shift=[.0,.0],matrix=[
            [1.,0.,0.,1.632],[0.,1.,0.,1.8],[0.,0.,1.,2.72]],sensor=36.,focal=36.)
        im=Image.new("RGB",(1280,720),(22,22,22))
        im.paste((201,201,201),(609,355,671,366))
        data=shelf_light(im,shot,2084)
        self.assertEqual(data['centre'],[640,360])
        self.assertEqual(data['above_128'],682)
        self.assertEqual(data['p95'],201)
        shot['matrix'][0][3]+=.125
        self.assertEqual(shelf_light(im,shot,2085)['p95'],22)
        shot['matrix'][2][3]=1.
        with self.assertRaisesRegex(ValueError,'背後'):
            shelf_light(im,shot,2086)


class Beeswax(unittest.TestCase):
    def test_unassociated_emission(self):
        # 燭火中央でRGBだけが白に飽和する点は周囲の炎でならす。
        exposure=dict(matrix=np.eye(4),sensor=36.,focal=41.)
        exposure["matrix"][:3,3]=(1.384,-.155,2.2282)
        sky=np.full((360,640,3),28.,'f')
        src=np.zeros((360,640,4),'f')
        src[169:189,309:329]=(106.,175.,241.,0.)
        src[180,320]=(255.,255.,255.,0.)
        src[205,315]=(243.,243.,243.,255.)
        merged=wick_image(sky,src,exposure)
        np.testing.assert_allclose(merged[180,320],merged[180,321],atol=.04)
        np.testing.assert_allclose(merged[205,315],src[205,315,:3])

    def test_transparent_sky(self):
        exposure=dict(matrix=np.eye(4),sensor=36.,focal=41.)
        exposure["matrix"][:3,3]=(1.384,-.155,2.2282)
        for width in (480,1280):
            h=width*9//16
            bg=np.zeros((h,width,3),'f')+(56.,42.,24.)
            src=np.zeros((h,width,4),'f')
            flame=np.s_[h//2-7:h//2+4,width//2-4:width//2+5]
            src[flame]=(116.,181.,241.,0.)
            src[4,4]=(117.,187.,242.,0.)
            src[-4,-6]=(78.,120.,127.,255.)
            src[-3,-4]=(61.,69.,84.,128.)
            merged=wick_image(bg,src,exposure)
            self.assertGreater(float(merged[flame][:,:,2].min()),232.)
            np.testing.assert_allclose(merged[4,4],bg[4,4])
            np.testing.assert_allclose(merged[-4,-6],src[-4,-6,:3])
            np.testing.assert_allclose(merged[-3,-4],bg[-3,-4]+(src[-3,-4,:3]-bg[-3,-4])*128./255.)
            self.assertEqual(measure(src,merged)['retained'],99)
            self.assertEqual(measure(src,bg)['retained'],0)
            src[flame]=(0.,0.,0.,255.)
            np.testing.assert_allclose(wick_image(bg,src,exposure)[flame],0.)


if __name__=='__main__':
    unittest.main()
