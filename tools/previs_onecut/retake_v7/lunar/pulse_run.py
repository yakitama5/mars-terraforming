"""F97〜110の露光中の感度だけを変えるテイク。"""
import sys
import run
from retreat_run import FIRST,LAST


def main(take,spec,*checks):
    if not take.startswith('Retreat') or take=='Retreat01':
        raise ValueError(take)
    if spec=='changed':
        spec=f'{FIRST}..{LAST}'
    capture=run.launch04.work
    def branch(job,blend,folder,args):
        assert job=='stage'
        capture('pulse_stage',blend,folder,args)
    run.launch04.work=branch
    run.main(take,spec,*checks)


if __name__=='__main__':
    main(*sys.argv[1:])
