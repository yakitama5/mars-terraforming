# Dear Mars OP v6　実写から決める動きと撮影の比較

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

2026-12-26。主題は、力を伝える手、線を引く手、月面に残す手応え。ここにある試案は制作時に検証する。実装の採用値、独立判定、監督の採否は各記録で確認する。[原典の適用と比較計画](nanolize.md) ／ [絵コンテ v5](../../../../docs/opening-previs/storyboard-v5/README.md) ／ [v5 設計](../../retake_v5/design.md)

効果音入り v5（V5 `Dear_Mars_720p30_mb_v5_sfx.mp4`） を ffprobe で照合。1280×720、30fps、映像3,116枚、映像・音声とも103.866667秒。[幅240pxの観察用一覧](../../assets/v6_retake_assets/reference/v5.jpg) は左から右、上から下へ次の通し原画 G（1始まり、復号番号 G−1）。v6 の時計へは離手・接紙・初動・接砂のイベントで写す。

~~~text
811   895   901   957   993  1020
1038 1044  1046  1048  1051  1063
1500 1540  1575  1615  1654  1670
1690 1716  1730  1808  1980  2077
2085 2105  2130  2172  2230  2289
2294 2333  2360  2408  2477  2544
~~~

映像は各配信元の公開映像を一時的に無音で復号し、抽出したコマを目視。以下の秒数はファイル冒頭からのおよその位置。第三者の画像・動画・音声・モーションを納品物に取り込まず、人物の容姿も再現しない。計測できた値と演出上の仮値を分けた。

## 2　柄を支え、体を先に出す

