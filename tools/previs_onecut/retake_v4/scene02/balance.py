"""照明のみを切り替える。同じコマでも別名保存し、順序と再起動を独立に測る。"""
import sys,re
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
if '--' not in sys.argv:
    from run import run
    name,keys=sys.argv[1:3]
    assert re.fullmatch('[a-z0-9]+_[a-z0-9]+',name)
    assert all(-1<int(n)<757 for n in keys.split(','))
    cache='stage' if name.split('_')[0] in ('old','flat','stable','group','fix','proof','chosen') else 'unlinked'
    run('scene02','rebuild/'+name,Path(__file__).resolve(),cache)
else:
    from unlink import *
    import shoot
    folder=Path(sys.argv[sys.argv.index('--')+1])
    mode=folder.name.split('_')[0]
    def setup(sc):
        if mode not in ('old','flat','stable','group','fix','proof','chosen'):
            check_links(sc)
        if mode=='base':
            for o in sc.objects:
                if o.type=='LIGHT' and o.name not in ('Savanna • warm sunlight','Dusty ground bounce'):
                    o.data.animation_data_clear()
                    o.data.energy=0.
        elif mode in ('flat','stable','group'):
            sc.cycles.use_light_tree=False
            if mode!='flat':sc.render.use_persistent_data=False
        elif mode not in ('old','all'):
            import relight
            relight.configure(sc,mode)
        if mode in ('base','all','old','flat','proof','stable','group','notree','fixed','nocache','solo','two','uncull','stbase'):
            vl=bpy.context.view_layer
            vl.cycles.denoising_store_passes=True
            vl.use_pass_object_index=True
            objects={i:o.name for i,o in enumerate(sorted(sc.objects,key=lambda o:o.name),1)}
            for i,name in objects.items():sc.objects[name].pass_index=i
            save(folder/'indices.json',objects)
            if mode in ('proof','group'):
                import relight
                relight.groups(sc,vl)
    def record(sc,path,label):
        save(path.with_suffix('.'+label+'.json'),dict(cache=sc.render.use_persistent_data,tree=sc.cycles.use_light_tree,
            seed=sc.cycles.seed,frame=sc.frame_current,world=sc.world.name,
            visible=sorted(o.name for o in sc.objects if not o.hide_render),levels=inspect_lights(sc)))
    def before(sc,path):
        record(sc,path,'before')
    def after(sc,path):
        record(sc,path,'after')
        if mode in ('base','all','old','flat','proof','stable','group','notree','fixed','nocache','solo','two','uncull','stbase'):
            ims=sc.render.image_settings
            ims.media_type='MULTI_LAYER_IMAGE'
            ims.file_format='OPEN_EXR_MULTILAYER'
            ims.color_depth='32'
            ims.exr_codec='NONE'
            bpy.data.images['Render Result'].save_render(str(path.with_suffix('.exr')),scene=sc)
            ims.media_type='IMAGE'
            ims.file_format='PNG'
            ims.color_mode,ims.color_depth='RGB','8'
            ims.compression=15
    shoot.main(folder,sys.modules[__name__])
