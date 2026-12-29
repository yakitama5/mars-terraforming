# S5　体積の積分条件と画質の独立比較

**VOLUME PASS　720p原画6組。** [I08n](I08n.md)で確認した蒸気の重なりと、噴射が金属を照らす関係を維持。最も差が見えるのは左の濡れた床の橙の反射。立体感や材質の読み取りを損なう変化は見つからなかった。改善回数に含めない対照実験。連続映像の合否は保留。

[絵コンテ20〜22](../../assets/v6_retake_assets/reviews/I08k/boards.jpg) ／ [実写の観察](../design/README.md#5点火から機体が動き始めるまで) ／ [撮影条件の検討](../../assets/v6_retake_assets/master_tests/throughput/README.md) ／ [幅240pxで左01・右02、表順](../../assets/v6_retake_assets/reviews/volume01/small.png) ／ [独立計測](../../assets/v6_retake_assets/reviews/volume01/local.json) ／ [撮影担当の計測](../../assets/v6_retake_assets/scene05/stockJet02/integration/compare.json)

## 同じ時刻で比較した原画

01は全て刻み倍率0.35・上限88。表の倍率と上限は02。差は0〜255で全画面RGB平均絶対差、ΔYは表示値の輝度平均の差（02−01、0.2126R＋0.7152G＋0.0722B）。6組とも撮影担当とRGB差の計算が一致。全12枚でRGB全て255の画素は0。所要時間の合計369.71→202.79秒はこの6枚の記録だけで、起動・準備時間は含まない。

| F | 変更前 | 変更後 | 倍率 / 上限 | 差 | ΔY | 秒 | 等倍での確認 |
|---:|---|---|---:|---:|---:|---:|---|
| 345 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0345.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0345.png) | 0.780 / 56 | 1.600 | +0.395 | 35.56→20.87 | 支持腕の先端と翼根の金属光、脚の下の暗部が残る。 |
| 355 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0355.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0355.png) | 0.780 / 56 | 1.461 | +0.303 | 36.86→21.94 | 外へ開いた腕の黄黒と軸、台に落ちる飛沫が分かれる。 |
| 405 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0405.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0405.png) | 0.780 / 56 | 1.440 | +0.575 | 53.30→28.68 | ベル下の縦筋、手前の配管、床の明るい反射を別々に追える。 |
| 478 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0478.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0478.png) | 0.780 / 56 | 1.060 | +0.210 | 198.31→95.83 | 右のひだが少し軟化。巻き返しと奥の暗部は分離。 |
| 597 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0597.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0597.png) | 0.758 / 58 | 0.151 | +0.008 | 22.60→13.94 | 白熱した芯と外炎の間に赤い谷が残り、左の塔にも暖色が映る。 |
| 656 | [01](../../assets/v6_retake_assets/scene05/stockJet01/frames/0656.png) | [02](../../assets/v6_retake_assets/scene05/stockJet02/frames/0656.png) | 0.405 / 84 | 0.082 | +0.001 | 23.07→21.53 | 翼と塔の間に青空。胴の帯、ベルの明るい縁、下流の筋が残る。 |

## F478での奥行きと熱

[右の蒸気](../../assets/v6_retake_assets/reviews/volume01/478-cloud.png) ／ [上縁](../../assets/v6_retake_assets/reviews/volume01/478-lip.png) ／ [ベル](../../assets/v6_retake_assets/reviews/volume01/478-bells.png) ／ [噴射](../../assets/v6_retake_assets/reviews/volume01/478-jet.png) ／ [局所の光量](../../assets/v6_retake_assets/reviews/volume01/light.json)。切り抜きは左から01、02、RGB絶対差の6倍。最後は差の位置だけを見る。

- [I08n](I08n.md)の右上端を720pに換算した左上(830,270)・450×135px。ガウスぼかしの差の標準偏差はσ3.15と13.5pxで9.07→8.30、13.5と42pxで12.76→12.38。同じ帯域の画像の相関は0.982と0.997。噴流側の明るい縁(870,327)・60×44pxは139.49→137.73、奥の陰(979,426)・52×34pxは98.73→102.08。ひだの細かな明暗は弱まる。手前と奥の明度差は35.65残り、薄くなって青空へ抜ける先端、下から巻き上がる厚い層を両方追える。
- 中央手前のベル外側で31.26→31.39、内部から噴き出す根元で112.11→112.18。暗いリブと橙に光る縁の分離が残り、白熱部に黒い隙間や四角い切れがない。白熱の筋と赤橙の外炎は幅240pxでも主役のまま。

## 放水・反射と上昇中の噴射

- [F345右](../../assets/v6_retake_assets/reviews/volume01/345-right.png)・[F355左](../../assets/v6_retake_assets/reviews/volume01/355-left.png)・[F405右](../../assets/v6_retake_assets/reviews/volume01/405-right.png)。口元の白い筋が交差する箇所は両版にある。離れた飛沫や落水は残り、新しい規則的な網目や白い帯は見えない。F355の左の水筋を含む範囲で輝度からσ1pxのぼかしを引いた標準偏差は9.67→9.64。
- [床の反射、左01・右02、上からF345・355・405](../../assets/v6_retake_assets/reviews/volume01/floor.png)。32px角で平均輝度差の絶対値が最大の窓は各コマとも左の脚の右下。左上座標(403,568)で+13.22、(418,569)で+11.89、(398,579)で+12.40。小さな暖色の映り込みが強まる傾向が3枚で共通する。床の継ぎ目や水面の凹凸は読める。
- [F597の根元](../../assets/v6_retake_assets/reviews/volume01/597-jet.png)・[F656の下流](../../assets/v6_retake_assets/reviews/volume01/656-tail.png)。根元を含む(512,334)・208×198pxの輝度差はF597で+0.066、F656で+0.010。下流も筋がひとかたまりになる変化は見えない。

## 検査範囲と残る確認

12枚のPNGと撮影記録、各記録の生成元と各テイクの `negative.json` をSHA-256で照合した。生成元の差は[launch.py](../scene05/launch.py)だけ。支持腕、翼と塔の実面、軌道、カメラ記録も一致。各組の撮影記録の差は生成元・体積・画像ハッシュ・時間だけ。光源23灯、乱数種、露光、飛沫、格子、散乱上限8は共通。1280×720、30fps、中央露光0.5コマ、適応サンプリング最小8・上限24・閾値0.038、OpenImageDenoise。刻み倍率と上限を同時に変えた結果で、各要因の寄与、画素ごとの実サンプル数、反復時のばらつきは未測定。

I08nは854×480・上限10の試写。今回の6組は隣接しておらず、点滅や粒のちらつきは判定できない。BとCの各等速検査でF135〜231と576〜686の設定移行、F345〜405の反射、F406〜462と521〜544の蒸気の出入り、F478→479・505→506の縁と噴射を確認する。F721〜741の煙幕と月面への接続も対象外。審査では実装変更、Blender・GPU使用なし。
