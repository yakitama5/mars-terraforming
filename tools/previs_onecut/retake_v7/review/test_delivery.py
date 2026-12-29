"""Dear Mars OP V7 の定型検証。上映時計、V6対応、カメラ軌道、復元台帳を標準ライブラリだけで確かめる。"""
from contextlib import redirect_stdout
from fractions import Fraction
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


clock7 = load('clock7', ROOT/'clock7.py')
restore = load('restore', ROOT/'room'/'restore.py')
bundle = load('bundle', ROOT/'room'/'bundle.py')
room = load('verify_room', ROOT/'review'/'verify_room.py')
LENGTHS = (360, 724, 300, 549, 347, 360, 560)
IGNITION, MOON = 2053, 2281


class ClockTest(unittest.TestCase):
    def test_every_frame(self):
        """7章3200コマの番号、PTS、標本を秒から計算し直す。"""
        expected = [(s, f) for s, n in enumerate(LENGTHS, 1) for f in range(1, n+1)]
        rows = list(clock7.sequence())
        self.assertEqual(len(rows), 3200, '総コマ数が違います')
        self.assertEqual([(r['scene'], r['F']) for r in rows], expected, '章内番号が違います')
        self.assertEqual([r['G'] for r in rows if r['F'] == 1],
                         [1, 361, 1085, 1385, 1934, 2281, 2641], '章の頭が違います')
        for g, row in enumerate(rows, 1):
            second = Fraction(g-1, 30)
            self.assertEqual(row['G'], g, '通し番号が違います')
            self.assertEqual(Fraction(row['PTS'], 15360), second, f'PTSが違います G{g}')
            self.assertEqual(Fraction(row['sample'], 48000), second, f'標本が違います G{g}')
            self.assertEqual(row['v6'], clock7.v6(g), f'V6参照が違います G{g}')

    def test_every_sample(self):
        """各コマの標本区間が隙間も重なりもなく全編を覆う。"""
        end = 0
        for g in range(1, sum(LENGTHS)+1):
            start, stop = clock7.sample(g), clock7.sample(g+1)
            self.assertEqual(start, end, f'標本に隙間か重なりがあります G{g}')
            self.assertEqual((start*30//48000+1, (stop-1)*30//48000+1), (g, g), f'区間がずれています G{g}')
            end = stop
        self.assertEqual(end, Fraction(sum(LENGTHS), 30)*48000, '尺から求めた標本数と違います')
        self.assertEqual(end, 5120000, '総標本数が違います')

    def test_events(self):
        """声、月面、接地の時刻を標本から秒に戻して確かめる。"""
        for name, second in (('five', '65.0'), ('ignition', '68.4'), ('moon', '76'), ('planting', '79.1')):
            with self.subTest(name):
                self.assertEqual(Fraction(clock7.sample(clock7.EVENTS[name]), 48000), Fraction(second))
        clock7.verify()

    def test_room_clock(self):
        """順序と代表点を保って中間コマを差し替えた場合も検出する。"""
        refs = [clock7.v6(g) for g in range(1, 3201)]
        room.check_clock(refs)
        refs[1935] = refs[1934]
        self.assertEqual(sorted(refs), refs)
        with self.assertRaisesRegex(ValueError, '比較時計 G1936'):
            room.check_clock(refs)

    def test_v6_mapping(self):
        """V6参照は戻らず、範囲内で、点火後と月面後の差が一定。"""
        refs = [clock7.v6(g) for g in range(1, 3201)]
        self.assertTrue(all(a <= b for a, b in zip(refs, refs[1:])), 'V6参照が逆行しています')
        self.assertTrue(all(type(r) is int and 1 <= r <= 3456 for r in refs), 'V6の範囲外です')
        self.assertEqual((refs[0], refs[-1]), (1, 3456), '両端が違います')
        self.assertEqual({g-refs[g-1] for g in range(IGNITION, MOON)}, {45}, '発射の遅れが45コマではありません')
        self.assertEqual({refs[g-1]-g for g in range(MOON, 3201)}, {256}, '月面以降の差が256コマではありません')


class CameraTest(unittest.TestCase):
    def test_speed(self):
        """速度は正で2.27倍以内、途中に段差がない。"""
        path = [clock7.camera(k/16) for k in range(-44*16, 302*16+1)]
        speed = [(b-a)*16 for a, b in zip(path, path[1:])]
        self.assertGreater(min(speed), 0, 'カメラが停止か逆行しています')
        self.assertLessEqual(max(speed), 2.27, 'カメラが速すぎます')
        self.assertLess(max(abs(b-a) for a, b in zip(speed, speed[1:])), .004, '速度に段差があります')

    def test_joints(self):
        """退避区間の両端で位置と速度が等速の軌道につながる。"""
        h = .01
        for a, position in ((75, 120), (191, 335)):
            with self.subTest(a=a):
                self.assertAlmostEqual(clock7.camera(a), position, places=9)
                self.assertAlmostEqual((clock7.camera(a)-clock7.camera(a-h))/h, 1, places=6)
                self.assertAlmostEqual((clock7.camera(a+h)-clock7.camera(a))/h, 1, places=6)


class LedgerTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name).resolve()
        self.home = self.base/'home'
        (self.home/'sound').mkdir(parents=True)
        self.data = '検証用の資料'.encode('utf-8')
        self.sha = hashlib.sha256(self.data).hexdigest()
        for path in (self.home/'note.txt', self.home/'sound/tone.bin', self.base/'outside.txt'):
            path.write_bytes(self.data)
        self.write('note.txt', 'sound/tone.bin')

    def write(self, *names):
        text = ''.join(f'{self.sha}  {name}\n' for name in names)
        (self.home/'SHA256SUMS.txt').write_text(text, encoding='utf-8')

    def verify(self, path=None):
        with redirect_stdout(io.StringIO()):
            return restore.verify(path or self.home)

    def rejects(self, reason, path=None):
        with self.assertRaisesRegex(ValueError, reason):
            self.verify(path)

    def test_valid(self):
        """正しい台帳は全件の照合結果を返す。"""
        self.assertEqual(self.verify(), {'note.txt': self.sha, 'sound/tone.bin': self.sha})

    def test_pack_delivery(self):
        """試写室と同じ方法で展開し、別々の検査で照合する。"""
        box = bundle.Collection()
        box.add('note.txt', self.home/'note.txt', self.sha)
        box.add('sound/tone.bin', self.data, self.sha)
        path = box.pack(self.base/'show.zip')
        self.assertEqual(box.pack(path), path)
        unpacked = self.base/'unpacked'
        card = box.check(path, unpacked)
        dest = unpacked/path.stem
        self.assertTrue(card['extracted'])
        self.assertEqual(room.check_ledger(dest, room.scan(dest)), (2, card['manifest']))
        self.assertEqual(self.verify(dest), box.sums)
        (dest/'sound/tone.bin').write_bytes(self.data[::-1])
        with self.assertRaisesRegex(ValueError, 'SHA-256不一致'):
            room.check_ledger(dest, room.scan(dest))

    def test_extra_file(self):
        """指定していない素材を含む試写室や参照先の欠落を検出する。"""
        (self.home/'backup.txt').write_bytes(self.data)
        sizes = room.scan(self.home)
        with self.assertRaisesRegex(ValueError, '余計なファイル'):
            room.check_ledger(self.home, sizes)
        with self.assertRaisesRegex(ValueError, '参照先なし'):
            room.local('stills/flakes-new.jpg', sizes, '同じ画角')

    def test_damage(self):
        """内容の破損、欠落、空の台帳を拒む。"""
        (self.home/'note.txt').write_bytes(self.data+b'!')
        self.rejects('不一致')
        (self.home/'note.txt').unlink()
        self.rejects('不一致')
        self.write()
        self.rejects('台帳が空です')

    def test_incomplete_projection(self):
        """個々のファイルが正常でも本編の時計や収録票がなければ通さない。"""
        with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, '台帳に必要な資料'):
            restore.validate(self.home)

    def test_approval(self):
        """別の映像のレビューや比較画像と取り違えない。"""
        names='Chin Fire Flight Soil Orbit Look Joins'.split()
        entries={}
        def put(name, record):
            path=self.home/name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(json.dumps(record), encoding='utf-8')
            entries[name]=restore.digest(path)
            return entries[name]
        contact=put('records/contact.json',dict(film=self.sha,pages={name:self.sha for name in names}))
        timing=put('records/timing.json',dict(movie=self.sha,count=3200))
        checks={}
        for name in names:
            entries[f'review/{name}.png']=self.sha
            summary=put(f'review/brief-{name}.json',dict(movie=self.sha))
            checks[name]=dict(summary_sha=summary,pages=[name],result='PASS')
        log=dict(film=self.sha,contact=contact,timing=timing,checks=checks)
        proof=dict(film=self.sha,approval=put('review/approval.json',log))
        with redirect_stdout(io.StringIO()):
            restore.screenings(self.home,entries,proof)
        for key,error in [('review/Chin.png','比較画像'),('review/approval.json','審査票'),
                          ('records/timing.json','審査対象'),('review/brief-Fire.json','審査記録')]:
            with self.subTest(key), self.assertRaisesRegex(ValueError,error):
                restore.screenings(self.home,dict(entries,**{key:'0'*64}),proof)
        with self.assertRaisesRegex(ValueError,'試写した版'):
            restore.screenings(self.home,entries,dict(proof,film='0'*64))
        pages={name:self.sha for name in ('Grain','Cuts','Steps')}
        entries.update({f'review/{key}.png':value for key,value in pages.items()})
        log['additional']=dict(result='PASS', pages=pages, detail=put('review/details.json',pages),
                               summary=put('review/steps.json',pages))
        proof['approval']=put('review/approval.json',log)
        with redirect_stdout(io.StringIO()):
            restore.screenings(self.home,entries,proof)
        with self.assertRaisesRegex(ValueError,'追加比較画像'):
            restore.screenings(self.home,dict(entries,**{'review/Grain.png':'0'*64}),proof)
        checks['Look']['pages']=[]
        proof['approval']=put('review/approval.json',log)
        with self.assertRaisesRegex(ValueError,'審査票と比較画像'):
            restore.screenings(self.home,entries,proof)
        checks.pop('Look')
        proof['approval']=put('review/approval.json',log)
        with self.assertRaisesRegex(ValueError,'7項目'):
            restore.screenings(self.home,entries,proof)

    def test_duplicate(self):
        """同じ名前の二重記載を拒む。"""
        self.write('note.txt', 'note.txt')
        self.rejects('2 行目が不正です')

    def test_escape(self):
        """中身が一致していても、展開先を出る表記や正規でない表記を拒む。"""
        for name in ('../outside.txt', str(self.base/'outside.txt'), 'sound/../note.txt',
                     './note.txt', 'sound//tone.bin', 'sound\\tone.bin', 'C:note.txt'):
            with self.subTest(name):
                self.write(name)
                self.rejects('不正な相対パス')

    def test_symlink(self):
        """ファイル、途中のフォルダ、展開先、台帳のリンクを拒む。"""
        (self.home/'link.txt').symlink_to(self.home/'note.txt')
        (self.home/'alias').symlink_to(self.home/'sound', target_is_directory=True)
        for name in ('link.txt', 'alias/tone.bin'):
            with self.subTest(name):
                self.write(name)
                self.rejects('リンクは使えません')
        self.write('note.txt')
        (self.base/'mirror').symlink_to(self.home, target_is_directory=True)
        self.rejects('展開先がありません', self.base/'mirror')
        ledger = self.home/'SHA256SUMS.txt'
        ledger.rename(self.base/'ledger.txt')
        ledger.symlink_to(self.base/'ledger.txt')
        self.rejects('台帳がありません')


