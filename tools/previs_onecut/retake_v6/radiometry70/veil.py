"""同じ上昇原板と同じ幕で旧版との差を確認。旧版は保管したライブラリと原本を使用。"""
from probe import *
from launch import process,bank,SRC
import importlib.util,shutil

def check(frames):
    more=np.load(take/'manifolds.npy',mmap_mode='r')
    cast=shutter.shoot
    def shoot(*args,**kwargs):
        return cast(*args,**dict(kwargs,threads=4))
    shutter.shoot=shoot
    results={}
    home=volume.HOME
    spec=importlib.util.spec_from_file_location('old_mantle',root/'old_mantle.py')
    previous=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(previous)
    latest=mantle.combine
    for tag in ('old','final'):
        volume.RESULT=root/tag
        volume.engine.cache_clear()
        if tag=='old':
            volume.HOME=root/'old'
            shutil.copyfile(root/'old.cpp',volume.HOME/'transport.cpp')
            mantle.combine=previous.combine
        else:
            volume.HOME=home
            mantle.combine=latest
        for f in frames:
            _,_,image,_,stats=process(None,None,f-cut.SHIFT,True,True,more)
            assert cv2.imwrite(str(root/tag/f'{f}.png'),image)
            if tag=='final':
                diff=cv2.absdiff(image,get(root/f'old/{f}.png'))
                v=np.load(bank(f)/f'{f:04}.npy')
                dark=diff[v<.05]
                results[f]=dict(mean=float(diff.mean()),max=int(diff.max()),covered=len(dark),covered_max=int(dark.max(initial=0)),mask=stats['foreground'])
                print(f,results[f],flush=True)
    tiles=[]
    for f in frames:
        tiles.append(np.hstack([cv2.resize(get(root/tag/f'{f}.png'),(240,135),interpolation=cv2.INTER_AREA)
                              for tag in ('old','final')]))
    assert cv2.imwrite(str(root/'final/curtain.png'),np.vstack(tiles))
    dump(root/'final/veil.json',results)

if __name__=='__main__':check(list(map(int,sys.argv[1:])))
