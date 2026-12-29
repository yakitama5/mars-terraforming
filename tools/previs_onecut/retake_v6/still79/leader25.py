"""旧テイクの検査とメタデータを残し、今回の変更箇所だけを追加。"""
from pathlib import Path
base=Path(__file__).resolve().parents[1]
previous=base/'still67/leader25.py'
script=previous.read_text()


def replace(anchor,new):
    global script
    assert script.count(anchor)==1,anchor
    script=script.replace(anchor,new)


replace("        compare_pose.install(shot)","""        from opposition77 import thumb
        thumb.position()
        compare_pose.install(shot)""")
replace("        rulerload.install(shot)","""        rulerload.install(shot)
        from fingers76 import grip
        from thenar75 import tissue
        grip.install(shot)
        tissue.install(shot)""")
replace("        from portrait66 import pigment66\n        pigment66.install(shot)","""        from eyebrow78 import brow
        brow.install(shot)
        sources.extend(root/name for name in ('thenar75/tissue.py','fingers76/grip.py','opposition77/thumb.py',
                                             'eyebrow78/brow.py','still79/run.py','still79/leader25.py'))""")
replace("root/'portrait66'):continue","root/'portrait66',root/'thenar75',root/'fingers76',root/'opposition77',root/'eyebrow78',root/'still79'):continue")
replace("else p.name)","else 'still79_'+p.name if p.parent==root/'still79' else p.name)")
exec(compile(script,str(previous),'exec'),dict(__file__=str(previous),__name__='__main__'))