class DustTest(unittest.TestCase):
    def test_symmetric_gather(self):
        """旗が地面に届く時刻を動かさず、露光中央に寄せるのは14コマだけ。"""
        pulse = load('pulse', ROOT/'lunar'/'pulse.py')
        weighted = []
        for f in range(1, 361):
            samples = pulse.profile(f)
            times = [x for x, _ in samples]
            weights = [w for _, w in samples]
            self.assertEqual(times, [i/32 for i in range(33)])
            self.assertEqual(weights, weights[::-1])
            self.assertTrue(all(0 < w <= 1 for w in weights))
            self.assertEqual(weights[16], 1.)
            self.assertAlmostEqual(sum((x-.5)*w for x, w in samples), 0.)
            if min(weights) < 1.:
                weighted.append(f)
        self.assertEqual(weighted, list(range(97, 111)))
        self.assertEqual(clock7.EVENTS['planting'], 2280+94)


class ReviewTest(unittest.TestCase):
    def test_cards_keep_clock_and_scope(self):
        """台帳を分けても、評者の版、再生尺、判定する区間が一致する。"""
        reports = load('briefs', ROOT/'review'/'briefs.py')
        source = dict(movie='movie-v7', seconds=3200/30, count=3200, video_rate=30,
                      unique_yuv=3200, unique_luma=3200, zero_drift=True, hand={'times': 284}, alerts=[],
                      chapters=[], color={}, vapour={'curve': [0, 1]}, emblem={}, psnr_min=43.,
                      motion={'review': [{'G': n} for n in (1460, 2257, 2290, 2480, 2931)]},
                      events=clock7.EVENTS, realtime_s=3200/30,
                      sound=dict(planting_peak_ms=6, planting_above190_db=13,
                                 aac_offsets=[0]*6, rate=48000, pcm_samples=5120000,
                                 truepeak_dbtp=-1.2, integrated_lufs=-22.6),
                      flight=dict(reflected={}, pressure_first_G=2054, pressure_full_G=2122,
                                  rise_first_G=2180),
                      moon=dict(field_mm=98, shadow_gap_mm=13, tip_G=2370, contact=2374,
                                gap_mm=[], impact_samples=3796800, max_speed_mps=3.36,
                                shadow_enter_G=2394, shots=[], handoff=[], gold={}, gold_overlap={},
                                slide=dict(travel_mm=3.5, projected_px=46, peak_px_per_frame=1,
                                           end_frame=87.5)))
        with tempfile.TemporaryDirectory() as folder:
            reports.save(folder, source)
            result = {p.stem[6:]: json.loads(p.read_text()) for p in Path(folder).glob('brief-*.json')}
        self.assertEqual(set(result), {'Chin','Fire','Flight','Soil','Orbit','Look','Joins'})
        for record in result.values():
            self.assertEqual((record['movie'], record['count']), ('movie-v7', 3200))
        self.assertEqual(result['Fire']['ignition'], IGNITION)
        self.assertEqual(result['Chin']['motion'], [{'G':1460}])
        self.assertEqual(result['Soil']['motion'], [{'G':2290}])
        self.assertNotIn('curve', result['Flight']['vapour'])
        self.assertNotIn('hand', result['Orbit'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
