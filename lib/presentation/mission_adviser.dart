import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../widgets/mina_live_portrait.dart';
import 'strategy_colors.dart';

export '../widgets/mina_live_portrait.dart' show MinaExpression;

/// Short, intermittent portrait gestures never animate the frame or background.
/// Timers leave the frame scheduler idle between gestures, including in tests.
class MinaAvatar extends MinaPortrait {
  const MinaAvatar({
    super.key,
    super.size = 40,
    super.semanticLabel,
    super.expression = MinaExpression.normal,
  }) : super._framed();
}

/// 会話と初回ガイドでは透過の立ち絵、丸い小アイコンでは軽量な原画を使う。
class MinaPortrait extends StatefulWidget {
  const MinaPortrait({
    super.key,
    this.size = 220,
    this.semanticLabel,
    this.expression = MinaExpression.normal,
    this.isTalking = false,
  }) : _framed = false;

  const MinaPortrait._framed({
    super.key,
    required this.size,
    this.semanticLabel,
    required this.expression,
  }) : _framed = true,
       isTalking = false;

  final double size;
  final String? semanticLabel;
  final MinaExpression expression;
  final bool isTalking;
  final bool _framed;

  static ImageProvider<Object> imageProvider(
    BuildContext context,
    String asset,
    double size,
  ) => ResizeImage.resizeIfNeeded(
    (size * 3).round(),
    null,
    AssetImage(asset, bundle: DefaultAssetBundle.of(context)),
  );

  @override
  State<MinaPortrait> createState() => _MinaPortraitState();
}

class _MinaPortraitState extends State<MinaPortrait> {
  @override
  Widget build(BuildContext context) {
    final fallback = _PortraitImage(
      size: widget.size,
      expression: widget.expression,
      framed: widget._framed,
    );
    return Semantics(
      label: widget.semanticLabel,
      excludeSemantics: true,
      child: Container(
        key: Key(
          widget._framed ? 'mina-avatar-frame' : 'mina-standing-portrait',
        ),
        width: widget.size,
        height: widget.size,
        decoration: widget._framed
            ? BoxDecoration(
                color: strategySelected,
                shape: BoxShape.circle,
                border: Border.all(color: strategyBlue.withValues(alpha: 0.5)),
              )
            : null,
        clipBehavior: widget._framed ? Clip.antiAlias : Clip.none,
        child: widget._framed
            ? fallback
            : MinaLivePortrait(
                size: widget.size,
                expression: widget.expression,
                isTalking: widget.isTalking,
                fallback: fallback,
              ),
      ),
    );
  }
}

/// アイコンと原画で代替する間だけ、従来のタイマーを維持する。
class _PortraitImage extends StatefulWidget {
  const _PortraitImage({
    required this.size,
    required this.expression,
    required this.framed,
  });

  final double size;
  final MinaExpression expression;
  final bool framed;

  @override
  State<_PortraitImage> createState() => _PortraitImageState();
}

