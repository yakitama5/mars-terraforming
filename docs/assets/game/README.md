# ゲーム用 3D モデルの管理

[ゲーム制作](../../game/README.md) ／ [モデル一覧](models.md) ／ [HTML モデル一覧レポート](report/index.html) ／ [台帳](models.yaml) ／ [Tripo の制作記録](tripo.json) ／ [OP のモデルを探す](../op/models.md)

タイトル用の既存3点は [NASA 由来の GLB と出典](../../game/title/title-spacecraft-assets.md) から照合する。ゲーム用の新しい Tripo モデルは [tripo.json](tripo.json) に登録する。アプリへの組み込みには、採用した軽量版の登録とゲーム側の実装が必要になる。

## HTML で見比べる

[HTML モデル一覧レポート](report/index.html)で、100モデルの正面と背面の画像、容量、使用場所、変更前後の差を見られる。検索、絞り込み、並べ替えもできる。通信もサーバーも使わないので、手元のファイルをブラウザで直接開く（`file://`）。macOS では次のコマンドで開ける。

```bash
open docs/assets/game/report/index.html
```

`index.html` は生成物なので直接編集しない。画面を変えるときは[ひな型](../../../tool/game_assets/model_report_template.html)を直し、[生成スクリプト](../../../tool/game_assets/generate_model_report.py)で更新する。

```bash
# GLB を変えたとき: Blender でサムネイルを描き直し、レポートを更新
python3 -B tool/game_assets/generate_model_report.py
# ひな型、台帳、計測値だけを変えたとき: 描画を省いて更新
python3 -B tool/game_assets/generate_model_report.py --skip-render
# 更新せず、GLB・台帳・画像との一致と、私的なパスの混入を検査
python3 -B tool/game_assets/generate_model_report.py --check
```

`.fsceneb` の容量はビルドで変換した結果から読む。GLB を変えたら、先に Web プレビューなどをビルドする。Blender の場所は環境変数 `BLENDER` で変えられる。

## 保管先

| 内容 | 制作機での配置 | 保管 |
| --- | --- | --- |
| Tripo の参照画像・書き出し原本・Blender 編集版 | `.game-models/<asset_id>/` | 本人用 Drive の `Dear Mars/ゲーム制作/3Dモデル/<asset_id>/`。Git 管理外 |
| ゲームに入れる軽量版 | `assets/game/models/<asset_id>.glb` | 公開できることを確認した GLB を Git に登録 |
| タイトル用の既存素材 | `assets/title/spacecraft/` | Git。上の出典を維持 |
| 状態・取得 ID・照合値 | `docs/assets/game/tripo.json` | Git。モデルごとの記録 |
| 一覧と台帳 | `docs/assets/game/models.md` と `models.yaml` | [生成器](../../../tools/model_catalog.py)で更新 |

[ビルドフック](../../../hook/build.dart)が変換対象を探すため、制作原本は `assets/` の外に置く。公開リポジトリに署名付き URL、アカウント、認証情報や非公開の画像を記録しない。Drive は本人だけがアクセスできる状態を維持する。

## Tripo の制作から実装まで

`tripo.json` の `models` に制作 ID ごとに1件ずつ追加する。小文字の英字で始まる英数字と `_`、`-` を使う。例えば `habitat_a_v01` とする。形や用途の異なる版を残すときは別 ID とする。

| status | 対応する記録 |
| --- | --- |
| `planned` | `asset_id`、`category`、`status` を記録。まだないファイルや ID は省略する |
| `generating` | 発行された `tripo_task_id` を記録。生成元の画像があれば `references` の配列に登録する |
| `ready` | `tripo_model_id`、`drive_folder_id`、`source` を記録。Blender 編集版は `edit` に記録できる |
| `adopted` | `runtime` に Git 管理の軽量版の相対パスを追加。ゲーム本体への読み込み、縮尺、マテリアル、性能は実装側で確認する |

分類は `buildings`、`vehicles`、`characters`、`environments`、`props`、`spacecraft`、`celestial_bodies`、`other` から選ぶ。参照画像はテキスト入力だけで生成した場合は省略できる。

`source`、`edit`、`references` の各ファイルには下記の4項目を記入する。ファイルを登録する時点で、制作 ID ごとの親フォルダの `drive_folder_id` も必要になる。画像と GLB の対応は制作 ID と完全な相対パスで照合する。

