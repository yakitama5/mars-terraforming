# 追走から夕暮れへの原画再撮影

走るマンモスから引いて谷を見せる。地平に近い草の発光だけを調整するため、カメラ、露光、照明、前景の草、空、役者の時刻は v4 のままにする。ここで作るのは光学処理や照明の引き継ぎを行う前の原画。C/01 の完成コマとは直接置換しない。

| 章 | v4 の原画 | 現行の章内番号 | 通し G |
| --- | --- | --- | --- |
| S2 | final01 F739〜755 | F707〜723 | 1067〜1083 |
| S2 | final02 F756 | F724 | 1084 |
| S3 | final01 F1〜31 | F1〜31 | 1085〜1115 |

## 実行

作業ディレクトリは tools/previs_onecut。dry は材質変更前、check は変更後を描画せずに検査する。両方とも v4 の設定検査に必要な GPU 指定値だけを保持し、Metal デバイスは選択しない。章ごとに 1 本ずつ順次 Blender を起動する。

```sh
python3 -B retake_v6/heritage38/run.py base38 'S2:739..756;S3:1..31' dry
python3 -B retake_v6/heritage38/run.py test38 'S2:739..756;S3:1..31' check
python3 -B retake_v6/serial.py python3 -B retake_v6/heritage38/run.py orchard38A 'S2:740,748,755,756;S3:1,2,7,14,19,24,28,31' final
python3 -B retake_v6/serial.py python3 -B retake_v6/heritage38/run.py orchard38A 'S2:739..756;S3:1..31' final
```

保存先は assets/v6_retake_assets/heritage38/テイク名/S2 または S3。章内の番号は v4 のまま昇順で撮影する。モードや材質、コードを変えたらテイク名も変える。

- heritage.json に撮影条件とコード指紋、check と final では loam.install の戻り値と loam.py の SHA-256 を保存。S3 の settings.json と shared.json は v4 の再現性の照合用に別途生成する。
- dry.log と audit/####.json に非描画時の照合結果を保存。コマ内の device や oidn_gpu は v4 の設定値。実行の有無は heritage.json の mode で判別する。
- final は cycles.log に Metal と OpenImageDenoise の出力を保存。BEGIN_FRAME と SHOT の間に Apple M5 Pro の Metal によるパストレース、同機でのノイズ除去、OpenImageDenoise の種類の記録を要求する。確認後に frames/####.pending を .json に確定する。再開時は画像の SHA-256 と撮影条件、照合結果が一致したコマをスキップする。
- S2 は stage.blend から照明と草を再構築。F756 だけ final02/qa/handles.json からカメラの補間を復元し、露光区間の全257点を照合。S3 は land.blend と still03.Take を使用する。各コマの camera、lighting または lamps、草の構成、S2 の表示対象と除外対象、S3 の空・海・グレア・粒子の時刻などを原画 JSON と照合し、元画像の SHA-256 も確認する。

## 2026-12-28 非描画検査

Blender 5.3.1 で audit38A（材質変更前）と audit38B（変更後）を順番に検査した。両方とも S2 の18コマと S3 の31コマが v4 の照合条件を満たした。2テイクの全 JSON から heritage_sha256 と loam_sha256 だけを除くと全49組が完全一致。S3 の settings.json、shared.json も v4 とバイト単位で一致した。S2 は61,489株、S3 は谷を拡張した64,373株。loam.py（9f42dbf8a974b456356b1c48fcbb98e2fe140407bbfc173e82ccee750646b95d）は S2 の108ノード、S3 の131ノードにそれぞれ44ノードを追加した。

指定2種類のコマ列、重複・範囲外・逆区間の拒否を確認。v4 の既存ログで実行記録の判定条件を確認した（S2 final01 568件、final02 3件、S3 final01 211件）。この検査では描画していない。新しいシェーダーのコンパイル、画質、フリッカー、撮影時間、実撮影の中断再開は未検証。試し撮りでは夕景への境界の前後、遠景の白飛び、意図しない手前の変色を確認する。

I35b からは第3章を F1〜103（G1085〜1187）へ延長。照明が落ちる途中で斜面の材質が戻るのを避けた。[現像手順と風の時計](../sward37/README.md#生え際と風の時刻) を参照。
