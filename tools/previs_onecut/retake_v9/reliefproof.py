"""頂と東斜面の段差を起伏、法線、反射率に分けて撮影する。"""
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from clock9 import OUT, check, sha, save
import stage as s
import summit


def main():
    name, = sys.argv[sys.argv.index("--")+1:]
    check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",name),name)
    base = OUT/name/"diagnostic"
    base.mkdir(parents=True,exist_ok=False)
    sc = s.reset(1280,48,clean=False,shadow=True)
    move,card = summit.build(sc,False)
    mesh = sc.objects["Terminator • eastern ridge"].data
    original = mesh.materials[0]
    # 無地は法線テクスチャを外し、同じ日照を当てる。別の2枚は光源から独立。
    neutral,bs,_=s.pigment("Rock • neutral",(.387,.387,.387),rough=.93)
    s.feed(neutral,bs,"Specular IOR Level",.04)
    samples = {}
    for mode in ("clay","normal","albedo"):
        if mode=="clay":
            mat=neutral
        else:
            mat=original.copy()
            bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            out=next(n for n in mat.node_tree.nodes if n.type=="OUTPUT_MATERIAL")
            light=s.node(mat,"Emission")
            if mode=="normal":
                normal=s.node(mat,"NewGeometry").outputs["Normal"]
                half=s.vec(mat,"MULTIPLY",normal,(.5,)*3)
                raw=s.vec(mat,"ADD",half,(.5,)*3)
            else:
                raw=bs.inputs["Base Color"].links[0].from_socket
            s.feed(mat,light,"Color",raw)
            s.feed(mat,out,"Surface",light.outputs[0])
        mesh.materials[0]=mat
        for g in (2138,2280):
            f=g-2010
            sc.frame_set(f)
            move(f)
            bpy.context.view_layer.update()
            dest=base/f"{g}-{mode}.png"
            sc.render.filepath=str(dest)
            bpy.ops.render.render(write_still=True)
            samples[dest.name]=dict(G=g,mode=mode,camera=card(sc,f),raw=sha(dest))
    save(base/"exposure.json",samples)


if __name__=="__main__":
    main()
