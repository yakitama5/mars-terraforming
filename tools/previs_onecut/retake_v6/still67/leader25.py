"""撮影時のみ改修を組み込み、図面、灯具、顔、指の実体の署名を各原画に残す。"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parents[1]/'opal43'
root=here.parent
studio=root/'scene04/studio.py'
drawing=root/'drawing25'
bench=root/'bench29'
arrow=root/'arrow34'
sys.path[:0]=[str(d)for d in (root,here,arrow,bench,drawing)]
assert hashlib.sha256(studio.read_bytes()).hexdigest()=='523662356bca0900dfb5913bbbec413def06b9f58ff9b6ff92d419cb1e74833b'
script=studio.read_text()
def inject(anchor,text):
    global script
    assert script.count(anchor)==1
    script=script.replace(anchor,anchor+text)
inject('        dimension.install(sc)','''
        import leader34, instruments25, finish29, emerald
        from knuckle40 import fingers
        from portrait41 import head
        leader34.install(shot)
        instruments25.install(shot)
        finish29.install(shot)
        fingers.install(shot)
        from palm56 import hand
        hand.install(shot)
        from thought64 import gesture
        from pressure65 import load as rulerload
        from still67 import compare_pose
        compare_pose.install(shot)
        rulerload.install(shot)
        head.install(shot)
        emerald.install(shot)
        from cornea57 import optics
        from glass58 import links
        optics.install(shot)
        from portrait66 import pigment66
        pigment66.install(shot)
        links.install(shot)
        from still67 import reading
        reading.isolate(shot)
        sources.extend(root/name for name in ('thought64/gesture.py','pressure65/load.py','portrait66/pigment66.py',
                                              'still67/compare_pose.py','still67/leader25.py','still67/ruleview.py','still67/reading.py','still67/run.py'))
        sources.extend(root/name for name in ('palm56/hand.py','cornea57/optics.py','glass58/links.py'))
        sources.extend(drawing/name for name in ('instruments25.py','graduations.py','graduations.png','run.py'))
        sources.append(bench/'finish29.py')
        sources.append(arrow/'leader34.py')
        sources.extend(here/name for name in ('emerald.py','leader25.py','run.py'))
        sources.extend(root/name for name in ('knuckle40/fingers.py','portrait41/head.py'))
        sources.append(BASE/'assets/textures_v4/tex_saturn_v_blueprint_clean.png')''')
inject("                row['graphite']=current(shot,k)","""
                if row['room'][1] and row['room'][2]:
                    row['knuckle40']=fingers.measure(shot)
                    if getattr(shot,'pose_comparison',None):
                        row['thought64']=shot.pose_comparison
                else:
                    row['outside40']=dict(actor=row['room'][1],props=row['room'][2])""")
inject("                    from occupied import export","\n                    fingers.include_in_matte()")
script=script.replace('if p.parent!=HERE:continue',"if p.parent not in (HERE,drawing,bench,here,arrow,root/'knuckle40',root/'portrait41',root/'cornea57',root/'palm56',root/'glass58',root/'still67',root/'thought64',root/'pressure65',root/'portrait66'):continue")
script=script.replace('target=code/p.name',"target=code/('drawing25_run.py' if p==drawing/'run.py' else 'glass58_'+p.name if p.parent==root/'glass58' else 'still67_'+p.name if p.parent==root/'still67' else p.name)")
script=script.replace("'cuff','scribe','bench'", "'rail67','press67','cuff','scribe','bench'")
inject("    c=sc.camera=shot.cuff_cam","\n    if group in ('rail67','press67'):\n        from still67 import ruleview\n        return ruleview.inspect(shot,group)")
scope=dict(__file__=str(studio),__name__='__main__',drawing=drawing,bench=bench,here=here,arrow=arrow,root=root)
exec(compile(script,str(studio),'exec'),scope)
