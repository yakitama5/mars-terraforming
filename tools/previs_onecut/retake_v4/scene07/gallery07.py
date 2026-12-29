"""固定倍率、追跡倍率、消灯、旧作の順に目視確認。"""
from inspect07 import *
from plan07 import EXTRA,CONTROL
def crop_at(point,w,h):
    x,z=point
    l=min(1280-w,max(0,x-w/2));t=min(720-h,max(0,z-h/2))
    return (l,t,l+w,t+h)
def pages(folder,group='main'):
    data={p['frame']:p for p in read(MOTION/'optical.json')['rows']}
    frames=sorted(MAIN+EXTRA)if group=='main'else list(range(1,561))
    def roll(label,title,keys,crop=None,cols=3,rows=4,size=(440,248),others=None):
        album(folder,label,title,list(keys),groups=(group,)if not others else others,w=size[0],h=size[1],cols=cols,rows=rows,crop=crop)
    roll('all','全景｜撮影時刻順、コマ番号はシーン内時刻',frames,cols=4,rows=5,size=(400,225))
    roll('old','支給v3と本画｜左 u = f+40、右 f',KEYS[1:],cols=2,rows=4,size=(650,366),others=('v3',group))
    roll('seam','06末尾→07冒頭｜同一照準を追う',range(1,17),crop=(394,166,914,508),size=(530,349),cols=3,rows=3)
    roll('reply','首の返しと照準点の遅れ｜等倍',range(16,46),crop=(284,50,997,579),cols=2,rows=3,size=(713,529))
    roll('belt','右腕から腰とホースへ｜主画の下端',range(1,17),crop=(388,452,832,720),size=(550,332))
    roll('grain','粒子の通常復帰｜地平と傷、f60から付加量ゼロ',range(45,66),crop=(408,191,905,507),size=(598,380),rows=3)
    roll('surface','金面の地平線と傷から計器へ｜固定窓、暖点と光条',range(66,124),crop=(396,213,925,588),size=(530,376),rows=3)
    roll('visor','固定環の縁・首と肩の接続｜金面から窓へ',range(123,165),crop=(301,0,1040,720),cols=2,rows=3,size=(600,585))
    roll('collar','顎・首の固定環・肩外面｜取付部の射線を別検査',range(137,146),crop=(446,499,847,720),size=(584,322))
    roll('hand','前腕と計器の遮蔽｜握りによる操作は加えない',range(144,175),crop=(448,302,1260,720),cols=2,size=(746,384))
    roll('name','銘板を残したまま機首へ遅れて追従',range(183,195),crop=(0,116,806,630),cols=2,rows=3,size=(705,450))
    roll('wing','外装と翼までの遠近、アンテナの流れ', [198,199,200,201,202,203,204,205,206,213,219,225,232,233,234,239,244,248,249,250,251,252,253,254],cols=2,size=(730,411))
    roll('nozzle','3口と白青の軸の入り｜画面左辺を固定',range(279,305),crop=(0,273,500,720),size=(504,450),rows=3)
    roll('tail','噴流の横断・後方トラス・色の分離', [308,314,316,317,318,319,320,321,322,323,324,325,326,329,340,350,351,352,357,371,380,389],crop=(0,296,480,720),size=(518,458),rows=3)
    roll('limb','右上の火星縁と背景の銀河｜接線・画面内の入り', [316,317,318,319,320,321,322,323,324,325,326,329,340,350,351,352,357,362,371,380,389],crop=(740,0,1280,490),size=(540,490),rows=3)
    roll('orbit','惑星の上下縁と後退、船体の縮小', [408,416,420,430,431,432,433,434,440,450,457,458,459,460,461,467],cols=2,size=(720,405))
    roll('letter','字形、基準線、出現速度｜同じ撮像窓', [f for f in frames if 457<=f<=533],crop=(315,223,965,460),cols=2,rows=5,size=(768,280))
    roll('black','題字と円盤を同時に黒へ｜明度補正なし',range(533,561),cols=4,rows=4)
    if group!='main':return
    roll('macro','別レンズ｜接触・計器・後方・主翼・噴流',MACRO,cols=2,rows=3,size=(758,426),others=('macro',))
    roll('sleeve','腰と前腕の重なりの奥行き｜斜め後方の記録',[0,16,45],cols=1,rows=3,size=(936,526),others=('side',))
    roll('film_control','同一Gでの粒子付加｜左から無粒子、通常、本線',[0,8,16,27,35,45,54,58,59,60,61,62,65,97,140],crop=(426,214,879,490),cols=3,size=(534,325),others=('grainfree','ordinary','main'))
    roll('layers','同じ傷の位置を追う｜月面、本線、機内',[70,83,93,97,108,115],cols=3,rows=3,size=(540,304),others=('moon','main','cabin'))
    roll('all_on','旧方式の省略と本線、逆順で全表示｜頭頂・顎・窓の縁',[93,97,108,115,116,120,121,122,135,136,140,152,153,154,159,160,161,166,168,190,194],cols=3,rows=4,size=(534,300),others=('legacy','main','reverse'))
    for mode in ['wake','mute','atmos','short','low','high','jet','noclamp']:
        ids=dict(CONTROL)[mode]
        roll('source_'+mode,'同じ画角・時刻での個別対照    '+mode,ids,cols=2,rows=4,size=(656,369),others=('main',mode))
if __name__=='__main__':pages(CACHE/sys.argv[1])

