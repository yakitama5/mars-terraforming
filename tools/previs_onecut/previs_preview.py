"""組立済み24fpsの演技を同一時刻の奇数コマで試写する。"""
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import scene1_v2 as first


def preview(scene, directory, frames):
    finale="AUR_glass_aft_flank_1" in scene.objects and "Gold visor" in scene.objects
    lunar="Lunar noon" in scene.objects
    night="S03_Full_Moon" in scene.objects
    workshop="Workshop_Root" in scene.objects
    launch="F1 port 0" in scene.objects
    first.setup_eevee(scene)
    if launch:
        for o in scene.objects:
            if o.type!="LIGHT":
                continue
            o.data.use_shadow=False
            o.data.specular_factor=0.
            o.data.volume_factor=.01
            # 前作の終端から補助光を連続させる。体積散乱の影響は噴射区間にも残す。
            if o.name.startswith("Pad_Sun_"):
                o.data.keyframe_insert("volume_factor",frame=1)
                o.data.volume_factor=.65
                o.data.keyframe_insert("volume_factor",frame=30)
            elif not o.name.startswith(("Water rim","Clamp fill")):
                o.data.volume_factor=.28
    if workshop:
        for name in ("Mat_WS_WindowGlass","Mat_S04_MaterializeOverlay"):
            bpy.data.materials[name].surface_render_method="BLENDED"
        for ob in scene.objects:
            if ob.type=="LIGHT" and ob.name.startswith("WS_"):
                ob.data.use_custom_distance=True
                ob.data.cutoff_distance=5.

    scene.render.resolution_x, scene.render.resolution_y = 854, 480
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    scene.render.image_settings.color_mode = "RGB"
    scene.eevee.taa_render_samples = 6
    scene.eevee.volumetric_tile_size = '4'
    # EEVEE の影用メモリは主光に集中。リンクされた補助灯は鏡面と霧への漏れを抑える。
    for obj in scene.objects:
        if lunar or launch or obj.type!="LIGHT" or obj.name in ("Sun_Mars","Savanna • warm sunlight"):
            continue
        obj.data.use_shadow=False
        obj.data.specular_factor=0.
        if obj.name.startswith("S03_Ocean_"):
            obj.data.specular_factor=.0024 if "MoonGlint" in obj.name else .18
            if "MoonGlint" in obj.name:
                obj.data.angle=.092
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
            gain=bsdf.inputs["Emission Strength"]
            gain.default_value=.48
            if night:
                gain.keyframe_insert("default_value",frame=1)
                gain.default_value=.035
                gain.keyframe_insert("default_value",frame=76)
            nt.links.new(bsdf.outputs[0],nt.nodes.get("Material Output").inputs["Surface"])
    scene.eevee.use_volume_custom_range=True
    ranges = [(1,92000.),(145,92000.),(200,2000.),(267,2000.),(308,100.),(636,100.)]
    if night:
        ranges=[(1,100.),(148,100.),(336,100.)]
        # 薄雲と光輪の透過を少数サンプルでも安定させる。
        for name in ("Mat_S03_Moon_Halo","Mat_S03_MoonCirrus"):
            mat=bpy.data.materials[name]
            mat.surface_render_method="BLENDED"
            mat.use_backface_culling=True
    scene.eevee.volumetric_start=.08
    scene.eevee.volumetric_samples=64
    scene.eevee.volumetric_sample_distribution=.64
    directory.mkdir(exist_ok=True)
    for f in frames:
        if night:
            scene.eevee.taa_render_samples=24 if f>=216 else 6
        for (a,x),(b,y) in zip(ranges,ranges[1:]):
            if a<=f<=b:
                scene.eevee.volumetric_end=x+(y-x)*(f-a)/(b-a)
        if workshop:
            scene.eevee.taa_render_samples=24 if f<62 or f>=332 else 12
            scene.eevee.volumetric_end=520.
        if 431<=f<=541 and not workshop:
            scene.eevee.volumetric_samples=128
            scene.eevee.volumetric_tile_size="2"
            scene.eevee.volumetric_end=32.
        else:
            scene.eevee.volumetric_samples=64
            scene.eevee.volumetric_tile_size="4"
        for obj in scene.objects:
            if obj.name.startswith("Under the mammoth • reflected"):
                obj.data.diffuse_factor=.34 if 431<=f<=541 else 1.
        if launch:
            scene.eevee.taa_render_samples=24 if f<=21 or f>189 else 12
            scene.eevee.volumetric_end=max(60.,430.-min(370.,max(0.,(f-51)*4.3)))
            scene.eevee.volumetric_samples=96 if f<127 else 128
            scene.eevee.volumetric_tile_size="4"
            scene.eevee.volumetric_sample_distribution=.23
        if lunar:
            scene.eevee.taa_render_samples=16 if f<56 or 83<=f<=113 else 12
            scene.eevee.volumetric_end=1.3
            scene.eevee.volumetric_samples=96
            scene.eevee.volumetric_sample_distribution=.25
            scene.eevee.volumetric_tile_size="2"
        if finale:
            scene.eevee.taa_render_samples=12 if f<28 else 24
        raw=directory.name.startswith("originals_")
        assert raw or f%2 or f==scene.frame_end
        dest = directory / (f"frame_{(f+1)//2:04d}.png" if f%2 else "end.png")
        if raw: dest=directory/f'original_{f:04d}.png'
        if dest.exists() and dest.read_bytes()[-8:-4]==b"IEND":
            continue
        print("RENDER",f,flush=True)
        first.render_still(scene, str(dest), f)


if __name__=="__main__":
    scene=bpy.context.scene
    folder,*frames=sys.argv[sys.argv.index("--")+1:]
    preview(scene,Path(bpy.data.filepath).parent/folder,
            list(map(int,frames)) or [*range(1,scene.frame_end+1,2),scene.frame_end])
