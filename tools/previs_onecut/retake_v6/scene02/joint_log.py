from board import DEST,read
import numpy as np,sys
d=read(DEST/sys.argv[1]/'grip.json')
for r in d:
    if r['frame']<686.75:continue
    print('%8.3f'%r['frame'],' '.join('%4d'%round(x*1000)for x in (*r['elbow_local'],*r['hand_local'])),round(r['elbow_deg'],1),round(r['wrist_from_rest_deg'],1),round(r['grip_mps'],2),round(r['hand_mps'],2),round(r['foot']['L'][1]*1000))
