"""個人素材を使わず、現行版の引越し、上映時計、修正と画寸変更を調べる。"""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import adoption
import assemble
import balance
import sound_map
import timeline
import catalog
import capture
import call_sheet
import cues
import conform
import flight
import optical
import orbit
import progress
import proposal
import reels
import reshoot
import edit
import kit
import land
import voyage

EXAMPLE = "tools/previs_onecut/assets/current/edit.json"


class Transfer(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.root = Path(space.name).resolve()
        self.work = self.root/"production"
        self.desk = self.root/"Drive"
        self.index = self.desk/kit.FOLDERS[4]/"catalog.json"
        self.index.parent.mkdir(parents=True)

    def sample(self, key, group, name, text, extra=None):
        src = self.root/key
        src.write_text(text)
        archive = self.desk/kit.FOLDERS[group-1]/f"Dear_Mars_{key}.zip"
        item = kit.make(archive, {name: (src, kit.sha(src)), **(extra or {})})
        item.update(folder=archive.parent.name, edit=group == 2, raw=src.stat().st_size)
        return item, archive

    def test_metal_device(self):
        from types import SimpleNamespace as Box
        import hardware
        cpu = Box(type="CPU", name="CPU", use=True)
        metal = Box(type="METAL", name="Apple test GPU", use=False)
        pref = Box(devices=[cpu, metal], refresh_devices=lambda: None)
        engine = Box(app=Box(version=(5,3,1)),
                     context=Box(preferences=Box(addons={"cycles":Box(preferences=pref)})))
        scene = Box(render=Box(), cycles=Box())
        with redirect_stdout(io.StringIO()):
            hardware.configure(scene, engine)
        self.assertEqual(hardware.selected(pref.devices), metal.name)
        self.assertFalse(cpu.use)
        self.assertTrue(scene.cycles.denoising_use_gpu)
        self.assertEqual((scene.cycles.device, scene.render.compositor_device), ("GPU","GPU"))
        for invalid in ([],[cpu],[metal,metal]):
            with self.assertRaises(RuntimeError):
                hardware.selected(invalid)
        cpu.use = True
        with self.assertRaises(RuntimeError):
            hardware.selected([metal,cpu])
        self.assertIsNone(hardware.Session.find_spec("stage"))
        with tempfile.TemporaryDirectory() as other:
            (Path(other)/"render.py").write_text("x=1\n")
            self.assertIsNone(hardware.Session.find_spec("render",[other]))
        for name, path in hardware.Session.targets.items():
            s = hardware.Session.find_spec(name, [str(path.parent)])
            self.assertEqual(Path(s.origin), path)
            self.assertIsInstance(s.loader, hardware.Session)
        with patch.object(capture.shutil, "which", return_value=sys.executable):
            for chapter in range(1,8):
                command=capture.command(chapter, 1920, 8, Path("take"), 177)
                self.assertEqual(command[command.index("-P")+1], "current/hardware.py")
                self.assertEqual(command.count("-P"),2)

    def test_voyage_blender_location(self):
        # 古い章と同じ順序でPATH、標準のアプリ配置を調べる。
        import spool
        for location in (sys.executable, None):
            with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
                log = Path(tmp)/"shoot.log"
                with patch.object(spool.shutil, "which", return_value=location), \
                     patch.object(Path, "is_file", return_value=True), \
                     patch.object(spool.subprocess, "run") as call:
                    spool.expose(Path(tmp), 4, "1621", 16, 1920, log)
                    self.assertEqual(call.call_args.args[0][3], location or capture.BLENDER)

    def test_choose_and_resume(self):
        edit_doc, a = self.sample("edit", 2, EXAMPLE, "edit")
        scene, b = self.sample("sets", 3, "tools/previs_onecut/current/capture.py", "capture")
        guide, c = self.sample("guide", 5, "docs/opening-previs/index.md", "read")
        self.index.write_text(json.dumps(dict(format=1, fps=30, archives=[edit_doc, scene, guide])))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(kit.choose(self.index, "edit"), [a])
            self.assertEqual(kit.choose(self.index, "reshoot"), [a, b])
            self.assertEqual(kit.choose(self.index, "all"), [a, b, c])
            self.assertEqual(kit.install([a], self.work)["added"], 1)
            self.assertEqual(kit.install([a, b], self.work)["unchanged"], 1)
            a.write_bytes(bytes(edit_doc["bytes"]))
            with self.assertRaises(ValueError):
                kit.choose(self.index, "edit")

    def test_review_separate(self):
        source, a = self.sample("edit", 2, EXAMPLE, "edit")
        review, b = self.sample("film", 1, "tools/previs_onecut/assets/v9_retake_assets/view.mp4", "movie")
        items = dict(format=2, fps=30, archives=[source, review])
        self.index.write_text(json.dumps(items))
        with redirect_stdout(io.StringIO()):
            self.assertEqual(kit.choose(self.index, "review"), [b])
            self.assertEqual(kit.choose(self.index, "edit"), [a])
            self.assertEqual(kit.choose(self.index, "reshoot"), [a])
            self.assertEqual(kit.choose(self.index, "all"), [a, b])
            review["edit"] = True
            self.index.write_text(json.dumps(items))
            with self.assertRaises(ValueError):
                kit.choose(self.index,"edit")

    def test_volumes(self):
        text = "撮影原画" * 14000
        info, archive = self.sample("exposures", 2, EXAMPLE, text)
        logs = self.desk/"logs"
        logs.mkdir()
        (logs/"exposures.json").write_text(json.dumps(info))
        parts = []
        data = archive.read_bytes()
        cut = max(1,len(data)//7)
        for i, start in enumerate(range(0,len(data),cut),1):
            f = archive.with_name(f"{archive.name}.{i:03}")
            f.write_bytes(data[start:start+cut])
            part = dict(file=f.name, bytes=f.stat().st_size, sha256=kit.sha(f))
            parts.append(part)
            receipt = dict(part, name=f.name, id=str(i), folder=info["folder"], shared=False)
            (logs/(f.name+".drive.json")).write_text(json.dumps(receipt))
        info["parts"] = parts
        (logs/"exposures.parts.json").write_text(json.dumps(info))
        found, index = catalog.contents(self.desk,"exposures",True)
        self.assertEqual(found["parts"],parts)
        self.assertEqual(kit.manifest(archive),index)
        self.index.write_text(json.dumps(dict(format=2, fps=30, archives=[info])))
        archive.unlink()
        with redirect_stdout(io.StringIO()):
            files = kit.choose(self.index,"edit")
            self.assertEqual(kit.install(files,self.work)["added"],1)
            self.assertEqual((self.work/EXAMPLE).read_text(),text)
            self.assertEqual(kit.install(files,self.work)["unchanged"],1)
            self.assertEqual(kit.install(files)["checked"],1)
            with self.assertRaises(ValueError):
                kit.packages(dict(info, parts=parts[::-1]))
            f.write_bytes(bytes(f.stat().st_size))
            with self.assertRaises(ValueError):
                kit.choose(self.index,"edit")
            f.unlink()
            with self.assertRaises(ValueError):
                kit.choose(self.index,"edit")
            proof = logs/(f.name+".drive.json")
            proof.write_text(json.dumps(dict(receipt,shared=True)))
            with self.assertRaises(ValueError):
                catalog.contents(self.desk,"exposures",True)

    def test_remote_receipt(self):
        info, archive = self.sample("edit", 2, EXAMPLE, "edit")
        logs = self.desk/"logs"
        (logs/"contents").mkdir(parents=True)
        (logs/"edit.json").write_text(json.dumps(info))
        receipt = dict(info, shared=False, name=info["file"], id="test")
        proof = logs/(info["file"]+".drive.json")
        proof.write_text(json.dumps(receipt))
        _, entries = catalog.contents(self.desk, "edit", True)
        self.assertEqual(entries, kit.manifest(archive))
        kit.install([archive], self.work)
        (logs/"contents/edit.json").write_text(json.dumps(entries))
        archive.unlink()
        self.assertEqual(catalog.contents(self.desk, "edit", True)[1], entries)
        seen = {}
        self.assertEqual(catalog.check_installed(self.work, entries, seen, "a"), 4)
        with self.assertRaisesRegex(ValueError, "重複"):
            catalog.check_installed(self.work, entries, seen, "b")
        (self.work/EXAMPLE).write_text("new")
        with self.assertRaisesRegex(ValueError, "原本"):
            catalog.check_installed(self.work, entries, {}, "a")
        for change in (dict(shared=True), dict(sha256="3"*64), dict(bytes=10)):
            proof.write_text(json.dumps({**receipt, **change}))
            with self.assertRaisesRegex(ValueError, "転送先"):
                catalog.contents(self.desk, "edit", True)

    def test_lookup_without_original_machine(self):
        row, archive = self.sample("edit", 2, EXAMPLE, "adopted")
        kit.install([archive],self.work)
        path = self.work/EXAMPLE
        book = dict(bundles=[dict(key="edit", group=2, entries=[dict(file=EXAMPLE, sha256=kit.sha(path))])])
        inventory = self.index.with_name("inventory.json")
        inventory.write_text(json.dumps(book))
        self.index.write_text(json.dumps(dict(format=1, fps=30, archives=[row], inventory=kit.sha(inventory))))
        archive.unlink()
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(kit.lookup(self.index, inventory, "all", pattern="EDIT.json"), 1)
            self.assertEqual(kit.lookup(self.index, inventory, "edit", self.work), 1)
            with patch.object(assemble, "ROOT", self.work):
                selected = assemble.selections(inventory, ["edit"])
            self.assertEqual(selected["edit"][1][EXAMPLE], (path, kit.sha(path)))
            path.write_text("retouched")
            with self.assertRaisesRegex(ValueError, "原本との差分"):
                kit.lookup(self.index, inventory, "edit", self.work)
            self.assertEqual(path.read_text(), "retouched")
            inventory.write_text("{}")
            with self.assertRaisesRegex(ValueError, "入力一覧の不一致"):
                kit.lookup(self.index, inventory, "all", pattern="edit")
        self.assertIn("Dear_Mars_edit.zip", out.getvalue())
        self.assertIn("変更あり", out.getvalue())

    def test_timeline_and_acoustic_splice(self):
        self.assertEqual(timeline.at("G0001"), 1)
        self.assertEqual(timeline.at("01:11:07"), 2138)
        self.assertEqual(timeline.at("02:30:03"), 4504)
        for name in ("0", "G4505", "00:00:30", "02:30:04", "01:60:00"):
            with self.assertRaises(ValueError):
                timeline.at(name)
        s = 1600
        join = dict(start=1230*s, length=1320*s, in_frames=19, out_frames=43)
        self.assertEqual([(a//s,b//s) for a,b,_ in sound_map.ranges(1100*s,200*s,join)],
                         [(1100,1230),(1230,1249),(2507,2550),(2550,2620)])
        self.assertEqual([(a,b) for a,b,_ in sound_map.ranges(1230*s,4,join)],
                         [(1230*s,1230*s+4),(2550*s,2550*s+4)])
        self.assertEqual(list(sound_map.ranges(2006*s,1,join)),[(3326*s,3326*s+1,"後半")])
        with self.assertRaises(ValueError):
            list(sound_map.ranges(3184*s,1,join))

    def test_reflection_inputs(self):
        def inputs(g):
            return set(timeline.paths(dict(exposures=list(timeline.reflection_paths(g)))))
        for g in (1230, 1890, 2551, 2597, 2949):
            self.assertFalse(inputs(g))
        for g, old in ((1320,1342), (2598,1278), (2608,1288), (2704,1384), (2705,1385), (2948,1628)):
            files = inputs(g)
            self.assertIn("current/tidal.py", files)
            self.assertIn(f"assets/v7_retake_assets/ocean/silver03/{old:04}.png", files)
            if old <= 1384:
                self.assertIn(f"assets/v6_retake_assets/C/01/show/plates/{old:04}.png", files)
        self.assertFalse(any(f.endswith(".npz") for f in inputs(2720)))
        data = list(timeline.reflection_paths(2802, "test/Lining01/frames/0098.png"))
        self.assertIn("test/Lining01/mattes/0098.npz", data[0]["files"])
        for g, name in ((2721,"still86B"), (2748,"still86B"), (2749,"Cloth02"), (2881,"Cloth02"),
                        (2882,"still86B"), (2948,"still86B")):
            self.assertTrue(any(p.endswith(f"/{name}/mattes/{g-2704:04}.npz") for p in inputs(g)))

    def test_exposure_uses_neighboring_cameras(self):
        def neighbors(g):
            paths, = list(timeline.reflection_paths(g))
            return [p for p in paths["files"] if "/frames/" in p]
        self.assertEqual(neighbors(2598), [timeline.wave_camera(i) for i in (1278,1279,1359)])
        self.assertEqual(neighbors(2948), [timeline.wave_camera(i) for i in (1628,1627)])
        for g, next_camera in ((2704,"scene04/final01/frames/0001.json"), (2720,"still86B/frames/0017.json"),
                               (2748,"Cloth02/frames/0045.json"), (2881,"still86B/frames/0178.json")):
            self.assertTrue(neighbors(g)[2].endswith(next_camera))
            self.assertEqual(neighbors(g)[0],neighbors(g+1)[1])
        self.assertTrue(neighbors(2705)[1].endswith("scene03/final01/frames/0300.json"))

    def test_secondary(self):
        def cases(g):
            return {(n,layer) for n,layer,_ in timeline.secondary(g)}
        self.assertEqual(cases(1208), {(1208, "ClearMoon")})
        self.assertEqual(cases(2400), {(1208, "ClearMoon")})
        self.assertEqual(cases(1320), {(1208, "ClearMoon"), (2662, None)})
        self.assertEqual(cases(2551), {(1208, "ClearMoon")})
        self.assertEqual(cases(748), {(f,None) for f in range(731,748)} |
                         {(f,"final01") for f in range(731,739)})
        self.assertEqual(cases(917), {(917,"masterV6_01"), (917,"Bed01")})
        self.assertEqual(cases(3253), {(3253,"Jetty01"), (3253,"Prior01")})
        self.assertEqual(cases(3582), set())
        self.assertEqual(cases(3921), {(3921,"Landing01"), (3921,"Traverse01")})
        for g in (2000,2010,2011,2026):
            lunar = g <= 2010
            number = g if lunar else 2010
            first = "source/objective" if lunar else "source"
            second = f"{first}/raw/{number}.png"
            info = dict(G=number, stamp=dict(inputs={"moon":""} if lunar else {"lunar_sketch":""}),
                        camera=dict(verified_assets={} if lunar else [{"name":"lens.fbx"}]))
            with patch.object(timeline.clk,"load",return_value=info):
                exp = timeline.exposure_paths(dict(G=g,second=second,set="sets/cut06.blend"))
            paths = set(timeline.paths(dict(exposures=exp)))
            self.assertIn(second, paths)
            self.assertIn(f"{first}/camera/{number}.json", paths)
            self.assertIn("sets/cut07.blend" if lunar else "sets/cut06.blend", paths)
            self.assertIn("assets/v9_retake_assets/sourceR1/lunar.png" if lunar else "assets/tripo_blender/lens.fbx", paths)

    def test_proposed_time_is_separate_from_edit(self):
        self.assertEqual([proposal.clock(t) for t in ("00:43","01:17.5","01:19")], [1291,2326,2371])
        with self.assertRaises(ValueError):
            proposal.clock("00:42.01")
        with self.assertRaises(ValueError):
            proposal.read(self.root, "other")
        with self.assertRaises(ValueError):
            proposal.read(self.root, proposal.MOVIE, [])

    def test_pattern_13_coverage(self):
        root = Path(__file__).resolve().parents[3]
        paths = root/proposal.FOLDER
        if not paths.exists():
            self.skipTest("絵コンテは公開Gitまたは05の書庫に含む")
        items = proposal.read(root,proposal.MOVIE)
        self.assertEqual(len(items["assets"]),9)
        self.assertEqual([c["first"] for c in items["cuts"]],
                         [1291,1381,1501,1621,1711,1771,1891,2011,2131,2221,2281,2326])
        self.assertEqual([g for c in items["cuts"] for g in range(c["first"],c["last"]+1)],list(range(1291,2371)))
        self.assertEqual(set(range(9)),{i for c in items["cuts"] for i in c["refs"]})
        self.assertEqual(len({r["image"] for r in items["cuts"]+items["assets"]}),21)
        draft = (paths/"issue_71_comment.md").read_text()
        guide = (paths/"README.md").read_text()
        for a,b in ((draft.replace("01:17.5", "01:17"), guide),
                    (draft,guide.replace("2326〜2370","2326〜2371")),
                    (draft.replace("Cut 02]","Cut 01]"),guide)):
            with self.assertRaises(ValueError):
                proposal.schedule(a,b)

    def test_shelves(self):
        data = dict(frames=[dict(image="assets/p.png",adapter=["current/adapter.py"])],
                    audio=[dict(code="current/adapter.py",files=["assets/s.wav"],entry="assets/book.json → prior[0]")])
        def group(key,number,*items):
            return dict(key=key,group=number,entries=[dict(file="tools/previs_onecut/"+p) for p in items])
        groups = [group("models",4,"assets/ship.fbx","assets/plus.jpg"), group("tools",3,"current/adapter.py"),
                  group("audio",2,"assets/s.wav","assets/book.json"), group("prints",2,"assets/p.png")]
        info = timeline.shelves(data,groups)
        self.assertEqual(info["library"],["assets/ship.fbx"])
        self.assertEqual(info["archive"]["assets/p.png"],[2,"prints"])
        self.assertEqual(info["archive"]["assets/book.json"],[2,"audio"])
        with self.assertRaisesRegex(ValueError,"未登録"):
            timeline.shelves(data,groups[:-1])
        with self.assertRaisesRegex(ValueError,"重複"):
            timeline.shelves(data,groups+[groups[1]])

    def test_guides(self):
        folder = self.index.parent
        for name in ("README.md","inventory.json","timeline.html"):
            (folder/name).write_text(name)
        (folder/"kit.py").write_bytes(Path(kit.__file__).read_bytes())
        guides = {k:kit.sha(folder/k) for k in ("kit.py","timeline.html","README.md")}
        data = dict(guides=guides, inventory=kit.sha(folder/"inventory.json"), film="example")
        self.index.write_text(json.dumps(data))
        with redirect_stdout(io.StringIO()):
            kit.check_guides(self.index)
        (folder/"timeline.html").write_text("different")
        with self.assertRaisesRegex(ValueError,"timeline.html"):
            kit.check_guides(self.index)

    def test_audio_changes(self):
        events = [dict(entry="cues.json → prior[0]", label="風"), dict(entry="cues.json → insert[1]", label="木"),
                  dict(entry="radio.json → events[5]", label="ignition")]
        gains = balance.changes(["prior[0]=-1.5", "insert[1]=+2", "events[5]=0"], events)
        self.assertEqual(gains["insert[1]"], dict(label="木",delta=2))
        self.assertEqual(gains["prior[0]"]["delta"], -1.5)
        for commands in (["events[6]=0"], ["insert[1]=nan"], ["prior[0]=-1","prior[0]=0"], ["prior[0]=100"]):
            with self.assertRaises(ValueError):
                balance.changes(commands, events)

    def test_complete_programs(self):
        book = {}
        for part in ("current", "retake_v9"):
            p = self.root/"tools/previs_onecut"/part
            p.mkdir(parents=True)
            guide = p/"README.md"
            guide.write_text("memo")
            book[guide.relative_to(self.root).as_posix()] = kit.sha(guide)
            script = p/"example.py"
            script.write_text("value = 0")
            book[script.relative_to(self.root).as_posix()] = kit.sha(script)
        catalog.check_scripts(book, self.root)
        runner = self.root/"tools/previs_onecut/retake_v6/py.sh"
        runner.parent.mkdir()
        runner.write_text("true")
        with self.assertRaisesRegex(ValueError, "retake_v6/py.sh"):
            catalog.check_scripts(book, self.root)
        book[runner.relative_to(self.root).as_posix()] = kit.sha(runner)
        catalog.check_scripts(book, self.root)
        script.write_text("value = 1")
        with self.assertRaisesRegex(ValueError, "制作コード"):
            catalog.check_scripts(book, self.root)
        with self.assertRaisesRegex(ValueError, "制作コード"):
            catalog.check_scripts({}, self.root)

    def test_screening_master(self):
        names = [catalog.FILM, catalog.MUTE, catalog.LIGHT]
        for name in names:
            (self.root/name).write_text(name)
        info = dict(movie=kit.sha(self.root/names[0]), movies={n:kit.sha(self.root/n) for n in names})
        items = {catalog.ASSETS+"/v9_retake_assets/example/"+k:v for k,v in info["movies"].items()}
        with self.assertRaisesRegex(ValueError,"追加映像"):
            catalog.check_review(items, info)
        items[catalog.ASSETS+"/v9_retake_assets/cut/"+catalog.CLIP] = "clip"
        catalog.check_review(items, info)
        self.assertEqual(len(timeline.movies(self.root, info)), 3)
        for name in names:
            (self.root/name).write_text("older")
            with self.assertRaises(ValueError):
                timeline.movies(self.root, info)
            (self.root/name).write_text(name)
            with self.assertRaisesRegex(ValueError, "映像"):
                catalog.check_review({k:("old" if k.endswith("/"+name) else v) for k,v in items.items()}, info)

    def test_scope(self):
        pc = "tools/previs_onecut/"
        old_root = pc+"assets/v8_retake_assets/prints/RunE/"
        new_root = pc+"assets/v9_retake_assets/"
        editor = {pc+p: "_" for p in ["current/edit.py", "retake_v9/clock9.py", "retake_v9/editor.py",
                                       "retake_v9/codec.py", "assets/current/edit.json"]}
        reshoot = {pc+p: "_" for p in ["current/capture.py", "current/voyage.py", "current/lineage.py",
                                        "current/mixdown.py", "current/reshoot.py", "current/progress.py",
                                        "current/call_sheet.py", "current/conform.py", "current/hardware.py",
                                        "current/sky_sources.py",
                                        "retake_v9/spool.py", "retake_v9/shoot.py", "retake_v9/develop.py"]}
        editor[old_root+"order.json"] = "_"
        editor[new_root+"mix/master.wav"] = "pcm"
        rows = []
        for g in range(1, 4505):
            old = edit.prior(g)
            digest = f"{g:064x}"
            rows.append(dict(G=g, pts=(g-1)*512, v8=old, sample=edit.sample(g), sha256=digest))
            if old:
                editor[old_root+f"plates/{old:04}.png"] = digest
            else:
                editor[new_root+f"print/plates/{g}.png"] = digest
                for part in ("", "objective/") if 2000 <= g <= 2010 else ("",):
                    reshoot[new_root+f"take/{part}camera/{g}.json"] = "_"
                    reshoot[new_root+f"take/{part}raw/{g}.png"] = "_"
        for cut in range(1, 8):
            reshoot[new_root+f"sets/cut{cut:02}.blend"] = "_"
        originals = {name:"plate" for name in capture.SCENES}
        reshoot.update({catalog.ASSETS+"/"+key:value for key,value in originals.items()})
        info = dict(order=rows, foley="mix", pcm="pcm", exposure="take", edition="print", sets="sets",
                    originals=originals)
        catalog.check_scope(editor, reshoot, info)
        with patch.dict(reshoot), self.assertRaisesRegex(ValueError, "sky_sources"):
            del reshoot[pc+"current/sky_sources.py"]
            catalog.check_scope(editor, reshoot, info)
        rows[2550]["sample"] += 1
        with self.assertRaisesRegex(ValueError, "G2551"):
            catalog.check_scope(editor, reshoot, info)
        rows[2550]["sample"] -= 1
        del reshoot[new_root+"take/objective/raw/2004.png"]
        with self.assertRaisesRegex(ValueError, "G2004"):
            catalog.check_scope(editor, reshoot, info)
        del editor[new_root+"print/plates/2000.png"]
        with self.assertRaisesRegex(ValueError, "G2000"):
            catalog.check_scope(editor, reshoot, info)

    def test_reshoot_inputs_match_adopted_cameras(self):
        assets = catalog.ASSETS+"/"
        v9 = assets+"v9_retake_assets/"
        src, raw, dest = v9+"sourceR1/", v9+"camera/", v9+"final/"
        pc = "tools/previs_onecut/retake_v9/"
        hull, glass = "voyage_carrack_hull_8k.fbx", "voyage_occhiale_sleeve_8k.fbx"
        files = {pc+"shoot.py":"code", pc+"develop.py":"grade", assets+"planets/moon.jpg":"planet",
                 assets+"tripo_blender/"+hull:"hull", assets+"tripo_blender/"+glass:"glass"}
        sheets = {src+"moon.json":dict(moon="planet", heights="height", lroc="image", geometry="mesh",
                                       albedo="color")}
        coast = "retake_v8/landscape/coast.py"
        files["tools/previs_onecut/"+coast] = "shore"
        for i in range(1213,1343):
            sheets[assets+f"v8_retake_assets/landscape/shore/{i}.json"] = dict(
                G=i, disk=[640,360,230], recipe={coast:"shore"})
        for stem in ("flax", "sailing", "lunar_sketch"):
            sheets[src+stem+".json"] = dict(sha256=stem)
            files[src+stem+".png"] = stem
        for name,digest in [("ldem_64_uint.tif","height"), ("lroc_color_16bit_srgb_16k.tif","image"),
                            ("selenography.npy","mesh"), ("lunar.png","color")]:
            files[src+name] = digest
        frames = []
        for g in range(1231,2551):
            models = {hull:"hull"} if g == 1321 else [dict(name=glass,sha256="glass")] if g == 1891 else {}
            stamp = dict(width=1280, draft=False, recipe={"shoot.py":"code"}, inputs={"flax":"report"})
            for sub in ("", "objective/") if 2000 <= g <= 2010 else ("",):
                files[raw+sub+f"raw/{g}.png"] = sub+str(g)
                sheets[raw+sub+f"camera/{g}.json"] = dict(G=g, stamp=stamp, raw=sub+str(g),
                                                         camera=dict(verified_assets=models))
            frames.append(dict(G=g, rgb=str(g), sha256=str(g*31)))
            files[dest+f"plates/{g}.png"] = str(g*31)
        log = dest+"1231_2550.json"
        sheets[log] = dict(input="camera", count=1320, recipe={"develop.py":"grade"}, frames=frames)
        for name in catalog.AIR_CODE:
            files["tools/previs_onecut/"+name] = "shore"
            sheets[log]["recipe"]["../"+name] = "shore"
        files.update({assets+name:"cloud" for name in catalog.AIR_FILES})
        files.update({p:"report" for p in sheets})
        def verify():
            with patch.object(catalog, "read", side_effect=lambda path:sheets[path.relative_to(self.work).as_posix()]):
                catalog.check_inputs(self.work, files, dict(exposure="camera", edition="final"))
        verify()
        with patch.dict(files), self.assertRaisesRegex(ValueError, "08の空の撮影入力"):
            del files[assets+catalog.AIR_FILES[-1]]
            verify()
        with patch.dict(sheets[log]["recipe"]), self.assertRaisesRegex(ValueError, "08の空の現像コード"):
            del sheets[log]["recipe"]["../current/skies.py"]
            verify()
        with patch.dict(sheets[log]["recipe"], {"../current/unexpected.py":"other"}), self.assertRaises(ValueError):
            verify()
        with patch.dict(sheets[assets+"v8_retake_assets/landscape/shore/1321.json"], G=1320):
            with self.assertRaisesRegex(ValueError, "背景カメラ 旧G1321"):
                verify()
        for key in [pc+"shoot.py", pc+"develop.py", src+"lunar.png", src+"sailing.png",
                    src+"lunar_sketch.png", "tools/previs_onecut/"+coast,
                    assets+"tripo_blender/"+glass, raw+"objective/raw/2004.png"]:
            with patch.dict(files,{key:"old"}), self.assertRaisesRegex(ValueError, "不一致"):
                verify()
        del files[log]
        with self.assertRaisesRegex(ValueError, "現像票"):
            verify()

    def test_keep_edits(self):
        _, a = self.sample("edit", 2, EXAMPLE, "edit")
        _, b = self.sample("other", 2, EXAMPLE, "modified")
        with self.assertRaises(ValueError):
            kit.install([a, b], self.work)
        self.assertFalse(self.work.exists())
        kit.install([a], self.work)
        changed = self.work/EXAMPLE
        changed.write_text("work in progress")
        with self.assertRaises(ValueError):
            kit.install([a], self.work)
        self.assertEqual(changed.read_text(), "work in progress")

    def test_link(self):
        _, a = self.sample("edit", 2, EXAMPLE, "edit")
        self.work.mkdir()
        (self.work/"tools").symlink_to(self.desk, target_is_directory=True)
        with self.assertRaises(ValueError):
            kit.install([a], self.work)
        self.assertFalse((self.desk/"previs_onecut").exists())

    def test_names(self):
        for name in ("/tmp/a", "tools/previs_onecut/../temp", "tools/previs_onecut/.git",
                     "tools/previs_onecut/clip:fork", "tools/unrelated", "tools/previs_onecut/x\\y"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                kit.safe(name)
        bad = self.root/"other.zip"
        with zipfile.ZipFile(bad, "x") as arc:
            arc.writestr(kit.metadata(EXAMPLE), "corrupt")
            arc.writestr(kit.metadata(kit.INDEX), "0"*64+"  "+EXAMPLE+"\n")
        with self.assertRaises(ValueError):
            kit.install([bad], self.work)
        self.assertFalse((self.work/EXAMPLE).exists())


class Shooting(unittest.TestCase):
    def test_clock(self):
        self.assertEqual(land.select(3, clear=True)[:3], (1208, 124, 880))
        self.assertEqual(land.select(3, 146)[:3], (1230, 146, 902))
        self.assertEqual(land.select(3, 147)[:3], (1231, 147, 903))
        self.assertEqual(land.select(4, 250)[:3], (1634, 250, 250))
        with self.assertRaises(AssertionError):
            land.select(4, 249, True)

    def test_single_dawn(self):
        trace = []
        def put(shot, clock, group):
            trace.append((clock, group))
            return {"frame":clock, "room":[clock<634]}
        prepare = land.before_daylight(put)
        for stage in range(630,637):
            trace.clear()
            self.assertEqual(prepare(None,stage)["frame"],stage)
            expected = [633,stage] if stage >= 634 else [stage]
            self.assertEqual(trace,[(i,"frames") for i in expected])

    def test_prepare_exposure(self):
        for low, high, chapter, base, take in cues.DIRECT:
            for g in (low, high):
                self.assertEqual(capture.select(g), (chapter, g-base, take))
        self.assertEqual(capture.select(1230)[1], 146)
        self.assertEqual(capture.select(2551)[1], 147)
        self.assertEqual(capture.select(3552)[1], 444)
        self.assertEqual(capture.select(3678)[1], 94)
        self.assertEqual(capture.select(4275)[1], 331)
        for g in (1231, 2300, 2550, 3585, 4505):
            with self.assertRaises(ValueError):
                capture.select(g)

    def test_every_exposure(self):
        seen = set()
        for lo, hi, scene, offset, take in cues.DIRECT:
            for g in range(lo, hi+1):
                self.assertNotIn(g, seen)
                seen.add(g)
                old = g - 1320*(g > 2550)
                f = old - (0, 360, 1084, 1384, 1933, 2264, 2624)[scene-1]
                _, home, number = reels.plate(old, scene, f, take)
                label = "final01" if take == "Sable02" else take
                self.assertIn(label, home.split("/"), g)
                self.assertEqual(cues.select(g), (scene, number, take), g)
                if scene == 5:
                    self.assertEqual(flight.pad_take(number)[1], take)
        self.assertEqual(len(seen), 3176)
        self.assertEqual(set(range(1, 4505))-seen, set(range(1231, 2551)) | set(range(3582, 3590)))
        self.assertEqual(sum(len(cues.additional(g)) for g in seen), 451)
        for lo, hi, layer in cues.SECONDARY:
            for g in range(lo, hi+1):
                chapter, frame, _ = cues.select(g)
                if layer == "orchard38F":
                    frame = g-328
                if layer == "masterV6_01" and chapter == 5:
                    frame = g-3207
                self.assertEqual(cues.select(g, layer), (chapter, frame, layer))
            for g in (lo-1, hi+1):
                with self.assertRaises(ValueError):
                    cues.select(g, layer)

    def test_integrated_optics(self):
        for width, target in [(1280, (603, 319, 31, 28)), (1920, (904, 478, 47, 43)),
                              (3840, (1809, 957, 93, 84))]:
            for rect in [dict(xywh=[603, 373, 31, 28]), dict(crop_xywh_bottom=[603, 319, 31, 28])]:
                self.assertEqual(optical.window(rect, width), target)
        with self.assertRaises(ValueError):
            optical.window(dict(xywh=[-1, 0, 2, 2]), 1280)

    def test_optional_comparison(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(reels,"ROOT",Path(tmp).resolve()):
            data = "0123.png"
            path = reels.ROOT/"0123.npz"
            path.write_bytes(b"linear")
            digest = kit.sha(path)
            row = {"linear":{"npz":digest}}
            missing = []
            self.assertEqual(reels.lunar_pass(data,row,True,missing),path.name)
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                reels.lunar_pass(data,row,True,missing)
            self.assertFalse(missing)
            path.unlink()
            with self.assertRaises(ValueError):
                reels.lunar_pass(data,row,True,None)
            self.assertIsNone(reels.lunar_pass(data,row,True,missing))
            self.assertEqual(missing,[(path.name,digest)])

    def test_registry(self):
        examples = [
            (60, 1, 60, "V7", "4/scene01/final01", 60),
            (61, 1, 61, "orbit/Quartz01/outbound", "8/orbit/Quartz01/outbound", 61),
            (254, 1, 254, "V7", "7/hull/optics/Integral02", 254),
            (577, 2, 217, "landscape", "5/scene01/stars01", 217),
            (917, 2, 557, "landscape", "6/scene02/sward37D", 557),
            (1082, 2, 722, "landscape", "6/heritage38/orchard38F/S2", 754),
            (1085, 3, 1, "landscape", "6/heritage38/orchard38F/S3", 1),
            (1187, 3, 103, "landscape", "4/scene03/final01", 103),
            (1436, 4, 52, "workshop/V7", "7/workshop/Cloth02", 52),
            (1780, 4, 396, "workshop/V7", "6/scene04/still86B", 396),
            (1933, 4, 549, "workshop/Keel01", "8/workshop/Keel01", 549),
            (2007, 5, 74, "Strike02", "8/pad/Strike02", 219),
            (2232, 5, 299, "Rise01", "8/pad/Rise01", 444),
            (2269, 6, 5, "Break06", "8/steam/Break06", 2269),
            (2607, 6, 343, "lunar/scene06/Regolith01", "8/lunar/scene06/Regolith01", 343),
            (2608, 6, 344, "V7", "7/lunar/scene06/Landing01", 344),
            (2625, 7, 1, "V7", "6/scene07/suit54B", 1),
            (3184, 7, 560, "V7", "6/scene07/masterV6_01", 560),
        ]
        for g, chapter, f, take, folder, number in examples:
            with self.subTest(g=g):
                script, actual, exposure = reels.plate(g, chapter, f, take)
                self.assertEqual((actual, exposure), (folder, number))
                reels.code(script)

    def test_whole_show(self):
        import shlex
        import clock9
        report = call_sheet.plan("Whole", list(range(1,4505)), 3840, 96)
        self.assertEqual((report["main"], report["extra"], report["voyage"]), (3176, 717, 1320))
        self.assertEqual(report["sky_v8"], "1213..1384")
        for row in report["jobs"]:
            args = shlex.split(row["command"])
            if args[2] != "current/capture.py":
                continue
            frames = clock9.frames(args[args.index("--spec")+1], 1, 4504)
            self.assertEqual(len(frames), row["count"])
            layer = args[args.index("--layer")+1] if "--layer" in args else None
            for g in frames:
                capture.request(g, layer)
        self.assertEqual(call_sheet.skies(1231), [1231])
        self.assertEqual(call_sheet.skies(2550), [1230])
        self.assertEqual(call_sheet.skies(2551), [1231])
        self.assertFalse(call_sheet.skies(1890))
        focus = call_sheet.plan("Test", [1999, 2011, 2026], 1920, 8)
        self.assertEqual(len(focus["jobs"]), 2)
        self.assertEqual(call_sheet.entry(2011)["additional"], "glass 2010")
        self.assertEqual(call_sheet.entry(2009)["additional"], "objective 2009")
        self.assertEqual(call_sheet.entry(3585)["reshoot"], "current/mist.py")
        for g in (0,4505):
            with self.assertRaises(ValueError):
                call_sheet.entry(g)

    def test_outside_rail(self):
        # 台車を止めた後の往復路も撮り直せること。範囲内の記録欠落は隠さない。
        for edge, last in [(170,213),(317,419)]:
            end = [edge,0.,0.,0.,110.,5.,110.,5.]
            rows = [[edge-2,*end[1:]],end]
            self.assertIs(orbit.offset(rows,edge,{}),end)
            with self.assertRaises(ValueError):
                orbit.offset(rows,edge-1,{})
            for f in range(edge+1,last+1):
                ticket = dict(frame=f, focus_m=f*.45, fstop=6.1)
                self.assertEqual(orbit.offset(rows,f,ticket)[:6],[f,0.,0.,0.,f*.45,6.1])
            with self.assertRaises(AssertionError):
                orbit.offset(rows,last+1,ticket)

    def test_partial_schedule(self):
        tasks = call_sheet.plan("Patch", [732,1181,2012,2869], 1920, 16)
        groups = {task["task"]:task for task in tasks["jobs"]}
        self.assertEqual(tasks["main"],4)
        self.assertIn("731..732",groups["主露光"]["command"])
        self.assertIn("--resume",groups["主露光"]["command"])
        self.assertTrue({"ClearMoon", "Cloth02", "final01", "上映順の照合"} <= groups.keys())
        self.assertNotIn("再編集と音の統合",groups)
        self.assertEqual(groups["書斎の現像"]["count"],1)
        for g in (902,916,923,1084,1166):
            self.assertEqual(capture.request(g,"Bed01")[1:], (g,"Bed01"))
        for g in (901,1167):
            with self.assertRaises(ValueError):
                capture.request(g,"Bed01")

    def test_conform(self):
        from collections import Counter
        self.assertEqual(Counter(conform.place(g)[0] for g in range(1,4505)),
                         dict(Space=1252, Field=852, Room=549, Pad=236, Sky=172, Steam=123, Ship=1320))
        for g, medium, n in [(1213,"Sky",1213),(1231,"Ship",1231),(2551,"Sky",1231),
                             (2704,"Sky",1384),(2705,"Room",2705),(3254,"Pad",3254),
                             (3490,"Steam",3490),(3612,"Steam",3612),(3613,"Space",3613)]:
            self.assertEqual(conform.place(g),(medium,n))
        for g in (0,4505):
            with self.assertRaises(ValueError):
                conform.place(g)

    def test_tools_after_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            ff = base/"v2_gallery_models/_pipeline_runs/scene01/ffmpeg.path"
            ff.parent.mkdir(parents=True)
            def find(command):
                return str(binary) if command in ("ffmpeg",str(binary)) else None
            with patch.object(capture,"ASSETS",base), patch.object(capture.shutil,"which",side_effect=find):
                binary = base/"first/ffmpeg"
                capture.local_tools()
                first = ff.read_text()
                self.assertEqual(first.strip(),str(binary))
                binary = base/"second/ffmpeg"
                capture.local_tools()
                self.assertEqual(ff.read_text().strip(),str(binary))
                self.assertIn(first,[p.read_text() for p in (base/"current/runtime").glob("*.path")])
                ff.write_text("manual")
                with self.assertRaises(ValueError):
                    capture.local_tools()
                self.assertEqual(ff.read_text(),"manual")

    def test_plan_aborted(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            dest = Path(tmp).resolve()/"First"
            with patch.object(progress.json,"dump",side_effect=InterruptedError), self.assertRaises(InterruptedError):
                with progress.session(dest,{"x":2},True):
                    self.fail("途中の撮影指示で起動")
            self.assertFalse(dest.exists())
            with progress.session(dest,{"x":2},True):
                self.assertEqual(json.loads((dest/"capture-plan.json").read_text()),{"x":2})

    def test_morning_at_native_width(self):
        from types import SimpleNamespace
        render = SimpleNamespace(resolution_x=1280,resolution_y=720)
        scene = SimpleNamespace(render=render)
        for width in (1280,1920,3840):
            def setup(obj,s,left,right):
                obj.image = (s.render.resolution_x,s.render.resolution_y,left,right)
                if left == "stop":
                    raise RuntimeError("中断")
            wrapper = land.at_resolution(setup,width)
            node = SimpleNamespace()
            wrapper(node,scene,"desk","cape")
            self.assertEqual(node.image,(width,width*9//16,"desk","cape"))
            self.assertEqual((render.resolution_x,render.resolution_y),(1280,720))
            with self.assertRaises(RuntimeError):
                wrapper(node,scene,"stop","cape")
            self.assertEqual((render.resolution_x,render.resolution_y),(1280,720))

    def test_morning_requires_matching_masks(self):
        import received
        frame = "a"*64
        gate = dict(stage=603, width=1920, height=1080, mean=.565, gate_sha256="b"*64)
        prior = {}
        def verify(layer, mask):
            card = dict(G_v9=3220, stage=603, sha256=frame, exposure=dict(dawn=mask))
            return received.dawn_projection(3220, 603, 1920, frame, card, prior, layer)
        with self.assertRaisesRegex(ValueError, "重ね撮り"):
            verify("Paper01", gate)
        prior["Main"] = {"dawn":verify("Main", gate)}
        self.assertEqual(verify("Paper01", gate), gate)
        for mask in ({}, dict(gate, width=1280), dict(gate, height=720), dict(gate, stage=602),
                     dict(gate, gate_sha256=""), dict(gate, gate_sha256="c"*64)):
            with self.assertRaisesRegex(ValueError, "夜明け"):
                verify("Paper01", mask)

    def test_reference_keeps_plate_and_original_card(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(adoption, "BASE", Path(tmp).resolve()):
            image = adoption.BASE/"0144.png"
            sheet = image.with_suffix(".json")
            image.write_bytes(b"original")
            ticket = {"sha256":kit.sha(image),"frame":144}
            sheet.write_text(json.dumps(ticket))
            original = adoption.signature(image, ticket)
            sheet.write_text(json.dumps(dict(ticket,frame=145)))
            self.assertNotEqual(original,adoption.signature(image, ticket))
            image.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                adoption.signature(image, ticket)

    def test_script_and_source_signatures(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(progress,"BASE",Path(tmp).resolve()):
            root = progress.BASE
            for name in ("v2_asset_loader.py","retake_v6/py.sh","v4/time.swift","current/padprint.py"):
                file = root/name
                file.parent.mkdir(exist_ok=True)
                file.write_text("one")
                first = progress.scripts()
                file.write_text("two")
                self.assertNotEqual(progress.scripts(), first, name)
            with patch.object(reshoot.clk,"ASSETS",root):
                ticket = root/"current/Film_Main/G0121/sealed.txt"
                ticket.parent.mkdir(parents=True)
                ticket.write_bytes(b"one")
                key = reshoot.exposed("Film_Main","121")
                ticket.write_bytes(b"two")
                self.assertNotEqual(reshoot.exposed("Film_Main","121"),key)
            version = "Blender 5.3.1\n  build hash: 1234abcd\n"
            with patch.object(progress.subprocess,"check_output",return_value=version):
                self.assertEqual(progress.blender(),dict(version="5.3.1",build="1234abcd"))

    def test_edition_lock_and_sound(self):
        with tempfile.TemporaryDirectory() as d, patch.object(progress,"BASE",Path(d).resolve()):
            assets = progress.BASE/"assets"
            active = assets/"current"
            plate = active/"ShipOne_Space"
            plate.mkdir(parents=True)
            sound = assets/"v9"/"FoleyNew"
            sound.mkdir(parents=True)
            audio = sound/"master.wav"
            audio.write_bytes(b"pcm")
            book = active/"edit.json"
            book.write_text(json.dumps(dict(foley="FoleyNew",pcm=kit.sha(audio))))
            record = plate/"finished.json"
            identity = progress.edition()
            record.write_text(json.dumps(dict(recipe=dict(edition=identity))))
            with patch.object(conform.clk,"ASSETS",assets), patch.object(conform.clk,"OUT",sound.parent):
                self.assertEqual(conform.edition("ShipOne",{"Space":plate},[1]),identity)
                self.assertEqual(sound_map.current(), sound)
                self.assertEqual(sound_map.current(dict(foley="FoleyNew",pcm=kit.sha(audio))), sound)
                with patch.object(timeline.lineage, "ledger", return_value=[{}]), \
                     patch.object(timeline, "mapping", return_value={}):
                    with self.assertRaisesRegex(ValueError,"音声"):
                        timeline.edition(dict(foley="FoleyNew",pcm="old"), only=1, verify=True)
                book.write_text(json.dumps(dict(foley="FoleyNew",pcm="new")))
                with self.assertRaisesRegex(ValueError,"撮影時の編集表"):
                    conform.edition("ShipOne",{"Space":plate},[1])
                with self.assertRaisesRegex(ValueError,"音声"):
                    sound_map.current()

    def test_development_resume(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d).resolve()/"Shot"
            details = dict(python="3.14", numpy="2", opencv="5", pillow="13", compiler="c++", video="9.0",
                           graphics=[dict(name="Metal",cores="2")], os="26")
            def sample(command, **kwargs):
                return json.dumps(details) if command[0]=="bash" else command[0]+" version 9.0"
            with patch.object(progress.subprocess, "check_output", side_effect=sample):
                with progress.session(folder,progress.development(),False):
                    pass
                with progress.session(folder,progress.development(),True):
                    pass
                for key, value in (("opencv","4"), ("os","27"), ("graphics",[dict(name="Other",cores="2")])):
                    with patch.dict(details,{key:value}), self.assertRaisesRegex(ValueError,"再開できません"):
                        with progress.session(folder,progress.development(),True):
                            pass

    def test_original_sets(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(capture,"ASSETS",Path(tmp).resolve()):
            name = capture.SCENES[0]
            file = capture.ASSETS/name
            file.parent.mkdir(parents=True)
            file.write_bytes(b"base")
            book = {name:kit.sha(file)}
            self.assertEqual(capture.checked_set(1,book),book[name])
            file.write_bytes(b"saved edit")
            with self.assertRaisesRegex(ValueError,"撮影原板"):
                capture.checked_set(1,book)

    def test_active_cut_changes_during_edit(self):
        with tempfile.TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            root = Path(d).resolve()
            base = root/"edit.json"
            audio = root/"sample.wav"
            audio.write_bytes(b"example")
            report = dict(pcm=kit.sha(audio))
            def opened(settings):
                self.assertEqual(settings, report)
                return root, audio, [], "0"*64
            for moment in ("open_cut", "select", "encode", "mux", "preview"):
                base.write_text(json.dumps(report))
                dest = root/moment
                def swap(*args, **kw):
                    base.write_text(json.dumps(dict(pcm="another")))
                    if moment == "open_cut":
                        return opened(*args)
                    if moment == "select":
                        return {}, (1280,720)
                args = ["edit.py", "--into", str(dest), "--preview"]
                with patch.object(edit, "SETTINGS", base), patch.object(sys, "argv", args), \
                        patch.object(edit,"open_cut",side_effect=opened), patch.object(edit,"audio",return_value=kit.sha(audio)), \
                        patch.object(edit,"select",return_value=({},(1280,720))), patch.object(edit,"check_movie"), \
                        patch.object(edit,"encode"), patch.object(edit,"mux"), patch.object(edit,"preview"), \
                        patch.object(edit,"sha",side_effect=lambda p: kit.sha(p) if p.exists() else "0"*64), \
                        patch.object(edit,moment,side_effect=swap):
                    with self.assertRaisesRegex(ValueError,"編集の途中"):
                        edit.main()
                    self.assertFalse((dest/"edit.json").exists())

    def test_edit_resume_rechecks_audio_and_index(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp).resolve()
            base = root/"assets/current"
            base.mkdir(parents=True)
            wav, index, settings = (base/f for f in ("track.wav","order.json","edit.json"))
            for path in (wav,index,settings):
                path.write_bytes(b"initial")
            args = ["python3","-B","current/edit.py","--index",str(index),"--into",str(base/"Show")]
            def make(cmd,**kwargs):
                output = Path(cmd[-1])
                output.mkdir()
                (output/"movie.mp4").write_bytes(b"movie")
            with patch.object(reshoot,"BASE",root), patch.object(reshoot.clk,"ASSETS",root/"assets"), \
                    patch.object(edit,"SETTINGS",settings), patch.object(edit,"registered",return_value={}), \
                    patch.object(edit,"select"), patch.object(edit,"open_cut",return_value=(base,wav,[],"hash")), \
                    patch.object(reshoot.subprocess,"run",side_effect=make) as run:
                reshoot.stage(args,6,{})
                reshoot.stage(args,6,{})
                for path in (wav,index,settings):
                    path.write_bytes(b"other")
                    with self.assertRaises(ValueError):
                        reshoot.stage(args,6,{})
                    path.write_bytes(b"initial")
                run.assert_called_once()

    def test_final_movie_clock(self):
        video = dict(codec_type="video",width=3840,height=2160,time_base="1/15360",avg_frame_rate="30/1",
                     start_pts=0,duration_ts=2306048,nb_frames="4504")
        sound = dict(codec_type="audio",codec_name="aac",channels=2,time_base="1/48000",sample_rate="48000",
                     start_pts=0,duration_ts=7206400)
        with patch.object(edit,"probe",return_value=dict(streams=[video,sound])):
            edit.check_movie("file",(3840,2160))
            for row, key, value in ((sound,"start_pts",1),(video,"avg_frame_rate","24/1"),
                                    (sound,"duration_ts",7206399),(video,"height",720)):
                with patch.dict(row,{key:value}), self.assertRaises(ValueError):
                    edit.check_movie("file",(3840,2160))

    def test_resume_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp).resolve()/"Field"
            config = dict(width=1920, samples=12, frames=[616])
            folder = dest/"G0616"
            with progress.session(dest,config,True):
                with self.assertRaises(BlockingIOError):
                    with progress.session(dest,config,True):
                        self.fail("二重起動")
                with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                    with progress.pending(folder) as part:
                        part.mkdir()
                        (part/"capture.log").write_text("中断")
                        raise RuntimeError()
            self.assertFalse(folder.exists())
            with progress.session(dest,config,True):
                with progress.pending(folder) as part:
                    part.mkdir()
                    (part/"capture.log").write_text("完了")
                    img = part/"0616.png"
                    img.write_bytes(b"frame")
                    row = dict(G=616,frames=[dict(file=img.name,sha256=kit.sha(img))],
                               samples=12, metal=True, oidn=True, resolution=[1920,1080],fps=30,sha256="blend",
                               reference="source", software="blender")
                    (part/"check.json").write_text(json.dumps(row))
                    progress.seal(part)
            self.assertTrue(progress.intact(folder,616,1920,12,"blend","source","blender"))
            for origin, software in (("other","blender"),("source","new")):
                with self.assertRaises(ValueError):
                    progress.intact(folder,616,1920,12,"blend",origin,software)
            with self.assertRaises(ValueError):
                with progress.session(dest,dict(config,width=3840),True):
                    self.fail("条件の混在")
            (folder/"0616.png").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                progress.intact(folder,616,1920,12,"blend","source","blender")
            self.assertTrue(list(dest.glob("unfinished_*/G0616/capture.log")))

    def test_reshoot_products(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp).resolve()
            dest = root/"assets/current"
            dest.mkdir(parents=True)
            home = dest/"Again_Process"
            home.mkdir()
            args = ["bash", "retake_v6/py.sh", "current/padprint.py", "assets/current/Again_Pad"]
            recipe = {"command":"photo", "code":"script"}
            target = root/args[3]

            def expose(cmd, **kw):
                self.assertEqual(kw, dict(cwd=root, check=True))
                path = Path(cmd[3])
                self.assertTrue(path.is_absolute())
                self.assertNotEqual(path, target)
                path.mkdir()
                (path/"report.json").write_text("partial")
                if fail:
                    raise subprocess.CalledProcessError(1, cmd)
                (path/"1234.png").write_bytes(b"pixel")

            with patch.object(reshoot, "BASE", root), patch.object(reshoot.clk, "ASSETS", root/"assets"), \
                    patch.object(subprocess, "run", side_effect=expose) as run:
                fail = True
                with self.assertRaises(subprocess.CalledProcessError):
                    reshoot.stage(args, 3, recipe)
                self.assertFalse(target.exists())
                fail = False
                reshoot.stage(args, 3, recipe)
                reshoot.stage(args, 3, recipe)
                self.assertEqual(run.call_count, 2)
                with self.assertRaises(ValueError):
                    reshoot.stage(args, 3, dict(recipe, code="other"))
                (target/"1234.png").write_bytes(b"different")
                with self.assertRaises(ValueError):
                    reshoot.stage(args, 3, recipe)
                with self.assertRaises(ValueError):
                    reshoot.stage(["a","b","c","assets/old"], 3, recipe)

            order = dest/"Again_order.json"
            job = ["python3", "-B", "current/conform.py", "--out", "assets/current/Again_order.json"]

            def timeline(command, **kw):
                self.assertNotEqual(Path(command[-1]), order)
                Path(command[-1]).write_text("4504")

            with patch.object(reshoot, "BASE", root), patch.object(subprocess, "run", side_effect=timeline):
                reshoot.assemble(job.copy(),home)
                reshoot.assemble(job.copy(),home)
                order.write_text("other")
                with self.assertRaises(ValueError):
                    reshoot.assemble(job.copy(),home)
                self.assertEqual(order.read_text(),"other")

    def test_voyage_inputs_follow_actual_sets(self):
        # 別の制作機に不採用の紙や読込時の複製を持ち込まなくても再開できる。
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            art = root/"source"
            fbx = root/"tripo_blender"
            for folder in (art, fbx):
                folder.mkdir()
            for name in ("sailing.json","sailing.png","lunar_sketch.json","lunar_sketch.png",
                         "moon.json","selenography.npy","lunar.png"):
                (art/name).write_text(name)
            tube = "voyage_occhiale_sleeve_8k.fbx"
            (fbx/tube).write_bytes(b"glass")
            with patch.multiple(voyage.clk, INPUT=art, ASSETS=root):
                first = voyage.sources([1621,1753],None)
                self.assertEqual(set(first["plates"]),
                                 {"sailing.json","sailing.png","lunar_sketch.json","lunar_sketch.png"})
                self.assertEqual(set(first["models"]),{tube})
                (art/"vellum.png").write_bytes(b"rejected")
                (art/tube).write_bytes(b"glass")
                self.assertEqual(first,voyage.sources([1621,1753],None))
                (fbx/tube).write_bytes(b"new")
                self.assertNotEqual(first,voyage.sources([1621,1753],None))
                (fbx/tube).write_bytes(b"glass")
                (art/"sailing.png").write_text("new map")
                self.assertNotEqual(first,voyage.sources([1621,1753],None))
                for g in (2000,2010,2011,2026):
                    extra = voyage.sources([g],None)
                    self.assertIn(tube,extra["models"])
                    self.assertEqual(set(extra["plates"]),{"lunar.png","selenography.npy","moon.json",
                                                        "lunar_sketch.png","lunar_sketch.json"})
                self.assertFalse(voyage.sources([2027],None)["models"])
                self.assertEqual(voyage.sources([1501],None)["plates"],{})

    def test_voyage_shore_requires_framing_keys(self):
        with patch.object(voyage.clk,"sha",side_effect=lambda p:p.name):
            one = voyage.sources([1231], None)
            self.assertEqual(set(one["shore"]),set(map(str,range(1230,1322))))
            self.assertEqual(one["sky"],{"1231":"1231.png"})
            self.assertEqual(set(one["plates"]),{"flax.png","flax.json"})
            self.assertEqual(voyage.sources([1320], None)["sky"],{"1342":"1342.png"})
            two = voyage.sources([1321], None)
            self.assertEqual(set(two["models"]),{"voyage_carrack_hull_8k.fbx"})
            self.assertFalse(two["shore"])
            end = voyage.sources([2550], None)
            self.assertEqual(end["shore"],{"1230":"1230.json"})
            for g in (2351,2478):
                self.assertEqual(voyage.sources([g],None)["air"],{})
            for g in (2352,2477):
                air = voyage.sources([g],None)["air"]
                self.assertEqual(len(air),31)
                self.assertIn("v7_retake_assets/skies/Shed01/1213.json",air)
                self.assertIn("v6_retake_assets/atmosphere/horsetail.npy",air)

    def test_voyage_resume(self):
        from types import SimpleNamespace
        import sys
        args = SimpleNamespace(blend=True, samples=12, width=1920,software=dict(version="5.3.1"))
        count = 0

        def verify(take,g,width):
            self.assertEqual(width,1920)
            return kit.sha(take/f"camera/{g}.json")

        def expose(take,cut,spec,samples,width,log,*extras):
            nonlocal count
            count += 1
            self.assertEqual((cut, spec, samples, width, extras), (7,"2011..2012",12,1920,("--blend",)))
            log.write_text(str(count))
            for home, group in [(take, [2011,2012]),(take/"objective", range(2000,2011))]:
                (home/"camera").mkdir(parents=True,exist_ok=True)
                for g in group:
                    card = home/f"camera/{g}.json"
                    if card.exists():
                        continue
                    card.write_text(json.dumps(dict(stamp=dict(samples=12, draft=False, cpu=False,version="5.3.1"))))
                    if count == 1 and g == 2003:
                        raise RuntimeError("中断")
            (take/"cut07.blend").write_bytes(b"set")

        stub = SimpleNamespace(verify=verify, expose=expose)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,spool=stub), redirect_stdout(io.StringIO()):
            take = Path(tmp)
            group = [2011,2012]
            with self.assertRaises(RuntimeError):
                voyage.expose_cut(args,take,7,group)
            self.assertFalse((take/"cut07.json").exists())
            first = voyage.expose_cut(args,take,7,group)
            self.assertEqual(len(first["objective"]),11)
            self.assertEqual(first["run"]["file"],"cut07_2.log")
            self.assertEqual(voyage.expose_cut(args,take,7,group),first)
            self.assertEqual(count,2)
            args.software["version"] = "5.4.0"
            with self.assertRaises(ValueError):
                voyage.expose_cut(args,take,7,group)
            args.software["version"] = "5.3.1"
            args.samples = 8
            with self.assertRaises(ValueError):
                voyage.expose_cut(args,take,7,group)
            args.samples = 12
            (take/"objective/camera/2002.json").unlink()
            with self.assertRaises(ValueError):
                voyage.expose_cut(args,take,7,group)

    def test_optics(self):
        self.assertEqual(list(voyage.schedule([2000])), [(6, [2000]), (7, [2011])])
        self.assertEqual(list(voyage.schedule([2026])), [(6, [2010]), (7, [2026])])
        self.assertEqual(list(voyage.schedule([1999, 2027])), [(6, [1999]), (7, [2027])])
        rows = list(range(1231, 2551))
        programs = list(voyage.schedule(rows))
        self.assertEqual([len(group) for _, group in programs], [90, 180, 120, 120, 150, 120, 540])
        self.assertEqual(voyage.spec([1741, 2009, 2010, 2011, 2281]), "1741,2009..2011,2281")

    def test_merge_indices(self):
        with tempfile.TemporaryDirectory() as d, patch.object(edit, "N", 3):
            base = Path(d).resolve()
            settings = base/"edit.json"
            settings.write_bytes(b"current")
            def make(name, gs, w=1280):
                folder = base/"current"/name
                folder.mkdir(parents=True)
                rows = []
                for g in gs:
                    path = folder/f"{g:04}.png"
                    path.write_bytes(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'+struct.pack(">II",w,w*9//16)
                                     + b"\x08\x02" + bytes([g])+name.encode())
                    rows.append(dict(G=g, source=path.relative_to(base).as_posix(), sha256=kit.sha(path),
                                     pts=(g-1)*512, sample=(g-1)*1600, time=edit.timecode(g)))
                index = base/(name+".json")
                index.write_text(json.dumps(dict(width=w, height=w*9//16, fps=30, edition=kit.sha(settings),
                                                 frames=rows)))
                return index
            with patch.object(edit, "ASSETS", base), patch.object(edit, "SETTINGS", settings):
                start = make("a", [1,2], 1920)
                finish = make("b", [3], 1920)
                fix = make("c", [2], 1920)
                low = make("d", [3])
                expected = {}
                merged, log = edit.combine([start,finish], [fix], kit.sha(settings), expected)
                self.assertEqual(expected, {g: kit.sha(p) for g,p in merged.items()})
                sample = [dict(G=g, v8=g, pts=512*(g-1), sample=1600*(g-1), sha256="old") for g in range(1,4)]
                with self.assertRaisesRegex(ValueError, "読込後に原画"):
                    edit.select(sample, base, merged, {**expected, 2: "other"})
                self.assertEqual([q.parent.name for q in merged.values()], ["a","c","b"])
                self.assertEqual([item["replace"] for item in log], [False,False,True])
                self.assertEqual(list(edit.combine([low], [])[0]), [3])
                for indices, changes, message in [
                        ([start], [], "未登録"), ([start,low], [], "画寸"),
                        ([start,finish,fix], [], "重複"), ([start], [finish], "差し替え先"),
                        ([start,finish], [fix,fix], "重複"), ([finish], [low], "画寸")]:
                    with self.assertRaisesRegex(ValueError, message):
                        edit.combine(indices,changes)
                settings.write_bytes(b"new")
                with self.assertRaisesRegex(ValueError, "元の編集表"):
                    edit.combine([start,finish], [])

    def test_edit(self):
        with tempfile.TemporaryDirectory() as d, patch.object(edit, "N", 3):
            base = Path(d)
            fixes = base/"patch"
            fixes.mkdir()

            def png(folder, g, w, value):
                path = folder/f"{g:04}.png"
                path.write_bytes(b'\x89PNG\r\n\x1a\n\0\0\0\rIHDR'+struct.pack(">II",w,w*9//16)
                                 + b"\x08\x02" + bytes([value]))
                return kit.sha(path)

            def order():
                return [dict(G=g, v8=g, pts=(g-1)*512, sample=(g-1)*1600,
                             sha256=png(base, g, 1280, g)) for g in range(1, 4)]

            with patch.object(edit, "BASE", base):
                png(fixes, 2, 1280, 22)
                changed, size = edit.select(order(), base, edit.replacements(fixes))
                self.assertEqual(list(changed), [2])
                self.assertEqual(size, (1280, 720))
                png(fixes, 2, 1920, 22)
                with self.assertRaisesRegex(ValueError, "解像度"):
                    edit.select(order(), base, edit.replacements(fixes))
                for g in range(1, 4):
                    png(fixes, g, 3840, g)
                _, size = edit.select(order(), base, edit.replacements(fixes))
                self.assertEqual(size, (3840, 2160))
                png(fixes, 1, 3840, 2)
                with self.assertRaisesRegex(ValueError, "重複"):
                    edit.select(order(), base, edit.replacements(fixes))
                png(fixes, 0, 1280, 0)
                with self.assertRaises(ValueError):
                    edit.replacements(fixes)


if __name__ == "__main__":
    unittest.main()
