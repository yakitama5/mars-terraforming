"""ファイルやGPUを変更しないゲート判定のテスト。"""
import unittest
from validate import verify
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest.mock import patch
from pickup import spans, logs


def gate(count, passed=True):
    result = [dict(iteration=i+1,verdict='FAIL',cuts=['FAIL']) for i in range(count)]
    if passed and count:
        result[-1].update(verdict='PASS',cuts=['PASS'])
    return result


class ReviewTest(unittest.TestCase):
    def test_chase(self):
        import hashlib
        from run import check_chase
        with TemporaryDirectory() as temp:
            root=Path(temp)
            base=root/'view'
            base.mkdir()
            sha=lambda b:hashlib.sha256(b).hexdigest()
            for label,frames,fps in [('view',range(1,719,2),15),('view_chase30',range(657,719),30)]:
                folder=root/label
                folder.mkdir(exist_ok=True)
                movie=folder.with_suffix('.mp4')
                movie.write_bytes(label.encode())
                d=dict(mp4=movie.name,sha256=sha(movie.read_bytes()),fps=fps,size=[854,480],pts_contiguous=True,
                       frames=len(frames),unique=len(frames),luma=[dict(source=f) for f in frames])
                if fps==30:
                    d.update(source_take=base.name,source=[dict(frame=f,sha256=sha(str(f).encode())) for f in frames])
                    for f in frames:
                        (base/('%04d.png'%f)).write_bytes(str(f).encode())
                    samples=[dict(frame=f,actor=a) for f in frames for a in 'ABC']
                    (folder/'shaft_contrast.json').write_text(json.dumps(dict(samples=samples)))
                (folder/'motion_metrics.json').write_text(json.dumps(d))
            check_chase(base)
            (base/'0704.png').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                check_chase(base)
            (base/'0704.png').write_bytes(b'704')
            d['luma'].pop()
            (folder/'motion_metrics.json').write_text(json.dumps(d))
            with self.assertRaises(ValueError):
                check_chase(base)
            movie.write_bytes(b'changed')
            d['luma'].append(dict(source=718))
            (folder/'motion_metrics.json').write_text(json.dumps(d))
            with self.assertRaises(ValueError):
                check_chase(base)

    def test_revised_source(self):
        import hashlib
        from run import check_reviewed
        with TemporaryDirectory() as temp, patch('run.HERE',Path(temp)):
            root=Path(temp)
            source=root/'asset.blend'
            script=root/'gate.py'
            source.write_bytes(b'original')
            script.write_bytes(b'gate')
            md=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            record=dict(mode='keys',fps=30,shutter=.5,source=md(source),scripts={'gate.py':md(script)})
            (root/'settings.json').write_text(json.dumps(record))
            check_reviewed(root,source,'keys')
            script.write_bytes(b'new')
            with self.assertRaises(ValueError):
                check_reviewed(root,source,'keys')

    def test_performance_review(self):
        from run import check_performance
        import hashlib
        with TemporaryDirectory() as temp:
            root=Path(temp)
            def write(name,**data):
                (root/(name+'.json')).write_text(json.dumps(dict(verdict='PASS',**data)))
            write('column_check')
            wrist=dict(max_deg_frame=[23.,692])
            write('acting',contact_mm_frame_leg=[.021],pivot_xy_range_mm_start_leg=[.019],
                  wrists=dict.fromkeys(('AL','AR','BR','CL'),wrist))
            stats=dict(samples=629,hits=0,left_wrist=dict(samples=805,intersections=dict(folds=0)))
            write('skin_motion',global_stats=stats)
            rows=[]
            for f in (341,361,553,565,703,707):
                data=str(f).encode()
                (root/('%04d.png'%f)).write_bytes(data)
                rows.append(dict(frame=f,ok=True,sample=dict(sha256=hashlib.sha256(data).hexdigest())))
            write('field_light',rows=rows)
            check_performance(root,'preview')
            with self.assertRaises(ValueError):
                check_performance(root,'keys')
            stats['left_wrist']['intersections']['folds']=1
            write('skin_motion',global_stats=stats)
            with self.assertRaises(ValueError):
                check_performance(root,'preview')
            stats['left_wrist']['intersections']['folds']=0
            write('skin_motion',global_stats=stats)
            (root/'0703.png').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                check_performance(root,'preview')

    def test_reopened(self):
        old=gate(1)
        old[-1]['superseded']=True
        with self.assertRaises(ValueError):
            verify(dict(stills=old,motion=gate(1)),('stills',))
        with self.assertRaises(ValueError):
            verify(dict(stills=gate(1),motion=old))

    def test_pickup_range(self):
        self.assertEqual(spans('23-25,24-26,33-33'),{23,24,25,26,33})
        with self.assertRaises(ValueError):
            spans('22-9')

    def test_pickup_hardware(self):
        with TemporaryDirectory() as temp, patch('pickup.OUT', Path(temp)):
            root=Path(temp)
            source=root/'base.log'
            folder=root/'revised'
            folder.mkdir()
            file=folder/'0005.png'
            file.with_suffix('.json').write_text(json.dumps({'sha256':'a'*64}))
            (folder/'pickup.json').write_text(json.dumps({'origin':{'0005':'base'}}))
            log="Path tracing on: Apple M5 Pro (Metal)\nDenoising on: Apple M5 Pro (Metal)\n"
            log+="FRAME_DONE "+str(dict(frame=5,sha256='a'*64))
            source.write_text(log)
            logs(folder,[file])
            for bad in [log.replace('aaaa','bbbb'),log.replace('Denoising on:', 'ignored'),
                        log.replace('(Metal)','(CPU)',1)]:
                source.write_text(bad)
                with self.assertRaises(RuntimeError):
                    logs(folder,[file])

    def test_storyboard(self):
        items=gate(1)
        with self.assertRaises(ValueError):
            verify(dict(scene=2,stills=items,motion=items))
        items[0]['cuts']=['PASS']*6
        verify(dict(scene=2,stills=items,motion=items))

    def test_preview_requires_stills(self):
        verify(dict(stills=gate(1),motion=[]),('stills',))
        with self.assertRaises(ValueError):
            verify(dict(stills=gate(2,False),motion=[]),('stills',))

    def test_fifty_allowed_with_redesigns(self):
        items = gate(50)
        for row in items[5::5]:
            row['redesign']='撮影構造の変更'
        verify(dict(stills=items,motion=gate(1)))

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
