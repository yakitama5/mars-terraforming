# Dear Mars OP の制作手順

[OP の現在地](../../docs/opening-previs/TASKS.md) ／ [版別の制作履歴](../../docs/opening-previs/history/README.md) ／ [制作素材の再利用](../../docs/assets/reuse.md) ／ [OP 用モデル一覧](../../docs/assets/op/models.md)

現行の監督試写は [V8 の制作と再現](retake_v8/README.md)。7章の通し番号は G1〜3184、章ごとの番号は F1 から始まる。30 fps で上映時刻は (G − 1) ÷ 30 秒。各版で尺が違うため、比較には[同じ動きが映る両版のコマ番号](retake_v8/review/README.md#見比べる位置)を使う。

## 目的別の入口

| 目的 | 最初に開くもの |
| --- | --- |
| V8 を見る | 制作機の[試写室](assets/v8_retake_assets/master/index.html)。別の環境では[試写室 ZIP の展開と照合](../../docs/opening-previs/render-inputs.md#v8-試写版の復元) |
| 音を直す、現像済みの原画から本編を再出力する | [復元資料と上映原画の使い分け](../../docs/opening-previs/render-inputs.md#v8-試写版の復元)と [V8 の音声編集](retake_v8/sound/README.md) |
| 画を撮り直す | [V8 の章別手順と採用テイク](retake_v8/README.md)から該当の章へ進み、[各章の入力](../../docs/opening-previs/render-inputs.md#素材を復元するときの参照先)と旧版の原画・中間素材を揃える |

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
- [旧映像の検査](verify/inspect_render_01s.py)の例にある `camera_master_spec.json` は同梱していない。宣言済みのワイプがない動画では `--allow-wipes` を省く。現行の判定には [V8 の検査記録](retake_v8/review/README.md)を使う。