- [Sdcsabac 撮影、Branko Paukovic, javelin throw](https://commons.wikimedia.org/wiki/File:Branko_Paukovic,_javelin_throw.webm)（CC BY-SA 4.0）。2.1秒のうち先頭2秒を10枚/秒で目視。0.3〜0.6秒には投げ腕を後ろへ残して足が先行、0.6〜0.8秒に前脚を大きく出し、伸びた前腕と柄が肩から後ろへ長い斜線になる。0.8〜1.0秒で胸と腕が追い越し、1.1〜1.6秒に上体が折れ、足が入れ替わり背後の脚が浮く。動体ぶれがあるので指順と離手の厳密な時刻はこの映像からは読めない。
- [World Athletics・London 2017 男子決勝](https://worldathletics.org/download/download?filename=8540e126-0766-428e-8a04-fcedbf63b167.pdf&urlslug=Men%27s+javelin+throw+-+2017+IAAF+World+Championships+Biomechanical+report) の動作定義と表5・6。13人の最後の右→左接地は右投げ換算147〜280ms、左→離手107〜147ms。Vetter はその前の左→右から400、220、133ms。離手時の体幹、上腕、前腕は水平基準で54.4、45.5、60.1度。関節の内角とは異なる。競技用投射角は追跡中の獲物への投射には使わない。
- [Athletics Ireland・Practice 1〜2](https://www.athleticsireland.ie/wp-content/uploads/2006/12/Javelin%20in%20the%20Junior%20Cycle.pdf)、[Scottish Athletics・引き手の位置](https://www.scottishathletics.org.uk/wp-content/uploads/2014/04/KEY-ELEMENTS-OF-JAVELIN-THROWING.pdf)、[上から引く動作](https://www.everythingtrackandfield.com/progressive-steps-to-teaching-the-javelin-throw/)。柄は掌の長手に斜めに置き、掌は上、少し内側、小指側が高い。親指を対向させて示指または中指と押さえ、残る指が円筒を包む。後ろへ引く間は前腕の回外を保ち、肘が先に出て伸展し、離手後に回内。上腕の回旋と前腕のねじりを別にし、手根だけで180度反転させない。

**30fpsの試案**　離手を R として、R−23 左接地、−11 右、−4 左で支持、−3〜−2 高い肘が手首に先行、−1〜0 指腹から柄が抜け、+1〜+6 腕を振り抜く。腰→胸→肩→肘→手の順。地面に対する支持足、肩に対する肘・手首の前後差、柄に対する各指腹の距離と柄長方向の滑り、掌法線と上・体内方向の内積を1/8コマ刻みで記録。離手前に親指と反対側の指が両方とも離れていないか、R+2 に再接触がないかを掌側・真横・本番で確認。G957〜993 は髪と握りが重なるので肩と手のシルエットを分ける。G1044〜1051 は槍の重心速度を離手の左右で照合し、軌道変更が次章の着地に及ぶか再測定。

**モーション候補**　[AthletePose3D 論文 §4](https://openaccess.thecvf.com/content/CVPR2025W/CVSPORTS/papers/Yeung_AthletePose3D_A_Benchmark_Dataset_for_3D_Human_Pose_Estimation_and_CVPRW_2025_paper.pdf) にやり投げあり。[配布条件](https://github.com/calvinyeungck/AthletePose3D/blob/main/license/README.md)が非商用科学研究に限定しており本制作には使わない。[CMU Graphics Lab](https://mocap.cs.cmu.edu/) は幅広い利用を認めるが、この投法・指の接触まで一致する収録は未確認。[SFU](https://mocap.cs.sfu.ca/) は研究向け。いずれも取得せず既存リグに動作の位相を設計する。

## 4　考えてから一本の線を引く

| 参照した実写 | 観察と適用 |
|---|---|
| [Vanessa Fuentes・定規と鉛筆](https://www.pexels.com/video/a-woman-drawing-on-paper-using-a-ruler-6065000/) 1秒間隔 | 0〜2秒で左指を広げ定規を押さえ、3〜5秒で右手が奥から手前へ。頭の位置は安定。6〜7秒は筆を退け、左を緩めて定規をずらし、顎と肩が戻る。8〜11秒は再固定して次の線。支持→描線→離紙→定規の解放を分ける。 |
| [Ron Lach・コンパス](https://www.pexels.com/video/an-architect-drawing-a-design-using-a-compass-9617516/) 2秒間隔 | 13〜19秒で親指と示指が支点を調整。21〜23秒に頭が紙の上へ入り、29〜39秒には非利き手が紙に開く。指の小さな操作のたびに首を同期させない。 |
| [Ron Lach・図面の確認](https://www.pexels.com/video/a-man-looking-at-the-blueprints-9617518/) 3秒間隔 | 1〜10秒に手を伸ばして紙を開き、28〜35秒は視線を横へ移し、上腕を上げて紙を取り替える。肘の曲げ伸ばしで袖の皺と張りが変わる。顎と手の直接接触はこの実写にはなく、そこはG1500〜1540の原板を基準にする。 |

[Lacquaniti ほか、1987](https://www.jneurosci.org/content/jneuro/7/3/819.full.pdf) の腕と手の運動計測では、軌跡が大きいほど肩・肘の寄与が増し、遠位関節との位相差は一定でない。[既存動作の測定](../../retake_v4/scene04/final_gestures.md) は F270〜307.5 に158.204mmの線。全長を固定手首で引くと届かない。短い合わせは前腕の接地を2mm以内の移動に保ち指先と手首を使う試案。長線は前腕の支持を失わずに滑らせ、手首と指で始終端を合わせる。長さを維持するなら平均約127mm/s。

顎の荷重を受ける指の位置を頭部座標で追い、指をほどく前に僅かに頭を起こす。視線の移動から首、肩へ各2〜4コマ遅らせる比較。袖口と肘の上下で断面を取り、縫い目の連続性、布の反転、前腕露出を調べる。左の指腹は離紙まで定規の異なる2点以上に残し、描線中の定規は紙座標で固定。筆先の高さ、線端とのずれ、鉛筆と各指の隙間を1/8コマ、接触変化時は1/32コマ刻みで測る。定規と筆先の順序は手元の拡大と俯瞰の双方で確認する。

## 5　点火から機体が動き始めるまで

[NASA Kennedy Space Center・Apollo 11 Historical Footage、Cut 2](https://commons.wikimedia.org/wiki/File:Video_-_Apollo_11_Historical_Footage_(KSC-19940705-MH-NAS01-0001-Apollo_11_25th_Historical_Footage_and_Broll-B_0905).webm) の39分26秒版。11分35秒から3秒間隔で48枚を目視。11:42〜11:57 は暗い中央を残して側方に橙黄の外炎が膨らみ、下から白い蒸気。12:00〜12:06 は機体横に煤色の煙。12:09〜12:22 は接続部から白い噴出と腕の退避。12:54〜13:18 は低い位置から左に白い水、暗い機体下端、橙色の照り返し、離昇とともに白熱部が広がる。13:27〜13:49 は上方から腕が退き、胴体に沿う白い粒と噴煙が見える。複数視点・スローの編集素材。時刻差から実速度は算出しない。

[NASA SP-4029 実績表](https://www.nasa.gov/wp-content/uploads/static/history/SP-4029/Apollo_11i_Timeline.htm) の GET は起動命令−8.9秒、中央5番点火−6.4秒、全基推力確認−1.6秒、固定腕解放・初動+0.30秒、アンビリカル離脱+0.63秒（1.07g）、塔回避のヨー+1.7〜9.7秒。点火と初動は6.7秒差。v5 G2077→2085の8コマは演出上の圧縮。カウントと実時間を混同せず、演出時計を別記する。

[AS-506 Mission Operation Report 表3](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/A11_MissionOpReport.pdf#page=27) の計画点火重量は6,374,505＋109,565lbで約2.94×10⁶kg。[Press Kit p.30](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_PressKit.pdf#page=30) の推力760万lbfは約33.8MN。概算推力重量比1.17、正味上向き約1.69m/s²。初期の1.07gから重力を引いた約0.69m/s²と区別する。地球自転を含む慣性系速度を発射台に対する上昇速度へ入れない。

試案は初動から t 秒の正味加速度を (0, 0) → (0.33, 0.686) → (0.70, 1.75) で線形補間し、以後は 1.75＋0.05(t−0.7) m/s²。燃料消費による緩増を含めた近似で最初の4秒だけを対象とする。刻み0.0001秒で積分した台に対する上昇量は1、2、3、3.7、4秒時に0.37、2.36、6.15、9.92、11.81m。実測軌跡ではない。ノズルと固定塔の世界距離、画面相対速度、カメラの上昇を別に測る。散水の起点は台、炎はノズル内、放出済みの煙は空間に置く。G2172の真下に近い構図は移動カメラの寄与を先に検討。根元の暗部が抜ける前に画面を一様な白へ飛ばさない。

## 6　影を受ける細砂

[Dubai の細砂](https://commons.wikimedia.org/wiki/File:Fine_sand.jpg) は掌の縁で粒が疎になり、山の中央では点が連続面として読める。含水率は不明。乾いた細砂の見え方の参考に限定する。[Ypiyush22 の海砂接写](https://commons.wikimedia.org/wiki/File:Closeup_of_sand.jpg) は粗粒・貝片・強い光沢の比較用。[NASA AS11-40-5878](https://eol.jsc.nasa.gov/SearchPhotos/photo.pl?frame=5878&mission=AS11&roll=40) では中央右の足跡に平行な溝と片側の硬い影、外周には崩れと不規則な小塊があり、その間の面は静か。いずれも写真を目視した。地球の砂の色、丸み、濡れた反射を月には持ち込まない。

[NASA NTRS・The Lunar Regolith、Grain Sizes](https://ntrs.nasa.gov/api/citations/20090026015/downloads/20090026015.pdf#page=5) は試料の平均粒径の多くが45〜100µm。v5 接写約0.34mm/pxでは約0.13〜0.29px。単粒の黒点を増やさず、細粒を粗さ・微細法線、疎な凝集塊だけを形状にする。[v5全域の凝集塊](../../assets/v5_retake_assets/scene06/bed02/geometry.json)の直径中央値0.565mmと単粒径は比較対象が異なる。固定座標で近景の塊密度を半減する比較から始める。竿接触前後で影の鋭さ、無地の面の輝度分散、飛砂あり・なしの差を測る。竿先と変位後の地面、月重力1.62m/s²の着地点を再照合。固定地表点、竿、靴の投影を分けて測り、空気中のような漂いを加えない。

この調査は設計と公開映像・前作の部分観察まで。外部サービスへの素材送信、Blender起動、v6の撮影、全編再生、実装・音響の合否判定は含まない。
