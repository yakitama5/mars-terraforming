# Dear Mars OP Scene 5 修正用プロンプト

Dear Mars の OP Scene 5（`s05_launch_multicut`）を引き継いで、F19 の船内と F20 のロケット点火部を作り直してください。全10秒の前回試写 `pass10full` を見て、この2カットの見た目がチープすぎると感じました。絵コンテ v4 を質感と構図の基準にしてください。

Tripo の新しいモデルは私が用意します。このチャットにモデルや取得先を渡したら制作を再開してください。まだ渡していなければ、現状と資料を確認したところで待ってください。

## 着手前に確認するもの

- 最新の `origin/develop` を取得し、専用の作業ツリーを使ってください。前回試写の描画コードは `95352e8`、試写への指摘を記録したコミットは `c372d16` です。まず `AGENTS.md` に従ってください。
- `docs/opening-previs/scene5_handoff.md`、`docs/opening-previs/TASKS.md` の Scene 5、`docs/opening-previs/codex_scene_workflow.md`、`docs/opening-previs/render-inputs.md`、`docs/opening-previs/v4-qa/s05_launch_multicut/review.md` を確認してください。
- 絵コンテ v4 Part 2 の F19・F20 を原寸で見て、前回の試写と比較してください。試写の統括 PASS は当時の試写確認結果です。船内と点火部に対する今回の指摘を修正の基準にしてください。 [前回試写](https://drive.google.com/file/d/1aph_gCKrRm4RFaLsm2b3VkNQh7oYrKJa/view) ／ [絵コンテ比較ボード](https://drive.google.com/file/d/1SnPDjUoDgQ4TpCU_bZxkZGjmBUMNNtNc/view)

## 修正してほしいところ

- **F19（試写の 0.0〜2.5 秒）**。空いた単調な壁や簡略な計器を改め、狭いアポロ型司令船の内部だと分かる画にしてください。左手前の女性と右奥の男性、閉じた金色のミラーバイザーを画内に保ちます。計器・コンソール・座席・手袋と操縦桿の関係を実際の画角で確認してください。右の三角窓に点火光が立ち上がり、窓の炎と、琥珀・シアンの光がバイザーへ映る様子を見せてください。
- **F20（試写の 2.5〜5.0 秒）**。発射台の下から F-1 ベル5基を見上げる画を保ち、発射台と火炎溝に奥行きが出るようにしてください。暗いベル口から点火し、白熱した芯と金色の排気、その外側の蒸気が立ち上がる過程を見せます。前回の噴流は輪郭が硬く、棒状に見えます。炎の濃淡や揺れ、蒸気の層を作り、点火後もベルと固定アームの形、退避の方向が読めるようにしてください。
- 今回の修正範囲は F19・F20 です。F21 の固定広角と Scene 4 採用 f432 から引き継いだ海岸・発射場・夜明け、F22 の機体と Scene 6 への接続資料を基準として維持してください。Scene 4 → 5 は意図したハードカットです。Scene 5 → 6 の実映像の接続確認は後続工程です。

## 素材と試写の確認

1. 受領したモデルの用途、スケール、向き、材質を確認し、更新する箇所を決めてください。既存の Git 管理外素材は台帳に従って Drive から復元し、リポジトリルートで `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` を実行してください。新素材の取得先・ファイル名・SHA-256、Colab ZIP 内と実読込先を記録してください。Scene 5 の素材選択は Scene 7・8 から独立させてください。
2. 既存の `tools/previs_onecut/v4/scenes/s05_launch_multicut.py`、`spec.py`、`run_scene_colab_cli.sh`、`run_s05_review_colab.sh` を確認してください。Colab CLI の L4 を使い、upload と exec は分けてください。まず F19 の `f001/030/059`、F20 の `f061/067/075/091/120` を描き、絵コンテ・前回・修正版を対応する時点で比較してください。併せてカット境界 `f060/061` と `f120/121`、F21・F22 の代表画と終端を確かめてください。
3. 前回と同じ体制が使える場合は、制作 Terra 6.1 High、統括 Sol 6.2 Max で進めてください。統括が比較ボードを確認したら、全10秒の 720p・12fps 試写を作り、実ファイルの1倍速再生もレビューしてもらってください。MP4 の全コマをデコードし、1280×720・12fps・10秒・120固有コマ・連続 PTS と、2.5／5.0／7.5 秒の切り替えを確認してください。Colab は区切りで stop し、`No active sessions` を確認してください。
4. 試写と比較ボードを既存の Dear Mars フォルダへ保存し、Drive とローカルで SHA-256 を照合してください。修正・残差・検証結果を `TASKS.md`、`scene5_handoff.md`、Scene 5 の `review.md` に、私の方針変更や評価を `docs/project-memory.md` に記録し、`develop` に反映してください。変更は OP 制作コード・資料に限定し、`lib/`、`test/`、`pubspec.yaml`、ルートの `assets/` は変更対象外です。1080p・24fps マスターは、修正版試写を私が確認して承認した後に描画してください。

[Dear Mars の成果物フォルダ（Drive）](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6)
