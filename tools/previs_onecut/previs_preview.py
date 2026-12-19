"""組立済み24fpsの演技を同一時刻の奇数コマで試写する。"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scene1_v2 as first


def preview(scene, directory, frames):
    first.setup_eevee(scene)
    scene.render.resolution_x, scene.render.resolution_y = 854, 480
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    scene.render.image_settings.color_mode = "RGB"
    scene.eevee.taa_render_samples = 6
    scene.eevee.volumetric_tile_size = '4'
    # EEVEE の影用メモリは主光に集中。リンクされた補助灯は鏡面と霧への漏れを抑える。
    for obj in scene.objects:
        if obj.type!="LIGHT" or obj.name in ("Sun_Mars","Savanna • warm sunlight"):
            continue
        obj.data.use_shadow=False
        obj.data.specular_factor=0.
        obj.data.volume_factor=.01
    for obj in scene.objects:
        if obj.name.startswith("Savanna • warm sunlight"):
            obj.data.specular_factor=.24
            obj.data.volume_factor=.28
    for mat in bpy.data.materials:
        nt=mat.node_tree
        if nt and any(getattr(n,"attribute_name",None)=="leaf_growth" for n in nt.nodes):
            bsdf=first.principled(mat)
            bsdf.inputs["Roughness"].default_value=.86
            bsdf.inputs["Specular IOR Level"].default_value=.05
            bsdf.inputs["Sheen Weight"].default_value=.04
            nt.links.new(bsdf.inputs["Base Color"].links[0].from_socket,bsdf.inputs["Emission Color"])
            for link in list(bsdf.inputs["Emission Strength"].links):
                nt.links.remove(link)
            bsdf.inputs["Emission Strength"].default_value=.48
            nt.links.new(bsdf.outputs[0],nt.nodes.get("Material Output").inputs["Surface"])
    scene.eevee.use_volume_custom_range=True
    ranges = [(1,92000.),(145,92000.),(200,2000.),(267,2000.),(308,100.),(636,100.)]
    scene.eevee.volumetric_start=.08
    scene.eevee.volumetric_samples=64
    scene.eevee.volumetric_sample_distribution=.64
    directory.mkdir(exist_ok=True)
    for f in frames:
        for (a,x),(b,y) in zip(ranges,ranges[1:]):
            if a<=f<=b:
                scene.eevee.volumetric_end=x+(y-x)*(f-a)/(b-a)
        if 431<=f<=541:
            scene.eevee.volumetric_samples=128
            scene.eevee.volumetric_tile_size="2"
            scene.eevee.volumetric_end=32.
        else:
            scene.eevee.volumetric_samples=64
            scene.eevee.volumetric_tile_size="4"
        for obj in scene.objects:
            if obj.name.startswith("Under the mammoth • reflected"):
                obj.data.diffuse_factor=.34 if 431<=f<=541 else 1.
        assert f%2 or f==scene.frame_end
        dest = directory / (f"frame_{(f+1)//2:04d}.png" if f%2 else "end.png")
        if dest.exists() and dest.read_bytes()[-8:-4]==b"IEND":
            continue
        print("RENDER",f,flush=True)
        first.render_still(scene, str(dest), f)


if __name__=="__main__":
    scene=bpy.context.scene
    folder,*frames=sys.argv[sys.argv.index("--")+1:]
    preview(scene,Path(bpy.data.filepath).parent/folder,
            list(map(int,frames)) or [*range(1,scene.frame_end+1,2),scene.frame_end])
