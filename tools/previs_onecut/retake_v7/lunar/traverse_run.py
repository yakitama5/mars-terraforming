"""別テイク専用。撮影票・起動手順・排他と露出条件は Landing01 に合わせる。"""
import run
import sys
# 起動側のシステムPythonではBlender用のNumPyを読み込まない。
FIRST,LAST = 180,343


def main(take,spec):
    if not take.startswith('Traverse'):
        raise ValueError(take)
    if spec=='changed':
        spec=f'{FIRST}..{LAST}'
    capture=run.launch04.work
    def branch(job,blend,folder,args):
        assert job=='stage'
        capture('traverse_stage',blend,folder,args)
    run.launch04.work=branch
    run.main(take,spec)


if __name__=='__main__':
    main(*sys.argv[1:])