| 項目 | 内容 |
| --- | --- |
| `file` | そのフォルダに置くファイル名。英数字、ピリオド、ハイフン、下線を使用。原本は FBX または GLB、編集版は BLEND、画像は PNG、JPEG、WebP |
| `drive_id` | 個々のファイルの取得 ID。ファイル名や親の ID とは区別する |
| `bytes` | 実ファイルのバイト数を整数で記録 |
| `sha256` | 取得したファイルを照合した SHA-256（小文字64桁） |

以下は計画中の1件を登録する書式。計画を決めてから登録し、生成を依頼されたときに Tripo を使う。

```json
{
  "asset_id": "habitat_a_v01",
  "category": "buildings",
  "status": "planned"
}
```

生成後は本人用フォルダに原本を保存し、親・ファイル名・サイズ・非共有・SHA-256 を確認する。軽量版は Blender で縮尺と原点、形状、法線、UV、材質を確認して書き出す。加工元は `source` → `edit`（ある場合）→ `runtime` の順で一覧に反映される。OP の制作表と棚卸しを更新する必要はない。

[登録検査](../../../tools/game_models.py)では、手元の絶対パスや一時 URL が埋め込まれた GLB、外部のテクスチャやバッファに依存する GLB、台帳にある非公開原本と同一のファイル、元の参照画像と完全に一致する埋め込み画像を検出する。圧縮や再加工でバイト列が変わると同一性の照合はできない。コミットする前にモデルとテクスチャの公開範囲を確認する。

## 量産パイプライン

Issue #73 の100モデルは[計画](../../../tool/game_assets/catalog_plan.json)に制作 ID、予算、生成文をまとめている。[軽量化](../../../tool/game_assets/optimize_glb.py)、[保管と登録](../../../tool/game_assets/register_assets.py)、[容量の検査](../../../tool/game_assets/check_budget.py)の順に実行する。

```bash
/opt/homebrew/bin/blender --background --factory-startup \
  --python tool/game_assets/optimize_glb.py -- --asset <asset_id>
python3 -B tool/game_assets/register_assets.py --asset <asset_id> --update-catalog
python3 -B tool/game_assets/check_budget.py
```

全点を作り直すときは[一括処理](../../../tool/game_assets/optimize_all.py)を使う。複数の Blender を同時に動かし、失敗した制作 ID を最後に示す。

```bash
python3 -B tool/game_assets/optimize_all.py --fallback-source-dir <原本の置き場>
```

- 原本は `.game-models/<asset_id>/source.glb` を優先し、なければ `--fallback-source-dir` の同じ配置から読む。どちらも変更しない。
- Tripo で生成したら、`.game-models/<asset_id>/` に `source.glb` と、`tripo_task_id`・`tripo_model_id` を書いた `tripo_meta.json` を置く。軽量化と登録は `--all-ready` で一括実行できる。
- 軽量化では三角形を減らした後に UV を展開し直し、BaseColor、ORM（R=遮蔽、G=粗さ、B=金属度）、接空間の法線の3枚を焼き付ける。原本の UV を残す方法は、継ぎ目の色がにじみ、頂点の上限も使い切るため採用しない。
- 原本に PBR の画像があれば転写する。BaseColor だけの原本では、色と高さから材質を推定し、濃淡から細かな凹凸を加える。推定なので、実際の材質と異なる場所が残る。
- 接地面は除く。三角形の上限を超えるときだけ、水平幅の3%未満の独立部品も除く。画像はすべて PNG で埋め込み、ビルド時の KTX2 だけで圧縮する。容量を抑えるため、8bit 値を BaseColor は3、ORM は8、法線は4の幅に丸める。
- 法線画像が表示の問題を起こしたときは `--no-normal-map` で省ける。
- 既定の条件で形が崩れるモデルは、計画の `speck_size`（省く小部品の大きさ）、`sharp_angle`、`uv_angle`、`ground_cut`（除く底面の高さ）で個別に調整する。原本の地面に穴があれば `floor_patch` と `floor_inset` で内側に床板を足す。微小な貫通穴が多く面を減らせない原本は `voxel_size` で形状だけを作り直す。小部品が頂点の上限を使い切ると、基礎のような大きな面が欠けることがある。
- 作り直した原本は `source.glb` として保管し、同じ Drive フォルダの旧版は `source_v01.glb` に改名して残す。台帳は採用中の原本だけを指す。
- 登録では原本を Drive に保管し、取得し直した SHA-256 と、所有者以外に権限がないことを確認する。`--update-catalog` は採用した GLB を `git add` する。
- `gdrive` は `/opt/homebrew/bin/gdrive` を使う。PATH に同名の別コマンドがある環境では、未ログインと表示されることがある。

