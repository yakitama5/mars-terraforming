import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:rive/rive.dart' as rive;

/// ゲーム内の並びと Rive の expression は独立。保存済みの呼び名も維持する。
enum MinaExpression {
  normal(0, 'assets/images/mission_control.png'),
  joy(3, 'assets/images/mina_joy.png'),
  anger(1, 'assets/images/mina_anger.png'),
  sorrow(2, 'assets/images/mina_sorrow.png'),
  delight(4, 'assets/images/mina_delight.png');

  const MinaExpression(this.riveId, this.assetPath);

  static const neutral = normal;
  final int riveId;
  final String assetPath;
}

/// 瞬きの指示を送る。渡した側で dispose する。
class MinaLivePortraitController extends ChangeNotifier {
  void blink() => notifyListeners();
}

/// ルナの透過立ち絵。表情、髪、瞬き、発話の時間制御はすべて Portrait が持つ。
///
/// [mouthOpenness] は表情本来の口元に加える開口量。手動同期には
/// [isTalking] を false にして 0〜1 を渡す。動きを減らす設定では原画を使う。
class MinaLivePortrait extends StatelessWidget {
  const MinaLivePortrait({
    super.key,
    this.expression = MinaExpression.normal,
    this.isTalking = false,
    this.mouthOpenness = 0,
    this.controller,
    this.idle = true,
    this.autoBlink = true,
    this.size = 220,
    this.semanticLabel,
    this.fallback,
  }) : assert(size >= 0 && size < double.infinity);

  static const asset = 'assets/rive/mina_portrait.riv';

  /// ウィジェット試験でネイティブプラグインの初期化だけを差し替える。
  @visibleForTesting
  static Future<bool> Function() initializeRuntime = rive.RiveNative.init;

  final MinaExpression expression;
  final bool isTalking;
  final double mouthOpenness;
  final MinaLivePortraitController? controller;
  final bool idle;
  final bool autoBlink;
  final double size;
  final String? semanticLabel;

  /// 読み込み中と静止時に使う原画。Rive と同じ位置・倍率で配置する。
  final Widget? fallback;

