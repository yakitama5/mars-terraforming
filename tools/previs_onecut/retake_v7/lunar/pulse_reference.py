"""露光を変える前の同じカメラで、飛砂のみを隠した比較用の原画を撮る。"""
import run

CONTROL='RetreatControl01'
FRAMES=(98,100,102,105,108)


def main():
    capture=run.launch04.work
    def branch(job,blend,folder,args):
        assert job=='stage'
        capture('retreat_stage',blend,folder,args)
    run.launch04.work=branch
    spec=','.join(map(str,FRAMES))
    run.main(CONTROL,spec,'nodust:'+spec)


if __name__=='__main__':
    main()
