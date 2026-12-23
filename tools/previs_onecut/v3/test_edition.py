"""版の保存と試写ページ作成の独立検査。"""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from edition import upscale,PROBE
import screening
import numpy as np
from resolution import compare


class Edition(TestCase):
    def test_resolution(self):
        key=b"rd.resolution_x, rd.resolution_y = (854,480) if mode=='preview' else (1280,720)"
        script=b'# 1280,720\n'+key+b'\n# 1280,720\n'
        out=upscale(script)
        self.assertEqual(out.count(b'2560,1440'),1)
        self.assertEqual(out.replace(b'2560,1440',b'1280,720'),script)
        for bad in (out,script+script,b''):
            self.assertRaises(ValueError,upscale,bad)

    def test_probe(self):
        self.assertEqual(sorted(PROBE),list(range(1,8)))
        for i,limit in enumerate((360,718,420,690,360,240,600),1):
            a,b=PROBE[i]
            self.assertTrue(0<a<b<=limit)

    def test_drift(self):
        original=np.full((720,1280,3),50,dtype='u1')
        self.assertFalse(compare(original,original)['inspect'])
        warm=original.copy()
        warm[:,:,0]+=4
        self.assertTrue(compare(original,warm)['inspect'])
        patch=original.copy()
        patch[80:160,:80]+=10
        self.assertTrue(compare(original,patch)['inspect'])
        self.assertRaises(ValueError,compare,original,patch[1:])

    def test_page(self):
        page=screening.page(dict(title='</script>'))
        self.assertEqual(page.count('</script>'),1)
        self.assertNotIn('__FILM__',page)
        self.assertNotIn('https://',page)
        self.assertNotIn('http://',page)
        self.assertIn('F番号',page)

    def test_poses(self):
        def get(p):
            if p.name=='skin_motion.json':
                return dict(verdict='PASS',stride_stats=[])
            if p.name=='acting.json':
                return dict(verdict='PASS',mammoth=dict(trunk_curve=[dict(name='tip')]))
            if p.name=='motion_metrics.json':
                return dict(luma=[dict(source=n) for n in range(657,719)],sha256='ok',mp4='test.mp4',
                            fps=30,size=[1280,720],pts_contiguous=True)
            if p.name=='acting_samples.json':
                return [[dict(frame=n,angle_deg=n-j) for n in range(657,719)] for j in range(1,4)]
            if p.name=='limbs.json':
                return [dict(frame=n,action=dict(rotations={'Head_0':dict(yaw=-n),'tip':dict(local_pitch=n)}))
                        for n in range(657,719)]
            raise ValueError(p)
        with patch.object(screening,'OUT',Path('.')),patch.object(screening,'read',get),\
                patch.object(screening,'digest',return_value='ok'):
            data=screening.motion()
            self.assertEqual(data['samples'][703-657],[-703,703,702,701,700])
            self.assertEqual(data['samples'][-1],[-718,718,717,716,715])
