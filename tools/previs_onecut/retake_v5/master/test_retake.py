"""本番の生成を伴わないフレーム対応、区間保護、判定と左右比較の回帰試験。"""
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
import numpy as np
import ast
from pathlib import Path
import printing
import compare
import legacy
import room
import plates
from clockwork import *


class Timing(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(OFFSETS,(0,360,1084,1384,1933,2196,2556,3116))
        seq=list(records())
        self.assertEqual(len(seq),3116)
        self.assertEqual(len(set(round(r['old_G'])for r in seq)),3116)
        self.assertEqual(sum(bool(r['shoot'])for r in seq),985)
        for i,r in enumerate(seq):
            self.assertEqual((i,i+1),(r['k'],r['G']))
            self.assertEqual(global_frame(r['scene'],r['frame']),i+1)
            self.assertEqual(room.chapter(i+1),r['scene'])
        for i,b in enumerate(OFFSETS[1:-1],1):
            self.assertEqual([r['old_G']for r in seq[b-15:b+15]],list(range(OLD_OFFSETS[i]-14,OLD_OFFSETS[i]+16)))

    def test_camera_clocks(self):
        self.assertEqual([grass.output(k)for k in (grass.TPS,grass.DRAW,grass.SWING,grass.RELEASE)],[598,649,678,688])
        self.assertEqual(plan.OVERHEAD+1,plan.WIRE)
        self.assertEqual(plan.source(plan.WIRE),511)
        self.assertEqual(1.70,(grass.output(grass.DRAW)-grass.output(grass.TPS))/FPS)
        self.assertEqual((global_frame(2,grass.STRIKE),global_frame(6,94)),(901,2290))
        self.assertEqual(global_frame(4,plan.WIRE),1808)
        self.assertEqual((global_frame(6,212)-1)*1600,3851200)
        self.assertEqual(len(room.events()),8)
        for s,f,a,b,_,_ in room.events():
            self.assertLessEqual(1,OFFSETS[s-1]+a)
            self.assertTrue(a<=f<=b)
            self.assertLessEqual(OFFSETS[s-1]+b,sum(LENGTHS))

    def test_emulsion(self):
        applied=[r['G']for r in records()if r['emulsion']>0]
        self.assertEqual(applied,list(range(OFFSETS[5]-19,OFFSETS[6]+60)))
        self.assertEqual(film.opacity(420),0.)
        self.assertEqual(film.opacity(24),1.)
        self.assertTrue(all(film.clock(6,t)==t for t in range(1,361)))

    def test_exposure(self):
        self.assertTrue(special(1,360))
        self.assertFalse(special(2,0))
        self.assertTrue(special(2,217))
        self.assertFalse(special(2,218))
        self.assertTrue(all(a<b for a,b in zip([starlight(2,f)for f in range(185,217)],
                                                [starlight(2,f)for f in range(186,218)])))
        self.assertEqual(starlight(2,218),0.)
        self.assertEqual(plates.intervals([7,2,3,8,3,6,9]),'2..3,6..9')


class ColourPlanes(unittest.TestCase):
    def test_ycbcr420(self):
        blank=bytes(12)
        ref=bytes([88,0,0,0,0,0,0,88,5,5,7,7])
        self.assertEqual(legacy.errors(ref,ref,8),dict(Y=0,Cb=0,Cr=0))
        self.assertAlmostEqual(legacy.errors(ref,blank,8)['Y'],44.)
        self.assertAlmostEqual(legacy.errors(ref,blank,8)['Cb'],5.)
        self.assertAlmostEqual(legacy.errors(ref,blank,8)['Cr'],7.)
        with self.assertRaises(AssertionError):legacy.errors(ref,blank[:-1],8)

    def test_higher(self):
        low=dict(Y=2,Cb=2,Cr=1,luma_mae=.51)
        high=dict(Y=3,Cb=2,Cr=1,luma_mae=.54)
        r=legacy.stats([dict(G=5,v4=high,v5=low),dict(G=7,v4=low,v5=high)])
        self.assertEqual(r['luma_mae']['higher'],[7])
        self.assertEqual(r['Cb']['higher'],[])
        self.assertEqual(r['Y']['v4'],r['Y']['v5'])


class Approval(unittest.TestCase):
    def test_preserve_reviews(self):
        import register
        with TemporaryDirectory()as folder,patch.object(plates,'VAULT',Path(folder)), \
                patch.object(register,'ALBUM',Path(folder)):
            wd=plates.book('A','01')
            wd.mkdir(parents=True)
            (wd/'submission.json').write_text('{}')
            with self.assertRaises(FileExistsError):register.register('A','01')
            with self.assertRaises(FileNotFoundError):register.register('A','02')
            self.assertEqual((wd/'submission.json').read_text(),'{}')
            self.assertEqual(plates.book('A','50').name,'50')
            for index in ('00','51','1','003'):
                with self.assertRaises(AssertionError):plates.book('A',index)

    def test_absent_or_failed(self):
        with TemporaryDirectory()as folder,patch.object(printing,'ALBUM',Path(folder)):
            with self.assertRaises(RuntimeError):printing.before('B')
            failed=Path(folder)/'A01.md'
            failed.write_text('CUT 01: FAIL | 投影\nVERDICT: PASS 0 / 1   Gate A FAIL')
            with self.assertRaises(AssertionError):printing.before('B')
            failed.write_text('CUT 01: BLOCKED | 資料不足\nVERDICT: PASS 1 / 1   Gate A PASS')
            with self.assertRaises(AssertionError):printing.before('B')

    def test_newest_only(self):
        with TemporaryDirectory()as folder,patch.object(printing,'ALBUM',Path(folder)):
            path=Path(folder)/'A01.md'
            path.write_text('CUT 01: PASS | 試験\nVERDICT: PASS 1 / 1   Gate A PASS')
            with self.assertRaises(AssertionError):printing.before('B')
            example=''.join(f'CUT {i:02}: PASS | 試験\n'for i in range(1,10))
            example+='VERDICT: PASS 9 / 9   Gate A PASS'
            path.write_text(example.replace('CUT 03','CUT 02'))
            with self.assertRaises(AssertionError):printing.before('B')
            path.write_text(example)
            self.assertEqual(printing.before('B'),{'A':sha(path)})
            with self.assertRaises(RuntimeError):printing.before('C')
            (Path(folder)/'A02.md').write_text('CUT 01: FAIL | 試験\nVERDICT: PASS 0 / 1   Gate A FAIL')
            with self.assertRaises(AssertionError):printing.before('B')


class Geometry(unittest.TestCase):
    def test_framing(self):
        from framing import distance
        box=np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
        self.assertEqual(distance(box,box+[.5,0.]),-.5)
        self.assertEqual(distance(box,box+[2.,0.]),1.)
        self.assertEqual(distance(box,box+[0.,-1.]),0.)
        self.assertAlmostEqual(distance(box,box+[3.25,8.]),7.)

    def test_moon_route(self):
        spans=plates.ranges(printing.S6)
        self.assertEqual(spans[-1][2:4],(101,344))
        self.assertEqual(spans[-1][1].name,'native'+printing.S6)
        self.assertEqual(plates.intervals(range(101,345)),'101..344')


class SoundClock(unittest.TestCase):
    def test_whistle(self):
        from crest import relative_energy, crest, RATE, UNIT
        t=np.arange(UNIT)*2*np.pi/RATE
        signal=lambda hz:np.column_stack((np.sin(t*hz),-np.sin(t*hz)))
        self.assertGreater(relative_energy(signal(2790)),99.9)
        self.assertLess(relative_energy(signal(1500)),.01)
        self.assertAlmostEqual(relative_energy(signal(2790)+signal(1500)),50.,places=3)
        self.assertEqual(crest({2192:-3.,2196:-4.,2197:-1.},2172,2196)['G'],2192)

    def test_layers(self):
        from stems import compare_signals,mass
        a=np.zeros((240*30+1,2),dtype='f')
        a[240*3:240*6,:]=.08
        a[240*13:240*14,0]=.5
        level=mass(a)
        self.assertEqual(level['rise_ms'],15)
        self.assertEqual(level['loudest_ms'],65)
        self.assertEqual(compare_signals(a,.5*a)['residual_peak'],0.)
        self.assertGreater(compare_signals(a,np.roll(a,1600,axis=0))['residual_peak'],.4)
        with self.assertRaises(AssertionError):mass(0*a)

    def test_sample_delays(self):
        from alignment import placements
        frames=[1,2,901,1048,1808,2290,2408,3116]
        cues=dict(fps=30,cues=[dict(cue_id='hit',frame=f)for f in frames])
        positions=placements(cues,{'hit':{'duration_sec':.2}})
        self.assertEqual([r['sample']for r in positions],[(g-1)*1600 for g in frames])

    def test_credits(self):
        rows=dict(grass={'provider':'freesound','source_url':'record','license':'link',
                         'public_metadata':dict(url='record',license_url='link',title='草',author='収録者')},
                  step={'source_cues':['grass']},root={'source_cues':['step','grass']})
        self.assertEqual(room.recordings('root',rows),['grass'])
        text=room.sound_credits([dict(id='root',g=901,scene=2,name='右前足')],rows)
        self.assertIn('00:30:00  G0901  S2 F541',text[-1])
        rows['step']['source_cues']=['root']
        with self.assertRaises(ValueError):room.recordings('root',rows)

    def test_offsets(self):
        from alignment import match
        rng=np.random.default_rng(543)
        a=rng.normal(0.,.1,(32000,2))
        for lag in [-1600,-1024,-12,0,17,1024,1600]:
            b=.76*np.roll(a,lag,axis=0)+rng.normal(0.,.005,a.shape)
            hit=match(a,b,4400,27100)
            self.assertEqual(hit['lag'],lag)
            self.assertGreater(hit['peak'],.99)
        for i,j in [(0,9600),(26100,32000)]:
            self.assertEqual(match(a,a,i,j)['lag'],0)
        self.assertTrue(match(0*a,a,0,32000)['quiet'])


class Comparison(unittest.TestCase):
    def test_director_stills(self):
        from story import CHANGES
        from panels import fit
        self.assertEqual([s for s,_,_,_ in CHANGES],[2,2,2,2,4,6,6,6])
        for s,f,_,_ in CHANGES:
            self.assertLessEqual(f,min(BEFORE[s-1],LENGTHS[s-1]))
        self.assertEqual(CHANGES[1][1],grass.STRIKE-5)
        self.assertEqual(CHANGES[3][1],grass.output(grass.RELEASE)+3)
        for size in [(480,854),(720,1280)]:
            image=np.zeros((*size,3),'uint8')
            self.assertEqual(fit(image,768).shape,(432,768,3))

    def test_preview_sampling(self):
        a=(np.indices((720,1280)).sum(axis=0)%2*255).astype('uint8')
        b=printing.reduce_preview(a)
        self.assertEqual(b.shape,(480,854))
        self.assertAlmostEqual(float(b.mean()),127.5,places=1)
        self.assertLess(float(b.std()),29.)
        for r in records():
            if r['shoot'] and not special(r['scene'],r['frame']):
                expected='windPreview01' if r['scene']==2 and 602<=r['frame']<=626 else printing.PROXY[r['scene']]
                self.assertEqual(printing.raw_source(r,True).parents[1].name,expected)

    def test_plate_changes(self):
        from rejoins import contacts,residual
        markers=[g for g,_ in contacts()]
        self.assertEqual(markers,[344,373,546,578,731,962,987,1066,1752,1808,2177,2297,2541,2616])
        flat=np.full((180,320),100.,'f')
        delta=residual(flat,flat+2)
        self.assertEqual(delta['bias'],2.)
        self.assertEqual(delta['remaining'],2.)
        self.assertEqual(delta['p95'],2.)

    def test_rates(self):
        from encoder import rates
        packets=[{'size':str(n)}for n in [1_000_000]*2+[125_000]*29+[2_000_000]]
        budget,peak,largest=rates(packets)
        self.assertEqual(budget,45.)
        self.assertEqual(peak,16_000_000.)
        self.assertEqual(largest,2_000_000)
        self.assertEqual(rates(packets[:30])[1],10_375_000.)

    def test_planes(self):
        def picture(Y,U,V):
            return bytes([Y])*(1280*720)+bytes([U])*(640*360)+bytes([V])*(640*360)
        raw=compare.stack(picture(71,72,73),picture(21,22,23))
        both=np.frombuffer(raw,dtype='uint8')
        start=0
        for i,(w,h)in enumerate([(1280,720),(640,360),(640,360)]):
            size=w*h*2
            data=both[start:start+size].reshape(h,2*w)
            self.assertTrue((data[:,:w]==21+i).all())
            self.assertTrue((data[:,w:]==71+i).all())
            start+=size
        self.assertEqual(start,len(raw))


if __name__=='__main__':unittest.main()
