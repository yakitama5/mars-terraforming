"""本人用原本なしで、上映番号、接続、露光の再開と改訂1の保護を検査。"""
import math
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import schedule
import produce
import concert
from window import review as window_review
import proposal
import current_link
import index13
import excerpt
from clock9 import N, SPF, sample, sha, load, save
from optics.path import transit, route, EXIT, R
from optics.graze import route as graze
from people.origin import STEPS, verify as generation


class ReviewPages(unittest.TestCase):
    def test_lifting_from_wet_grit(self):
        from sync13 import breakaway
        cue={'peak_G':1961,'G':1954}
        def shot(gap):
            return {'bed':{'sand_mm':gap}}
        rows={str(g):shot(.4 if g<=1960 else 3.1) for g in range(1953,1964)}
        self.assertEqual(breakaway(rows,cue),(1961,.4,3.1))
        for g,change in ((1960,.6),(1961,1.4),(1962,.0),(1954,math.nan)):
            with self.assertRaises(ValueError):
                breakaway({**rows,str(g):shot(change)},cue)
        for control in (dict(cue,G=1953),dict(cue,peak_G=1962)):
            with self.assertRaises(ValueError):
                breakaway(rows,control)

    def test_repeat_survey(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'one.json',Path(tmp)/'two.json'
            stage={str(g):{'mm':.11} for g in range(2011,2261)}
            save(a,stage)
            save(b,stage)
            record=dict(survey=sha(a),released_pad_rounding_um={})
            check=window_review.repeat_survey
            self.assertEqual(check(a,b,record)['count'],250)
            for alt,override in ((a,{}),(b,dict(survey='')),
                                  (b,dict(released_pad_rounding_um={2235:{'thumb':1.}}))):
                with self.assertRaises(ValueError):
                    check(a,alt,{**record,**override})
            stage['2027']['mm']+=.00001
            save(b,stage)
            with self.assertRaisesRegex(ValueError,'G2027'):
                check(a,b,record)
            del stage['2027']
            save(b,stage)
            with self.assertRaises(ValueError):
                check(a,b,record)

    def test_preview_sizes(self):
        import movie_review
        video=dict(codec_type='video',avg_frame_rate='30/1',r_frame_rate='30/1',nb_frames='47')
        stereo=dict(codec_type='audio',channels=2,sample_rate='48000')
        with tempfile.TemporaryDirectory() as tmp:
            movie=Path(tmp).resolve()/'review.mp4'
            movie.touch()
            with patch.object(movie_review,'OUT',movie.parent), patch.object(
                    movie_review,'probe',return_value=dict(streams=[video,stereo])):
                for width in (640,704,736,928,1280):
                    video.update(width=width,height=width*9//16)
                    self.assertEqual(movie_review.Reel(movie,1291,motion_preview=True).width,width)
                    if width not in (640,1280):
                        with self.assertRaisesRegex(ValueError,'画寸'):
                            movie_review.Reel(movie,1291)
                for pair in ((624,351),(720,405),(1280,719),(1312,738)):
                    video.update(width=pair[0],height=pair[1])
                    with self.assertRaisesRegex(ValueError,'画寸'):
                        movie_review.Reel(movie,1291,motion_preview=True)

    def test_packet_scope(self):
        from types import SimpleNamespace
        from screen_packet import packet
        reel=SimpleNamespace(first=1291,last=2370)
        for note in ("","レビュー " * 500,"https://example.org","/Users/a","file:x",
                     "Authorization","a@b","password","\\\\document"):
            with self.assertRaises(ValueError):
                packet(reel,note,1291,1320,1)
        for a,b in ((1290,1400),(2368,2371)):
            with self.assertRaises(ValueError):
                packet(reel,"確認",a,b,1)

    def test_range(self):
        from screen_packet import roster
        for n in range(2,241):
            bits=list(roster(1711,1711+3*(n-1)+1,3))
            self.assertLessEqual(len(bits),10)
            self.assertTrue(all(2<=b["count"]<=24 for b in bits))
            self.assertEqual([b["g"]+i*b["step"] for b in bits for i in range(b["count"])],
                             list(range(1711,1711+n*3,3)))
        for bad in ((1,1,1),(2,3,2),(1,241,1),(3,2,1),(0,10,1),(1,100,0),(1,100,91)):
            with self.assertRaises(ValueError):
                list(roster(*bad))


class Clock(unittest.TestCase):
    def test_programme(self):
        import store13
        digests=[(Path(file),str(i)*64) for i,file in enumerate(
            [concert.MASTER,concert.LIGHT,concert.MUTE,excerpt.CLIP])]
        with tempfile.TemporaryDirectory() as root:
            place=Path(root).resolve()
            store13.programme(place,digests)
            base=place/store13.kit.FOLDERS[0]
            guide=(base/'V9_R2_guide.txt').read_text()
            self.assertIn('00:43:00　00:02:00　G1291',guide)
            self.assertIn('01:19:00　00:38:00　G2371',guide)
            self.assertIn('01:24:29　00:43:29　G2550',guide)
            manifest=(base/'V9_R2_SHA256SUMS.txt').read_text().splitlines()
            self.assertEqual(dict(line.split('  ')[::-1] for line in manifest),
                             {f.name:h for f,h in digests})
            store13.programme(place,digests[::-1])
            for bad in (digests[:-1],digests+[digests[0]],[(digests[0][0],'f'*64)]+digests[1:]):
                with self.assertRaises(ValueError):
                    store13.programme(place,bad)

    def test_director_schedule(self):
        board=proposal.read(schedule.ROOT.parents[1],schedule.BASELINE,include_images=False)
        self.assertEqual(len(board['cuts']),12)
        self.assertEqual(len(board['assets']),9)
        for cut in board['cuts']:
            first,last,n=cut['first'],cut['last'],int(cut['n'])
            self.assertEqual(schedule.scene_number(first),(n,1))
            self.assertEqual(schedule.scene_number(last),(n,last-first+1))
        self.assertEqual(sample(1291),43*48000)
        self.assertEqual(sample(2371),79*48000)
        self.assertEqual(N*SPF,7206400)

    def test_reshoot_sources(self):
        import store13
        path=schedule.ROOT/'pattern13/film.py'
        key='pattern13/film.py'
        digest=sha(path)
        source=dict(file=store13.rel(path),sha256=digest)
        book=[dict(key='shared',group=3,entries=[source])]
        needed={key:digest}
        self.assertEqual(store13.require_sources(book,{},needed),1)
        self.assertEqual(store13.require_sources([],{'code':(3,[path])},needed),1)
        for missing in ([],[dict(group=5,entries=[source])]):
            with self.assertRaisesRegex(ValueError,'書庫にない'):
                store13.require_sources(missing,{},needed)
        with self.assertRaisesRegex(ValueError,'内容が異なる'):
            store13.require_sources(book,{},{key:'a'*64})
        with self.assertRaisesRegex(ValueError,'内容が異なる'):
            store13.require_sources([],{'code':(3,[(path,'0'*64)])},needed)
        with self.assertRaisesRegex(ValueError,'重複'):
            store13.unique(book,{'code':(3,[path])})

    def test_production_board(self):
        root=schedule.ROOT.parents[1]
        folder=root/proposal.FOLDER
        files=[folder/'README.md',folder/'issue_71_comment.md']
        files+=sorted(folder.glob('*/*.jpg'))
        items=[dict(file=f.relative_to(root).as_posix(),sha256=sha(f)) for f in files]
        self.assertEqual(len(items),23)
        bundle=dict(key='r2_pattern_13',group=5,entries=items)
        original=dict(bundle,key='pattern_13')
        board=index13.storyboard([bundle])
        self.assertEqual(len(board['cuts']),12)
        self.assertEqual(len(board['assets']),9)
        self.assertEqual(bundle['key'],'r2_pattern_13')
        for bad in ([],[original],[original,bundle],[bundle,bundle],
                    [dict(bundle,group=4)],[dict(bundle,entries=items[:-1])]):
            with self.assertRaises(ValueError):
                index13.storyboard(bad)
        for n in (0,1,2,22):
            bad=deepcopy(bundle)
            bad['entries'][n]['sha256']='0'*64
            with self.assertRaises(ValueError):
                index13.storyboard([bad])

    def test_screening_controls(self):
        import check_index
        probe=check_index.script()
        for token in ('パターン13の12カット','参照9枚','章数','同じ容量の別ファイル','Dear_Mars_r2_camera.zip',
                      'Dear_Mars_r2_figures.zip','r2_moon.zip','G1546〜1567','二重露光の書庫'):
            self.assertIn(token,probe)
        for prior in ('Dear_Mars_shot_b.zip','cut06.blend','cut07.blend'):
            self.assertNotIn(prior,probe)

    def test_revised_index(self):
        board=proposal.read(schedule.ROOT.parents[1],schedule.BASELINE,include_images=False)
        text=current_link.template(board)
        for old in ('G2000〜2010','次の改稿','Dear_Mars_pattern_13.zip','仮割り','現行のA案','G1231〜2550 は絵コンテ再検討中'):
            self.assertNotIn(old,text)
        self.assertEqual(text.count('<!-- DATA -->'),1)
        for token in ('改訂2','Dear_Mars_r2_pattern_13.zip','G2266〜2313','index13.py','produce.py','current/reshoot.py',
                      '指針と左の人差し指','風防の反射と拡大像','下受けに置く音',
                      '[1836, "ガラスを透かす左眼"]','[2214, "送り環から離れる示指"]',
                      'G1546〜1567','G1961で砂床','合焦と右眼の変化','人物の生成記録','_rigged.fbx'):
            self.assertIn(token,text)
        for g in [1290,*schedule.START,2266,2313,2370,2371,4504]:
            item=dict(frames=[dict(G=g)],audio=[],video='example',pcm='example',
                      board=board,show='Test')
            result=current_link.short(item)
            if schedule.FIRST<=g<schedule.NEXT:
                self.assertEqual(result['pattern13']['n'],f'{schedule.scene_number(g)[0]:02}')
            else:
                self.assertNotIn('pattern13',result)

    def test_inputs(self):
        for g,models,lunar in [(1291,3,False),(1711,3,False),(2011,3,False),
                               (2266,3,True),(2313,3,True),(2314,0,True),(2370,0,True)]:
            files,inputs=index13.scene_files(schedule.scope(g),g)
            self.assertEqual(models,len(files))
            self.assertTrue(all(f.startswith('assets/tripo_blender/') for f in files))
            self.assertEqual(lunar,any(f.endswith('/selenography.npy') for f in inputs))
            self.assertEqual(g>=2352,any(f.endswith('/sky_sources.py') for f in inputs))
            role='navigator' if g<=1710 else 'astronomer'
            steps={Path(path).stem for path in inputs if '/Tripo/'+role+'/' in path}
            self.assertEqual(steps,set(STEPS) if g<=2313 else set())

    def test_figure_branches(self):
        jobs={}
        for step,(kind,parent) in STEPS.items():
            task=dict(status='success',task_type=kind,task_id='work-'+step,
                      model_family='hd',model_ids=[step])
            jobs[step]=dict(task=task,config=dict(source_model_id=parent))
        jobs['01_geometry']['config'].update(texture=False)
        jobs['02_texture']['config'].update(texture_quality='extreme')
        for step in ('04_export','08_rig_export'):
            jobs[step]['config'].update(format='fbx',texture_packaging='embedded')
        jobs['04_export']['config'].update(texture_size=8192)
        generation(jobs)
        for step,field,k,v in [('02_texture','config','texture_quality','standard'),
                               ('02_texture','config','source_model_id','other'),
                               ('03_pbr','task','status','failed'),
                               ('04_export','config','texture_size',4096),
                               ('04_export','config','source_model_id','07_rig'),
                               ('06_remesh','config','source_model_id','03_pbr'),
                               ('07_rig','task','task_id','work-01_geometry'),
                               ('08_rig_export','config','source_model_id','03_pbr')]:
            with self.subTest(step=step,key=k),self.assertRaises(ValueError):
                variant=deepcopy(jobs)
                variant[step][field][k]=v
                generation(variant)

    def test_exposure(self):
        selection=schedule.picks('all')
        self.assertEqual(len(selection),1080)
        self.assertEqual([sum(u.includes(g) for g in selection) for u in schedule.UNITS],
                         [420,300,303,105])
        two=[g for g in selection if len(schedule.scope(g))==2]
        self.assertEqual(two,list(range(2266,2314)))
        self.assertEqual(1080+len(two),1128)
        self.assertTrue(all(schedule.scope(g) for g in selection))

    def test_boundaries(self):
        for bad in ('1290','1291..2371','-1','2370..1360','2011,2011','2290..2301,2300',
                    '1291..1292..1293','A','1291,','../'):
            with self.assertRaises(ValueError):
                schedule.picks(bad)
        for bad in ('','../test','Take/1','Take 3','123','--force'):
            with self.assertRaises(ValueError):
                schedule.name(bad)
        for g in (1290,2371):
            self.assertRaises(ValueError,schedule.scene_number,g)

    def test_simultaneous(self):
        g=schedule.picks("2300,2010..2012,1710..1711,2370")
        self.assertEqual(schedule.intervals(g),'1710..1711,2010..2012,2300,2370')
        jobs=produce.commands('Fix',g,['bench=PlateB'])
        self.assertEqual(len(jobs),4)
        self.assertEqual(jobs[-1][-8:],['--sea','Sea/Fix','--bench','Bench/PlateB',
                                         '--window','Window/Fix','--moon','Camera/Fix'])
        self.assertTrue(all('--blend' in job for job in jobs[:-1]))
        self.assertIn('2011..2012,2300',jobs[1])
        self.assertIn('2300,2370',jobs[2])
        for bad in (['moon=../test'],['flower=B'],['window=A','window=B'],['--width']):
            self.assertRaises(ValueError,produce.commands,'Fix',g,bad)
        self.assertRaises(ValueError,produce.commands,'Fix',[2011],['sea=Old'])
        self.assertRaises(ValueError,produce.commands,'Fix',[2011],width=640)
        self.assertRaises(ValueError,produce.commands,'Fix',[2300,2010])

    def test_voyage(self):
        self.assertEqual((excerpt.CUT+1,excerpt.LAST,excerpt.EXTRA),(1231,2550,1320))
        self.assertEqual((schedule.FIRST-excerpt.CUT-1,excerpt.LAST-schedule.NEXT+1),(60,180))
        self.assertEqual(excerpt.EXTRA*SPF,2112000)
        self.assertEqual(len({excerpt.CLIP,concert.MUTE,concert.MASTER,concert.LIGHT}),4)

    def test_objective(self):
        from optics.path import along
        old=lambda n:(538.,354.,570.-(n-359)*15.,15.,4.1)
        # 露光中に接眼へ逆走したり、満月の増速が急になったりしない。
        times=[2266.+k/20 for k in range(821)]
        arc=[along(t) for t in times]
        z=[transit(t)[0] for t in times]
        scale=[math.log(route(t,old)['disk'][2]) for t in times]
        for values,minimum,maximum in [(arc,.33,1.34),(z,.003,.044),(scale,.04,.192)]:
            rates=[20*(b-a) for a,b in zip(values,values[1:])]
            self.assertGreater(min(rates),minimum)
            self.assertLess(max(rates),maximum)
        for g in (*range(2246,2269),*range(2307,2371)):
            self.assertEqual(along(g),g)
        # 画面上の全周と大きさは現像後、別途 disc.py で測る。
        for g in range(2297,2307):
            r=route(g,old)['disk'][2]
            self.assertTrue(175.<r<350.)

    def test_motion(self):
        self.assertTrue(all(transit(g)[0]<transit(g+1)[0] for g in range(2246,2314)))
        self.assertLess(transit(2309)[0],EXIT)
        self.assertGreater(transit(2314)[0],EXIT)
        def old(n):
            return 538.,354.,570.-(n-359)*15.,15.,4.1
        positions=[route(g,old) for g in range(2266,2371)]
        r=[p['disk'][2] for p in positions]
        top=r.index(max(r))
        # 最接近で太陽高度も底を打ち、引きとともに改訂1の斜光へ戻る。
        sun=[p['sun'] for p in positions]
        # 対物を抜けるまでの満月。同じ海を正面から見ながら縁だけ欠けないこと。
        self.assertTrue(all(v==sun[0] for v in sun[:2307-2266]))
        # 月に近づくと外から見渡す球の範囲が狭まる。画角内の欠けは半径の1%未満。
        for p in positions[:2311-2266]:
            edge=math.asin(1737./math.hypot(*p['location']))
            phase=math.radians(90.-p['sun'])
            self.assertLess(1.-math.cos(max(0.,phase-edge)),.01)
        self.assertEqual(sun.index(min(sun)),top)
        self.assertTrue(all(a>=b for a,b in zip(sun[:top],sun[1:])))
        self.assertTrue(all(a<=b for a,b in zip(sun[top:],sun[top+1:])))
        self.assertLess(max(abs(a-b) for a,b in zip(sun,sun[1:])),4.2)
        self.assertLess(abs(sun[top-1]-sun[top+1]),.01)
        self.assertEqual(sun[-1],old(359)[3])
        self.assertEqual(top+2266,2332)
        # 進入・離脱は同じ高さでも向きを変える。極点では低い姿勢のまま火口を横切る。
        self.assertGreater(positions[top]['pitch'],math.radians(66.))
        self.assertTrue(0.<positions[top]['yaw']<positions[top+12]['yaw'])
        self.assertEqual((positions[0]['yaw'],positions[-1]['yaw']),(0.,0.))
        for p in positions:
            d=p['distance']
            a,b=p['pitch'],p['yaw']
            sight=(-math.sin(a)*math.sin(b),math.sin(a)*math.cos(b),-math.cos(a))
            hit=tuple(x+d*u for x,u in zip(p['location'],sight))
            self.assertLess(math.dist(p['center'],hit),1.e-8)
        self.assertTrue(all(a<b for a,b in zip(r[:top],r[1:])))
        self.assertTrue(all(a>b for a,b in zip(r[top:],r[top+1:])))
        x,y,r=positions[-1]['disk']
        self.assertAlmostEqual(r,570.)
        self.assertEqual((x,y,positions[-1]['pitch'],positions[-1]['roll']),(538.,354.,0.,0.))
        self.assertTrue(all(math.isfinite(p['distance']) and p['distance']>0 for p in positions))


class Observation(unittest.TestCase):
    def test_over_the_head(self):
        d={str(g):dict(sky=[None]*9,rim_arc={'0.055':{},'0.064':{},'0.074':{},'0.083':{}})
           for g in range(2020,2038)}
        self.assertEqual(window_review.moon_clearance(d)['rays'],64)
        for radius in ('0.055','0.064','0.074','0.083'):
            d['2024']['rim_arc'][radius]={'Hair':1}
            with self.assertRaises(ValueError):
                window_review.moon_clearance(d)
            d['2024']['rim_arc'][radius]={}
        del d['2037']['rim_arc']
        with self.assertRaises(ValueError):
            window_review.moon_clearance(d)

    def test_sky_at_first_light(self):
        d={str(g):dict(sky=[None]*9,rim_arc={'0.055':{},'0.064':{},'0.074':{},'0.083':{}})
           for g in range(2015,2038)}
        d['2015']['rim_arc']['0.064']={'Pillar':3}
        self.assertEqual(window_review.moon_clearance(d,True)['clear_through_rad'][2015],.055)
        for g,r in ((2015,'0.055'),(2016,'0.064'),(2018,'0.074'),(2019,'0.083')):
            d[str(g)]['rim_arc'][r]={'Hair':1}
            with self.assertRaises(ValueError):
                window_review.moon_clearance(d,True)
            d[str(g)]['rim_arc'][r]={}

    def test_focus_contrast(self):
        class Lines:
            def __getitem__(self,pt):
                return 98 if pt[1] in (148,149,150) else 17
        pair={role:dict(ends=[[35,149],[66,149]]) for role in ('fixed','turning')}
        self.assertEqual(window_review.ivory(Lines(),pair,2196)['fixed']['contrast'],81)
        for y in (169,2):
            with self.subTest(y=y),self.assertRaises(ValueError):
                pair['turning']['ends']=[[35,y],[66,y]]
                window_review.ivory(Lines(),pair,2196)

    def test_drawtube_contact(self):
        def sample(mm=-.2):
            return dict(hits=7,samples=113,mm=mm,surface='Bead')
        rows={str(g):dict(pressure=dict(thumb=sample(),index=sample())) for g in range(2011,2209)}
        for g in (2216,2217):
            rows[str(g)]=dict(pressure=dict(thumb=None,index=dict(hits=0,mm=.217)))
        self.assertEqual(window_review.contact(rows)['index']['frames'],198)
        for fake in (None,sample(.2031),sample(-.62),dict(sample(),hits=0)):
            with self.subTest(fake=fake),self.assertRaises(ValueError):
                rows['2196']['pressure']['index']=fake
                window_review.contact(rows)
        rows['2196']['pressure']['index']=sample()
        rows['2217']['pressure']['thumb']=sample()
        with self.assertRaises(ValueError):
            window_review.contact(rows)

    def test_focus_lines(self):
        def card(d):
            return dict(sample=dict(drive_deg=d-13),marks=dict(
                difference_deg=d,fixed=dict(visible=list(range(1,10)),ends=[[0,0],[18,0]]),
                turning=dict(visible=list(range(3,10)),ends=[[28,d],[44,d]])))
        cards={str(g):card(13 if g<2196 else -14 if g<2208 else 0) for g in range(2178,2212)}
        self.assertEqual(window_review.witness(cards)['offset_px'],[13,-14,0])
        for g,key,value in [(2196,'visible',[1]*9),(2196,'ends',[[28,1],[44,1]]),
                            (2209,'ends',[[28,1.1],[44,1.1]])]:
            with self.subTest(g=g,key=key),self.assertRaises(ValueError):
                parts=cards[str(g)]['marks']['turning']
                parts[key]=value
                window_review.witness(cards)
            cards[str(g)]=card(-14 if g<2208 else 0)
        cards['2182']['marks']['difference_deg']+=.6
        with self.assertRaises(ValueError):
            window_review.witness(cards)

    def test_adjustment(self):
        rows={}
        for g in range(2178,2261):
            a=min(g-2178,18)-.75*min(max(g-2196,0),12)
            rows[str(g)]={'player':{'blink':{'R':.44 if g<2209 else .08}},
                          'sample':{'drive_deg':-a*1.4,'travel_mm':.19*(a-9.),
                                    'grip_angle':(1.-a*1.4)%360.,
                                    'grip':{'drawtube':{'min_mm':-.14,
                                            'pad_mm':{'thumb':-.1,'index':-.14}}}}}
        validate=window_review.adjustment
        self.assertEqual(validate(rows)['G'],[2178,2196,2208])
        for g,field,bad in [(2189,'drive_deg',-3.),(2190,'travel_mm',.4),(2249,'drive_deg',0.),
                            (2182,'grip_angle',155.),(2208,'grip_angle',169.)]:
            damaged={**rows[str(g)]['sample'],field:bad}
            self.assertRaises(ValueError,validate,{**rows,str(g):{'sample':damaged}})
        rows['2211']['player']['blink']['R']=.44
        self.assertRaises(ValueError,validate,rows)
        rows['2211']['player']['blink']['R']=.08
        rows['2208']['sample']['grip']['drawtube']['pad_mm']['thumb']=.2
        self.assertRaises(ValueError,validate,rows)
        rows['2208']['sample']['grip']['drawtube']['pad_mm']['thumb']=-.1
        rows['2203']['sample']['grip']['drawtube']['min_mm']=1.7
        self.assertRaises(ValueError,validate,rows)

    def test_glide(self):
        from optics.graze import glide
        # 上昇時にも止め絵を挟まない。速度、地形を大きく見せる区間、出口を調べる。
        ticks=[glide(2325.+i/20.) for i in range(901)]
        speed=[(b-a)*20 for a,b in zip(ticks,ticks[1:])]
        self.assertGreater(min(speed),.24)
        self.assertLess(max(speed),1.73)
        self.assertEqual(glide(2331),2331.)
        self.assertEqual(glide(2368),2368.)
        self.assertTrue(2337.<glide(2344)<2338.)
        self.assertEqual([g for g in range(2325,2347) if 2328.<=glide(g)<=2338.],list(range(2328,2345)))

    def test_graze(self):
        def old(n):
            return 538.,354.,570.-(n-359)*15.,15.,4.1
        picks=range(2266,2371)
        track={g:graze(g,old) for g in picks}
        for g in picks:
            if g<=2296 or g>=2368:
                self.assertEqual(track[g],route(g,old))
            elif g<=2313:
                # 最後の対物ガラスのコマまで光軸を固定する。以後は地平線へ滑らかに倒す。
                for item in ('location','center','disk','shift','focal','pitch','yaw','roll'):
                    self.assertEqual(track[g][item],route(g,old)[item])
            elif g<=2317:
                for item in ('center','distance','focal','yaw','roll'):
                    self.assertEqual(track[g][item],route(g,old)[item])
                self.assertEqual(track[g]['disk'][2],route(g,old)['disk'][2])
            c=track[g]
            # 斜めにかすめている間も中心への光軸と撮影距離、投影倍率は同じ点から決める。
            d=c['distance']
            a,b=c['pitch'],c['yaw']
            bearing=(-math.sin(a)*math.sin(b),math.sin(a)*math.cos(b),-math.cos(a))
            aim=tuple(x+d*u for x,u in zip(c['location'],bearing))
            self.assertLess(math.dist(c['center'],aim),1.e-8)
            self.assertAlmostEqual(c['disk'][2],1280.*R*c['focal']/(36.*d))
            x,y=c['shift']
            self.assertAlmostEqual(c['disk'][0],640.-1280.*x)
            self.assertAlmostEqual(c['disk'][1],360.+1280.*y)
        height=[math.hypot(*track[g]['location'])-R for g in picks]
        # 南縁が中央丘を一度隠す低空案。実際の面との間隔は保存セットで別途測る。
        self.assertAlmostEqual(min(height),2.36,places=3)
        self.assertTrue(all(height[g-picks.start]>height[g+1-picks.start]
                            for g in range(2326,2332)))
        self.assertTrue(all(height[g-picks.start]<height[g+1-picks.start]
                            for g in range(2332,2349)))
        self.assertEqual(picks[height.index(min(height))],2332)
        self.assertLess(track[2319]['sun'],route(2319,old)['sun'])
        # 画面内に収まるうちは満月を保ち、接近中は単位高の岩が水平面に落とす
        # 影の伸びで光の動きを評価する。低い光ほど角度の変化以上に影が伸びる。
        incoming=[math.radians(track[g]['sun']) for g in range(2296,2333)]
        self.assertGreaterEqual(min(.5+.5*math.sin(a) for a in incoming[:12]),.978)
        shadows=[1./math.tan(a) for a in incoming]
        self.assertTrue(all(0.<=b-a<.314 for a,b in zip(shadows,shadows[1:])))
        # 現在の低い光でも、最接近の一瞬だけ段丘が黒く消えない。
        # 引きは高度を戻す間に影をゆっくり短くする。
        self.assertTrue(4.8<shadows[-1]<5.1)
        retreat=[1./math.tan(math.radians(track[g]['sun'])) for g in range(2332,2354)]
        self.assertTrue(all(0.<=a-b<.09 for a,b in zip(retreat,retreat[1:])))
        for field,step in (('sun',6.5),('pitch',math.radians(7.5))):
            row=[track[g][field] for g in picks]
            self.assertLess(max(abs(a-b) for a,b in zip(row,row[1:])),step)
        for g in range(2266,2370):
            u,v=track[g],track[g+1]
            self.assertTrue(u['sun']>=v['sun'] if g<2332 else u['sun']<=v['sun'])
            self.assertTrue(u['distance']>v['distance'] if g<2332 else u['distance']<v['distance'])

        # 孔のそばをかすめる最中の倍率と旋回速度。向きの段差は
        # 地平線が一枚だけ横に滑るので、各時刻の差分も調べる。
        nearby=range(2326,2348)
        log_size=[math.log(track[g]['disk'][2]) for g in nearby]
        yaw=[math.degrees(track[g]['yaw']) for g in nearby]
        def velocity(data):
            return [b-a for a,b in zip(data,data[1:])]
        self.assertLess(max(map(abs,velocity(log_size))),.15)
        self.assertLess(max(map(abs,velocity(yaw))),1.3)
        self.assertLess(max(map(abs,velocity(velocity(yaw)))),.25)
        # 地平線の入りで回り込みが急になるのを防ぐ。加速の上限も調べる。
        pitch=[math.degrees(track[g]['pitch']) for g in range(2312,2328)]
        self.assertTrue(all(x>0. for x in velocity(pitch)))
        self.assertLess(max(map(abs,velocity(velocity(pitch)))),2.2)
        self.assertLess(track[2323]['pitch']-track[2322]['pitch'],math.radians(2.5))

    def test_centre_of_crater(self):
        from optics.basins import check_flight
        guide=dict(nearest=2332,horizon=list(range(2322,2338)),
                   three_rims_500=list(range(2326,2335)),
                   floor_visible=list(range(2335,2346)),centre_passage=[],
                   wall_pass=list(range(2332,2337)),northward=list(range(2341,2349)),
                   exit_log_step=(.203,2348))
        check_flight(guide)
        for change in [dict(horizon=list(range(2322,2335))),
                       dict(horizon=list(range(2322,2347))),
                       dict(three_rims_500=list(range(2328,2335))),
                       dict(centre_passage=[2341]),
                       dict(wall_pass=[2332,2333,2334,2335]),
                       dict(wall_pass=[2332,2333,2334,2336,2337]),
                       dict(northward=list(range(2341,2348))),
                       dict(exit_log_step=None),dict(exit_log_step=(.24,2347)),
                       dict(floor_visible=list(range(2336,2346))),
                       dict(floor_visible=list(range(2335,2343)))]:
            with self.assertRaises(ValueError):
                check_flight(dict(guide,**change))

    def test_pass_south_wall(self):
        def old(n):
            return 538.,354.,570.-(n-359)*15.,15.,4.1
        # 最接近を過ぎてからの南縁を数える。再び下から入る同じ縁は除く。
        # 検査用の月面資料なしでも、三次元の設計円をカメラへ投影できる。
        from optics.basins import FOREGROUND
        x,y,r,_,_=FOREGROUND
        ring=[]
        for i in range(240):
            a=math.tau*i/240.
            u,v=x+r*math.cos(a),y+r*math.sin(a)
            ring.append((u,v,math.sqrt(R*R-u*u-v*v)))
        def project(c):
            def rot(a,b,t):
                return (a*math.cos(t)-b*math.sin(t),a*math.sin(t)+b*math.cos(t))
            def pixels(point):
                a,b,d=(s-t for s,t in zip(point,c['location']))
                a,b=rot(a,b,-c['yaw'])
                b,d=rot(b,d,-c['pitch'])
                a,b=rot(a,b,-c['roll'])
                self.assertLess(d,0.)
                f=1280.*c['focal']/36.
                return -f*a/d,360.+1280.*c['shift'][1]+f*b/d
            points=[pixels(v) for v in ring]
            span=[u for u,_ in points]
            return points[180][1],max(span)-min(span)
        screen={g:project(graze(g,old)) for g in range(2332,2351)}
        end=max(screen,key=lambda g:screen[g][0])
        wall=[g for g,(v,_) in screen.items() if g<=end and 440.<=v<=870.]
        self.assertGreaterEqual(len(wall),5)
        self.assertEqual(wall,list(range(wall[0],wall[-1]+1)))
        self.assertTrue(all(graze(g,old)['location'][1]>graze(g-1,old)['location'][1]
                            for g in range(2341,2349)))
        size={g:w for g,(_,w) in screen.items()}
        self.assertLess(max(math.log(size[g-1]/v) for g,v in size.items()
                            if g>end and v>=360.),.24)

    def test_foreground_rim(self):
        # 月の基準球上の南縁。手前をかすめて画面下に一度送り、上昇中に戻す。
        def old(n):
            return 538.,354.,570.-(n-359)*15.,15.,4.1
        x,y=120.1,-77.1-11.62
        z=math.sqrt(R*R-x*x-y*y)
        def along(c):
            def rot(a,b,r):
                return (a*math.cos(r)-b*math.sin(r),a*math.sin(r)+b*math.cos(r))
            a,b,d=(s-t for s,t in zip((x,y,z),c['location']))
            a,b=rot(a,b,-c['yaw'])
            b,d=rot(b,d,-c['pitch'])
            a,b=rot(a,b,-c['roll'])
            self.assertLess(d,0.)
            return 360.+1280.*(c['shift'][1]+c['focal']/36.*b/d)
        screen={g:along(graze(g,old)) for g in range(2328,2353)}
        outside=[g for g,y in screen.items() if y>=720.]
        self.assertGreaterEqual(len(outside),8)
        self.assertEqual(outside,list(range(outside[0],outside[-1]+1)))
        self.assertLess(screen[2332],720.)
        self.assertGreater(max(screen.values()),800.)
        self.assertLess(screen[2348],720.)
        # 前縁だけを送る。火口底まで抜けると上昇中に同じ丘が下から戻って見える。
        # 手前を過ぎるほど奥の壁と火口底の高さの差が拡がり、対岸の斜面まで読める。
        y=-77.1
        z=math.sqrt(R*R-x*x-y*y)
        centre={g:along(graze(g,old)) for g in screen}
        self.assertTrue(all(265.<v<560. for v in centre.values()))
        self.assertTrue(all(abs(centre[g]-centre[g-1])<75. for g in range(2330,2353)))
        y+=11.62
        z=math.sqrt(R*R-x*x-y*y)
        relief={g:centre[g]-along(graze(g,old)) for g in outside}
        self.assertGreater(max(relief.values()),200.)
        self.assertTrue(all(relief[g]>relief[g-1] for g in range(outside[0]+1,2344)))
        self.assertTrue(all(relief[g]>190. for g in range(2343,2346)))
        # 擦過する縁は最低高度の後に手前に拡がり、離れるときまで一続きに下辺を越す。
        self.assertGreaterEqual(len(outside),9)
        self.assertGreater(max(screen.values()),1200.)
        self.assertTrue(all(screen[g+1]>screen[g] for g in range(2332,2341)))
        # 高度が上がっても水平線へ戻さず、上から見る向きへ一度で移行する。
        slope=[graze(g,old)['pitch'] for g in range(2335,2359)]
        self.assertTrue(all(0.<a-b<math.radians(4.6) for a,b in zip(slope[:13],slope[1:14])))
        self.assertTrue(all(a>b for a,b in zip(slope,slope[1:])))

    def assert_grasp(self,hand,wrist,bases,lengths):
        joints=[]
        for i,name in enumerate(('index','middle','ring','little','thumb')):
            chain=[joint[:3] for joint in reversed(hand[name])]
            root=tuple(a-b for a,b in zip(chain[0],wrist))
            self.assertAlmostEqual(math.hypot(*root),math.hypot(*bases[i]),delta=.04)
            for j,other in enumerate(joints):
                self.assertAlmostEqual(math.dist(root,other),math.dist(bases[i],bases[j]),delta=.04)
            for j,(a,b) in enumerate(zip(chain,chain[1:])):
                self.assertAlmostEqual(math.dist(a,b),lengths[i][j],delta=.04)
            joints.append(root)

        def side(j):
            (x,y,z),(u,v,w),(a,b,c)=j[0],j[3],j[4]
            return (y*w-z*v)*a+(z*u-x*w)*b+(x*v-y*u)*c
        self.assertGreater(side(joints)*side(bases),0.)

    def test_astronomer_hands(self):
        from bench.lens_grip import PINCH, WRIST
        from window.knuckles import LEFT,L_CARPUS,RIGHT,R_CARPUS
        # 原型の左右は、手首を基準にした付け根四点の面と、母指のある側から判定。
        # 8K原型に移した手のボーンから採寸。位置は手首から、長さは mm。
        # 最後の距離は爪の中心付近まで。指先には皮膚の厚みが加わる。
        right=((-40.7,-59.5,-72.),(-50.1,-36.5,-77.3),(-49.1,-15.7,-81.4),
               (-44.9,4.2,-79.4),(-1.,-30.3,-34.5))
        right_lengths=((36.85,29.95,21.36),(39.11,30.71,22.8),(35.8,28.88,18.65),
                       (27.3,22.28,15.91),(29.97,36.25,20.))
        left=((37.1,-60.8,-76.3),(46.4,-37.1,-83.5),(45.4,-14.4,-87.6),
              (41.2,5.2,-84.5),(-5.2,-30.9,-36.1))
        left_lengths=((35.6,30.,21.05),(37.6,31.47,23.86),(34.42,28.55,19.8),
                      (26.14,22.7,16.41),(32.2,35.8,20.35))

        self.assert_grasp(PINCH,WRIST,left,left_lengths)
        self.assert_grasp(LEFT,[v*1000. for v in L_CARPUS],left,left_lengths)
        self.assert_grasp(RIGHT,[v*1000. for v in R_CARPUS],right,right_lengths)

    def test_workshop(self):
        from bench.continuity import verify, inspection_acceleration
        origin=[0.,0.,0.]
        hand=dict(scale=1.,elbow=origin,wrist=origin)
        state=dict(LeftHand=hand,RightHand=hand)
        face=dict(line=dict(visible=True))
        pupils=dict(L=origin,R=origin)
        lens=[[float(i==j) for i in range(4)] for j in range(4)]
        offer=dict(angle_deg=0.,lateral_mm=0.)
        tube=dict(offer=offer,skin=dict(mm=3.),bearing_hand=2.,bearing_glass=.0)
        seam=dict(min_mm=.45,inside=0,overlap=0)
        hems=dict(L=seam,R=seam)
        trace={side:[origin]*64 for side in ('L','R')}
        sample=dict(hem_trace_mm=trace,hems=hems,lens=lens,face=face,posture=state,pupils=pupils,rag_to_glass_mm=-.2,
                    robe=dict(roll=dict(mm=11.2)),
                    rag=dict(rim_mm=6.7,table_mm=.6,sand_mm=6.74),pad_to_hold=dict(mm=1.),tube=tube)
        still={g:sample for g in range(1764,1804)}
        self.assertEqual(inspection_acceleration(still)['m_s2'],0.)
        jump=dict(LeftHand=dict(hand,wrist=[.015,0.,0.]),RightHand=hand)
        still[1780]=dict(sample,posture=jump)
        self.assertRaises(ValueError,inspection_acceleration,still)
        eyes={"eye."+side:p for side,p in pupils.items()}
        shot=dict(hem_trace_mm=trace,lens=lens,performer=dict(state=state,points=eyes))

        def pose(g,**values):
            pressure=-.2 if g<=1985 else 3.
            return dict(index=pressure,thumb=pressure,other=pressure)|values

        for g in range(1711,2011):
            verify(g,dict(shot,contact_mm=pose(g)),dict(sample,grip=pose(g)))
        for g,change,pressed in (
            (1750,dict(posture=dict(state,RightHand=dict(hand,wrist=[.001,0.,0.]))),{}),
            (1781,dict(hems=dict(hems,L=dict(seam,min_mm=-.1,inside=1))),{}),
            (1782,dict(hem_trace_mm=dict(trace,L=[origin]*63)),{}),
            (1783,dict(hem_trace_mm=dict(trace,R=[origin]*63+[[.0,.02,.0]])),{}),
            (1816,dict(face=dict(line=dict(visible=False))),{}),
            (1978,dict(hems=dict(hems,R=dict(seam,overlap=2))),{}),
            (1876,dict(robe=dict(roll=dict(mm=-1.14))),{}),
            (1915,dict(rag=dict(sample['rag'],rim_mm=-3.654)),{}),
            (1917,dict(rag_to_glass_mm=.42),{}),
            (1934,dict(pad_to_hold=dict(mm=-1.3)),{}),
            (1959,dict(pad_to_hold=dict(mm=-.42)),{}),
            (1937,dict(pad_to_hold=None),{}),
            (1932,{},dict(other=.12)),
            (1962,{},dict(thumb=1.)),
            (1985,dict(tube=dict(tube,bearing_glass=1.14)),{}),
            (1992,{},dict(index=-.1)),
            (1994,dict(tube=dict(tube,bearing_hand=-2.1)),{})):
            with self.subTest(g=g),self.assertRaises(ValueError):
                grip=pose(g,**pressed)
                verify(g,dict(shot,contact_mm=grip),dict(sample,grip=grip,**change))

    def test_window(self):
        sample=dict(tube_mm=4.,camera_mm=100.,R_cuff_mm=15.,L_cuff_mm=23.,
                    grip=dict(drawtube=dict(min_mm=1.),lever=dict(min_mm=-.2)))
        player=dict(LeftHand=dict(scale=1.),RightHand=dict(scale=1.),pupil_mm=[0.,0.,-22.],look_error_deg=.001)
        card=dict(objective=[],pupil=[],player=player,sample=sample,axis=[],barrel={},
                  moon_pixel=[],optical_path=dict(rays=17,obstructions=[]))
        probes=dict(sky=[None]*9,behind_objective=[None]*9,
                    visible_eye=dict(globe=151,iris=76,pupil=21))
        for g in (2050,2198,2222):
            window_review.verify(g,card,{**card,**probes})
        window_review.verify(2135,card,{**card,**probes},2135)
        with self.assertRaises(ValueError):
            window_review.verify(2135,card,{**card,**probes,'sky':['beam']+[None]*8},2135)
        for g,key,bad in [
            (2050,'player',dict(player,look_error_deg=.171)),
            (2050,'sky',[None]*8+['frame']),
            (2050,'behind_objective',[None]*8),
            (2198,'optical_path',dict(rays=17,obstructions=['housing'])),
            (2198,'player',dict(player,pupil_mm=[.4,1.,-22.])),
            (2222,'visible_eye',dict(globe=195,iris=21,pupil=0)),
            (2222,'sample',dict(sample,grip=dict(drawtube=dict(min_mm=-.1))))]:
            with self.subTest(g=g,probe=key), self.assertRaises(ValueError):
                wrong={**card,key:bad}
                window_review.verify(g,wrong,{**probes,**wrong})
        with self.assertRaises(ValueError):
            window_review.verify(2198,card,dict(card,axis=[1.]))


    def test_eye_light(self):
        class Patch:
            def __getitem__(self,pt):
                return 126+11*(pt[0]-122)
        eye=dict(centre=[122.9,172.2],pupil=11)
        measure=window_review.eye_light
        self.assertEqual(measure(Patch(),eye,2208),dict(
            centre=eye['centre'],pupil_samples=11,p10=82,p50=126,p95=181))
        self.assertIsNone(measure(Patch(),dict(centre=None,pupil=0),2181))
        for bad in (dict(pupil=0),dict(centre=[5.9,72]),dict(centre=[940,714])):
            with self.assertRaises(ValueError):
                measure(Patch(),dict(eye,**bad),2220)

    def test_window_wrists(self):
        part=dict(min_mm=.91,inside=0,overlap=0)
        cards={str(g):dict(wrists=dict(L=part,R=part)) for g in range(2011,2261)}
        wrists=window_review.wrists
        self.assertEqual(wrists(cards)['R']['minimum_mm_G'],(.91,2011))
        for side in 'LR':
            for item in (dict(part,min_mm=-.4),dict(part,inside=1),dict(part,overlap=2),None):
                bad=dict(cards['2223']['wrists'])
                bad[side]=item
                self.assertRaises(ValueError,wrists,{**cards,'2223':dict(wrists=bad)})
        del cards['2223']
        self.assertRaises(ValueError,wrists,cards)

    def test_pad_rounding(self):
        def sample(v,minimum=45.,shadow=1):
            return dict(grip=dict(drawtube=dict(pad_mm=dict(index=v),min_mm=minimum)),shadow=shadow)
        compare=window_review.pad_rounding
        self.assertEqual(compare(sample(80.134),sample(80.135)),{'index':-1.})
        self.assertIsNone(compare(sample(80.134),sample(80.136)))
        self.assertIsNone(compare(sample(80.134),sample(80.135,shadow=2)))
        self.assertIsNone(compare(sample(.134,.1),sample(.135,.1)))

    def test_approach(self):
        radii={g:121.*1.078**(g-2241) for g in range(2241,2260)}
        self.assertAlmostEqual(window_review.advance(radii)['percent'][2248],7.8)
        for growth in (1.005,1.041):
            with self.assertRaises(ValueError):
                window_review.advance({**radii,2248:radii[2247]*growth})

    def test_moon_margin_and_wall(self):
        shot=dict(type='PERSP',shift=[0.,0.],focal=36.,sensor=36.,matrix=[[1,0,0],[0,1,0],[0,0,1]])
        card=dict(exposure=shot,moon=[0,.001,-1],moon_pixel=[640.,358.72])
        self.assertGreater(window_review.moon_margin(card),285.)
        self.assertLess(window_review.moon_margin(dict(card,moon=[0,.25,-1],moon_pixel=[640.,40.])),0.)
        with self.assertRaises(ValueError):
            window_review.moon_margin(dict(card,moon_pixel=[641.,359.]))
        # 画面右端に窓が残るときも、枠より左の透けを見逃さない。
        camera=dict(shot,shutter=.5,stop=8.,focus=1.2,
                    matrix=[[1,0,0,1.74],[0,0,-1,0],[0,1,0,1.46]])
        shots={k:camera for k in range(2153,2158)}
        width=window_review.wall_width(2154,shots)
        self.assertTrue(800<width<1280)
        self.assertEqual(window_review.wall_width(2157,shots),1280)
        shots[2155]=dict(camera,focal=42.)
        self.assertLess(window_review.wall_width(2154,shots),width)
        strip=[0]*256
        strip[255]=width*720
        self.assertEqual(window_review.backdrop(strip,2154,width),0.)
        strip[255]-=1
        strip[0]=1
        with self.assertRaises(ValueError):
            window_review.backdrop(strip,2154,width)
        alpha=[0]*256
        alpha[255],alpha[248]=1280*720-1,1
        self.assertLess(window_review.backdrop(alpha,2204),.03)
        alpha[255],alpha[254]=1280*720-721,720
        with self.assertRaises(ValueError):
            window_review.backdrop(alpha,2204)


class Ledger(unittest.TestCase):
    def test_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve()
            path=schedule.inside(root,'Trial/index.json')
            schedule.once(path,{'G':2011})
            schedule.once(path,{'G':2011})
            self.assertRaises(ValueError,schedule.once,path,{'G':2010})
            self.assertEqual(load(path),{'G':2011})
            report=root/'Trial/optical_check.json'
            row={'wall':{2154: (0.,2154),2237:(0.,2237)}}
            schedule.once(report,row)
            digest=sha(report)
            schedule.once(report,row)
            self.assertEqual(sha(report),digest)
            row['wall'][2154]=(1.,2154)
            self.assertRaises(ValueError,schedule.once,report,row)
            self.assertEqual(sha(report),digest)
            (root/'alias').symlink_to(path)
            for bad in ('','..','/tmp/example','alias','x/../../foo'):
                self.assertRaises(ValueError,schedule.inside,root,bad)

    def test_register(self):
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory).resolve()
            with patch.object(schedule,'OUT',dest),patch.object(produce,'OUT',dest):
                home=schedule.folder('Print','Reel')
                rgba=b'a'
                refs,views={},{}
                for u in schedule.scope(2300):
                    src=schedule.folder(u.folder,'Example')
                    stamp=dict(scene=u.scene,width=1280,engine='CYCLES',draft=False,
                               recipe={'pattern13/film.py':'a','pattern13/'+u.scene.replace('.','/')+'.py':'b'})
                    save(src/'take.json',stamp)
                    (src/'set.blend').write_bytes(b'abc')
                    save(src/'set.json',dict(objects=1,G=2300,sha256=sha(src/'set.blend')))
                    f=src/'raw/2300.png'
                    f.parent.mkdir()
                    f.write_bytes(rgba)
                    card=src/'camera/2300.json'
                    save(card,dict(G=2300,F=2300,camera={},stamp=stamp,raw=sha(f)))
                    refs[u.key]=dict(take=src.relative_to(dest).as_posix(),camera=sha(card),raw=sha(f))
                    views[u.key]={}
                p=home/'plates/2300.png'
                p.parent.mkdir(parents=True)
                p.write_bytes(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x05\x00\x00\x00\x02\xd0\x08\x02')
                ticket=home/'camera/2300.json'
                save(ticket,dict(G=2300,cut=11,F=20,sources=refs,camera=views,sha256=sha(p)))
                with patch.object(produce,'ASSETS',dest):
                    receipt=produce.record(home,2300,1280,{})
                    self.assertEqual(receipt['sample'],2299*1600)
                    self.assertEqual(receipt['source'],'Print/Reel/plates/2300.png')
                    self.assertRaises(ValueError,produce.record,home,2300,1920,{})
                    f.write_bytes(b'other')
                    self.assertRaises(ValueError,produce.record,home,2300,1280,{})
                    f.write_bytes(rgba)
                    altered=load(ticket)
                    del altered['sources']['moon']
                    save(ticket,altered)
                    self.assertRaises(ValueError,produce.record,home,2300,1280,{})

    def test_truncated(self):
        with tempfile.TemporaryDirectory() as directory:
            index=Path(directory)/'index.json'
            save(index,dict(frames=[dict(G=1291),dict(G=2370)]))
            self.assertRaises(ValueError,concert.allocation,index,[],[],'base')


if __name__=='__main__':
    unittest.main()
