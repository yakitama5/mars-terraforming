# 制作素材の再利用ガイド

[資料トップ](../README.md) ／ [保管と更新](README.md) ／ [3Dモデル一覧](models.md) ／ [OP 台帳](op/models.yaml) ／ [ゲーム台帳](game/models.yaml) ／ [制作素材の索引](materials.tsv) ／ [照合状況](TASKS.md)

[検索用 ZIP の使い方](README.md#まとめて閲覧する) ／ [原本を制作機に戻す](README.md#制作機での復元)

## 作業を選ぶ

| 作業 | 入口 | どこまで戻れるか |
| --- | --- | --- |
| 現行の OP を見る・直す | [編集と再撮影](../../tools/previs_onecut/current/README.md) | 本人用 Drive「OP制作 / 現行版」の01で試写する。05の `timeline.html` で全章の上映Gから修正先と必要な書庫を検索できる。 |
| V9 の初回試写を見る | [試写と復元](../opening-previs/render-inputs.md#v9-試写版の復元) | 本人用 Drive の `OP制作/V9/` と制作機の `v9_retake_assets/delivery/` に同じ13件。試写 ZIP は章付き軽量版。上映原画から再出力する場合は V8 の原画 ZIP も使う。 |
| V8 を見る・比較する | [試写と復元](../opening-previs/render-inputs.md#v8-試写版の復元) | 個人用 Drive の `OP制作/V8` から試写 ZIP を展開する。V7 の音声入り本編と同じ動作での左右比較を収録。 |
| V7 を見る・比較する | [試写と復元](../opening-previs/render-inputs.md#v7-試写版の復元) | 個人用 Drive の `OP制作/V7` から試写 ZIP を展開する。本編、無音版、V6との左右比較、抜粋、クレジットがある。 |
| V7 の音を直す・動画を書き出す | [管制と効果音](../../tools/previs_onecut/retake_v7/sound/README.md) ／ [出力の SHA-256](../opening-previs/render-outputs-v7.sha256) | 復元 ZIP 内の原音と編集記録を使う。映像の再圧縮には原画 ZIP の現像済み PNG 3,200枚も必要。 |
| カットを作り直す | [7章の時刻と採用テイク](../opening-previs/scenes/README.md) → [撮影コード](../../tools/previs_onecut/README.md) → [入力の復元](../opening-previs/render-inputs.md#素材を復元するときの参照先) | 3D の変更にはモデル、材質と撮影時の中間素材が必要。現行版の02〜04で、以前の版のうち今も使っている入力を復元する。 |
| モデルを選ぶ | [絵コンテ v5](../opening-previs/storyboard-v5/README.md) → [画像と生成記録](../opening-previs/tripo-refs/README.md) → [モデル一覧](op/models.md#op) | 撮影に使う版を `path` と SHA-256 で特定する。流用の制約と Blender の寸法補正も確認する。 |
| ゲーム用の Tripo モデルを作る | [専用の制作記録と手順](game/README.md) | 制作 ID を起点に参照画像と原本、編集版、軽量版をたどる。 |
| タイトル・ゲーム画面を作る | [タイトル素材](../game/title/README.md) ／ [導入と人物の素材](../game/experience/generated-story-assets.md) ／ [画面の記録](../screenshots/README.md) | タイトル用 GLB、実装用画像、検証用の映像を区別する。 |

**版の選び方**　撮影用の素材は [OP の台帳](op/models.md)、アプリに組み込む素材は [ゲームの台帳](game/models.md)で配置先と SHA-256 を確認する。現行版は編集索引と入力一覧を使う。V8 と V9 初回試写の照合には各版の復元 ZIP の `models/` にある撮影時の OP 用台帳を使う。V7 の照合や再出力には `OP制作/V7` 内の固定版を使う。制作時のコード・台帳は [8d57212](https://github.com/yakitama5/mars-terraforming/tree/8d57212a6189329162881cc12f9d76a03154f9de) でも参照できる。別の版を上書きせず、照合値の違うファイルは由来を確認する。

## ファイルから逆引きする

[制作素材の索引](materials.tsv)は絵コンテ v5 の各コマ、Forma の設計、天体画像、衛星画像、材質、雲の VDB、モデルに付属する画像や設定を収録する。パス・取得 ID・サイズ・SHA-256 で照合できる。`git` と `drive` のパスはリポジトリのルート基準、`drive_source` は Scene 5 の原本フォルダ基準。旗と設計図のテクスチャは画像対応表の同名原画と同じ内容で、用途ごとに配置先を分けている。

- 形状を探すときは[3Dモデル一覧](models.md)から、生成時の画像を探すときは[画像対応表](op/models.md#参照画像)からたどる。
- 同じ名前でも異なる配置を同一視しない。例として [OP の Saturn V](../../tools/previs_onecut/assets/models/nasa_saturn_v.glb) と [タイトルの Saturn V](../../assets/title/spacecraft/nasa_saturn_v.glb) は内容が一致する。[出典と加工範囲](../../tools/previs_onecut/assets/licenses/SPACECRAFT-NOTICE.md)を参照する。

## 章別の素材と加工

この表は再利用の候補をまとめたもの。上映中に使ったカットは [V9 の追加分](../../tools/previs_onecut/retake_v9/README.md) と [V8 の制作記録](../../tools/previs_onecut/retake_v8/README.md) を優先する。`p1_`〜`p4_` はモデルの制作グループ、01〜31 は絵コンテのコマ、G は本編の通し番号。

| 章 | 原資料とモデル | 映像での加工・確認 |
| --- | --- | --- |
| 1　宇宙船と火星 | [銀河](../../tools/previs_onecut/assets/cosmos) ／ [惑星の色と法線](../../tools/previs_onecut/assets/planets) ／ [AURORA の外板・断熱箔](../../tools/previs_onecut/assets/textures_v4) | [外板・太陽電池の光](../../tools/previs_onecut/retake_v7/hull/README.md) ／ [星と遠景の解像](../../tools/previs_onecut/retake_v7/hull/optics/README.md) |
| 2　サバンナ | [山肌・草・空の参照](../opening-previs/v4-qa/s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md) ／ [雲の VDB 2種](../../tools/previs_onecut/assets/textures_v4) ／ [マンモスの走行](../../tools/previs_onecut/assets/s02_mammoth/anim_mammoth_s02_anatomical_run.glb) | [山肌と霧](../../tools/previs_onecut/retake_v7/basin/README.md)。動物の本体と走行クリップを分け、足と地面の接触を確認する。 |
| 3　航海と天体観測 | [船体と月の標高](../opening-previs/render-inputs.md#v9-航海と天体観測の素材) ／ [帆と索](../../tools/previs_onecut/retake_v9/nau.py) | [照準](../../tools/previs_onecut/retake_v9/altitude.py) ／ [紙と針](../../tools/previs_onecut/retake_v9/desk.py) ／ [接眼部](../../tools/previs_onecut/retake_v9/tube.py) ／ [山と月相](../../tools/previs_onecut/retake_v9/summit.py) |
| 3　狩猟・月・海 | [狩人の走行クリップ](../../tools/previs_onecut/assets/tripo/wave1) ／ [石槍の差し替え経緯](../opening-previs/tripo-refs/v2/decisions.md) ／ [月](../../tools/previs_onecut/assets/planets/moon.jpg) | [夕雲](../../tools/previs_onecut/retake_v7/skies/README.md) ／ [波と反射](../../tools/previs_onecut/retake_v7/ocean/README.md) |
| 4　工房 | [人物・製図用具と図面](../opening-previs/render-inputs.md#scene-4-の付属品図面qa_v40_5) ／ [Forma の原設計と GLB](../../tools/previs_onecut/assets/forma_s04) | [左手と顎](../../tools/previs_onecut/retake_v7/workshop/README.md) ／ [肌と布](../../tools/previs_onecut/retake_v7/workshop/cloth/README.md)。旧設計の再編集用に `.forma` を残す。 |
| 5　発射 | [FBX と付属画像](../opening-previs/s05-tripo/sources.tsv) → [変換済み GLB](../opening-previs/s05-tripo/models.json) ／ [油圧配管](../opening-previs/render-inputs.md#v6-発射台の油圧配管) ／ [地球・発射場の画像](../../tools/previs_onecut/assets/s05_earth_sat) | [地形と設備](../../tools/previs_onecut/retake_v7/cape/quay.py) ／ [霜・氷片と煙](../../tools/previs_onecut/retake_v7/pad/README.md) |
| 6　月面 | [月面色と標高の出典](../opening-previs/render-inputs.md#scene-6-f24-の月面色と標高) ／ [宇宙服](../opening-previs/tripo-refs/v2/p2_06_lunar_astronaut_ref.jpg) ／ [旗](../opening-previs/tripo-refs/v2/p2_08_lunar_flag_ref.jpg) | [砂と接地、引きの採用版](../../tools/previs_onecut/retake_v7/lunar/README.md#採用カット) ／ [刺繍と画面の検査](../../tools/previs_onecut/retake_v7/review/README.md#金の刺繍の見え方) |
| 7　バイザー・AURORA | [外殻](../opening-previs/tripo-refs/v2/p2_07_hero_helmet_shell_ref.jpg) ／ [操縦士](../opening-previs/tripo-refs/v2/p3_04_aurora_pilot_ref.jpg) ／ [窓と噴流の原設計](../../tools/previs_onecut/assets/forma_s05) | [バイザーから操縦席への接続](../../tools/previs_onecut/retake_v7/README.md#バイザーから操縦席へ) ／ [AURORA の最終撮影](../../tools/previs_onecut/retake_v7/hull/README.md#本撮影の受け入れ結果) |

## マンモスの本体と走行クリップ

[モデル一覧](op/models.md#op)の本体と下表のクリップを組み合わせる。クリップだけを Blender で開くと、アクションはあるがメッシュとスキンは表示されない。各クリップが動かすノード名と本体のジョイント名を照合した。

| 対象 | 本体 | 走行クリップ | 動かすボーン |
| --- | --- | --- | ---: |
| Scene 2 の解剖形状の修正版 | `s02_mammoth/char_mammoth_s02_anatomical.glb` | [anim_mammoth_s02_anatomical_run.glb](../../tools/previs_onecut/assets/s02_mammoth/anim_mammoth_s02_anatomical_run.glb) | 23 |
| 旧 Wave 1 | `tripo_blender/char_mammoth.glb` | [char_mammoth_run_clip.glb](../../tools/previs_onecut/assets/tripo/wave1/char_mammoth_run_clip.glb) と同じ内容の `tripo_blender/anim_mammoth_run.glb` | 24 |

本体のパスは `tools/previs_onecut/assets/` からの相対。復元時は [制作機での復元](README.md#制作機での復元) を使い、役割の違う2体の名前を取り違えないようにする。

## 再利用時に一緒に確認するもの

- **音声**　[Gemini TTS の収録条件](../../tools/previs_onecut/retake_v7/sound/take.json)と復元 ZIP の `sound/charon.wav` を使う。効果音は [原録音と出典](../../tools/previs_onecut/retake_v5/audio/sfx_cache/sfx_manifest.json) → [V6 の配置](../../tools/previs_onecut/retake_v6/rescore/cues.md) → [V7 の編集](../../tools/previs_onecut/retake_v7/sound/mix.py) → [V8 の配置と同期](../../tools/previs_onecut/retake_v8/sound/README.md) → [V9 の追加効果音](../../tools/previs_onecut/retake_v9/foley.py)の順で確認する。CC0 の録音は23種。効果音の配置は V7 が198件、V8 が199件。V9 は V8 に摩擦音の合成を含む29件を追加した。楽曲は含まない。
- **出典**　[タイトルの3D素材](../game/title/title-spacecraft-assets.md)、[OP 素材の取得元と利用条件](../opening-previs/render-inputs.md)、[旧絵コンテと検品](../opening-previs/v4-qa/README.md)を確認する。動作を研究した映像と、上映に組み込んだ素材を区別する。
- **保管**　Git には制作コード・資料・登録済みの軽量素材、本人用の非共有 Drive には大型原本・試写・復元一式を置く。新しい素材は[登録と照合](README.md#台帳の更新)を行い、[確認状況](TASKS.md)に記録する。
