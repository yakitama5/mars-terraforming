# Scene 4　静止原板の作り直し方

リポジトリのルートから実行する。実時間の記録と採否は [静止報告](still01.md) と独立審査に分ける。生成物のルートは `tools/previs_onecut/assets/v4_retake_assets/scene04`。以前の絵コンテv4、v3、Scene 1〜3、支給データ、Driveには出力しない。全コマを1つのジョブで順に処理し、ジョブの終了を待ってから次を実行。再開時に既存原画と設定のSHAが異なれば停止する。

## 環境と再実行

- 撮影は /Applications/Blender.app/Contents/MacOS/Blender の5.3.1、6dba84d904e6。ローカルApple M5 ProとMetalが必要。CPU代替はしない。描画時に `--debug-cycles` と `--cycles-device METAL` を渡し、各コマで Path tracing、Denoising、OpenImageDenoise のログを照合。撮影の前に [check04](check04.py) がScene 3の独立合格、引渡しと入力のSHAを照合し、[rail04](rail04.py) が保存した実FCurveと実ハンドルを復元する。
- 既に用意された hand02、survey01、stage01 を用いる場合は次の数値解析から実行可能。保存した設定で再撮影する場合、元の台帳を保持して新しいフォルダ名を使う。監査済の原板を作り直すと Blender 自身の保存情報やスレッド差でSHAが変わり得るため、同一の台帳に混ぜない。
- 完全に新しい作業コピーからの再構築は `bash tools/previs_onecut/retake_v4/scene04/rebuild04.sh`。支給・v3・S3承認版のアセット、Xcodeコマンドラインツール、Blenderに同梱のPython3.13とNumPy、および [jaw04.py](jaw04.py) で参照する同じ環境の SciPy が必要。既存キャッシュへ上書きしないよう、保存場所に hand02、survey01、stage01 がある場合は終了する。
- 実施時は手を置き直す前の hand01 と共通の original.blend、probe.blend、original.json、stencil.npz、seated.json、supports.json、surfaces.dylib、cover.dylib を hand02 に複製。初期姿勢の全測定から hand01/topology.npz を参照して再探索した。初期の数値探索や撮影診断のコードとログは hand01/code、hand01/*.log、light01、light01b、light01c に保全。別作業コピーで旧診断がない場合は [labels04](labels04.py) で同じ頂点ラベルを生成し、再配置後の測定のみ行う。旧診断の画像、初期のカメラ軌道を比較する場合は、hand01、light01c、hand02/before_tilt も保持する。

以下では `qa_python` を、Pillow と NumPy を既存のローカルキャッシュから読む Python とする。

```bash
src=tools/previs_onecut/retake_v4/scene04
out=tools/previs_onecut/assets/v4_retake_assets/scene04
qa_python() {
  PYTHONPATH="$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv" /opt/homebrew/bin/python3.14 -B "$@"
}
for module in gesture04 cover04 projection04 chart04 motion04 exposure04 precision04 contacts04; do
  qa_python "$src/$module.py" || break
done
```

補助資料。gaze04 は同じ焼き込み済原板から視線と瞼のFCurveを読み、室内の表情のタイミングだけを検査する。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b "$out/hand02/animated.blend" --python-exit-code 1 -P "$src/gaze04.py"
```

## 静止撮影

基準光路と手の全角度を撮影後、入口の独立光路を撮影する。物理時刻F0を含む。前者のF1〜56は対照に残し、採用入口には混ぜない。F57以後は同じカメラ、同じ原板を用い、共通の原画に抜取対照を設ける。still01b は入口の照明差を直した後に別起動の標本順の差を特定した診断専用。still01c で基準灯の順番と全物体の登録順を固定する。各コマンドはBlenderを再起動し、同一プロセスでの反復、別起動、撮影順変更を検証する。

```bash
python3 -B "$src/launch04.py" still04 still01 'test;frames:115,87,130,145,168,176,186,196,207,270,289,307,636,450,511,585,0,1,15,293,294,494,495,510;bare:1;furnished:0;no_bay:293;bay:294;with_actor:495;no_actor:494;no_tools:510;no_props:510;with_tools:511;with_props:511;repeat:115,636,0;frames:all;hands:87,115;hands:130..210;jaw:115,130,136,145;rear:115,130,136,145;palms:87,115,130,145;eye:115,130,145,164,176,196;side:168,176,179,182,186,191,196,198,207,230;thumb:168,176,179,182,186,191,196,198,207,230;point:269,270,289,307,307.5,308,311,312.5;lamp:87;wide:115,145,168,176,196'
python3 -B "$src/entry04.py" still01b 'frames:1,0,15,16,17,24,28,34,42,49,56,57,58,60,65,115,270,636;bare:1,17,24,28,34,42,49,56;direct:1,17,24,28,34,42,49,56,57;dark:1;less_clamp:1;repeat:1,34,115,636,0;frames:0..57'
python3 -B "$src/entry04.py" still01b 'restart:636,115,0,196,585,1,24,34,56,270'
python3 -B "$src/entry04.py" still01b 'cold:115,270,636,585,196;warm:636,585,270,115,196'
python3 -B "$src/fixed_launch04.py" still01c 'frames:636,115,196,270,585,65,87,164,176,198,207,289,307,381,510,511,630,0,1,16,17,24,28,34,42,49,56,57,58,60;repeat:636,115,196,270,585,34,1,0;frames:0..57;bare:1,17,24,28,34,42,49,56;direct:1,17,24,28,34,42,49,56,57;dark:1;less_clamp:1'
python3 -B "$src/fixed_launch04.py" still01c 'restart:115,270,636,196,585,1,24,34,56,0;reverse:585,196,636,270,115'
qa_python "$src/archive04.py" still01 still01c
```

[archive04](archive04.py) は基準・比較・登録順固定の元ログ、再計算したハッシュ、原板識別、カメラ、撮影条件を照合し、採用入口と共通原画の組を生成。手の比較や対照、撮影ログごとの出自は `still01c/qa/capture.json` の source、source_log、group を参照する。以前に保存された比較専用の原画がない場合は同時刻の基準光路の再撮影結果を使う。実測値の資料は [手と筆記](gestures.md) にまとめた。旧原板の読み込みから全工程を一度にやり直す一括試験は未実施。
