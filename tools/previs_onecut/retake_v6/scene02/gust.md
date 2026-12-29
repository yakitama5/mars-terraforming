# I01j　風でしなる上部と着地後の小穂の反動

[前稿の審査](../reviews/I01i.md) に対し、穂先の幅、風が稈に伝わる向きと速さ、着地時の小穂と芒の姿勢を変更した。原板は scene02/motion01。固定三脚、焦点、揺れの拍、根の位置、F541の足底、地面の支持と風の下部は I01i と同一。Oat12を撮影した入力を保持する。I01j のキャッシュは [branch07](../../assets/v6_retake_assets/scene02/branch07/) にある。

## 実装

- [gust_model.py](gust_model.py) で稈を節35から上へ等長の12区間に分け、風が上端に達するまでの遅れを最大約1.65コマとした。風の向きと周期は従来の2成分を継承。F538.55から脚の進入方向に合わせて穂首を曲げる。節の戻り、枝の回転、芒のしなりを別にした。49本の枝に付けた147粒は各枝を基準とした姿勢を維持し、風と荷重による角度は各枝の向き、分岐位置、長さで変わる。隣と接近する7本は反動を37%に抑制した。芒は地面で長さを保ったまま回る。力学シミュレーションではなく、実形状への回転と補間による演出。
- [gust_rig.py](gust_rig.py) で上部の稈と小穂、支持枝、芒に同じ時間の変形を適用。主穂だけを照らす逆光をF451で7.25から10.1へ強め、F541は6.4に戻す。周辺の9穂には適用しない。前稿で植え直した110株に加え、主穂と交わる Steppe 0 の58株を踏圧前から移動し、Steppe 1 の4株と短草の2枚の葉を初期形状から短くした。
- [gust_check.py](gust_check.py) は原板の実リグから風324時点と踏み込み182時点を記録する。[gust_neighbors.py](gust_neighbors.py) は全506時点で周囲の9穂、Steppe四層、短草と主穂の交差を確認。[gust_report.py](gust_report.py) は各区間で稈・枝・支持枝・籾・芒を包むカプセルの共通分離面を調べる。隣接する接合部は除外。分離余裕が0.06mmを下回るときは補間区間を最大8分割し、両端の中心線と半径を補間して再検査する。

## 測定

[集計と露光内の値](../../assets/v6_retake_assets/scene02/branch07/summary.json) に原画入力の SHA-256、露光17枚×5時点、分離と剛体近似の残差を保存した。投影幅は oat12 の F451 のカメラで投影した0.3〜99.7百分位。F395.5と419.5の水平値も同じカメラを使った。

| 項目 | I01i | I01j |
| --- | ---: | ---: |
| F451の穂の範囲 px | 41.6 × 154.4 | 57.3 × 167.7 |
| F395.5→419.5 軸先水平移動 px | 12.5 | 34.83 |
| 区間35・40・45の傾斜の変動幅 ° | 各0.00023 | 6.10・7.99・9.99 |
| F536に対する単一剛体近似からの F543 の最大ずれ mm、籾・芒 | <0.001・0.69 | 7.09・11.01 |
| F543→544→545の軸先高さ mm | 10.34→23.23→13.57 | 8.93→23.89→13.31 |

区間ごとの143,362組で未分離0、最小余裕0.0604mm。全支持枝の長さ変動幅は最大0.01044mm。芒を含む穂の床間隔は最小0.296mm、支持枝4.063mm。F543で4小穂が床から0.55mm以内、F544は0、F545は2。F544の露光の5時点で軸先の高さは22.84、23.79、23.89、23.29、22.16mm。F538.551697で未変形時の最初の4面接触を検出。変形後は体と主穂の交差0。F541まで草の先行倒れ0%、F541.5以降1,856株、範囲外0。根の中心と足底の指定三角形の重心は水平差0。

三角形で調べる体・周辺草・地面は標本間の任意時刻までは保証しない。別の植生ノード、毛皮、原画の明暗や画面での見え、全編、音の判定は別途必要。

## 再現

起点は tools/previs_onecut。既存キャッシュの再検査は次の2本。BlenderとGPUは不要。

```sh
bash retake_v6/py.sh retake_v6/scene02/gust_model.py --verify
bash retake_v6/py.sh retake_v6/scene02/gust_report.py --verify
```

再生成する場合は撮影中を避けて次を順に実行。最初の2本の Blender 検査は初期配置で干渉する草を特定するためのもの。最後の --apply は smoke ディレクトリに撮影入口の照合記録を出す。各プロセスでCPUのジオメトリ測定だけを実施する。

```sh
scene2_geometry() {
  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene02/motion01/stage.blend --python-exit-code 1 -P "retake_v6/scene02/$1.py" -- "${@:2}"
}
bash retake_v6/py.sh retake_v6/scene02/gust_model.py
scene2_geometry gust_check --identify
scene2_geometry gust_neighbors --identify
scene2_geometry gust_check
scene2_geometry gust_neighbors
bash retake_v6/py.sh retake_v6/scene02/gust_report.py
scene2_geometry gust_check --apply
```

plate.py では jointed 分岐のうち oat13 で gust_rig を grain_rig として読み込み、gust_model.py と gust_rig.py を撮影記録の対象に加える。側面を撮る対象に oat13 を加える。撮影の実行は親の直列キューに限定する。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat13 391,397,421,437,451,470,498,522,536,538,539,540,541,542,543,544,545 preview 1
```
