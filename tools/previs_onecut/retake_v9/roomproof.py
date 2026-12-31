"""窓辺の対照撮影。針・革・石の読みを被写界深度と照明の寄与に分ける。"""
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from clock9 import OUT, START, check, sha, save
import stage as s
import desk
import tube


def light_planes(sc,cut):
    window={"Pupil • side window","Glancing window","Opening","Cold glass","Reveal","Sill • grazing"}
    if cut==5:
        lights={o.name for o in sc.objects if o.type=="LIGHT"}
        pairs = [("table",{"Lamp"}), ("wick",{"Study • wick"}),
                 ("other",lights-{"Lamp","Study • wick"})]
        return [(key,[1741,1752,1845],lights-enabled) for key,enabled in pairs]+[("dark_tip",[1741,1795,1811,1845,1864,1876],{"Oil lamp • brass rim","Oil lamp • reflected reed","Oil lamp • high return"}),
                ("no_shadow",[1752,1845,1855],set()),("pinhole",[1845,1890],set())]
    lights={o.name for o in sc.objects if o.type=="LIGHT"}
    frames = [1945,1967,1973,1983,1997]
    return [("pinhole",[1945,1955,1967,1973,1983,1997],set()), ("inside",frames,window),
            ("window",frames,lights-window),("pigment",frames,lights)]


def main():
    name,cut=sys.argv[sys.argv.index("--")+1:]
    cut=int(cut)
    check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",name) and cut in (5,6),name)
    base=OUT/name
    sc=s.reset(1280,64)
    sc.frame_end=150 if cut==5 else 120
    move,card=(desk if cut==5 else tube).build(sc,False,cut)
    for mode,gs,disabled in light_planes(sc,cut):
        dest=base/mode
        dest.mkdir(exist_ok=False)
        for obj in sc.objects:
            if obj.type=="LIGHT":
                obj.hide_render=obj.name in disabled
        if cut==5:
            sc.objects["Brass leg • contact"].visible_shadow=mode!="no_shadow"
        if mode=="pigment":
            mesh=sc.objects["Sleeve • binding"].instance_collection.objects[0]
            samples = {*mesh.data.materials,*sc.objects["Ferrule"].data.materials}
            for obj in sc.objects:
                if obj.name.startswith(("Bench","Mortise","Saddle","Pin")) and obj.type=="MESH":
                    samples.update(obj.data.materials)
            for mat in samples:
                bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                out=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
                lit=s.node(mat,"Emission")
                base_color=bs.inputs["Base Color"]
                s.feed(mat,lit,"Color",base_color.links[0].from_socket if base_color.is_linked else base_color.default_value[:])
                s.feed(mat,out,"Surface",lit.outputs[0])
        sc.render.use_motion_blur=mode!="pinhole"
        for g in gs:
            f=g-START[cut-1]+1
            sc.frame_set(f)
            move(f)
            sc.camera.data.dof.use_dof=mode!="pinhole"
            bpy.context.view_layer.update()
            image=dest/f"{g}.png"
            data=card(sc,f)
            sc.render.filepath=str(image)
            bpy.ops.render.render(write_still=True)
            save(dest/f"{g}.json",dict(G=g,mode=mode,camera=data,disabled=sorted(disabled),raw=sha(image)))


if __name__=="__main__":
    main()
