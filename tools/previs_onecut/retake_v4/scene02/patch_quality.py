"""本番02の全枚検査。カメラの整数キーと1/8fの評価点は本番01と一致する。"""
from final_quality import *

if __name__=='__main__':
    take=OUT/'final02'
    qa=take/'qa'
    poses=read(take/'camera.json')['rows']
    save(qa/'motion_eval.json',dict(rail=track(take,poses),cast=launch(take,poses),reference=digest(take/'camera.json')))
    by_frame={r['frame']:r for r in poses}
    verify_match(take,OUT/'shared06')
    actors(take,by_frame)
    shaft(take,by_frame)
    picture(take)
    overview(take)
    timed(take)
