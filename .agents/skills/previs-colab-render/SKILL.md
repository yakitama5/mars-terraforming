---
name: previs-colab-render
description: Dear Mars OP の静止画・試写・マスターを Blender と Colab CLI で描画、回収する。
---

親は割当から回収までを [軽量担当](../previs-orchestration/SKILL.md) に委譲する。担当は再委譲しない。

## GPU の割当

- 同じジョブで L4 の新規割当が 503 等の一時的な確保失敗になったら、時刻・理由・回数を記録。既存セッションがないことを確認し、1〜4回目は原則180秒後に再試行。5回目の失敗後は次の要求を T4 に切り替える。担当交代で回数を戻さない。
- Scene 5 Step A では同名セッションがないことを確認し、`colab --auth=oauth2 new -s dear-mars-s05-stepa --gpu T4` で先に確保する。成功後、セッション一覧に同名があることを確認し、`run_s05_step_a_colab.sh` の第3引数にその名前を指定して再利用する。新しいVMでは素材転送を省略しない。表示名に頼らず実GPUを確認し、画質設定を維持する。
- 認証・残高不足・素材・描画エラーは割当失敗に含めない。通信断で成否不明なら既存処理を先に照合する。T4 も確保できなければ原因と次の判断を親へ返す。

## 描画と回収

- docs/opening-previs/TASKS.md で対象・承認範囲を確認。素材不足時だけ [モデルの復元手順](../mars-model-write/SKILL.md) に従う。ルートで `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`。正本、ZIP、Blender実読込の版とSHAを照合する。
- tools/previs_onecut/v4/ の対象ドライバーを使い、GPU・Blender・run・commitを記録。upload と exec は分ける。先に代表画と境界を比較し、[厳格レビュー](../previs-orchestration/SKILL.md#厳格レビュー)で独立検品。構図確定後に720p/12fps試写、ユーザー承認後のみ1080p/24fpsマスター。
- Scene 4再描画だけは S04_CHARACTER=v40、S04_QA_REQUIRE_GLINT=0.47 で本編と同じプロセスのf001を判定する。
- 切断時は同じVMのプロセス・ログ・終了状態・ZIPを調べ、再起動前に監視再開か回収を試す。回収後は展開とSHAを確認し、自分のセッションをstop。colab --auth=oauth2 sessions で終了確認。
