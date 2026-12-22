# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

## 2026-12-21 全7シーンのリテイク v3

旧24fps版は比較用に保持。現在の制作条件はローカルのBlender 5.3.1、M5 Pro Metal、CyclesとOpenImageDenoise、AgX、30fps、シャッター0.5。既存のパック済み原本を読み取り、出力は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/` に分離する。元のDriveフォルダとTripo v2は変更しない。

### Scene 1

- [設計](../../tools/previs_onecut/v3/scene01/design_plan_v3.json) と [独立審査](../../tools/previs_onecut/v3/scene01/review.json)。天の川は ESO/S. Brunier の [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) を回転し色と輝度を調整。船と火星の照明から分離した。船は等速で進み、追従カメラが減速する。翼根を補い、既存3基のベルを開口して内壁と口縁を修正。
- 静止画は3回目に4カット合格。原画 `k04/` 16枚、別角度 `i05/` 9枚。半コマごとの投影検査で船体25,502点の最接近は5.06m。元の画角外から通過後に機体全体が消える箇所はない。f42と360の再実行で再描画0枚。
- 試写は2回目で4カット合格。初回の前後端の補間誤差を前後10枚の追加キーで修正。719標本で船速285.988〜286.011m/s。試写は `s01p02.mp4`。本番は `scene01_720p30_mb_v3.mp4`、12秒、360枚、平均0.795秒/枚。全枚で光線追跡とデノイズのMetalログを照合し、MP4は全枚固有・PTS連続。試写と本番の対応180枚で平均絶対輝度差1.42/255。各シーンのhandoff.jsonは出力ディレクトリに保存し、レビューJSONにも値を収録する。
- リポジトリ直下から `python3 tools/previs_onecut/v3/run.py scene01 final scene01_720p30_mb_v3 all` で同一条件のPNGを再開。結合はBlender同梱Pythonで `tools/previs_onecut/v3/encode.py scene01_720p30_mb_v3 360`。スクリプトと入力のSHAが変わった場合はこのシーンの制作コミットを使用する。
- `bash tools/check.sh`（Flutter 711件）、ゲート6件、Python構文検査合格。人間による等速鑑賞、実行中の強制終了、iOS、1440p実測は未実施。Scene 2以降と接続は未検証。独立審査とユーザー採用を区別する。

### Scene 2

- **2026-12-22 再審査と本番完了**。旧試写2回目までの合格は撤回。旧本番の664枚は `s02superseded664` に分け、再開対象から除外した。槍が動きを先導する4か所の握り、3人の異なる走法、元の穂の高さと股下通過、マンモスの体重移動および柱状脚を維持した。
- `scene02_720p30_mb_v3.mp4` の全718枚で光線追跡・デノイズのM5 Pro Metalとハッシュを照合。復号後も全枚固有で時刻は連続。原画23.933秒、平均7.715秒/枚、合計5,539.462秒。F0662保存前に約27時間の実時刻の空きがあり、集計は描画中の単調時計を使用。Scene 1からは題字のマッチカット。接続動画60枚で境界の平均輝度差2.598階調。動作確認用の62枚は `scene02_720p30_mb_v3_chase30.mp4`。本番からの拡大図 `runners_2.png` のF0703、0707、0718で先頭の槍は21.63°、25.58°、17.18°。
- 本番と同一の変形を計測した `skin_motion.json` の1ストライドの槍の仰角差は順に12.83〜12.84°、12.87〜12.88°、13.66〜13.67°。握り前後幅は14.53〜15.84cm、22.02〜24.46cm、39.47〜40.39cm。接地中の足底8,807点は1/8コマ刻みで最大水平変位0.020231mm未満。F0704に先頭の柄が薄く映るが連続している。1440p全編・人による実速鑑賞は未実施。v3テスト42件合格。Scene 3では `handoff.json` の85点と露光中の速度、草の時刻、粉塵を引き継ぐ。
- 柱状脚は原本の4本の脚の横軸を測り直し、作業リグを鉛直中立の1軸関節へ組み直す。原画全718枚と、動作中の0.25フレームごとの関節・足底を測る。肘と膝35°、手根と足根15°を上限として描画前に停止可能にした。計測結果は毎テイクの `column_check.json` と `limbs.json`。目視用には左右の前後脚について最大屈曲、着地前、着地、着地後の接写と関節線入りの2種類を作る。
- 静止画6回目で左右の付け根の伸縮、7回目で支持期を過ぎた直後の足裏の滑りと前足の縁の突起を検出。肩、腰ごとに上端を1対として固定し、着地と離地で足を水平に移動させない区間を追加。予定時刻から独立した `soil_contacts.json` も描画前に照合する。
- 8回目の脚の特写 `s02legs8` は原画32枚と `lateral.png`、`oblique.png`、関節線入りの2枚で合格。1,545時刻で膝・肘最大31.40°、足首14.51°未満、足の最高点は脚長の15.34〜15.36%。着地28回を抽出した。描画前は各足32〜33点の代表点で検査する。
- `pad_audit.py` で荷重パッド8,807頂点の全点をf442.75〜718.25で1/8フレームごとに検査した。中間の水平変位が最大0.124mmだったためキーの間隔を1/4から1/8フレームに変更。再測定の `s02pads8c/pads.json` では延べ19,419,435点で接地中の水平変位0.044mm未満、傾き0.00021°未満。連続時間の極値を証明したものではない。股下カメラは旧版の対応する85時刻で、奥行き0.25・1・20mの画面中心と四隅の投影差が720pで最大0.167px未満。
- [設計](../../tools/previs_onecut/v3/scene02/design_plan_v3.json) と [独立審査](../../tools/previs_onecut/v3/scene02/review.json)。旧636枚の時間配分を変更した。接地後に走行を加速し、23.93秒・718原画。手前4層の草を追加、既存の株はカメラ区間ごとの視錐台で間引いた。近景の脚に泥、爪、皺と13.5万本の毛を追加。脚の加速度と風を受ける減衰ばねを120Hzで積分。全毛束が相互衝突するシミュレーションは行っていない。
- 3人の重心移動・体幹の回旋と支持脚を調整した。元の手首から先を1.08mm間隔の距離場で再構成。柄と指の近接、本人・隣人・槍同士の面交差を評価後メッシュで検査。旧審査では静止画は5回目の主要27枚と別角度9枚で6カット合格。f617.75〜718.25の403時刻×3人で交差0件。指腹の4区間で最近接距離は最大0.2634mm。母指と掌の区別は目視。支持点は骨の計測と地表から足裏までの距離を分けて記録した。
- 動画初回で着地直前の足に光源の縁、腹下の濃い土煙、狩人の蹴り土不足を検出。面光源を走路外へ移し、マンモスの後脚が見えるよう濃度を変更。狩人の支持時刻から実際の足先の位置と進行方向を取り直し、VDBの粉塵と重力で飛ぶ土粒を分けた。試写2回目はf541から末尾まで再撮影。部分再撮影では `pickup.py` が前半の原画ごとの出所を保存し、`encode.py` が元ログまでたどってハッシュとMetal実行を照合する。

- 上半身と槍について追加の必須条件を受領し、静止画8回目の合格を撤回。試写 `s02p03` はf375まで188枚で停止。既存の一部素材として保存し、通し試写には数えない。草、砂塵、照明、股下通過、摺動しない4握りを比較基準にした。撮影前に `acting_report.py` で前脚の実着地から頷きまで、4節の鼻の巻き上げと戻し、背中と尾、走者3人の各着地と同足1周期を照合する。
- 牽制は一度。頭蓋と牙の向きを揃え、左の牙先に残った鼻のウェイトを除去。巻き上がる鼻の先が画面から切れたため、股下を抜けて横に回る箇所だけ向きと画角を調整。全718原画でカメラ位置と焦点面、露出、シャッターを維持。初回測定では振り向き+20°と−19°、頷きは着地から2〜3f、鼻の節間の遅れは3.25〜3.75f。前脚の接地に対する肩の沈み、後脚で押し上がる腰、尾の上下左右の動きと逆ロールを追加した。
- 走者は各自の足底が地表から3mm以内に入った時刻を着地とし、同じ足の着地間で1周期。腰と胸を逆相で回し、足と手のIKを再計算した。先頭の実測はf703→707→718で21.6°→25.6°→17.2°。一方、`s02k09` の1/4f検査で右前脚f485の荷重代表点が0.044258mm、左前脚の末端支点のXY範囲が0.044325mm。1/8f全面検査の最大値とも基準点が異なるので、いずれも0.044mm未満を要求する。
- 第10回は接地を改善。姿勢決定後に肩と腰の根元の残差を補正し、`s02k10/pads.json` は荷重全点の最大0.020231mm未満、軸のXY範囲は0.02360mm未満、角度・高さ違反なし。最後尾の頭と手がf658で入るよう、股下通過後に並走距離と向きを調整。股下85時刻の投影差は最大0.167px未満。f609の段差は異なる奥行きの2脚が重なる投影。牙を頭蓋に剛結し、1,004頂点で形状の変化は最大0.001mm未満。
- 別プロセスの `surface_check.py` と `compare_skin.py` が、変形後の皮膚と槍の断面をf639.75〜718.25で1/8フレームごとに測定。腰・頭の上下幅8.56〜10.53cm、胸郭と骨盤の回旋の相関−0.99〜−0.89。槍の仰角差は順に12.81〜12.83°、12.86〜12.88°、13.65〜13.67°。先頭の左手が前後14.53〜15.84cm動いた。実握りの追従、指と柄、槍とマンモスは別検査。
- 第10回の静止画は3/6。草の質感保持を満たさず不合格。光源・露出に変更がなくても、`grass_compare.py` で原画を画面の上中下に分けると7時刻全てで平均輝度がずれた。樹木の再配置、旧カリング、描画順、光源の受光グループを比較。専用ライトについて、配置オブジェクトと複製元の30組を同じ受光対象にそろえて再撮影する。終盤の胸毛、遊腕、旋回への影響を試写で再検査する。
- 第11回は前半の草の輝度差が全4時刻で0.86階調未満。最後尾の左手首が折れていることを12方向の接写で確認。後半の撮影を止めた。槍の中心・仰角・4つの握りを維持し、最後尾の槍と掌を一緒に軸まわりに30°回し、肘を手首の軸に沿う平面から後ろへ27°振った。腕全体を写すと接合面同士が374組重なったままだったので、手の甲から前腕にかけて13段を張り直した。
- 1/4fでは柄と身体の交差0件でも、間の364時刻に交差があった。手首の向きと位置を柄の支持点に合わせて1/8f刻みで解いた。再測定 `s02skin12c/wrist_surface.json` で3本と各人の面交差がf617.75〜718.25の805時刻で各0件。最後尾の左手と胴体、手首の非隣接面の交差も各0件、前腕と手首→握り中心の方向差70.30〜82.84°から21.24〜27.22°。指腹は4区間の近似で、母指は接写で別に確認する。
- f689〜695の左胸の輪郭に角があった。重みの急変で生じる変位を左肩の皮膚33,806点と毛束3,130本に同時補正。f692のy337→340の左端の差は9.5pxから0.2px。荷重する足の対象範囲外であることを再点検する。
- 第12回は5/6。F0689〜0695で左胸の段差、F0692で最後尾の手首のくびれが消えた。握り1,612組の検査で面交差なし。F0703、0707、0718の先頭の槍は21.63°、25.58°、17.18°。独立審査で3人の構えと鼻の巻き上げ・反動を確認した。沈み込みのリズムと旋回時のブレは動画で再確認する。
- `s02k12/pads.json` は実メッシュの足底8,807点を1/8フレーム刻みで検査。水平変位は最大0.020231mm未満、角度と高さの違反0。股下通過の85枚はカメラの再投影差0.167px未満。肩を補修した後に撮った `s02legs12` の側面と斜め32枚で、着地前後、最大屈曲時に下腿が折り返さないことを目視した。
- 草の影だけF0361で中央の平均輝度差が5.80階調。F0341でも下段に10.10階調差。地面と穂の受光の分離、照明の除外、影、鏡面反射を別々に試し、すべての草から影を除くとF0361の差を再現した。原因を1つに特定できていない。第13回から配置元と複製元で影を統一し、全工程で降下から追走まで先に陰影の一致を検査する。
- 第13回静止画の `s02k13`（48枚）と試写第3回の `s02p04.mp4`（359枚）は各6/6。F0659で手元の動きが速く、F0663〜0665から構えが読める。F0683、0691、0693で先頭の槍の明暗差が小さいが、復号映像で柄の軌道を追える。修正前の188コマに対する輝度差は上下中3帯で最大1.23。比較画像と復号コマ一覧は各テイク内、画面上の槍の角度は `screen_acting.json`、実際の槍の明度差は `shaft_contrast.json` で確認。
- F0718後半でカメラが止まることを試写用奇数原画の外で検出。第14回の事前検査で補正開始キーが上書きされていたため、生成前に停止、修正。補正後 `s02k14b` のカメラはF0717.25までの1,016時刻で以前と一致、F0718露光の前後半とも4.19m/s。ところがF0341の輝度が9.35階調ずれたため不採用。第15回は影響しない区間を採用原画のまま引き継ぎ、追走と終端を撮り直す。撮影設定とカメラ、演技、足底、出所、SHA、GPUログは `exit_pickup.py` で照合する。本番も初めに8地点を検査する。
- 第15回静止画は `s02k15` 49枚で6/6。F0717.25までの照合1,016時刻に差がなく、足・地表・演技の各記録のハッシュが一致。採用済み38枚と新撮11枚で照明差は最大0.964階調。F0680・0704の先頭の槍が草と重なるため、通し試写と併せてF0657〜0718の連続62枚を480p30で再撮影。両動画と追走の元画像・復号時刻の対応を `run.check_chase` で検査する。
- `motion_graph.py` でF0640〜0718の317時刻を同一目盛で比較。各列の縦線は実際の接地。上段は頭と鼻4節、背の傾斜と骨盤、下3段は槍・肩・骨盤・上下動。1/4コマごとの骨と槍の値は `acting_samples.json` と `limbs.json`、1/8コマの変形後の測定は `skin_motion.json`。測定点と標本間隔が異なるため混同しない。
- 動画第4回は6/6。全景 `s02p05.mp4` 359枚と追走 `s02p05_chase30.mp4` 62枚のPTS連続、重複なし。F0683・0685・0704は柄の明度差が小さい。復号した15枚の比較で柄と握りが一緒に動き、F0717→0718でも先頭の槍は21.3°→17.2°。試写と第15回静止画でカメラ・姿勢・接地・露光の記録9種が一致。比較シートは `s02p05/retake.png`、`runners_1.png`、`runners_2.png`、`resistance.png`。初回からの握りや照明の検証値は途中のものであり、最終採用値は第15回と動画第4回以降の記録を参照。
- `handoff.py` で承認済みのMP4・最終原画・引き渡し記録を照合する。終端原画を時刻0にして最初の3コマの位置、回転、速度、焦点、露出を比較。ガードフレームを最終原画として扱う誤り、接続時のシャッター途中の停止を試験に加えた。追走85点は前後1/4コマの中央差分と直前原画からの速度を別々に格納。
- 高解像度の指定は `v3/run.py scene02 final scene02_1440p30_mb_v3 all 1440` のように別名と末尾の高さを使う。解像度に合わせて周辺光量と粒状感の画像を生成。720pの確認版が優先で、1440p全編は描画しない。

### Scene 3

- [設計](../../tools/previs_onecut/v3/scene03/design_plan_v3.json) と [審査](../../tools/previs_onecut/v3/scene03/review.json)。旧版336枚の14秒を維持。時刻はScene 2につなげて走行823枚目相当をScene 3の105枚目とする。入口の0枚目は照合用。月を追う間に海側の座標へ移り、窓へ後退し続ける。草原はF0132まで、海は初出前のF0255から評価する。
- 最初の走路延長は左前脚の接地が0.0483mmずれたので棄却。旧露光後に限って肩と腰の位置補正を追加。別の試行では狩人の先の着地点を選び直した影響で左足の位置が約21cm変化。着地点を元のモーションから採り、草の風2系統、30群の内部時刻と12個の土煙を確定版から継承した。追走の再生成は `v3/run.py scene03 prepare` に重複しない `walk03` で始まるログ名を渡す。既存の承認済みフレームには上書きしない。
- 静止画1回目は3カット不合格。雲が稜線と海面の手前に浮き、夜の前景がつぶれた。2回目も不合格。天体と雲の前後は改善したが、丘の上に白い線、滑らかな白波と均一な光輪が残った。3回目は月と海の2カット合格。入口の稜線は20px角で最大平均差3.03階調未満に縮小。マンモス胴体と影の分離、見かけ上の槍先と尾の重なりが残る。F0070.75相当で実距離0.76mに対し投影差0.0435px。
- `v3/weather_grid.py` で三次元密度と光学厚をOpenVDBに保存し、6層を時間で移流。撮影前にBlenderで `v3/water_check.py` を実行し、33成分の海面を閉じた水塊として評価。形状、露光内の速度と順不同再開を照合。指標には月面の透過、海面の中央と左右の輝度、反射位置を含める。
- 投影位置を `v3/spacing.py` で1/4枚ごとに追跡し、確定済みの最終露光の後にだけ走者の加速を調整した。尾と槍は720p換算で最小10.92px、空間では0.824m。姿勢の継承85点は中心時刻で最大0.00097mm未満。確認範囲は走路の時刻713.75〜853.25、1/8枚間隔。検査 `v3/extension_check.py` は計983万7419頂点の足裏、最大滑り0.02961mm、傾き0.000210°、角度・高さ違反0件。手首・槍・胴との交差0件。槍の仰角幅12.84、12.88、13.67°、頭と腰の上下動9.07〜10.45cm。
- 第4稿で胴と脚は夜景でも判別でき、月・海も合格。入口の稜線は再び白くなった。設定が同じでも別プロセスで再現性が崩れたので `v3/ridge_audit.py` で照明パスを分解。草原用の逆光から遠景41点を外し、崖の専用灯で照らした。2つの比較原画で差55超の618画素を測定。線形輝度の中央値は正常時0.12716、白い筋があるとき0.35607、修正後2回は0.12721、0.12689。照合はBlender同梱Pythonの `v3/ridge_compare.py s03k03 s03k04 ridge04 ridge03 ridge05 ridge06`。次の試写の前に原画上240行で前作終端と同時刻の20px四方平均差が6階調以内、増分30超が125画素以内かを検査する。

- 第5回の原寸33枚 `s03k05` を独立審査し、3/3。入口の稜線は30階調超の上昇が2206から8画素、20px四方の最大平均差は1.48に低下。F55〜86の胴・前脚の追跡枠で中央値10.71〜14.06。終盤の月の反射と波の谷の青さ、薄雲の透過を確認。
- 動画 `s03p01` は14秒、15fps全210枚が固有でPTS連続。初回の接続審査は不合格。旧Scene 2試写の稜線に白い線があり、境界だけで消えた。以後は承認本編の奇数時刻から縮小して前作の検査映像を作る。`v3/review_edge.py 2 s03p01` の第2回は3/3。前作の本番から縮小した `s02_approved15_s03p01.mp4` は境界の平均差0.266/255。山麓のカメラ移動補正後に差30超の画素が山0、谷10。前作も本作も再着色なし。月を除外した雲の28組と海面の36組で双方向追跡が成立。波の時刻欠落と反転なし。静止画・試写・本番のカメラ、草、走路、間隔、受け渡しの6点は同一。

- 本番 `scene03_720p30_mb_v3.mp4` 14秒、420枚すべて固有でPTS連続、平均6.520秒/枚。両Metalログ、PNGとMP4のハッシュを照合。試写と対応する210枚の平均絶対輝度差1.845/255、白飛び最大0.00272%。Scene 2からの本番境界は輝度差0.319/255、移動速度偏差0、角速度偏差0.0000155rad/s。原画・コンタクトシート、復号した各フレームの縮小一覧、問題箇所の拡大を確認。雲57組、波73組で追跡成立。終端月光帯の10枚の最大隣接輝度差0.687/255。次の入りは同じ海・空の位相と反射を `v3/sea_link.py` と `v3/tide_match.py` で照合する。
- Blender同梱Pythonの `-m unittest discover -s v3` 53件と `bash tools/check.sh` （Flutter 711件を含む）に合格。iOS変更なし、実機と1440p本番は対象外。Scene 4以降と全編結合、ユーザーの採用判断は未確認。

### Scene 4

- [設計](../../tools/previs_onecut/v3/scene04/design_plan_v3.json) と [審査](../../tools/previs_onecut/v3/scene04/review.json)。旧人物と重ね着を取り除き、支給された `char_von_braun_v40` のFBX、8Kの色、4Kの法線・金属度・粗さの5ファイルを既存記録のSHA-256と照合した。元の服のまま髪の表層と肌の細部を追加。机の局所光、ガラスの内側のコイル、笠の内外の反射を分けた。
- 左肘を机につけ、左手の示指で顎を支えた姿勢から定規に移る。右手は3点で鉛筆を握る。旧版で芯側が広かった円錐を修正し、F270〜307.5に158.2mm動かしF312.5で芯を上げる。採用済みの演出に従い線は紙に残さない。各関節、指、机、顎、定規、鉛筆は変形後の頂点と面を1/8コマ刻みで検査。作業用データは `assets/motion_cache_v3/designer/`。
- Scene 3の波、法線、泡、月と空、露光を窓の向こうへ引き継いだ。紙のロケットから塗りを抜き、底部を軸に模型の骨組みを0〜90°へ起こす。骨組みと重ねる外板、艤装、5基のノズルはScene 5の機体原本を使用。室内の暗部と紙を別の時刻で朝の海岸に移行。F634以降は室内レイヤーを外し、発射場側で段間・支持部の実座標を測る。
- Tripoで支持脚と投光器を新規生成し `assets/v3_retake_models/` に保存。支持脚の追加PBR処理はサービス側で失敗。再発注せず、受領した8K色と形状にローカルで金属度・粗さ・細かな傷を追加した。投光器は色・法線・金属度・粗さを使用。キャッシュ識別子とハッシュを審査記録に保存。

- 静止画第5回までに人物、机、設計図、灯具、組み立てと接合を修正。F625〜635に旧海の格子の角が動くため5連続不合格。設計担当へ差し戻し、[SideFXの延長面](https://www.sidefx.com/docs/houdini/fluid/oceans.html) と [NASAの水平線の距離](https://spdf.gsfc.nasa.gov/pub/documents/archived_websites/pwg.gsfc.nasa.gov/stargaze/Shorizon.htm) を参照して遠海の形状を再設計した。`v3/ocean_edge.py` は沿岸44,421頂点を維持し、外周840点を共有して沖へ104周を追加。半径130km、遠方は地球の球面に沿わせ、天空を透かす。カメラの位置から求めた球面への接線と各フレームの33列の投影を比較。

- 第6回の `s04k06` 本編用105枚と `s04_macro06` 接写18枚で5カットの静止画に合格。F115のシェードから月の中心線まで146px、F164目元の最大輝度197.78。3,953時点で顎と指0.428〜0.504mm、左肘は最小0.412mm、鉛筆の三指は最大0.441mm未満。F510と511の投影差0.131px、F585で90°、F690で段間0mm、38点の取り付け位置のずれ0mm。F620〜648全29枚で水平線の角を解消。別角度の検査灯はF683・684だけ。

- 試写第1回 `s04p01.mp4` の全345枚・境界30枚の復号と5カットの独立判定に合格。別角度で接触を検査した人物・筆記具の動作が本編でも見える。F65〜71の局所変化は窓台を通る月の光。反射帯の差はScene 3本番の縮小版F419から1.83/255、12サンプルの試写同士で−0.28/255。白飛びは全編最大0.00122%。

- `scene04_720p30_mb_v3.mp4` は23.000秒、690枚すべて固有でPTS連続。両MetalログとPNGハッシュを検証。平均4.103秒/枚、合計2,831.278秒。試写との対応345点で平均絶対輝度差2.107/255、白飛び最大0.00228%。境界60枚を検査し、F420→1の輝度差は全体0.044/255、光帯は原画0.056/255、MP4で0.097/255。移動速度偏差0、角速度偏差は0.00000873rad/s未満。F620以降の全71枚で遠海の曲面への接線と33列の投影の差は0.0017px以内。
- 再開試験で原画を5枚指定、再描画は0枚。初回は設備名と光源名の列挙順だけが変わったため `run.py` で内容が同一なら元の順を保ち、値の違いならエラーにする。再検査で終端記録・引き渡し・設定・カメラ・原画の9件すべて同じSHA-256。再開は `python3 tools/previs_onecut/v3/run.py scene04 final scene04_720p30_mb_v3 all`、測定はBlender同梱Pythonで `v3/workshop_motion.py`、`v3/eye_track.py`、`v3/horizon_check.py` の各引数にテイク名。補助検査のNumPyは標準のmacOS Pythonにはない。

- `bash tools/check.sh`（Flutter 711件）、Blender同梱Pythonでの `unittest discover -s v3` 69件、`validate.py scene04`、`handoff.read(4)` の照合に合格。iOSの変更なし。実機、1440pでの本番計測、次シーンの接続とユーザーの採用判断は未確認。

- `git diff --cached --check` は `coastal.py`、`desk_check.py`、`erection.py`、`mobile.py` の末尾空行を検出。4本とも審査・収録済みのSHA-256と同じバイト列を再開に使うため維持。

## v2 以前の制作記録

> 2026-12-18、[絵コンテ v5](storyboard-v5/README.md) を作成し、全31コマを個別ファイルにした。Drive の `絵コンテ/v5`（フレームは `v5/frames`）にフレーム31枚・一覧シート5枚・README を納品し、Drive のメタデータで全37件のファイル名とバイト数の一致を確認した。[v5（Drive）](https://drive.google.com/drive/folders/1Vvahokdx8uqGQ3mT8N7-axaQYGqzJHlP)
>
> 2026-12-18、ユーザーが v5 を制作の基準とし、Scene 5・6 の採用動画を作り直すと決めた。旗は国際探査旗、月面の飛行士は女性1人。Scene 4 は一部を作り直す（[決定事項](decisions.md#採用済み)）。

## v5 への移行

- [x] 2026-12-18、Scene 4 は最後の切り替わり（18）だけを作り直すとユーザーが決めた。
- [x] 2026-12-18、v5 のシーン区切り（7シーン）をユーザーが決めた。[spec_v5.py](../../tools/previs_onecut/v4/spec_v5.py) に定義し、[整合性テスト](../../tools/previs_onecut/verify/test_spec_v5.py)（8件）を `tools/check.sh` に追加して合格。v4 の spec.py は変更していない。
- [ ] v5 の 18（Scene 4 の最後）と Scene 5・6（19〜25）を制作する（設計図の実体化・組み立て・5カウント・点火・ホワイトアウト・月面）。20 は夕景で進める。
- [ ] Scene 7（26〜31）を Blender で制作する。モデルは基本 Tripo。26→27 は同じバイザーへのズームアップからズームアウトで場面を転換する。

## Tripo v2 参照画像 79 件の重複棚卸し（2026-12-19）

画像生成・Tripo 呼び出し・Drive 書き込み・`status` 変更は行っていない。Drive は読み取り専用（`gdrive files list/info` のみ）。

- [x] Drive 棚卸しを [gdrive_dearmars_inventory.json](../../tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json) に保存（`python3 tools/gdrive_inventory.py` で再取得）。
  - **`DearMarsPrevis` 直下は空フォルダ `out_v4` と `cache` だけ**（ファイル 0）。3D 素材の実体は `21.App/Dear Mars/Assets/3Dモデル`（380 エントリ・315 ファイル・約 2.9 GB）にあり、`models.yaml` の `drive_folder_id` もここを指す。そのため両方を棚卸しの対象にした。
  - `tripo_v2` には p1_01〜p1_11 の FBX が 12 ファイルある。`p1_08_swing_arm_crew.fbx` は同名が 2 件重複。
- [x] 突合は [existing_assets.py](../../tools/existing_assets.py)（`models.yaml`・Drive 棚卸し・`tripo-refs/` から 112 グループを構築し、新規 79 件へ強/弱の候補を付ける）。候補ありは 72 件、候補なしは 7 件（p1_19〜p1_21、p2_14・p2_15、p4_11・p4_12）。強/弱は手書きヒントとファイル名の語の重なりによる**緩い判定**で、流用可否の結論ではない。
- [x] [review_gallery.html](tripo-refs/v2/review_gallery.html) に、既存候補の比較表示、フィルタ（重複候補あり・Drive実体あり・未仕分けのみ）、ビュー切替タブ、5 状態の仕分け＋メモ（`localStorage`）、Markdown コピーを追加。`python3 tools/build_ref_gallery.py` で再生成する（Drive へ接続せず、スナップショットだけで動く）。
- [x] 79件の重複棚卸し＆仕分け完了（新規3D化53件＋要リテイク4件[5モデル]＋生成済11件＋既存流用11件）。結果は [decisions.md](tripo-refs/v2/decisions.md)。`dearmars_assets_master.csv` の `status` に反映済み（`reuse`・`retake` を追加）。次は todo 53件の Tripo 3D 化と、retake 4件の参照画像修正。
- [x] retake 4件（5モデル）の参照画像修正・4面図が完了（2026-12-19）。p4_06 は 2 件に分割し、CSV は全 80 件（`done` 11 / `todo` 58 / `retake` 0 / `reuse` 11）。次は todo 58件の Tripo 3D 化。`_retake_backup/` は `.gitignore` で除外。
- [x] **Batch 1（2026-12-19）**: Phase 1 の残り 16 件（p1_12〜p1_23・p1_25・p1_28・p1_29・p1_32）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 1K は 1024 / 2K は 2048 / 4K は 4096 で書き出し）で 3D 化し、Drive の `tripo_v2` へ `<id>.fbx` でアップロード、CSV を `done` へ更新、`tripo_state.json` と `models.yaml` に Drive ID・SHA-256・Tripo ID を記録した。**Phase 1 の 3D 化は全 32 件で完了**（done 27 / reuse 5）。残りは Phase 2〜4 の todo 42 件。FBX 自体は Git に含めない（`tripo_v2/` は ignore）。
  - 1K（p1_22）は Tripo のテクスチャ生成が最小 2K のため、2K で作って 1024 で書き出した。4K（p1_23・p1_25）のテクスチャ生成は `detailed`（p1_09 の `extreme` より低コスト）。
  - 併せて `references.tsv` の未生成モデル欄（52 行）を空にし、p4_06 を p4_06a/b の 2 行へ分割して `tools/model_catalog.py` が通る状態に直した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）は行っていない。FBX の PBR 4 マップ名の有無のみ確認。Blender への読込は未検証。
- [x] **Batch 2（2026-12-19）**: Phase 2 の未生成 15 件（p2_01〜p2_15。p2_16 は既存流用）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件）。`dearmars_assets_master.csv` は `done` 42 / `todo` 27（Phase 3〜4）/ `reuse` 11。ローカルは `tools/previs_onecut/assets/tripo_v2/lunar/`（Git 対象外）。
  - `p2_06_lunar_astronaut` は 4面図（front/right/back/left）のマルチビュー生成（HD v3.5・detailed・80000 面・三角形）→ テクスチャ 8K（4面図参照）→ PBR → Auto-Rig（biped・mixamo 規約）→ FBX（blender プリセット・8K・アニメーションなし）。FBX にスケルトン（ボーン 65 本）と PBR 4 マップ名を確認。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）と Blender への読込・リグ動作確認。FBX の PBR 4 マップ名の有無のみ確認。
  - 解決済み: Drive の `p1_08_swing_arm_crew.fbx` 重複コピー（`13zYk1Gv9a4DfLzqxOfISUGklOMVIsH3M`）を、ユーザーの承認のうえ `gdrive files delete` で完全削除した（コネクタではゴミ箱移動が権限なしで拒否されたため）。台帳参照中の `1-NNW_5-oOChI1oatOXTHcfmPrM34a5xv` は残存を確認。`gdrive_dearmars_inventory.json` は次回の棚卸し再取得で重複が消える。
  - 残り: Phase 3〜4 の計 27 件。（→ Batch 3・4 で完了）
- [x] **Batch 3（2026-12-19）**: Phase 3 の未生成 19 件（p3_01〜p3_19）を Tripo（HD v3.5 detailed・三角形 → Texture 3.5 → PBR → FBX（blender プリセット・埋め込みテクスチャ）、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/aurora/`（Git 対象外）。`dearmars_assets_master.csv` は `done` 61 / `todo` 8（Phase 4）/ `reuse` 11。**残りは Phase 4 の計 8 件**（p4_06a・p4_06b・p4_07〜p4_12）。
  - `p3_04_aurora_pilot` は `p3_04_aurora_pilot_views/` の 4 面図（front/right/back/left）からマルチビュー生成（60000 面・三角形）→ テクスチャ 4K（4 面図参照）→ PBR → Auto-Rig（biped・mixamo 規約。p2_06 と同じ）→ FBX（blender プリセット・4K・アニメーションなし）。FBX にスケルトン（LimbNode 130 出現 = ボーン 65 本。p2_06 と同数）とスキンと PBR 4 マップ名を確認、アニメーションスタックは 0。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - CSV と `references.tsv` の解像度の食い違いは CSV を優先した（`p3_17_sensor_mast` は CSV が 4K、`references.tsv` の注記が 2K だったため注記を 4K に直した）。`references.tsv` の p3 行は models 欄を埋めた。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、窓ガラス・発光面の別作成が前提のもの（p3_01・p3_03）の確認、リグ動作確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。
