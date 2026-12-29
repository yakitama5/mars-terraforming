"""審査用ファイルは使わず、既存v4と通し番号の対応表を用いて操作の単体テストを行う。"""
from room import *


def demo():
    folder=VAULT/'baseline/ui'
    folder.mkdir(exist_ok=True,parents=True)
    frames=list(records())
    def im(g):
        r=frames[g-1]
        return picture(previous(r['scene'],round(r['old_frame'])))
    sounds=[dict(id='test',g=i+1,end=i+30,scene=chapter(i+1),name='試験',volume=-10,band=[None,1800]) for i in OFFSETS[:-1]]
    program_data=program(im,frames,sounds,{k:os.path.relpath(ORIGINAL,folder)for k in ['sfx','silent','old','pair']})
    program_data['notes'][1]['thumb']=jpeg(picture(VAULT/'scene02/gate04/frames/0541.png'),248,87)
    program_data['scenes'][1]['thumb']=jpeg(picture(VAULT/'scene02/gate04/frames/0598.png'),248,87)
    template(program_data,folder/'test.html')
    print(folder)


if __name__=='__main__':demo()
