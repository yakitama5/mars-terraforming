"""画の時計に合わせる音の役割。秒は素材位置と包絡、開始位置は全て同期表から取る。"""
def compose(g,a,play):
    b=[None]+[g(s,1) for s in range(1,8)]+[g.frames[7][-1]+1]
    def sec(x,y):return (y-x)/30
    def bed(src,at,end,label,offset,rate,gain,fi,fo,hp,lp,pan=0):
        play(src,at,label,offset,rate,sec(at,end),gain,fi,fo,hp,lp,pan)
    def hit(src,at,label,offset,rate,duration,gain,pan=0,lp=11000,hp=35):
        play(src,at,label,offset,rate,duration,gain,.001,min(.12,duration*.34),hp,lp,pan,True)
    # 1 星空から草へ。遠景ではジェットの高音を先に引く。
    bed('vent',b[1],b[2],'深宇宙の底鳴り',12,.96,-13,1.4,4,28,195)
    bed('jet',a.flyby,a.bridge,'イオン推進の残響',98,.74,-17,.58,6.8,120,2500,-.23)
    bed('jet',a.flyby,a.pan_peak,'船尾の近接通過',35,1.16,-14,.35,2.2,450,5800,-.32)
    bed('vent',a.pan_peak,b[2],'船影の後退',49,1.17,-18,.7,3,50,460,.2)
    bed('vent',a.bridge,a.macro,'星空から降りる気流',38,1.32,-19,3,4,75,2100)
    bed('grass',b[2],a.field,'上空の風',3,.74,-24,4,2,230,3100)
    bed('grass',a.field,a.calm,'草原を渡る風',3.13,.83,-18,2.4,5,155,7500)
    bed('grass',a.macro,a.strike,'穂先の擦れ',3.65,1.33,-22,.25,.07,660,9200,.28)
    bed('launch',a.macro,a.under,'迫る地響き',10,1.42,-9,1.67,.29,28,195)
    hit('crush',a.strike,'穂を踏み潰す',.988,.76,.75,-7,.08)
    hit('thud',a.strike,'前脚の衝撃',4.2,.62,.7,-3,0,1200,23)
    bed('vent',a.under,a.chase,'腹の下を抜ける風',17.9,2.54,-12,.16,.91,170,2200,.24)
    hit('snort',a.under,'近い鼻息',0,.53,.76,-10,-.37,3950)
    hit('trumpet',a.chase,'マンモスの咆哮',.48,.72,2.94,-11,.3,4300)
    hit('snort',a.chase,'咆哮の鼻鳴り',0,.39,.95,-17,.26,2100)
    for i,(at,foot) in enumerate(a.steps):
        if at==a.strike:continue
        fore=foot.startswith('fore')
        gain=(-8 if fore else -14)-min(i*.23,9)
        hit('thud',at,'マンモスの足音 '+foot,[4.21,10.59,18.97][i%3],(.75,.87,.79,.92)[i%4],.36,
            gain,.19 if foot.endswith('R') else -.1,1200,32)
        if fore:
            hit('crush',at,'足元の砂塵 '+foot,[.988,2.475,4.23][i%3],.9+.03*(i%4),.34,gain-10,.3,5700)
    for i,(at,actor,old) in enumerate(a.runners):
        hit('gravel',at,'走者の接地 '+actor,(1.25,1.75,2.34,8.64,13.03,20.48)[i%6],
            .91+.055*(i%5),.23,(-16 if actor=='B' else -22)-max(0,(at-a.release)*.23),
            dict(A=-.4,B=-.12,C=.38)[actor],6800)
    hit('swish',a.swing,'槍の振り抜き',.02,.64,.27,-10,-.45,11000,680)
    hit('swish',a.release,'槍の風切り',.02,1.31,.18,-5,.32,13500,1850)
    bed('grass',a.release,a.land,'飛翔の尾',3.24,1.8,-19,.03,.28,1250,6500,.5)
    hit('gravel',a.land,'槍先と土',13.03,.69,.45,-14,.6)
    hit('thud',a.land,'槍の着地',10.59,1.21,.24,-15,.58,1900)
    bed('vent',a.dusk,a.sea,'薄暮に鎮まる風',53,1.2,-23,.2,1.2,55,670)
    bed('room',a.calm,b[4],'夜の凪',38,1.1,-32,.85,3,85,1020)
    bed('surf',a.sea,a.ruler[0][0],'夜の寄せ波',8,.88,-15,1.45,3,90,6200)
    bed('surf',b[4],a.wire,'窓の向こうの波',12,.86,-25,1.7,4.5,155,1220)
    bed('room',b[4],a.built,'工房の室音',17,1,-26,1.7,2.3,75,6800)
    for i,(at,end) in enumerate(a.ruler[:2]):
        bed('graphite',at,end,'定規の滑り',.17,.74,-22,.05,.15,300,4250,.23)
        hit('ruler',end,'定規の止まり',.09,1+i*.15,.36,-20,.2,5300)
    bed('graphite',a.draw,a.lift_pencil,'鉛筆の一筆',.4,.84,-13,.01,.075,190,10500,-.15)
    hit('switch',a.draw,'芯の接触',0,.87,.12,-23,-.15,4500)
    hit('metal',a.wire,'骨組みの出現',.1,.49,1.2,-22,.08,4800)
    bed('jet',a.lift,a.built,'立ち上がる機体',18,.76,-18,.22,.32,120,3100)
    hit('metal',a.built,'起立の固定',.11,.32,1.26,-23,-.14,2800)
    bed('vent',a.built,a.water,'遠い射場の機械音',63,1.42,-20,.5,.58,68,1000)
    for i,at in enumerate(a.countdown):
        hit('beep',at,'発射準備信号 '+str(5-i),0,.31,.132,-18+i*.79,0,6200,350)
        if i<3:hit('metal',at,'外板と塔腕の作動',.1,[.39,.33,.48][i],.74,-25,.22*(-1)**i,2900)
    bed('hose',a.water,a.liftoff,'放水の噴射',.48,.9,-13,.37,.45,95,6700,-.16)
    bed('cascade',a.water,a.ignition,'水の打ち付け',2,.65,-16,.54,.19,70,2800,.17)
    bed('steam',a.countdown[3],a.smoke,'高圧の蒸気',21.46,.89,-16,.24,.76,1000,9700,.26)
    hit('thud',a.ignition,'点火衝撃',18.96,.53,.64,-6.75,0,2200,27)
    hit('crackle',a.ignition,'点火と燃焼',4.12,.69,3.58,-11,0,8300,70)
    bed('launch',a.ignition,a.cutoff,'ロケットの重低音',25,1.6,-7,.08,.018,24,480)
    bed('jet',a.liftoff,a.cutoff,'離床の轟音',31,.68,-9,2.45,.015,70,4600)
    bed('cascade',a.smoke,a.cutoff,'煙幕に包まれる噴流',4,.47,-4.4,.33,.014,90,5600)
    bed('mask',a.cutoff,a.light,'ヘルメットの呼吸',.2,1,-35,.26,1.6,180,2100)
    bed('vent',a.cutoff,a.cabin,'生命維持装置',24,1.5,-43,.7,1.95,100,880)
    hit('thud',a.impact,'竿が刺さる振動',10.59,.81,.42,-16,0,155,39)
    hit('beep',a.radio,'通信のロジャービープ',0,.42,.119,-27,0,3200,390)
    hit('radio',a.radio,'通信ノイズ',0,.94,.35,-33,0,3100,520)
    bed('room',a.light,a.window,'操縦席の空調',42,1.3,-27,.9,1.1,90,2500)
    hit('switch',a.cabin,'操縦席のスイッチ',0,.87,.17,-22,.33)
    hit('beep',a.cabin,'計器の応答',0,.57,.089,-31,.29)
    hit('switch',a.window,'計器の切替',0,1.23,.14,-24,-.26)
    bed('jet',a.outside,a.title,'船外エンジン',94,.93,-13,1.35,4.9,100,4450,.15)
    bed('jet',a.beacon,a.fade,'遠ざかる推進音',99,.82,-21,1.6,6.8,165,1900,-.27)
    bed('vent',a.follow,b[8],'火星を望む低い気流',44,.92,-15,2,sec(a.title,b[8]),36,420)
    bed('vent',a.title,b[8],'題字から暗転へ',16,.83,-28,.32,sec(a.fade,b[8]),40,170)