- [x] **Batch 4（最終・2026-12-19）**: Phase 4 の未生成 8 件（p4_06a・p4_06b・p4_07〜p4_12）を Tripo（HD v3.5 detailed・三角形・単体画像 → Texture 3.5 standard + delight → PBR → FBX（blender プリセット・埋め込みテクスチャ））で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/prehistoric/`（Git 対象外）。`dearmars_assets_master.csv` は **`done` 69 / `reuse` 11 / `todo` 0（計 80 件）**。
  - **全 Phase 完了**: v2 新規 69 件の 3D 化＋既存流用 11 件＝全 80 件。台帳は `models.yaml` 199 件で `model_catalog.py --check` 合格、`gdrive_dearmars_inventory.json` 439 件、`review_gallery.html` は 80 アセット・ローカル画像リンク 156 件で切れ 0。
  - 解像度は CSV 準拠（2K は 2048・1K は 1024 で書き出し。Tripo のテクスチャ生成は最小 2K のため p4_12 も 2K で作って 1024 で書き出した）。面数は CSV の `face_limit`（p4_06a/b 20000・p4_07 80000・p4_08 60000・p4_09 35000・p4_10/p4_11 30000）。
  - `p4_12_tall_grass_cluster` は CSV が quad 5000 面の超軽量だが、依頼が「アップ用高精細 1 モデル」であり、HD v3.5 は三角形のみのため **三角形 50000 面**で生成した（大量散布用ではなく、アップで映す 1 モデル）。散布に使うなら Blender 側で間引く。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、スケール（CSV の `target_size_m`）の確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。次は `f3d` での一括目視確認。
- [ ] `models.yaml` の整合の確認: Drive に同名の重複がある `char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`・`char_von_braun_v35_4k.glb`・FBX 1 件・`prop_f1_engine_bell_4k.glb`・`p1_08_swing_arm_crew.fbx`。台帳外のコピーなので、整理するかはユーザーが決める（今回は触っていない）。

検証: `build_ref_gallery.py` がローカル画像リンク 155 件の存在を確認（切れ 0）。ブラウザで 79 カード・既存 112 件の表示、フィルタ件数、仕分けの保存、画像の読み込みを確認した。`bash tools/check.sh` は実行していない（ゲーム本体に変更なし）。「Markdown でコピー」は、クリップボードを差し替えて出力内容（区分ごとの ID とメモ）を確認した。実際のクリップボードへの書き込みは未確認。

## Scene 7（v4 基準・v5 採用で方針を置き換え）

v4 の方針は[置き換えた判断](decisions.md#v5-採用で置き換えた判断)に移した。下のヘルメット参照画像は、v5 の 26 のバイザーで使える見込み。

- [x] 2026-12-18、F27 のバイザーアップ用ヘルメットの[参照画像 v01](v4-qa/s07_step_a/review.md)を Antigravity CLI の画像生成で作成した。Opus 5.5 High の独立検品で PASS。Tripo の入力として保存。
- [ ] ユーザーが参照画像 v01 から Tripo でヘルメットを制作する。
- [ ] 着陸形態の LM の参照画像を作る（v5 の 25 で使う）。

## Scene 6（v4 基準・作り直し対象）

- [x] 2026-12-18、ユーザーが承認した[参照画像](decisions.md#scene-6-の機体)から CSM・LM を Tripo Max 8K で再制作。[FBX 原本と部品の接触を調整した Blender 版](render-inputs.md#scene-6-の機体-v01)を Drive に保管し、テクスチャと SHA-256 を照合した。
- [x] 2026-12-18、調整版を Step A に組み込み、結合部のリング端面を接触させて [r04](v4-qa/s06_step_a/review.md#r04-の静止画と検品) の F23・F24 を同じ機体で描画した。Opus 5.5 High の独立検品で両コマ PASS（2 / 2）。
- [x] 2026-12-18、ユーザーが [r04 比較ボード](v4-qa/s06_step_a/r04/compare_board.png) の構図と新モデルを[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、Step B の[試写 b06](v4-qa/s06_step_b/review.md)（720p・12fps・8秒）を制作。Opus 5.5 High の独立検品で b01〜b05 の指摘を修正し、b06 が PASS（1 / 1）。
- [x] 2026-12-18、ユーザーが b06 の動きと尺を[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、b06 と同じ動作で 1080p・24fps の[完成版 m01](v4-qa/s06_step_b/review.md#完成版-m011080p24fps) を制作した。全192コマの機械検品と独立検品に合格。ローカル `.previs_colab_dist/s06_step_b/m01/out/scene6_step_b_m01.mp4`、SHA-256 `f907caf0…bd7a8e73f`。
- [x] 2026-12-18、ユーザーが m01 を Scene 6 の[採用版](decisions.md#scene-6-の機体)とした。
- [x] 2026-12-18、ユーザーが m01 を Drive の `OP制作/Scene06` に納品した。Drive のメタデータで保存先と 13,086,934 bytes の一致を確認。[完成版（Drive）](https://drive.google.com/file/d/1EsTpODXteJLFJ6KjQsesVF3ykvWrtepF/view)

[Step A r03 の比較ボード](v4-qa/s06_step_a/r03/compare_board.png)は旧機体の比較用の記録。

## Scene 5（v4 基準・作り直し対象）

- **完了** — Step A の全6カットは独立レビューに合格し、2026-12-17 にユーザーが構図を承認した。[r100 比較ボード](v4-qa/s05_step_a/r100/compare_board.png) ／ [検証記録](v4-qa/s05_step_a/review.md)
- **完了** — Step B の [統合試写 b05](v4-qa/s05_step_b/review.md#統合試写-b05)（720p・12fps）は、2026-12-17 にユーザーが内容を承認した。
- **完了** — 1080p・24fps の [完成版 m01](v4-qa/s05_step_b/review.md#完成版-m011080p24fps) を、b05 と同じ動作で制作した（2026-12-18）。全420コマの機械検品と、全6カットの独立検品に合格。ローカル `.previs_colab_dist/s05_step_b/m01/out/scene5_step_b_m01.mp4`、SHA-256 `8f081f92…c481ce4f8`。Colab は停止済み。2026-12-18 にユーザーが Scene 5 の採用版とした。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view)

## その他のシーン

- Scene 1〜4 は採用済み（Scene 4 は 18 だけを作り直す）。Scene 5・6 は v5 に合わせて作り直す。Scene 8 にあたる 26〜31 の映像化は未確定。[シーン一覧](scenes/README.md)
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md)
- [x] **FBX 7件リテイク（2026-12-19）**: 一次検品（[f3d_qa_report.md](tripo-refs/v2/f3d_qa_report.md)）と目視の結果を受け、`p1_07`（8K/10万面）・`p1_08`（4K/10万面）・`p1_10`（4K/10万面）・`p1_11`（8K/10万面）・`p4_05`（4K/5万面・`reuse`→`done`）・`p1_14`（4K/8万面）・`p3_10`（4K/8万面）を HD v3.5 `detailed`・単体参照画像で作り直した。いずれも `face_limit` 上限エラーなし（指定値のまま）。FBX は PBR 4 マップ埋め込みを確認し、Drive `tripo_v2` へ新規アップロード、`tripo_state.json`・CSV・`models.yaml`・`references.tsv`・ギャラリーを更新。**`done` 70 / `reuse` 10 / 計 80 件**。旧ローカル FBX は `tripo_v2/_retake_backup/`（Git 対象外）に退避。旧 Drive ファイルは自動削除せず、旧 File ID 一覧を [decisions.md](tripo-refs/v2/decisions.md) に残した（手動整理待ち）。未実施: Blender への実読込確認、各メッシュ工程のプレビュー目視（最終 f3d 比較のみ実施）。
- [x] **v2 全80件の Blender 5.3.1 実読込検証（2026-12-19）**: 読込 80/80 成功、PBR 4マップ接続・色空間（Base=sRGB、他=Non-Color）の異常 0。リグは p2_06・p3_04 が65ボーンで屈曲テストも破綻なし。金箔・バイザーはそのままで金属質、補正不要。p4_05 は約46°傾斜、p1_04 は約5°。glTF 読込のボーン球（Icosphere）除外と、reuse の原点・スケール差に注意。詳細は [blender_qa_report.md](tripo-refs/v2/blender_qa_report.md)。復元は `tools/sync_v2_assets_from_gdrive.py`、検証は `tools/validate_v2_blender_assets.py`、撮影は `tools/render_v2_blender_check.py`。肘・指までの詳細ポーズと本番ライティングでの質感確認は未実施。

## 共通 v2 アセットローダー（2026-12-19）

- [x] [v2_asset_loader.py](../../tools/previs_onecut/v2_asset_loader.py) を追加。`load_v2_asset(id, target_size_m=, scale_mult=, tilt_fix_deg=, ground=, center_xy=)` が root Empty を返す。階層は `root(スケール) > fix(傾き補正＋接地オフセット) > 取り込み物` で、Apply Scale を使わず「傾き補正 → 寸法スケーリング → 接地」の順を構造で固定する。ボーン球は `pose_bone.custom_shape` から厳密に特定して除外し、PBR は Base Color=sRGB・他3マップ=Non-Color を検査・修正する。傾き補正は `p1_04` Y+5°・`p4_05` X+46° を内蔵。
- [x] Blender 5.3.1 の実読込で確認（`p1_04`・`p4_05`・`p2_06`・`p3_04`・`p4_02`・`p1_08`）: 補正後の主軸の Z からのずれは p1_04 0.5°・p4_05 0.2°、接地後の底面 Z は 0、65ボーンの p2_06/p3_04 とボーン球を持つ reuse GLB（p4_02）も寸法が崩れず Icosphere は 0、PBR 異常 0。
- **既存 Scene 1 にロケットは登場しない**: Scene 1 は星空→AURORA→火星→タイトル（Frame 01〜04）。ロケット発射は **Scene 5（Frame 19〜22、組み立て→5カウント→点火→ホワイトアウト）**。Scene 1 v2 の組み直しは下記「Scene 1 v2」で着手済み（ローカル検証まで）。

## Scene 1 v2（Frame 01〜04）組み直し — ローカル検証版

- 実装: `tools/previs_onecut/aurora_assembly_v2.py`（AURORA 19 部品の組立モジュール・親 Empty 1 つ）/ `scene1_v2.py`（World・火星・ライト・カメラ・タイトル・出力）/ `scene1_v2_plan.py`（numpy のみの軌道計画と audit）。旧 `v4/scenes/s01_*` は無変更で比較用に残す。
- 実行: `blender -b --python tools/previs_onecut/scene1_v2.py -- all`（audit / turnaround / keyframes / playblast / encode 単独も可。約 11 分）。
- 出力（gitignore 済み・非コミット）: `tools/previs_onecut/assets/v2_gallery_models/_scene1_v2_check/` の `aurora_v2_turnaround.png` / `scene1_v2_keyframes.png` / `scene1_v2_motion_preview.mp4`。
- 設計: 船は 36m に正規化、機首 +Y・上 +Z。カメラは原点固定で回転・焦点距離・DoF・ロールのみ動かし、船が相対移動する（log 距離）。ライトは `light_linking` で Sun_Mars（火星のみ）/ Sun_Ship（船のみ）に分離。
- Gate 1（Opus）反映: 絵コンテ座標からの軌道逆算、ライト分離、方向 slerp 照準、タイトルの透明ミックスフェード、星 ~1px、ラジエーター/翼の配置、テクスチャ 2048 制限。
- Gate 2（Opus）反映: 大気リムの符号（位置ベクトルで昼側マスク化）、火星暗部のパレット補正と法線弱化、火星テクスチャ回転、タイトル幅 34%・字間・疑似グロー・フォント候補、ベル/翼の照り返し強化と背面リム Sun、船の姿勢を火星へ向ける、F3 までのパン緩和（ピーク約 31°/s）、F4 の遅いプッシュ、代表コマ差し替え。
- 未反映・先送り: ラジエーターを放熱フィンとして立てる造形（M5）、窓の暖色/シアンの透け、Sun_Ship 方向の定数化、後退速度の指数増加（慣性飛行との矛盾）、火星位相 58°→40〜45° の再検討。
- 未検証: EEVEE（試写は Cycles 10spp）、ffmpeg 不在のため Blender FFMPEG で mp4 化、コンソール/座席の内装配置の目視、Scene 2 開始状態との接続、`tools/check.sh`。MLI↔居住区A の隙間 0.49 units（浮いて見える可能性）。火星リムは f92 頃から右端に先出しされる（意図した予告）。
- 次の判断: ラジエーター造形の修正有無、火星位相、Colab 本描画へ移す時期。

### Scene 1 v2 本番出力済み（上記ローカル検証版を更新）

- v5 01〜04。旧組立・共通ローダーを使用。カメラの曲線移動、追尾遅延、MLI継手、尾灯の接地、噴口の陰影、遠景の機首方向を修正。非人型キーフレーム制御で Tripo モーション生成なし。
- 独立検品は Cycles 960×540 40 spp が3回目、EEVEE 854×480 12fps が初回で全4カット合格。ユーザー採用は別。L4切断後、Drive経由で Tesla T4 OptiX、Blender 5.3.1 Cycles 64 spp。全264枚と進捗ログを [Drive](https://drive.google.com/drive/folders/1bCWneYtMgknBOSeDaREf6thOlWX8Lo5w) に保存。MP4のSHA一致、全コマ復号・代表画確認、VM停止済み。
- 出力基点は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/`（Git対象外）。`scene01/` に `keyframes_iter_3.png`、`scene01_480p12_iter_1.mp4`、`motion_metrics_iter_1.json`、`review_log.json`、`scene01_720p24_final.mp4`、`handoff.json`。終端は36.5mm、AgX Medium High Contrast。次はScene 2の発光開始と照合。
- `bash tools/check.sh` 合格（Flutter 711件）。旧版SHAリストの91件はローカルに無く照合不可。今回のパックは再読込で未格納画像なし。遮蔽部全接触、VM消失後の途中再開、iOS実機は未検証。