### Phase 0 の実測（2026-12-30）

Tripo の Smart Mesh `Nexus-v2.0-20260801` を、三角形、上限2,000〜2,500面、標準テクスチャ、PBR なしで使用した。

| 制作 ID | 三角形 | 頂点 | 画像 | GLB (bytes) | `.fsceneb` (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `mars_hab_dome_v1` | 1,100 | 1,705 | 256px | 102,204 | 128,320 |
| `mars_hab_ug_v1` | 1,100 | 1,747 | 256px | 101,656 | 125,552 |
| `mars_ice_mine_v1` | 1,019 | 1,932 | 256px | 109,032 | 132,992 |
| `mars_greenhouse_v1` | 1,100 | 1,726 | 256px | 101,604 | 123,912 |
| `mars_workshop_v1` | 1,100 | 1,868 | 256px | 101,752 | 125,784 |
| `mars_power_solar_v1` | 1,099 | 1,900 | 256px | 105,372 | 132,128 |
| `veh_const_rover_v1` | 568 | 1,094 | 256px | 67,512 | 109,832 |
| `veh_const_crane_v1` | 501 | 1,077 | 256px | 78,580 | 112,880 |

頂点の上限を Tier A 2,000、Tier S 2,800 に増やし、接写する主力車両4点の画像を 256px にした後の値である。

100モデルの予測は GLB 8.68 MB（上限15 MB）、`.fsceneb` 11.35 MB（上限12 MB）。Tier B の実測が 256px の車両2点だけなので、128px が中心の残りを大きめに見積もっている。Tier S と C は未計測で、三角形数から按分した。128px の Tier B と Tier S を数点作った時点で予測を見直す。

### Phase 1 の完了（2026-12-30）

Phase 0 と合わせて52点（#001〜#052）を採用した。原本と軽量版を並べて描画し、次の点を作り直した。

| 制作 ID | 採用版 | 理由と対応 |
| --- | --- | --- |
| `mars_workshop_v3` | v02 | 屋根の裂けと床の穴。屋根と一枚床を明示 |
| `const_frame_ug_v1` | v02 | 坑口を開いた形に変更 |
| `const_frame_dome_v1` | v03 | v02 は頂部が裂けて不採用。三角形の網目をやめ、太い縦リブと水平リングにした |
| `const_frame_ice_v1` | v01 | 原本は変えず、`speck_size` などの調整で基礎の欠けを解消 |
| `veh_mars_mobile_crane_v1` | v02 | ブームが途切れ、部品が浮いていた |
| `const_scaffold_v1` | v02 | 板が崩れていた。色のにじみを防ぐため 128px の画像を追加 |

52点の実測は GLB 3.88 MB、`.fsceneb` 3.89 MB。100モデルの予測は GLB 8.19 MB（上限15 MB）、`.fsceneb` 8.70 MB（上限12 MB）で、Tier と画像サイズの組み合わせごとに平均すると 8.22 MB と 8.86 MB になる。

当時は `const_frame_power_v1` と `const_frame_ug_v1` に火星に合わない緑色が残っていた。次の Phase 2 前半で作り直した。Phase 1 の追加分は単体の描画だけを確認しており、都市画面での向き、大きさ、建築の演出との重なりは未確認。

### Phase 2 前半（2026-12-30）

地球の14点、月の8点、研究施設の2点（#053〜#076）を追加し、採用は76点になった。月の8点は灰色のレゴリス、研究施設の2点は無地のコンクリート基礎とし、草地を入れない指定を生成文に加えた。原本と軽量版を表から、軽量版を裏からも描画し、次の点を作り直した。

| 制作 ID | 採用版 | 理由と対応 |
| --- | --- | --- |
| `const_frame_power_v1` | v03 | 緑の地面を赤茶のレゴリスとコンクリートに変更。v02 は地面に大きな穴があり不採用 |
| `const_frame_ug_v1` | v03 | 緑をなくし、開いた坑口を維持。手前の地面に小さな穴が残る |
| `earth_industry_v2` | v02 | v01 は敷地に複数の穴。途切れない一枚の敷地を明示 |
| `earth_river_bridge_v1` | v02 | v01 は片端が欄干でふさがっていた。両端を開けた対称形を明示 |

以前採用していた `const_frame_power_v1` の v01 と `const_frame_ug_v1` の v01・v02 は、Drive に旧版として残した。今回生成して不採用にした版は制作機だけにあり、Drive には保管していない。

76点の実測は GLB 6.41 MB、`.fsceneb` 6.83 MB。100モデルの予測は GLB 8.21 MB（上限15 MB）、`.fsceneb` 8.69 MB（上限12 MB）。

この時点の確認は単体の描画と Web ビルドまで。都市画面と iOS では、100点の完了後に確認した。`const_frame_ug_v1` の穴が都市画面で目立つかを見て、作り直しを判断する。

### Phase 2 後半と100点の完了（2026-12-30）

研究施設の11点、宇宙機の2点、地球と月の車両・自然物・小物の11点（#077〜#100）を追加し、100点すべてを採用した。地球の樹木・公園・岩と地球の車両を除く17点は、草や植物を入れない指定を生成文に加えた。次の3点を作り直した。

| 制作 ID | 採用版 | 理由と対応 |
| --- | --- | --- |
| `fac_r05_ice_rig_v1` | v03 | v01 は基礎が裂けて欠けていた。全体を載せる一枚の厚い基礎を明示。v02 は Tripo 側で生成に失敗し、同じ生成文で再実行した |
| `sc_lunar_shuttle_v1` | v02 | v01 は脚につながらない接地板が浮いていた。4脚と支柱の接続を明示 |
| `env_earth_tree_broad_b` | v02 | v01 は葉の角が多く頂点の上限を超え、調整すると葉がちぎれた。丸い塊の樹冠に変更 |

不採用の v01 は制作機だけにあり、Drive には保管していない。

100点の実測は GLB 8.24 MB（上限15 MB）、`.fsceneb` 8.84 MB（上限12 MB）。上の各段階にある予測値は当時の記録で、この値が最終の実測になる。Tier 別と分類別の内訳、演出の仕様、残る検証は[都市の Tripo モデル](../../game/city/tripo-3d-assets.md)にまとめた。

### Issue #87 の高品質化（2026-12-30）

全100点を作り直した。変更前の値は [baseline_metrics.json](../../../tool/game_assets/baseline_metrics.json) に残した。

| 項目 | 更新後の実測 |
| --- | --- |
| 三角形の合計 | 180,253（変更前 89,150） |
| BaseColor | 512px 60点、256px 40点 |
| PBR | 100点すべてが BaseColor・ORM・法線の3枚を持つ |
| GLB 合計 | 33.15 MB（上限 38 MB） |
| `.fsceneb` 合計 | 35.19 MB（上限 36 MB） |

Tier 別の上限と平均は[都市の Tripo モデル](../../game/city/tripo-3d-assets.md#現行の品質と容量issue-87)にまとめた。

- 火星の主役8点（`mars_hab_dome_v1`・`v3`、`mars_hab_ug_v1`、`mars_greenhouse_v1`、`mars_ice_mine_v1`、`mars_workshop_v1`、`mars_power_solar_v1`、`mars_power_rtg_v1`）は、Tripo の HD `v3.5-20261108`、上限15,000面、4Kテクスチャ、PBR ありで再生成した。旧原本は各 Drive フォルダに `source_v01.glb` として残した。
- 残る92点は以前の原本から焼き直した。原本の三角形が予算より少ないモデルは増えない。
- KTX2 の容量は、ほぼ画素数で決まる。すべての Tier A の ORM と法線を256pxにすると `.fsceneb` が上限を超えるため、256pxは再生成した8点と、地球を除く Tier S に絞った。512pxの車両・宇宙機は主力の6点だけとした。
- `const_frame_ug_v1` の地面の穴と `fac_r05_ice_rig_v1` の縁の裂け目には、内側に床板を足した。裂け目の輪郭は残る。
- Web では8点を並べて描画し、法線と ORM の表示に破綻がないことを確認した。都市画面でも火星 M1 の全景と接写を目視した。
- 最終版（`_CityMesh.tube` 修正後）で、iOS `iPhone 18 Pro` シミュレーターの統合テスト3本、Web ビルド、全自動検査を再実行済み。すべて合格した。目視した版は[箱庭の記録](../../game/city/diorama-quality.md#検証)に示した。実機での描画負荷、発熱、GPU メモリは未確認。
- `mars_hab_dome_v3` の広場には、生成文にない植え込みが付いた。放置型のドーム居住地区 Lv.3 の、発展した段階の姿として現版を採用する。将来の差し替え候補とする。

### 都市画面への組み込み

- [カタログ](../../../lib/rendering/city_model_catalog.dart)が、区画の状態から制作 ID と代替の版を決める。[ローダ](../../../lib/rendering/city_game_models.dart)が表示中の天体の分だけを読み、未生成や読み込み失敗のモデルは従来のコード生成メッシュで表示する。
- 計画に ID がある GLB は、ファイルを追加すれば次のビルドから使われる。画面側の変更は要らない。
- [建築の演出](../../../lib/rendering/city_construction_animator.dart)は新設と建て替えが2.20秒、増強と工事中からの完成が1.65秒。初回表示、都市の切替、再起動では再生しない。

2026-12-30 に Web のプロファイルビルドで、火星6種の接地と縮尺、新設と建て替えの4段階、地球・月の代替表示、放置型の予約と工事中を確認した。当時は基礎・骨組みなど未生成の92点を代替表示だけで確認した。

100点がそろった後、同じ日に iOS シミュレーター（iPhone 18 Pro、iOS 27.2）と Web のリリースビルドで確認した。

- iOS では `turn_city_test.dart`、`city_progression_test.dart`、新しい [`city_3d_animation_test.dart`](../../../integration_test/city_3d_animation_test.dart) の3本が合格。3天体の建物の接地、4段階の演出、天体の切り替え、読み込んだモデルの解放を検査し、画像でも目視した。
- Web では `main_turn.dart` と `main.dart` の両方で、WebGL のエラーと外部への通信がないことを確認した。
- 2回目以降の演出で例外になる `Ticker` の不具合を直した。
- Issue #72 の画面と統合した後、コミット `068cf6d` で iOS の3本が再び合格した。ターン制では、報告を閉じてから建築の演出を再生する。
- 圧縮した画像のモデルは iOS で正しく表示された。端末は ETC2 と ASTC に対応し、どちらへ変換されたかは未確認。
- iOS 実機での表示、描画速度、GPU メモリ、発熱は未確認。

原因、所要時間、残る制約は[都市の Tripo モデル](../../game/city/tripo-3d-assets.md#ticker-の不具合と修正)に記録した。

## 更新と確認

軽量版を追加した場合はその GLB だけを先に `git add --` してから、リポジトリのルートで次のコマンドを実行する。台帳の登録だけで生成・課金・配信は発生しない。

```bash
python3 -B tools/model_catalog.py --scope game
python3 -B tools/model_catalog.py --scope game --check
git diff -- docs/assets/game
```

[生成器の検査](../../../tools/game_models_test.py)で、生成中、原本保管、軽量版採用の各段階と不正な組み合わせを確認できる。通常の検査は Drive に接続しない。生成された2ファイルと制作記録を一緒にコミットする。

## 原本を復元する

[台帳](models.yaml)の `storage` が `drive` のモデルと画像を `drive_id` で取得する。本人用の対象フォルダを確認し、別の一時領域でサイズと SHA-256 を照合してから記録の配置先に置く。手元で異なる内容のファイルがある場合は残す。既存のタイトル用 GLB と採用した軽量版は Git から復元する。

```bash
python3 -B tools/model_catalog.py --scope game --check-local
```

[検索用 ZIP](../../../tools/pack_asset_guide.py)は `python3 -B tools/pack_asset_guide.py --scope game` で作成する。展開した `Dear_Mars_game_assets/index.html` から検索できる。制作原本は本人用 Drive へのリンクで参照する。
