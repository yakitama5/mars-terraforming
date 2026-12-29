# Scene 4　試写01

[試写映像](../../assets/v4_retake_assets/scene04/preview01/scene04_480p30_preview01.mp4) ・ [Scene 3からの30枚](../../assets/v4_retake_assets/scene04/preview01/qa/edge.mp4) ・ [検査台帳](../../assets/v4_retake_assets/scene04/preview01/qa/validation.json) ・ [拡大対照261枚](../../assets/v4_retake_assets/scene04/preview01/qa/sheets/) ・ [設計](design.md) ・ [静止01c](still01.md) ・ [手の原計測](gestures.md)

試写は全636枚、F1〜636＝G1417〜2052、30fpsで21.2秒。全編の47.2秒から68.4秒直前。F0はG1416の検査用で収録しない。以降のファイル名は `tools/previs_onecut/assets/v4_retake_assets/scene04/preview01/qa/` を基準にする。

## 入口と出口

- [入口](../../assets/v4_retake_assets/scene04/preview01/qa/entry.png) と [出口](../../assets/v4_retake_assets/scene04/preview01/qa/exit.png) は前後15fにわたる1/8f間隔、各241時刻。両端の実FCurve10系列の左右ハンドルから傾きを再計算した。速度・角速度・レンズ・両軸画角・合焦・絞り・露出の左右差0。入口は前作試写01と本番01で同じ実ハンドル。出口は別時計へ移したカメラと比較した。各241時刻のカメラ行列、時刻、両軸画角、投影、焦点、露出、中央露光幅が基準と一致。実撮影637時刻と720p測定で投影行列最大差9.54×10⁻⁷、画角差は横0、縦3.18×10⁻⁸rad。縦センサー長はピクセル比の単精度丸めで最大9.65×10⁻⁷mm差。実機ログ、poses.json、continuity.json、静止の survey01/controls.json と shift.json を参照。
- ±15fの並進速度最小は入口2.19245・出口0.33616m/s、角速度最小0.01211・0.32453rad/s。隣接速度内積最小4.8075・0.11327、全尺最小速度0.01774m/s。両境界の中央露光各4097点で補正前後の投影差最大0.0130・0.0588px（720p換算）。出口には加速度253.1m/s²、100超が0.895msの山が残る。露光中の最低速度0.491m/s。加速度の連続性は保証しない。entry_exposure.png、exit_exposure.png、full.png、window.png、paper.png は静止の同じ実軌道。F636後は転写検査の範囲だけ。
- [共通露光](../../assets/v4_retake_assets/scene04/preview01/qa/equal.png) はS3試写01 F300とS4試写01 F0。海、雲、月、粒子の時計・カメラは同一。RGB平均絶対差0.00829/255、最大1。境界映像はS3 F286〜300＋S4 F1〜15で、元の復号YUVと全30枚のMD5が一致。全枚固有、連続PTS、同一の色タグと画素比。接続の隣接輝度絶対差平均は原画3.450・復号3.525。edge.json、edge_{frames,decoded}_*.png を参照。

## 視覚と動作

### CUT14　海から設計者へ

[月光帯](../../assets/v4_retake_assets/scene04/preview01/qa/lunar_entry.png) は月軸の左右22px、水平線下24〜124pxを出力寸法に換算。F0→1の原画154.41→156.96、復号は前作末尾152.61→155.08。室内灯の入るF16→17で原画172.09→171.43、通常光路へ戻るF56→57で110.60→110.36。最大隣接変化はF34→35の5.56階調。窓台、柱、卓上灯が入っても冒頭に反射の暗化なし。F115では左の顎支持の奥に机へ休めた右の指と鉛筆が分かれた。reflection.json と sheets/{window,column,lamp,jaw,desk}_*。

### CUT15　顎から定規、つまみから三指へ

[顔と机](../../assets/v4_retake_assets/scene04/preview01/qa/expression.mp4) ・ [固定倍率の持替え](../../assets/v4_retake_assets/scene04/preview01/qa/pencil.mp4) ・ [角加速度](../../assets/v4_retake_assets/scene04/preview01/qa/regrip.png)。拡大動画は左原画・右復号、等速。F87〜235は固定範囲と左右の指を追った拡大の両方を作成。切出し中心の不足時刻だけ投影中心を線形補間した。画像の補間なし。F164の眼周辺9×7pxで輝度最大135.05→134.90。視線を落とし、顎から離れた左手が定規へ向かう途中で反射の点滅は認めなかった。

- 承認済みの6401時刻の接触・角度検査をSHAで照合。撮影中181時刻の変形後の肌・鉛筆・定規の照合最大差0.000382mm。全節の回転制限までの余裕は最低0.717°（右中指基節F376.40625）。机や指の変形後形状、袖の内側で隠れた縫合の重複は静止の報告を参照。標本間の全時刻や皮膚圧は保証しない。
- F189〜204の右手首はF196の角加速度338.08rad/s²、F196.28125の角速度2.960rad/sが最大。F196の露光幅内の積分回転量1.88°。母指末節XはF196→197で9.068→2.400°、投影中心は右0.71・上1.70px。F196の軸表面との間隔は示指0.194・母指0.348・中指1.568mm、中指はF197に0.38mmまで近づく。軸が回る速さは目立つが、指先と鉛筆の離脱や逆向きの飛びは見られない。F191〜381は左手と定規の間隔0.386〜0.414mm。hands.json、sheets/{eye,left,right,contact}_*、[元データ](../../assets/v4_retake_assets/scene04/hand02/) を参照。