  Widget _still(BuildContext context) {
    // scene.rml の Portrait に合わせて、読み込み完了時の顔の縮みと上下の跳びを防ぐ。
    const board = 1280.0;
    const extent = 1254 * .96;
    return FractionallySizedBox(
      widthFactor: extent / board,
      heightFactor: extent / board,
      alignment: const Alignment(
        2 * 38 / (board - extent) - 1,
        2 * 61 / (board - extent) - 1,
      ),
      child:
          fallback ??
          Image.asset(
            expression.assetPath,
            bundle: DefaultAssetBundle.of(context),
            fit: BoxFit.contain,
            gaplessPlayback: true,
            errorBuilder: (context, error, stack) =>
                Icon(Icons.support_agent, size: size * .6),
          ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final bundle = DefaultAssetBundle.of(context);
    // Web 試遊は同梱した WASM だけを使う。素の flutter run で CDN へ出ない。
    const localRuntime =
        !kIsWeb || bool.hasEnvironment('RIVE_NATIVE_WASM_HOST');
    final animate = localRuntime && !MediaQuery.disableAnimationsOf(context);
    return Semantics(
      label: semanticLabel,
      excludeSemantics: true,
      child: SizedBox.square(
        dimension: size,
        child: RepaintBoundary(
          child: animate
              ? _AnimatedPortrait(
                  key: ObjectKey(bundle),
                  bundle: bundle,
                  options: this,
                  visible:
                      TickerMode.valuesOf(context).enabled &&
                      (ModalRoute.isCurrentOf(context) ?? true),
                )
              : _still(context),
        ),
      ),
    );
  }
}

class _AnimatedPortrait extends StatefulWidget {
  const _AnimatedPortrait({
    super.key,
    required this.bundle,
    required this.options,
    required this.visible,
  });

  final AssetBundle bundle;
  final MinaLivePortrait options;
  final bool visible;

  @override
  State<_AnimatedPortrait> createState() => _AnimatedPortraitState();
}

class _AnimatedPortraitState extends State<_AnimatedPortrait>
    with WidgetsBindingObserver {
  _MinaRig? _rig;
  bool _blinkPending = false;
  bool _foreground = true;
  bool get _active => widget.visible && _foreground;

  @override
  void initState() {
    super.initState();
    final state = WidgetsBinding.instance.lifecycleState;
    _foreground = state == null || state == AppLifecycleState.resumed;
    WidgetsBinding.instance.addObserver(this);
    widget.options.controller?.addListener(_blink);
    unawaited(_load());
  }

  Future<void> _load() async {
    try {
      final data = await widget.bundle.load(MinaLivePortrait.asset);
      if (!mounted) return;
      // 壊れたアセットをネイティブのデコーダへ渡さない。
      if (data.lengthInBytes < 4 || data.getUint32(0) != 0x52495645) {
        throw const FormatException('RIVE ヘッダーがありません');
      }
      if (!await MinaLivePortrait.initializeRuntime() || !mounted) return;
      final file = await _decodePortrait(Uint8List.sublistView(data));
      if (file == null) throw const FormatException('Mina を読み込めません');
      if (!mounted) {
        file.dispose();
        return;
      }
      final rig = _MinaRig(file);
      _rig = rig;
      rig.update(widget.options, null);
      _syncPlayback();
      if (_blinkPending) _blink();
      setState(() {});
    } catch (error) {
      _rig?.dispose();
      _rig = null;
      if (kDebugMode) debugPrint('ルナの立ち絵を PNG で表示します。$error');
    }
  }

  void _syncPlayback() {
    final controller = _rig?.controller;
    if (controller != null && controller.active != _active) {
      controller.active = _active;
    }
    if (!_active) _blinkPending = false;
  }

  void _blink() {
    if (!_active || widget.options.expression == MinaExpression.delight) return;
    _blinkPending = _rig == null;
    _rig?.blink.trigger();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _foreground = state == AppLifecycleState.resumed;
    _syncPlayback();
  }

  @override
  void didUpdateWidget(covariant _AnimatedPortrait oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.options.controller != widget.options.controller) {
      oldWidget.options.controller?.removeListener(_blink);
      _blinkPending = false;
      widget.options.controller?.addListener(_blink);
    }
    _rig?.update(widget.options, oldWidget.options);
    _syncPlayback();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.options.controller?.removeListener(_blink);
    _rig?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      _rig?.view ?? widget.options._still(context);
}

Future<rive.File?> _decodePortrait(Uint8List bytes) async {
  final useRive = rive.Factory.rive.isSupported;
  final factory = useRive ? rive.Factory.rive : rive.Factory.flutter;
  if (!kIsWeb || !useRive) {
    return rive.File.decode(bytes, riveFactory: factory);
  }

  // rive_native 0.1.11 の Web 版は File.decode 完了後に PNG を展開する。
  // 眉や口の線だけが先に出ないよう、全画像に実寸が入るまで原画を維持する。
  final sources = <(rive.ImageAsset, Uint8List)>[];
  final images = <rive.RenderImage>[];
  rive.File? file;
  try {
    file = await rive.File.decode(
      bytes,
      riveFactory: factory,
      assetLoader: (asset, data) {
        if (asset is! rive.ImageAsset || data == null) {
          asset.dispose();
          return false;
        }
        // コールバックの後に WASM のバッファが解放される。
        sources.add((asset, Uint8List.fromList(data)));
        return true;
      },
    );
    if (file == null) return null;
    for (final (_, data) in sources) {
      final image = await factory.decodeImage(data);
      if (image == null) throw const FormatException('立ち絵の画像を読めません');
      images.add(image);
    }
    final timer = Stopwatch()..start();
    while (images.any((image) => image.width == 0 || image.height == 0)) {
      if (timer.elapsed > const Duration(seconds: 5)) {
        throw TimeoutException('立ち絵の画像を展開できません');
      }
      await WidgetsBinding.instance.endOfFrame;
    }
    for (var i = 0; i < sources.length; i++) {
      if (!sources[i].$1.renderImage(images[i])) {
        throw const FormatException('立ち絵の画像を設定できません');
      }
    }
    return file;
  } catch (_) {
    file?.dispose();
    rethrow;
  } finally {
    for (final image in images) {
      image.dispose();
    }
    for (final (asset, _) in sources) {
      asset.dispose();
    }
  }
}

/// 各プロパティの参照は一度だけ取得し、ViewModel より先に解放する。
class _MinaRig {
  _MinaRig(this.file) {
    try {
      final painter = rive.RiveWidgetController(file);
      _painter = painter;
      final model = painter.dataBind(rive.DataBind.auto());
      _model = model;
      expression = _hold(model.number('expression'));
      blink = _hold(model.trigger('blink'));
      talking = _hold(model.boolean('isTalking'));
      openness = _hold(model.number('mouthOpenness'));
      idle = _hold(model.boolean('idle'));
      autoBlink = _hold(model.boolean('autoBlink'));
      view = IgnorePointer(
        child: rive.RiveWidget(controller: painter, fit: rive.Fit.contain),
      );
    } catch (_) {
      dispose();
      rethrow;
    }
  }

  final rive.File file;
  rive.RiveWidgetController? _painter;
  rive.RiveWidgetController get controller => _painter!;
  rive.ViewModelInstance? _model;
  final _handles = <rive.ViewModelInstanceValue>[];
  late final rive.ViewModelInstanceNumber expression, openness;
  late final rive.ViewModelInstanceBoolean talking, idle, autoBlink;
  late final rive.ViewModelInstanceTrigger blink;
  late final Widget view;

  T _hold<T extends rive.ViewModelInstanceValue>(T? property) {
    if (property == null) throw StateError('MinaPortrait の入力が不足しています');
    _handles.add(property);
    return property;
  }

  void update(MinaLivePortrait next, MinaLivePortrait? old) {
    if (next.expression != old?.expression) {
      expression.value = next.expression.riveId.toDouble();
    }
    if (next.isTalking != old?.isTalking) talking.value = next.isTalking;
    if (next.idle != old?.idle) idle.value = next.idle;
    if (next.autoBlink != old?.autoBlink) autoBlink.value = next.autoBlink;
    if (next.mouthOpenness != old?.mouthOpenness) {
      final value = next.mouthOpenness;
      openness.value = value.isFinite ? value.clamp(0.0, 1.0) : 0;
    }
  }

  void dispose() {
    _painter?.dispose();
    for (final handle in _handles) {
      handle.dispose();
    }
    _model?.dispose();
    file.dispose();
  }
}
