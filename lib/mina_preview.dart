import 'dart:math' as math;

import 'package:flutter/material.dart';

import 'presentation/strategy_colors.dart';
import 'widgets/mina_live_portrait.dart';

/// ゲームの進行・セーブに触れずに単独起動できる確認画面。
void main() => runApp(const MinaPreview());

class MinaPreview extends StatelessWidget {
  const MinaPreview({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'ルナの表情',
    theme: ThemeData(
      fontFamily: 'NotoSansJP',
      scaffoldBackgroundColor: strategyBackground,
      colorScheme: ColorScheme.fromSeed(
        seedColor: strategyBlue,
        brightness: Brightness.dark,
      ).copyWith(primary: strategyBlue, surface: strategyPanel),
    ),
    home: const _PreviewScreen(),
  );
}

class _PreviewScreen extends StatefulWidget {
  const _PreviewScreen();

  @override
  State<_PreviewScreen> createState() => _PreviewScreenState();
}

class _PreviewScreenState extends State<_PreviewScreen> {
  static const _labels = {
    MinaExpression.neutral: '通常',
    MinaExpression.anger: '怒り',
    MinaExpression.sorrow: '悲しみ',
    MinaExpression.joy: '喜び',
    MinaExpression.delight: '大喜び',
  };
  final _controller = MinaLivePortraitController();
  MinaExpression _expression = MinaExpression.neutral;
  bool _idle = true;
  bool _automatic = true;
  bool _talking = false;
  bool _light = false;
  double _mouth = 0;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      minimum: const EdgeInsets.all(16),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1120, maxHeight: 920),
          child: LayoutBuilder(
            builder: (context, bounds) {
              final wide =
                  bounds.maxWidth > bounds.maxHeight && bounds.maxWidth >= 620;
              final stage = Expanded(
                child: Center(
                  child: AspectRatio(
                    aspectRatio: 1,
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: _light
                            ? const Color(0xffdfedf7)
                            : strategySelected,
                        border: Border.all(color: strategyLine),
                      ),
                      child: LayoutBuilder(
                        builder: (context, box) => _portrait(box.maxWidth),
                      ),
                    ),
                  ),
                ),
              );
              final controls = SingleChildScrollView(child: _controls(context));
              return Flex(
                direction: wide ? Axis.horizontal : Axis.vertical,
                mainAxisSize: MainAxisSize.min,
                spacing: 20,
                children: [
                  stage,
                  SizedBox(
                    width: wide ? math.min(500.0, bounds.maxWidth * .57) : null,
                    child: ConstrainedBox(
                      constraints: BoxConstraints(
                        maxWidth: 500,
                        maxHeight: bounds.maxHeight * (wide ? 1 : .54),
                      ),
                      child: controls,
                    ),
                  ),
                ],
              );
            },
          ),
        ),
      ),
    ),
  );

  Widget _portrait(double size) => MinaLivePortrait(
    controller: _controller,
    expression: _expression,
    isTalking: _talking,
    mouthOpenness: _talking ? 0 : _mouth,
    autoBlink: _automatic,
    idle: _idle,
    size: size,
    semanticLabel: 'ルナ、${_labels[_expression]}',
    fallback: Stack(
      fit: StackFit.expand,
      children: [
        Image.asset(_expression.assetPath, gaplessPlayback: true),
        const Align(
          alignment: Alignment.bottomLeft,
          child: Chip(label: Text('原画')),
        ),
      ],
    ),
  );

  Widget _controls(BuildContext context) {
    final reduced = MediaQuery.disableAnimationsOf(context);
    return Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            const Expanded(
              child: Text(
                'ルナの表情',
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
              ),
            ),
            IconButton(
              tooltip: '背景の明暗を切り替え',
              onPressed: () => setState(() => _light = !_light),
              icon: Icon(
                _light ? Icons.dark_mode_outlined : Icons.light_mode_outlined,
              ),
            ),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 6,
          children: [
            for (final entry in _labels.entries)
              ChoiceChip(
                key: Key('expression-${entry.key.riveId}'),
                label: Text(entry.value),
                showCheckmark: false,
                selectedColor: strategyBlue,
                labelStyle: TextStyle(
                  color: _expression == entry.key
                      ? strategyBackground
                      : strategyText,
                ),
                selected: _expression == entry.key,
                onSelected: (_) => setState(() => _expression = entry.key),
              ),
          ],
        ),
        const Divider(height: 24, color: strategyLine),
        if (reduced)
          const Text('端末の設定で動きが抑えられているため、原画を表示しています。')
        else ...[
          Wrap(
            spacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilterChip(
                label: const Text('呼吸と揺れ'),
                selected: _idle,
                onSelected: (value) => setState(() => _idle = value),
              ),
              FilterChip(
                label: const Text('自動瞬き'),
                selected: _automatic,
                onSelected: (value) => setState(() => _automatic = value),
              ),
              FilledButton.tonalIcon(
                key: const Key('manual-blink'),
                onPressed: _expression == MinaExpression.delight
                    ? null
                    : _controller.blink,
                icon: const Icon(Icons.visibility_outlined, size: 18),
                label: const Text('瞬き'),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Wrap(
            spacing: 12,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilterChip(
                label: const Text('口パク'),
                selected: _talking,
                onSelected: (value) => setState(() => _talking = value),
              ),
              Text(
                _talking ? '発話中' : '口の開き  ${(_mouth * 100).round()}%',
                style: const TextStyle(color: strategyMuted),
              ),
            ],
          ),
          Slider(
            value: _talking ? 0 : _mouth,
            onChanged: _talking
                ? null
                : (value) => setState(() => _mouth = value),
          ),
        ],
      ],
    );
  }
}