### CUT16・17　作図、抜き、真俯瞰

[作図](../../assets/v4_retake_assets/scene04/preview01/qa/drawing.mp4) ・ [退避](../../assets/v4_retake_assets/scene04/preview01/qa/retreat.mp4)。F270〜307.5の線は158.204mm、横ずれ最大0.00324mm。定規移動0。試写で芯は左56.83・上44.67px、変位72.28px。芯先〜4.31mmの2帯は301時刻の各帯で最低85頂点が見える。F292〜307.5はその上の4.31〜24mm帯が指に重なり、芯先の白い先細りは小さい。F251〜316の521時刻で芯の中心への直線を定規・人体が遮る量は0。F307.5は運動測定の時刻で、映像ではF307と308を比較。F312.5には紙から65mm。sheets/{graphite,stroke,nib,leave,rule}_* と lead_sight.png を参照。退出時は腕と頭が重なって順に下へ抜ける。F490→510で投影長が1.689%伸びる。真俯瞰の細字は480pのため拡大しても潰れる箇所がある。

### CUT18　図面から組立へ

[起立と射場](../../assets/v4_retake_assets/scene04/preview01/qa/rise.mp4) ・ [カウント前後の測定](../../assets/v4_retake_assets/scene04/preview01/qa/countdown.png)。F510の図の先端・基部からF511の骨格の差は0.420・0.365px、F511同時刻の図とのずれは0.123・0.111px（720p換算）。F570、600の予拍からF630を「5」とする。数字・音は加えない。明るい接合面と赤塔の動きが合図。下段の片側はF629、他方はF632で表示を開始し、F633以降に継ぎ目が明瞭になる。F630ちょうどに拍が伝わるかは独立審査の重点。非表示中の殻の初期値は可視運動に含めない。F636の下段の左右位置は親座標で−3.5981、+3.4973m、上段0。未締結を維持。F620以後の水平線33列で誤差最大0.00164px。phase.json、assembly.png、horizon.png、sheets/{rig,seam,launch,horizon}_* を参照。

## 撮影・画質・再現

- Blender 5.3.1、M5 ProのCycles MetalとGPU OpenImageDenoise、AgX、30fps、中央0.5f、Light Tree・Persistent DataともOFF。静止01cのカメラと灯順を維持。試写854×480、SAR1280/1281、DAR16:9、適応標本上限16・最低6・閾値0.055。原画の照合対象は静止の128時刻（F0含む）。本線の636枚は735回分の両GPUログ。40枚の開口と59枚の夜明けは2層。撮影本線合計2528.440秒、平均3.976秒、中央値4.484秒、p95は6.442秒。起動待ち・F0・検査撮影・符号化を除く。
- 別起動で既存F1・57・636をSHA・設定照合でスキップ後、異なる順で10時刻を再撮影。RGB平均絶対差最大0.02098、32×18分割で局所平均絶対輝度差最大0.157。微差があり、画素完全一致ではない。resume.json、entry_capture.json を参照。
- H.264 CRF8、YUV420p、TV、BT.709行列・原色、IEC 61966-2-1伝達。636枚の原画と復号は各々固有、PTS欠落なし。FFmpegの実速読出しで全MD5一致。実行20.746秒はバッファを含む。原画対復号の輝度MAE1.731、平均−1.659。F0を除く承認静止127時刻を縮小した比較は試写原画MAE1.723、復号2.417。
- 全枚の復号縮小一覧、重点時刻と明暗の突出候補の前後拡大を目視。全画面平均の前後同方向の突出量は原画最大0.239・復号最大0.340階調。32×18領域で最大のF58は手が入る輪郭。ほかは水面・卓上の反射、図面の上を移動する腕や骨格など。全画面の閃光・暗転を認めず。外景F293→294、人物F494→495、道具F510→511、射場F574→575、夜側F633→634で復号平均は66.95→67.34、155.76→155.83、159.41→160.18、34.82→34.05、112.23→113.63。brightness.png、light.json、outliers_*、sheets/{all,raw,switch,compare,former}_* を参照。
- [手順](preview01.sh) はリポジトリ直下から順に実行。撮影には承認済みの静止・動作キャッシュを要する。再検査は実速読出し時間と検査資料のSHAを更新する。今回は各工程を個別実行し、検査用の前作ローカル時計と芯の区分を修正後に該当検査を再実行した。最終の原画・設定・復号・撮影ログ等1930点の台帳は checksums.json、検査成果325点と入力・実装等76点は validation.json。

```bash
bash tools/previs_onecut/retake_v4/scene04/preview01.sh shoot
bash tools/previs_onecut/retake_v4/scene04/preview01.sh restart
bash tools/previs_onecut/retake_v4/scene04/preview01.sh qa
```

試写SHA-256は `6cc0e8e77e1782059182dbc9f9cdfec396868f68189bddd1526963f0d8ea5678`、境界は `7605833fe599bd633cc02364d15eb89cf1fcf9888f370ee372d3089bfa65ad7f`、validation.json は `51a2df09eb6b59e46e162c81b2c874283c5ec83015008d8e67a97380eaaac1ee`。独立審査、有人での等速通覧、監督採否、720p本番全尺、次作の実画像への接続、Flutter・iOS検証は未実施。

