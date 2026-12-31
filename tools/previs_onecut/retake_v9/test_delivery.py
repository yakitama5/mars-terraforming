"""個人用の原画、音声、Blenderを必要としないV9上映時計と復元のテスト。"""
import hashlib
import re
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import clock9 as clk
import restore
import editor
import delivery
import phase_check
import pointing


class Clock(unittest.TestCase):
    def test_splice(self):
        self.assertEqual(clk.START,(1231,1321,1501,1621,1741,1891,2011,2281))
        self.assertEqual(clk.LENGTHS,(90,180,120,120,150,120,270,270))
        self.assertEqual(clk.timecode(clk.N+1),"02:30:04")
        self.assertEqual(clk.sample(clk.N+1),7206400)
        self.assertEqual([clk.prior(g) for g in (1230,1231,2550,2551,2580,4504)],
                         [1230,None,None,1231,1260,3184])
        self.assertEqual(clk.CHAPTERS,(1,361,1085,2705,3254,3585,3945))
        self.assertEqual([clk.prior(clk.from_v8(g)) for g in range(1,3185)],list(range(1,3185)))
        for fn,values in ((clk.prior,[0,4505]),(clk.from_v8,[0,3185]),(clk.cut_frame,[1230,2551])):
            for index in values:
                with self.assertRaises(ValueError):
                    fn(index)

    def test_sail_after_clear_moon(self):
        cover = {g: .11 for g in range(1261,1273)}
        cover.update({1260:.00026, 1273:0., 1274:.01798, 1275:.07894, 1276:.9992, 1277:1.})
        result = pointing.crossing(cover)
        self.assertEqual(result["rope"], [1261,1272])
        self.assertEqual((result["cloth_start"],result["full"]), (1274,1276))
        for changes in ({1273:.01}, {1265:0.}, {1277:.99}, {1261:1.1}, {1277:0.}):
            with self.assertRaises(ValueError):
                pointing.crossing({**cover, **changes})
        del cover[1273]
        with self.assertRaises(ValueError):
            pointing.crossing(cover)

    def test_sync(self):
        words = [clk.MARKS[k] for k in ("five","four","three","two","one","ignition")]
        self.assertEqual(words,list(range(3177,3328,30)))
        self.assertEqual(clk.sample(words[-1]),5321600)
        self.assertEqual(clk.sample(clk.MARKS["planting"]),5883200)
        self.assertEqual(clk.sample(2551)-clk.sample(1231),2112000)
        self.assertEqual(clk.timecode(clk.MARKS["planting"]),"02:02:17")

    def test_cut(self):
        for i,(g,n) in enumerate(zip(clk.START,clk.LENGTHS),1):
            self.assertEqual(clk.cut_frame(g),(i,1))
            self.assertEqual(clk.cut_frame(g+n-1),(i,n))
        self.assertEqual(clk.frames("1741,1890..1892,2011",1741,2550),[1741,1890,1891,1892,2011])
        for bad in ("1230","2002..2010,2010","2002..1999","2550..2551"):
            with self.assertRaises(ValueError):
                clk.frames(bad,1231,2550)

    def test_phase_inputs(self):
        source = dict(G=2401,F=391,camera=dict(sun=37.,bearing=14.),
                      stamp=dict(width=640,samples=36,cpu=False,draft=False,shutter=.5,inputs={"moon":"original"}))
        take = dict(source,stamp=dict(source["stamp"],width=1280,samples=136))
        phase_check.same_camera(source,take,2401)
        for changes in (dict(G=2402),dict(camera=dict(source["camera"],sun=36.)),
                        dict(stamp=dict(take["stamp"],shutter=.3)),dict(stamp=dict(take["stamp"],control="still"))):
            with self.assertRaises(ValueError):
                phase_check.same_camera(source,dict(take,**changes),2401)

    def test_only_one_physical_alignment(self):
        import math
        def card(offset, angle):
            t = math.radians(angle)
            return dict(near=[0.,0.],far=[1.,0.],pole=[2.,-offset],error_px=offset,error_degrees=angle,
                        aperture=[[0.,0.,0.],[1.,0.,0.]],target=[math.cos(t),math.sin(t),0.])
        cards = [card(2.,.1) for _ in range(120)]
        cards[64:67] = [card(.1,.0075),card(.00002,.00004),card(.1,.0075)]
        self.assertEqual(pointing.verify(cards)["aligned"],[1566])
        for i, issue in [(63,card(.1,.007)),(64,card(.01,.0005)),(65,card(.08,.002)),
                         (65,dict(cards[65],target=[0.,1.,0.]))]:
            with self.subTest(i=i), self.assertRaises(ValueError):
                pointing.verify(cards[:i]+[issue]+cards[i+1:])

    def test_screening_positions(self):
        entries = re.findall(r"(\d\d:\d\d:\d\d)　G(\d+)",delivery.GUIDE)
        self.assertEqual([int(n) for mark,n in entries],
                         [1230,1361,1566,1713,1741,1855,1891,2011,2138,2281,2551,3177,3327,3678])
        for mark,number in entries:
            self.assertEqual(mark,clk.timecode(int(number)))
        self.assertEqual((clk.FPS,clk.RATE,clk.SPF),(30,48000,1600))

    def test_damage(self):
        old = [dict(source=f"p{i}") for i in range(3184)]
        inserts = {f"plates/{g}.png":f"n{g}" for g in range(1231,2551)}
        rows = []
        for g in range(1,4505):
            v = clk.prior(g)
            cut,f = (None,None) if v else clk.cut_frame(g)
            rows.append(dict(G=g,v8=v,cut=cut,F=f,sha256=old[v-1]["source"] if v else f"n{g}",
                             pts=512*(g-1),sample=1600*(g-1)))
        restore.verify_order(rows,old,inserts)
        for g,k,value in [(1231,"G",1230),(2551,"v8",1232),(2281,"F",271),(1741,"cut",4),
                          (3327,"pts",0),(3678,"sample",0),(2550,"sha256","p0"),(2810,"sha256","x")]:
            with self.subTest(G=g,key=k):
                prior = rows[g-1].copy()
                rows[g-1][k] = value
                with self.assertRaises(ValueError):
                    restore.verify_order(rows,old,inserts)
                rows[g-1] = prior


