# Dear Mars OP の制作手順

[OP の現在地](../../docs/opening-previs/TASKS.md) ／ [版別の制作履歴](../../docs/opening-previs/history/README.md) ／ [制作素材の再利用](../../docs/assets/reuse.md) ／ [OP 用モデル一覧](../../docs/assets/op/models.md)

[V9 の撮影と再現](retake_v9/README.md)では [V8](retake_v8/README.md) の第3章に航海と天体観測を加えた。7章の通し番号は G1〜4504、30 fps で上映時刻は (G − 1) ÷ 30 秒。[上映時計](../../docs/opening-previs/scenes/README.md)で旧G1231以降は44秒後ろに送る。V7 と V8 の比較は[同じ動きの対応表](retake_v8/review/README.md#見比べる位置)を使う。

## 目的別の入口

**現行は [V9 改訂1](retake_v9/revision1.md) の720p試写。** 第3章のつなぎは[新コンテ・パターン13](../../docs/opening-previs/storyboard-pattern13/README.md)を受領済み。次の制作依頼まで現行の画・音・尺を維持する。全編の再編集・撮影には [現行版の手順](current/README.md) を使う。別の制作機では本人用 Drive「OP制作 / 現行版」の05から始める。

| 目的 | 最初に開くもの |
| --- | --- |
| 現行版を見る | Drive の01にある通し本編・軽量版・試写室 ZIP。制作機では `assets/v9_retake_assets/masterR1/index.html` |
| 修正箇所を探す | 05 の `timeline.html` または [上映G・時刻から探す索引](current/timeline.py)。セット・原画・音源・撮影票の収録先は [展開と照合](current/kit.py) の `--find` で確認 |
| V9 初回試写を参照する | [初回版の保管先](../../docs/opening-previs/render-inputs.md#v9-試写版の復元) |
| 追加の8カットを直す | [改訂箇所と審査記録](retake_v9/revision1.md)と[船体・月面の出典](../../docs/opening-previs/render-inputs.md#v9-航海と天体観測の素材) |
| V8 を見る | 制作機の[試写室](assets/v8_retake_assets/master/index.html)。別の環境では[試写室 ZIP の展開と照合](../../docs/opening-previs/render-inputs.md#v8-試写版の復元) |
| V8 の音を直す、現像済みの原画から本編を再出力する | [復元資料と上映原画の使い分け](../../docs/opening-previs/render-inputs.md#v8-試写版の復元)と [V8 の音声編集](retake_v8/sound/README.md) |
| V8 の画を撮り直す | [V8 の章別手順と採用テイク](retake_v8/README.md)から該当の章へ進み、[各章の入力](../../docs/opening-previs/render-inputs.md#素材を復元するときの参照先)と旧版の原画・中間素材を揃える |

各手順の相対パスは、別記がなければ `tools/previs_onecut` が基点。動画・原画・検査票へのリンクは、該当の素材を `assets/` に復元した環境で開ける。上映用 PNG からはモデル、リグ、シミュレーションを復元できない。撮り直す前に[撮影素材の準備と検査](../../docs/opening-previs/render-inputs.md#撮影素材の準備と検査)で、入力の配置と GPU の排他処理を確認する。

## 旧版から引き継ぐもの

| 版 | 撮影と比較の基準 |
| --- | --- |
| [V7](retake_v7/README.md) | V8 の比較元。3,200コマの[試写と復元](../../docs/opening-previs/render-inputs.md#v7-試写版の復元)を独立して残した |
| [V6](retake_v6/README.md) | [監督修正版](retake_v6/director/README.md)の 3,456 コマが V7 の比較元。初回 120 秒版から発射場の待ちを 144 コマ短縮した |
| [V5](retake_v5/README.md) | V4 の採用画と撮り直しを組み合わせた 3,116 コマ。[効果音の配置](retake_v5/audio/README.md)と[独立検品](retake_v5/reviews/README.md)を収録 |
| [通し版 V4](retake_v4/contract.md) | [絵コンテ v5](../../docs/opening-previs/storyboard-v5/README.md)に沿った7章。[閲覧02](retake_v4/master/final02.md)が V5 の比較元 |

[V2 の記録](../../docs/opening-previs/history/v2.md)は直下の `scene*_v2.py`、[V3 の記録](../../docs/opening-previs/history/v3.md)は [v3/run.py](v3/run.py) に対応する。通し版の V4 以降は `retake_v4/` から始まる版別のディレクトリを使う。

## 旧絵コンテと補助スクリプト

[v4/run_v4.py](v4/run_v4.py) は[絵コンテ v4 の8シーン](../../docs/opening-previs/v4-qa/README.md)を描画する。旧工程の入力を調べるときは次の違いに注意する。

- [マンモスのウェイト補正](scripts/fix_mammoth_weights.mjs)と[突進クリップの作成](scripts/gen_mammoth_charge_anim.py)は旧 Wave 1 の `char_mammoth_rigged.glb` 専用。現在のマンモスは[Scene 2 の素材](../../docs/opening-previs/render-inputs.md#scene-2-追加モデルの復元2026-12-18)から復元する。
- [旧 Tripo 素材の変換](scripts/prepare_tripo_for_blender.mjs)は `assets/tripo/wave1`〜`wave3` の28体と4クリップを読み、`assets/tripo_blender/` に同名の出力があると上書きする。旧版の検証には作業用コピーを使う。現行の撮影に必要なモデルは[配置先と照合値](../../docs/opening-previs/render-inputs.md#素材を復元するときの参照先)を参照。
- [旧人物の試作](v4/s04_character.py)が参照する `civ6_char_plan.md` は当時の作業メモ。MPFB 版の扱いと採用した人物の違いは[書斎の引き継ぎ](../../docs/opening-previs/scene4_handoff.md)にある。
- [旧映像の検査](verify/inspect_render_01s.py)の例にある `camera_master_spec.json` は同梱していない。宣言済みのワイプがない動画では `--allow-wipes` を省く。現行の判定には [V9 の検査記録](retake_v9/README.md#検品と再審査)、既存区間の比較には [V8 の検査記録](retake_v8/review/README.md)を使う。