### Scene 2 v2（05〜10）本番出力済み

- v2マンモス・狩人3人・槍・木・岩と旧版の走路を使用。Tripo生成の走りは20f以降に両足が止まるため、胸の前傾を既存走行に重ねた。`assets/motion_cache/scene02_p4_02_run.fbx`、同03・04を保存。以降はキャッシュを使う。
- 静止画5回目5/5、動画2回目6/6。岩・脚の裂け・鼻・槍と草の重なり、二重の太陽、急回転を修正。全318枚の復号とPTS・636原画の数値検査済み。等速目視と別角度の全接地実測は未実施。前作とのカメラ行列・レンズ差0。ゲーム変更なし、`bash tools/check.sh` 合格、iOS未実施。
- `_pipeline_runs/scene02/` の `keyframes_iter_5.png`、`scene02_480p12_iter_2.mp4`、`motion_metrics_iter_2.json`、`review_log.json`、`handoff.json` を参照。画像52・VDB5・外部参照0。[本番一式](https://drive.google.com/drive/folders/1pywY3InCmyBrZFxqn8GrX104PdV0Nbic) はgdriveで読み戻しSHA一致。共通の公式配布はRenderWork/_cacheに保存。
- Mac本番完了。636コマ、26.5秒。制作コミット `acec67c`。

### Scene 3 v2

- 11〜13。Scene 2 のマンモス・狩人3人・槍・走行FBXを継承。月面、走者の接地、波頭、終端減速を修正。静止画4回目5/5、試写2回目3/3。EEVEEの赤い閃光は再撮影で解消。168コマ復号、336原画検査。右母趾球の支持標本不足、等速目視は未実施。
- [Drive本番一式](https://drive.google.com/drive/folders/10NtjzmWTYPHnpJIJ83AwpkgEYgGKhLEc) をSHA照合。画像51、VDB4。前作との平均差1.36/255、旧Scene 4開始位置・レンズ差0。
- 検査記録は `_pipeline_runs/scene03/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 4 は月・海・巻雲・World、43.5mmと波時刻7.66667を継承」。
- Mac本番完了。336コマ、14秒。制作コミット `a5ec537`。

### Scene 4 v2

- 14〜18。旧版の人物・完成動画は使わず、p4_04と既存工房・道具・図面で架空の設計者を構成。Tripo作図動作を胸などに反映。静止画4回目5/5、動画4回目5/5。前腕が一時的に主図を隠す。手首・鉛筆と衣装・塔腕の交差を修正し、試写の一過性発光は再描画比較で除外。全216枚復号、432原画検査。ユーザー採用は未確認。
- [Drive本番一式](https://drive.google.com/drive/folders/1wZQH52NuDp4K2IEU4KJsbwwQYQqN6rKK) はSHA一致、パック画像82、外部依存0。
- 検査記録は `_pipeline_runs/scene04/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 5 は最終カメラ速度と各4mの段間、右の支持腕と機体の親子関係を継承」。
- Mac本番完了。432コマ、18秒。制作コミット `5db7ff9`。

### Scene 5 v2

- 19〜22。前作の段と右塔、v2機器、5基のノズルをキーフレーム制御。Tripo追加なし。噴流、放水、支持腕、灯具と終端の白を調整。静止画4回目4/4、動画4回目4/4。EEVEEで影バッファ警告と黄変があり、再描画照合で黄変を解消。全144枚と原画288コマの干渉を検査。試写の飛沫はやや粗い。
- [Drive本番一式](https://drive.google.com/drive/folders/1amoUSHFxEP8G604AJdD3uHhbln0ViHqD) はSHA一致、パック画像69、外部依存0。
- 検査記録は `_pipeline_runs/scene05/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 6は試写f288の白から月面に移行。カメラは継承しない」。
- Mac本番完了。288コマ、12秒。制作コミット `eff0042`。

### Scene 6 v2

- 23〜25。v2着陸船、女性飛行士1人、青金の国際探査旗、月面と地球。Tripoの旗立てを胴・首・右腕に使用。静止画4回目5/5、動画2回目3/3。旗竿の継ぎ手、影、地球の出現を修正。96枚全固有、192原画で足滑り・握りの交差0、前作白と試写冒頭は画素一致。粉塵は控えめ。
- [Drive本番一式](https://drive.google.com/drive/folders/1_j0PVeqOVELi5TX0HYRGDTPVMLirrH7I) はSHA一致、画像52、外部依存0。再構築はscene6_v2、原画計測はscene6_metrics、2回目のカメラ補正はscene6_arc.py -- --saveの順。
- 検査記録は `_pipeline_runs/scene06/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 7はScene 6 f191/192の65骨と金面・開口・殻・光源を継承し、同じバイザーへ接近」。
- Mac本番完了。192コマ、8秒。制作コミット `6d0cb79`。

### Scene 7 v2

- 26〜31。月面の最終姿勢からバイザーを抜け、操縦士、AURORA、火星と題字、暗転へ。Tripoの操縦動作を `assets/motion_cache/scene07_p3_04_pilot.fbx` に保存。握りと座席、バイザーの縁を修正。共通組立で見つけた前翼の約36mmの隙間に対し、Scene 7で4翼の取付金具を追加。Scene 1は既存版を保持。
- 静止画3回目と試写2回目で合格。全132コマ復号、264原画計測。バイザー通過付近の角加速度と遠景の加速は警告あり。比較画では動きの飛びなし。接触検査は全方向を網羅していない。
- [Drive本番一式](https://drive.google.com/drive/folders/12mm5c4N45eBVC5tsZvJHUBsxsV3_ovpL) はパック画像126、外部依存0。`_pipeline_runs/scene07/` の `keyframes_iter_3.png`、`motion_sheet_iter_2.png`、`motion_metrics_iter_2.json`、`review_log.json` に記録。最終カメラと累積FBX一覧は `handoff.json` に保存。
- Mac本番完了。264コマ、11秒。制作コミット `ae0ce3a`。

### 2026-12-21 全7シーンの本番と再開手順

- Drive接続待ちを解消し、Scene 2冒頭でユーザーの指示によりローカルに切り替えた。Colab L4を停止し、サーバー側の稼働セッション0を確認。Driveの書き込みはRenderWork内に限定。旧連番は残し、Scene 2から7までMacで1コマ目から順に描画。Scene 1のみT4版。再実行にColabは不要。
- MacのMetalを利用できる権限で、リポジトリ直下から `python3 tools/previs_onecut/previs_local.py` を実行。Blender 5.3.1、パック済み入力・監査JSON、Scene 1完成版、ffmpeg（環境変数 `FFMPEG` または `scene01/ffmpeg.path`）を使う。Scene 2初回は6.547秒。Cyclesの光線追跡とOpenImageDenoiseの両方がApple M5 Pro Metalで、CPUデバイスは無効。煙が重いScene 5は合計約9時間45分。
- 出力基点の `sceneNN/metal_frames/` にPNG、設定、進捗とSHA-256を保存。再実行時に全2,148枚を照合し再描画なしで結合。本番MP4は `sceneNN/sceneNN_720p24_final.mp4`。Scene 5の281〜288枚目とScene 6の冒頭にある白転中の同一復号画は、別々に描画したPNGに由来。全PNGのハッシュはシーン内で固有。
- `Dear_Mars_720p24_final.mp4` は無音、H.264、1280×720、24fps、2,412枚、100.5秒。全編復号、連続PTS、個別版との全フレーム一致を確認。`master_check.json` にSHA-256を保存。試写通し版は `Dear_Mars_480p12.mp4`（1,206枚）。
- `joins_720p.png` に全境界の前後を保存。Scene 4の最初の12枚は海面中央だけ前作終端から徐々に反射を強め、平均絶対輝度差を10.21から0.88へ軽減。全境界は順に0.49、4.35、0.88、1.99、0.01、1.42（255段階）。補正前の `Dear_Mars_720p24_direct.mp4` も保存した。
- 本番代表画と境界を目視し、Python構文検査と `bash tools/check.sh` 合格（Flutter 711件）。本番全編の等速目視、実行中の強制終了試験、iOS実機は未実施。ユーザーによる映像採用判断は別途。