class _PortraitImageState extends State<_PortraitImage>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  static const _blinkAsset = 'assets/images/mina_blink.png';
  static const _idleInterval = Duration(seconds: 5);
  static const _blinkDuration = Duration(milliseconds: 120);
  late final AnimationController _motion;
  Timer? _idleTimer, _blinkTimer;
  bool _blinking = false;
  bool _active = false;
  bool _attached = true;
  bool _environmentAllowsMotion = false;
  bool _foreground = true;
  ImageProvider<Object>? _blinkProvider;
  double? _blinkPixelRatio;
  int _blinkLoadGeneration = 0;
  bool _blinkReady = false;

  @override
  void initState() {
    super.initState();
    _motion = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 420),
    );
    final lifecycle = WidgetsBinding.instance.lifecycleState;
    _foreground = lifecycle == null || lifecycle == AppLifecycleState.resumed;
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _environmentAllowsMotion =
        TickerMode.valuesOf(context).enabled &&
        (ModalRoute.isCurrentOf(context) ?? true) &&
        !MediaQuery.disableAnimationsOf(context);
    _precacheBlink();
    _syncPlayback();
  }

  @override
  void didUpdateWidget(covariant _PortraitImage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.size != widget.size ||
        oldWidget.expression != widget.expression) {
      _precacheBlink();
    }
    if (oldWidget.expression == widget.expression) return;
    _blinkTimer?.cancel();
    _blinking = false;
    if (_active) {
      _motion.forward(from: 0);
      _scheduleIdle();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _foreground = state == AppLifecycleState.resumed;
    _syncPlayback();
  }

  @override
  void deactivate() {
    _attached = false;
    _syncPlayback(resetMotion: false);
    super.deactivate();
  }

  @override
  void activate() {
    super.activate();
    _attached = true;
    _syncPlayback();
  }

  void _syncPlayback({bool resetMotion = true}) {
    final active = _attached && _foreground && _environmentAllowsMotion;
    if (active == _active) return;
    _active = active;
    _idleTimer?.cancel();
    _blinkTimer?.cancel();
    if (active) {
      // 読み込み中の立ち絵は Rive の開始姿勢と重ねる。円形アイコンは従来の挨拶を残す。
      if (widget.framed) _motion.forward(from: 0);
      _scheduleIdle();
    } else {
      _motion.stop();
      if (resetMotion) _motion.value = 0;
      if (_blinking) {
        _blinking = false;
        // During deactivation the next build, if any, already sees open eyes.
        if (_attached) setState(() {});
      }
    }
  }

  void _scheduleIdle() {
    _idleTimer?.cancel();
    _idleTimer = Timer(_idleInterval, () {
      if (!mounted || !_active) return;
      _motion.forward(from: 0);
      if (widget.expression == MinaExpression.normal && _blinkReady) {
        setState(() => _blinking = true);
        _blinkTimer = Timer(_blinkDuration, () {
          if (!mounted || !_active) return;
          setState(() => _blinking = false);
        });
      }
      _scheduleIdle();
    });
  }

  ImageProvider<Object> _imageProvider(String asset) =>
      MinaPortrait.imageProvider(context, asset, widget.size);

  void _precacheBlink() {
    if (widget.expression != MinaExpression.normal ||
        !_environmentAllowsMotion) {
      return;
    }
    final provider = _imageProvider(_blinkAsset);
    final pixelRatio = MediaQuery.devicePixelRatioOf(context);
    if (provider == _blinkProvider && pixelRatio == _blinkPixelRatio) return;
    _blinkProvider = provider;
    _blinkPixelRatio = pixelRatio;
    _blinkReady = false;
    final generation = ++_blinkLoadGeneration;
    var failed = false;
    unawaited(
      precacheImage(provider, context, onError: (_, _) => failed = true).then((
        _,
      ) {
        if (mounted && generation == _blinkLoadGeneration) {
          _blinkReady = !failed;
        }
      }),
    );
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _idleTimer?.cancel();
    _blinkTimer?.cancel();
    _motion.dispose();
    super.dispose();
  }

  Widget _portrait(String asset, {Key? key}) => Image(
    image: _imageProvider(asset),
    key: key,
    fit: widget.framed ? BoxFit.cover : BoxFit.contain,
    alignment: widget.framed ? Alignment.center : Alignment.bottomCenter,
    gaplessPlayback: true,
    excludeFromSemantics: true,
    errorBuilder: (_, _, _) => asset != MinaExpression.normal.assetPath
        ? _portrait(
            MinaExpression.normal.assetPath,
            key: const Key('mina-normal-fallback'),
          )
        : Icon(
            Icons.support_agent,
            size: widget.size * 0.6,
            color: strategyBlue,
          ),
  );

  @override
  Widget build(BuildContext context) => RepaintBoundary(
    child: AnimatedBuilder(
      animation: _motion,
      child: _portrait(
        _blinking ? _blinkAsset : widget.expression.assetPath,
        key: const Key('mina-portrait'),
      ),
      builder: (context, child) {
        final phase = _motion.value;
        final sway = math.sin(phase * math.pi * 2);
        return Transform.translate(
          key: const Key('mina-portrait-motion'),
          offset: Offset(
            sway * widget.size * .012,
            math.sin(phase * math.pi) * widget.size * .025,
          ),
          child: Transform.rotate(
            angle: sway * .025,
            alignment: const Alignment(0, .5),
            child: child,
          ),
        );
      },
    ),
  );
}
