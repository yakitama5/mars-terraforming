# F-1 の引出線を右上のベルへ結ぶ

[初回審査](../reviews/drawing01.md)のF400・423・424で矢じりが外枠と重なった。紙面の原画で右上ベルの右下縁 (540.5, 626.5) を指す。既存の鉛筆の線を始点から逆に延長し、外枠の外 (580.19, 631.26) で折る。傾き0.12の細線が枠を横切る。長さ12.6、幅9画素の三角を枠の内側に収めた。文字・下線・筆線の軌道と濃さはdrawing25Bを維持し、道具とbench29の手・袖・灯具等の処理を引き継ぐ。

## 測定

[投影比較](../../assets/v6_retake_assets/arrow34/test1/projection.png) ／ [測定値](../../assets/v6_retake_assets/arrow34/test1/report.json) ／ [全時刻](../../assets/v6_retake_assets/arrow34/test1/projection.json)

- 背景BlenderのCPUで書斎の材質を構築した。F17〜468の452コマで、筆跡の長さ・濃度・芯の誤差などの記録と、筆線・文字・下線の投影範囲・遮蔽数がdrawing25qa/test3と一致。
- 鉛筆の移動中のF307は定規が矢先を覆う。F327〜357と364〜435では筆跡が完成し、測定点すべてが見える。F358〜363は定規が横切り、F360〜362で三角の頂点すべてが隠れる。F452で濃度0.5。
- 比較図はF330・350・370・400・423・424を上から並べ、各段に2倍と等倍を示す。左2列は1280×720、右2列は854×480。各組の左がdrawing25B、右がarrow34A。原画の紙面をカメラへ投影し、三角と線分を1画素当たり64点で計算した。右2列の三角の底辺は3.18〜4.58画素、外枠の最寄りの暗い画素中心から三角までの距離は1.51〜2.15画素。矢先を除く線の軸は枠を横切る。
- 画像は照明・遮蔽物・レンズ・圧縮を含めない幾何比較。描画時間の比較と実画の可読性は未検証。特にF330・370と正対するF400・423・424で、ベルを指す先端と外枠の間に紙色が残るかを撮影後に確認する。

## 実行

tools/previs_onecut を起点とする。CPU検査の出力名は未使用のものにする。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/arrow34/validate.py -- test2
bash retake_v6/py.sh retake_v6/arrow34/projection.py test2
```

以下は親が直列で撮影する。撮影前の検査では描画の呼出しを外し、起動先・masterV6_01に記録された全入力の署名・両方の範囲とstudio.pyの拡張後の構文を確認した。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/arrow34/run.py arrow34A 'frames:290,307,330,350,370,423,424,452;trace:307' final
python3 -B retake_v6/serial.py python3 -B retake_v6/arrow34/run.py arrow34A 'frames:17..469' final
```
