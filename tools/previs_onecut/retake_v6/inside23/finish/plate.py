"""本編カメラと1234の設定は元の plate.main に任せる。"""
import runpy,sys
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parents[1]
host=runpy.run_path(str(here/'plate.py'),run_name='inside23')
import extension_cuff_fix,grip,recoil,burnish
c=host['c']
def prepare(folder):
    original=extension_cuff_fix.settle
    def finish(body):
        info=original(body)
        # メッシュの単独検査と同じ時刻で、親子行列と形状キーを評価してから基準姿勢を読む。
        # 拡張を取り付けただけでは古い matrix_world が残り、手元を誤った原点で回してしまう。
        sc=c.bpy.context.scene
        frame,sub=sc.frame_current,sc.frame_subframe
        t=recoil.source(639.)
        sc.frame_set(int(t),subframe=t%1)
        c.bpy.context.view_layer.update()
        arm,staff,right,wood=list(grip.actors(sc))[1]
        assert body==right
        info['inside']=recoil.install(arm,staff,body,wood)
        assert info['inside']['count']==77649,info['inside']
        info['finish']=burnish.install(staff,body,wood)
        sc.frame_set(frame,subframe=sub)
        c.bpy.context.view_layer.update()
        c.write(folder/'inside.json',info)
        return info
    extension_cuff_fix.settle=finish
    for file in ('run.py','plate.py','polish.py','reverse_hold.py','recoil.py','burnish.py','finish/plate.py'):
        path=here/file
        target=folder/('inside_'+file.replace('/','_'))
        if target.exists():assert c.digest(path)==c.digest(target)
        else:c.shutil.copyfile(path,target)

if __name__=='__main__':
    path,selection,mode,stages=sys.argv[sys.argv.index('--')+1:][:4]
    prepare(Path(path))
    host['plate'].main(Path(path),selection,mode,stages)
