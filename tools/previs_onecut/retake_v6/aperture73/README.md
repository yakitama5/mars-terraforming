# I27e　発射台の被覆率

主題は塔の手前と奥に広がる蒸気を割って上昇する機体。[I27d の指摘](../reviews/plume04.md) に対し、[等倍](../../assets/v6_retake_assets/aperture73/lens/detail.png) は上から物理 F419・442・503・527 の順、[幅240px](../../assets/v6_retake_assets/aperture73/lens/look.png) は F265・419・442・481・503・527・595 の順。左が plume04、右が今回。各原板は launch26WYZ、現像済みの合成前画素を全て照合した。

深度4点が F516 で1点に戻り、旋回後は追加光にレンズ積分がなかった。さらに原板と重複する噴流を減らす処理が、未積分の蒸気比率から細い線を復元していた。[深度](../plume27/volume.py) は F282 以降、最後まで2×2。各露光で深度差のある輪郭を最近・最遠から求め、[点像](../depth63/lens.py) は旋回時と同じ近似値 σ1.36px で散乱光・透過率・蒸気・噴流の各寄与を積分。原板はそのまま。手前の金属で背景の炎まで素通しになるため、合成時に高透過側から前景色の下限を推定し、混入した炎の増分へ背景側の透過率を適用した。前景の反射にも影響し得る近似で、噴流のある深度境界だけが対象。

|表示輝度|plume04|今回|
|---|---|---|
|[F442 支柱](../../assets/v6_retake_assets/aperture73/lens/edge442.png) x724–727 y607|163・155・187・143|173・159・152・135|
|[F503 塔](../../assets/v6_retake_assets/aperture73/lens/edge503.png) x209–210 y434|172・25|150・117|
|[F527 塔](../../assets/v6_retake_assets/aperture73/lens/edge527.png) x269–271 y637|24・153・19|67・72・61|

拡大図は左から合成前・plume04・今回。光の段差を抑えた。支柱の頭部は暖色のにじみが残る。F527 の初回試行で蒸気・噴流比率を外すと 61・99・51。今回の方が原板の鉄骨の柔らかさに近い。

[再検査](../../assets/v6_retake_assets/aperture73/lens/report.txt) で周囲5×5の中央値より暗い最大差は F527 右で6.01→5.23、F503 左で8.34→7.21、F595 右で23.68→23.09。F503 と595 は比較画像の下50行を測ったため旧記録と矩形が異なる。F442 右煙と F265 の全画面は差0、飛沫を維持。F527 x495–694 y550–719 の全成分248以上は両版0%。CPU 5スレッドの現像込みで F442・503・527 は13.17・14.73・11.65秒。並行負荷あり、旧版との速度差は未測定。

[境界](../../assets/v6_retake_assets/aperture73/continuity.json) は WYZ に F515〜517 がないため、同一軌道の masterV6_01 の記録と WYZ の配管で追加光だけを検査。各3露光、透過率平均0.6670→0.6729→0.6792、隣接差の絶対値平均0.02322・0.02320。新原板の連番合成・等速確認・独立審査は別途。

再現は tools/previs_onecut から NumPy・OpenCV のある Python で行う。既存の CPU 用 OpenVDB 読み込みを使用。

```sh
export PYTHONPATH=retake_v6/director
python3 -B retake_v6/aperture73/measure.py lens 442 527 503 419 595 265 481
python3 -B retake_v6/aperture73/compare.py
python3 -B retake_v6/aperture73/continuity.py
```
