---
name: previs-colab-render
description: Dear Mars OP の静止画・試写・マスターを Blender と Colab CLI で描画、回収する。
---

- docs/opening-previs/TASKS.md で対象・承認範囲を確認。素材不足時だけ render-inputs.md から復元。ルートで `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`。正本、ZIP、Blender実読込の版とSHAを照合する。
- tools/previs_onecut/v4/ の対象ドライバーを使い、GPU・Blender・run・commitを記録。upload と exec は分ける。先に代表画と境界を比較し、Opus 5.5で独立検品。構図確定後に720p/12fps試写、ユーザー承認後のみ1080p/24fpsマスター。
- Scene 4再描画だけは S04_CHARACTER=v40、S04_QA_REQUIRE_GLINT=0.47 で本編と同じプロセスのf001を判定する。
- 切断時は同じVMのプロセス・ログ・終了状態・ZIPを調べ、再起動前に監視再開か回収を試す。回収後は展開とSHAを確認し、自分のセッションをstop。colab --auth=oauth2 sessions で終了確認。
