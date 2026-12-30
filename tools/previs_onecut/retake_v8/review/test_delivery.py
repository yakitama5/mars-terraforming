"""配布物を持たない CI でも新しい上映時計と破損の検出を試す。"""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE),str(HERE/'room')]
import clock8 as clk
import catalog
import restore
import checkroom


def rows():
    result = []
    for item in clk.sequence():
        g = item['G']
        item['peer'] = None if 2232<=g<=2261 else g+46 if 1983<=g<=2231 else item['v7']
        item['capture'] = dict(pure=2262<=g<=2269,height=g*.002)
        if 1934<=g<=1982:
            t = clk.approach(item['F'])
            item['capture']['clock'] = dict(G=g,F=item['F'],projected=t,mechanical=round(t))
        item['source'] = str(g)
        result.append(item)
    return result


class ScreeningClock(unittest.TestCase):
    def test_order(self):
        clk.verify()
        cards = rows()
        restore.order(cards)
        self.assertEqual(len(cards),3184)
        self.assertEqual(tuple(a['G'] for a in cards if a['F']==1),
                         (1,361,1085,1385,1934,2265,2625))
        self.assertEqual(cards[-1]['sample']+1600,5094400)
        for index,key,value in [(117,'PTS',1),(1102,'G',1),(2280,'sample',0),
                                (1384,'source','1'),(2200,'peer',None)]:
            before = cards[index][key]
            cards[index][key] = value
            with self.assertRaises(ValueError):
                restore.order(cards)
            cards[index][key] = before

    def test_decoded(self):
        cards = rows()
        frames = [dict(r,frame=r['F'],yuv=str(i),luma=str(i),rgb=str(i)) for i,r in enumerate(cards)]
        restore.decoded(cards,frames)
        for key in ('frame','scene','G','peer','PTS','sample','source','yuv','luma','rgb'):
            with self.subTest(key=key):
                copy = frames[2006].copy()
                frames[2006][key] = frames[2][key]
                with self.assertRaises(ValueError):
                    restore.decoded(cards,frames)
                frames[2006] = copy

    def test_count(self):
        self.assertEqual(clk.CALLS,(1857,1887,1917,1947,1977,2007))
        self.assertEqual(clk.sample(clk.IGNITION),3209600)
        record = [dict(word=w,G=g,start_sample=clk.sample(g)-(5760 if i==5 else 0),
                       accent=clk.sample(g)+(0 if i==5 else 4800),end_sample=clk.sample(g)+21000)
                  for i,(w,g) in enumerate(zip(clk.WORDS,clk.CALLS))]
        restore.radio(record)
        for i,key in [(1,'start_sample'),(5,'accent')]:
            record[i][key] += 1
            with self.assertRaises(ValueError):
                restore.radio(record)
            record[i][key] -= 1

    def test_sound_events_follow_the_motion(self):
        cues = [('槍の振り抜き',1046),('槍の風切り',1048),('定規の滑り',1575),
                ('定規の止まり',1603),('定規の滑り',1695),('定規の止まり',1765),
                ('放水の噴射',1967),('水の打ち付け',1983),('中央点火の衝撃',2007),
                ('ホールド解除',2133),('ヘルメットの吸気へ',2255),('ヘルメットの呼吸',2265),
                ('竿が刺さる振動',2358),('旗竿を押し込む振動',2389)]
        def verify(items):
            events = [dict(label=label,frame=g,duration_sec=.125) for label,g in items]
            rows = [dict(event=e,start_sample=clk.sample(e['frame'])) for e in events]
            restore.placements(rows,events)
        example = cues+[('音',2405)]*(199-len(cues))
        verify(example)
        for i,g in [(0,1038),(1,1047),(12,2374),(13,2358)]:
            with self.subTest(i=i),self.assertRaises(ValueError):
                edited = example.copy()
                edited[i] = (edited[i][0],g)
                verify(edited)

    def test_decision_rejects_incomplete_or_different_screening(self):
        # 実在する本編の照合値はテストに持ち込まない。
        fixture = {'sha256':'demo'}
        for person in ('codex','opus','lead'):
            fixture[person] = dict(sha256='demo',cuts=['PASS']*7,notes=['確認']*7,open=0,new=0,complete=True)
        fixture['opus'].update(model='claude-opus-5-6',bridges=['PASS']*7,bridge_notes=['確認']*7)
        restore.decision(fixture,'demo')
        for person in ('codex','opus','lead'):
            for key,bad in [('cuts',['PASS']*6),('cuts',['PASS']*6+['FAIL']),('complete',False),
                            ('new',1),('open',1),('sha256','earlier'),('notes',['確認']*6+[''])]:
                with self.subTest(person=person,key=key),self.assertRaises(ValueError):
                    restore.decision({**fixture,person:{**fixture[person],key:bad}},'demo')
        for key,bad in [('model','other'),('bridges',['PASS']*6+['BLOCKED']),('bridge_notes',[])]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                restore.decision({**fixture,'opus':{**fixture['opus'],key:bad}},'demo')

    def test_review_files_match_both_movies(self):
        traces = [f'trace{i}.png' for i in range(1,8)]
        common = ['waveform.png','screening.txt']
        groups = [common+traces]+[common+[f'cut{i}.txt',t] for i,t in enumerate(traces,1)]
        lookup = {name:'ok' for group in groups for name in group}
        report = dict(opus={'files':groups},source='new',reference='old',evidence=lookup)
        receipt = dict(take='new',reference='old')
        book = {'review/evidence/'+k:v for k,v in lookup.items()}
        restore.reviewed(report,book,receipt)
        with self.assertRaises(ValueError):
            restore.reviewed(report,{**book,'review/evidence/trace5.png':'other'},receipt)
        with self.assertRaises(ValueError):
            restore.reviewed(report,book,{**receipt,'reference':'other'})
        groups[2],groups[3] = groups[3],groups[2]
        with self.assertRaises(ValueError):
            restore.reviewed(report,book,receipt)

    def test_frame_sheets_follow_the_reviewed_chapter(self):
        panels = {}
        groups = [[] for _ in range(8)]
        for version,prefix,edges in [(7,'old',catalog.OLD_HEADS+(3200,)),(8,'roll',tuple(clk.HEAD))]:
            for i,(a,b) in enumerate(zip(edges,edges[1:]),1):
                name = f'{prefix}{i}_01.jpg'
                groups[i].append(name)
                panels[name] = dict(sha256='ok',frames=[[version,g] for g in range(a+1,b+1)])
        for i,end in enumerate(clk.HEAD[1:],1):
            for name in (f'run{i}_v8_01.jpg',f'pair{i}_01.jpg',f'detail{i}_01.png'):
                panels[name] = dict(sha256='ok',frames=[[8,g] for g in range(end,min(end+2,3185))])
                groups[i].append(name)
                if not name.startswith('detail'):
                    groups[0].append(name)
        boards = dict(movies={'7':'v7','8':'v8'},tables=panels,reviewed={'7':3200,'8':3184})
        report = dict(sha256='v8',reference='v7',evidence={k:'ok' for k in panels},opus={'files':groups})
        restore.coverage(report,boards)
        for movie in ('7','8'):
            with self.subTest(movie=movie),self.assertRaises(ValueError):
                restore.coverage(report,{**boards,'movies':{**boards['movies'],movie:'other'}})
        for key in ('old2_01.jpg','roll2_01.jpg','run5_v8_01.jpg'):
            with self.subTest(key=key),self.assertRaises(ValueError):
                changed = {**panels[key],'frames':panels[key]['frames'][1:]}
                restore.coverage(report,{**boards,'tables':{**panels,key:changed}})
        with self.assertRaises(ValueError):
            restore.coverage({**report,'evidence':{**report['evidence'],'detail5_01.png':'other'}},boards)
        groups[2].remove('detail2_01.png')
        groups[1].append('detail2_01.png')
        with self.assertRaises(ValueError):
            restore.coverage(report,boards)

    def test_approach(self):
        self.assertEqual(clk.approach(1.),1.)
        self.assertEqual(clk.approach(50.),96.)
        points = [clk.approach(i/8) for i in range(0,52*8+1)]
        rates = [(b-a)*8 for a,b in zip(points,points[1:])]
        self.assertGreaterEqual(min(rates),.999999)
        self.assertLess(max(rates),2.211)
        self.assertLess(max(abs(b-a) for a,b in zip(rates,rates[1:])),.022)
        self.assertAlmostEqual(rates[8],1.,places=3)
        self.assertAlmostEqual(rates[399],1.,places=3)
        self.assertEqual(len(set(round(clk.approach(f)) for f in range(1,51))),50)
        cards = rows()
        # 改ざん後も前後の差が1〜3の範囲に収まる例。露光中央の位置と照合する。
        cards[1957]['peer'] += 1
        with self.assertRaises(ValueError):
            restore.order(cards)

    def test_ascent(self):
        self.assertEqual([clk.physical(g) for g in range(1983,2262)],list(range(195,474)))
        self.assertEqual(clk.physical(2231),443)
        self.assertEqual(clk.physical(clk.COVER-1),473)
        self.assertEqual((clk.COVER,clk.INSIDE),(2262,2269))
        with self.assertRaises(ValueError):
            clk.physical(clk.COVER)
        cards = rows()
        cards[2245]['capture']['height'] = cards[2244]['capture']['height']
        with self.assertRaises(ValueError):
            restore.order(cards)
        cards = rows()
        cards[2262]['capture']['pure'] = False
        with self.assertRaises(ValueError):
            restore.order(cards)

    def test_excerpts_keep_picture_and_stereo_sample_positions(self):
        clips,records = [],[]
        for key,_,first,last in catalog.EXCERPTS:
            common = dict(file=key+'.mp4',sha256=key)
            start,stop = clk.sample(first),clk.sample(last+1)
            records.append(dict(**common,first=first,last=last,frames=last-first+1,start=start,stop=stop))
            length = stop-start
            offsets = sorted(set(range(0,length-12000,24000))|{length-12000})
            clips.append(dict(**common,frames=[dict(G=g,margin=1.) for g in range(first,last+1)],
                              windows=[dict(offset=s,channel=c,lag=0,correlation=.999)
                                       for s in offsets for c in (0,1)]))
        report = dict(film='film',clips=clips)
        restore.clip_alignment(report,records,'film')
        last = clips[-1]
        for row,field,value in [(last,'sha256','prior'),(last['frames'][82],'margin',-.1),
                                (last['windows'][-1],'lag',1),(last['windows'][0],'channel',1),
                                (last,'windows',last['windows'][:-2])]:
            old,row[field] = row[field],value
            with self.subTest(field=field),self.assertRaises(ValueError):
                restore.clip_alignment(report,records,'film')
            row[field] = old

    def test_media(self):
        self.assertEqual(clk.v7(clk.EVENTS['planting']),2374)
        self.assertEqual(clk.v7(clk.N),3200)
        self.assertEqual(len(catalog.CHAPTERS),7)
        for (_,g),a,b in zip(catalog.CHAPTERS,clk.HEAD,clk.HEAD[1:]):
            self.assertTrue(a<g<=b)
        for _,_,first,last in catalog.EXCERPTS:
            self.assertTrue(1<=first<last<=clk.N)
            self.assertEqual((last-first+1)*1600%1024,0)
        for _,_,angles in catalog.STILLS:
            self.assertTrue(all(1<=g<=clk.N and not 2232<=g<=2261 for _,g in angles))

    def test_cue_buttons_follow_own_audio(self):
        for cues,count,first,fire in [(catalog.CUES,clk.N,clk.CALLS[0],clk.IGNITION),
                                      (catalog.PRIOR_CUES,3200,1951,2053)]:
            indices = [g for _,g in cues]
            self.assertEqual(indices,sorted(set(indices)))
            self.assertTrue(1<=indices[0]<indices[-1]<=count)
            self.assertEqual(dict(cues)['five'],first)
            self.assertEqual(dict(cues)['点火'],fire)
        self.assertEqual(clk.v7(dict(catalog.CUES)['five']),1857)
        self.assertNotIn('追加の上昇',dict(catalog.PRIOR_CUES))

    def test_comparison_samples(self):
        frames = [g for _,_,angles in catalog.STILLS for _,g in angles]
        self.assertEqual(len(frames),len(set(frames)))
        self.assertEqual(len({clk.v7(g) for g in frames}),len(frames))
        # 数字は語頭から同じ長さを戻す。その他の音は同じ動作へ移る。
        self.assertEqual(len(catalog.SOUND),12)
        self.assertTrue({610,682,1046,1047,1048,2358,2392,2394}<=set(frames))
        for (label,mode,g),(other,old,f) in zip(catalog.SOUND[::2],catalog.SOUND[1::2]):
            self.assertEqual((label,mode,old),(other,'main','prior'))
            if label=='カウントと点火':
                self.assertEqual((clk.CALLS[0]-g,1951-f),(39,39))
            else:
                self.assertEqual(clk.v7(g),f)

    def test_index(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            folder = base/'data'
            folder.mkdir()
            src = folder/'clock'
            src.write_bytes(b'012345')
            table = folder/'SHA256SUMS.txt'
            row = restore.digest(src)+'  clock\n'
            table.write_text(row)
            self.assertEqual(len(restore.verify(folder)),1)
            table.write_text(row*2)
            with self.assertRaises(ValueError):
                restore.verify(folder)
            (base/'clock').write_bytes(src.read_bytes())
            table.write_text(row.replace('  clock','  ../clock'))
            with self.assertRaises(ValueError):
                restore.verify(folder)
            table.write_text(row)
            src.write_bytes(b'0123')
            with self.assertRaises(ValueError):
                restore.verify(folder)

    def test_alignment(self):
        cards = rows()
        data = dict(peer=[r['peer'] for r in cards],length=3184,priorLength=3200,
                    heads=list(clk.HEAD[:-1]),priorHeads=list(catalog.OLD_HEADS),
                    cover7=2278,cover8=2262)
        self.assertEqual(checkroom.pairings(data)[2006],2053)
        for g in (1460,1957,2007,2230,2232,2262,2358,3184):
            i = g-1
            value = data['peer'][i]
            data['peer'][i] = cards[i]['peer'] = 100
            with self.assertRaises(ValueError):
                checkroom.pairings(data)
            with self.assertRaises(ValueError):
                restore.order(cards)
            data['peer'][i] = cards[i]['peer'] = value


if __name__=='__main__':
    unittest.main()