class Sequence(unittest.TestCase):
    def test_split_index(self):
        # 分けて現像したとき、先に出来た08が先頭にならず、重複・欠けも見逃さない。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            master = root/"order.json"
            old = [dict(G=g,source=f"v8-{g}",PTS=(g-1)*512,sample=(g-1)*1600)
                   for g in range(1,3185)]
            clk.save(master,old)
            def write(lo,hi):
                records = []
                for g in range(lo,hi+1):
                    number,f = clk.cut_frame(g)
                    records.append(dict(G=g,sha256=f"new-{g}",cut=number,F=f))
                clk.save(root/f"{lo}_{hi}.json",dict(frames=records))
            with patch.object(editor,"V8_KEY",clk.sha(master)):
                write(2281,2550)
                write(1231,1890)
                with self.assertRaisesRegex(ValueError,"不足"):
                    editor.index(root,master)
                write(1891,2280)
                run = editor.index(root,master)
                self.assertEqual(len(run),4504)
                self.assertEqual([run[g-1]["sha256"] for g in (1230,1231,1891,2281,2550,2551)],
                                 ["v8-1230","new-1231","new-1891","new-2281","new-2550","v8-1231"])
                write(2281,2282)
                with self.assertRaisesRegex(ValueError,"原画番号"):
                    editor.index(root,master)
                old[0]["source"] = "replaced"
                clk.save(master,old)
                with self.assertRaisesRegex(ValueError,"order.json"):
                    editor.video_index(master)

    def test_release_folder_is_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            keep = Path(tmp)/"master.mp4"
            keep.write_bytes(b"existing film")
            with self.assertRaisesRegex(ValueError,"新しい出力先"):
                editor.encode(keep,[],None,None)
            self.assertEqual(keep.read_bytes(),b"existing film")

    def test_raw_and_clip_use_deterministic_encoder(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/editor.SILENT
            # 既存の本番と途中出力を残したまま再開できること。
            target = dest.with_suffix(".writing.mp4")
            target.write_bytes(b"in progress")
            with self.assertRaisesRegex(ValueError,"作成中"):
                editor.encode(dest,[],None,None)
            self.assertEqual(target.read_bytes(),b"in progress")
            with self.assertRaisesRegex(ValueError,"作成中"):
                editor.run(dest,[])
            self.assertEqual(target.read_bytes(),b"in progress")
            second = Path(temp)/clk.MUTE
            with patch.object(editor.subprocess,"Popen") as start, patch.object(editor,"probe") as probe:
                start.return_value.__enter__.return_value.returncode = 0
                probe.return_value = {"streams":[{"nb_frames":0,"duration_ts":0,"width":1280,"height":720}]}
                def create(cmd, **kwargs):
                    Path(cmd[-1]).write_bytes(b"silent")
                    return start.return_value
                start.side_effect = create
                editor.encode(second,[],None,None)
                cmd = start.call_args.args[0]
                self.assertEqual(cmd[cmd.index("-threads:v")+1],"1")
                self.assertIn("-n",cmd)
                self.assertNotIn("-y",cmd)
                # 同じ長さでも画寸が違うファイルを受理しない。
                large = Path(temp)/"proof.mp4"
                with self.assertRaisesRegex(ValueError, "書き出し時計"):
                    editor.encode(large, [], None, None, size=(3840, 2160))
                self.assertFalse(large.exists())
                cmd = start.call_args.args[0]
                self.assertEqual(cmd[cmd.index("-level:v")+1], "5.1")

    def test_voyage_without_v8_archive(self):
        import json
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            source,rec = home/"source.zip",home/"rec.zip"
            to_bytes = lambda value: json.dumps(value).encode()
            digest = lambda data: hashlib.sha256(data).hexdigest()
            def write(path, files):
                with zipfile.ZipFile(path,"x") as z:
                    content = []
                    for name,data in files.items():
                        z.writestr(path.stem+"/"+name,data)
                        content.append(digest(data)+"  "+name+"\n")
                    z.writestr(path.stem+"/"+restore.SUMS,"".join(content))
            old = [{"source":digest(f"base{i}".encode())} for i in range(clk.V8_N)]
            pics = {f"plates/{g}.png":f"v{g}".encode() for g in range(clk.CUT+1,clk.LAST+1)}
            rows = []
            for g in range(1,clk.N+1):
                v=clk.prior(g)
                cut,f=(None,None) if v else clk.cut_frame(g)
                key=old[v-1]["source"] if v else digest(pics[f"plates/{g}.png"])
                rows.append(dict(G=g,v8=v,cut=cut,F=f,sha256=key,pts=(g-1)*512,sample=clk.sample(g)))
            files = [dict(file=n,sha256=digest(n.encode())) for n in (clk.MUTE,clk.FILM,clk.LIGHT,editor.CLIP)]
            write(source,pics)
            write(rec,{"records/v8.json":to_bytes(old),"records/order.json":to_bytes(rows),
                       "review/audit.json":to_bytes({"files":files}),"sound/insert.wav":b"new"})
            def picture(dst, sequence, folder, base):
                self.assertIsNone(base)
                self.assertEqual(sequence,rows[1230:2550])
                self.assertEqual((folder/"1231.png").read_bytes(),b"v1231")
                dst.write_bytes(b"silent")
            def sound(mute, wav, dst):
                self.assertEqual(mute.read_bytes(),b"silent")
                self.assertEqual(wav.read_bytes(),b"new")
                dst.write_bytes(editor.CLIP.encode())
            dest = home/"rebuilt"
            with patch.object(restore,"V8_KEY",digest(to_bytes(old))), \
                 patch.object(restore,"encode",picture), patch.object(restore,"mux",sound):
                restore.restore(None,source,rec,dest,strict=True,voyage=True)
                self.assertEqual(clk.load(dest/"order.json"),rows[1230:2550])
                with self.assertRaisesRegex(ValueError,"新しい出力先"):
                    restore.restore(None,source,rec,dest,strict=True,voyage=True)
                with self.assertRaisesRegex(ValueError,"V8原画"):
                    restore.restore(None,source,rec,home/"full",strict=True)
                other = home/"other.zip"
                pics["plates/1500.png"]=b"different"
                write(other,pics)
                with self.assertRaisesRegex(ValueError,"G1500"):
                    restore.restore(None,other,rec,home/"mixed",strict=True,voyage=True)
                self.assertFalse((home/"mixed").exists())

    def test_preview_chapter_starts_and_sound(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(editor,"run") as run:
            root = Path(tmp)
            editor.preview(root/clk.FILM)
            path,args = run.call_args.args
            self.assertEqual(path,root/clk.LIGHT)
            self.assertEqual(args[args.index("-threads:v")+1],"1")
            self.assertEqual(args[args.index("-c:a")+1],"copy")
            keys = args[args.index("-force_key_frames")+1].split(",")
            self.assertEqual([1+round(30*float(k)) for k in keys],list(clk.CHAPTERS))
            meta = (root/"chapters.ffmeta").read_text(encoding="utf-8")
            self.assertEqual(meta.count("TIMEBASE=1/30"),7)
            self.assertEqual([int(g)+1 for g in re.findall(r"START=(\d+)",meta)],list(clk.CHAPTERS))
            self.assertEqual([int(g) for g in re.findall(r"END=(\d+)",meta)],
                             [g-1 for g in clk.CHAPTERS[1:]]+[clk.N])

    def test_existing_chapter_list_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(editor,"run") as run:
            root = Path(tmp)
            meta = root/"chapters.ffmeta"
            meta.write_text("prior")
            with self.assertRaisesRegex(ValueError,"章情報の版"):
                editor.preview(root/clk.FILM)
            self.assertEqual(meta.read_text(),"prior")
            run.assert_not_called()


class Archive(unittest.TestCase):
    def test_bad_name_and_duplicates(self):
        for value in ("/etc/a", "../old", "dir/../a", "a\\b", "x//v", ".", "./dir", "C:/temp"):
            with self.assertRaises(ValueError):
                restore.member(value)
        with self.assertRaises(ValueError):
            restore.manifest(("a"*64+"  one\n")*2)

    def test_unlisted_or_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"bundle.zip"
            value = b"one"
            for link in (True,False):
                with zipfile.ZipFile(path,"w") as z:
                    info = zipfile.ZipInfo("bundle/picture")
                    if link:
                        info.external_attr = 0o120777 << 16
                    z.writestr(info,value)
                    z.writestr("bundle/SHA256SUMS.txt",hashlib.sha256(value).hexdigest()+"  picture\n")
                    if not link:
                        z.writestr("bundle/new",b"not listed")
                with self.assertRaises(ValueError):
                    restore.verify_archive(path)

    def test_mixed_editions(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            for name in (clk.LIGHT,"credits.txt","index.html","portable/index.html",
                         "review/audit.json","Dear_Mars_v9_changes.jpg"):
                (home/name).parent.mkdir(exist_ok=True,parents=True)
                (home/name).write_bytes(name.encode())
            rows = [dict(G=i,v8=None,sha256=str(i)) for i in range(1231,2551)]
            clk.save(home/"order.json",rows)
            review = {k:clk.sha(home/k) for k in (clk.LIGHT,"credits.txt","Dear_Mars_v9_changes.jpg")}
            review["index.html"] = clk.sha(home/"portable/index.html")
            rec = {k:clk.sha(home/n) for k,n in (("review/room/index.html","index.html"),
                   ("review/room/portable/index.html","portable/index.html"),("records/order.json","order.json"),
                   ("review/audit.json","review/audit.json"),("sound/credits.txt","credits.txt"))}
            code = ["clock9.py","codec.py","editor.py","restore.py"]
            rec.update({k:k for k in code})
            groups = dict(review=review,recovery=rec,blender={"code/retake_v9/"+k:k for k in code},
                          originals={f"plates/{i}.png":str(i) for i in range(1231,2551)})
            delivery.verify_groups(home,groups)
            for group,key in (("originals","plates/1741.png"),("review",clk.LIGHT),
                              ("recovery","review/audit.json"),("blender","code/retake_v9/editor.py")):
                with self.subTest(group=group), self.assertRaises(ValueError):
                    delivery.verify_groups(home,{**groups,group:{**groups[group],key:"other"}})

    def test_bytes(self):
        with tempfile.TemporaryDirectory() as name:
            file = Path(name)/"bundle.zip"
            data = b"sample"
            key = hashlib.sha256(data).hexdigest()
            for valid in (True,False):
                with zipfile.ZipFile(file,"w") as z:
                    z.writestr("bundle/SHA256SUMS.txt",key+"  stills/01.png\n")
                    z.writestr("bundle/stills/01.png",data if valid else b"changed")
                if valid:
                    row = restore.verify_archive(file,Path(name)/"extract")
                    self.assertEqual(row,{"stills/01.png":key})
                    self.assertEqual((Path(name)/"extract/bundle/stills/01.png").read_bytes(),data)
                else:
                    with self.assertRaises(ValueError):
                        restore.verify_archive(file)
