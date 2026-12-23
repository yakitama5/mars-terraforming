import 'dart:ui' show FramePhase, FrameTiming;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mars_terraforming/mina_preview.dart';
import 'package:mars_terraforming/presentation/mission_dialogue.dart';
import 'package:mars_terraforming/widgets/mina_live_portrait.dart';
import 'package:rive/rive.dart' as rive;

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('実ファイルの連続操作、発話、画面を隠したときの停止', (tester) async {
    final previous = binding.framePolicy;
    binding.framePolicy = LiveTestWidgetsFlutterBindingFramePolicy.fullyLive;
    addTearDown(() async {
      await tester.pumpWidget(const SizedBox.shrink());
      binding.framePolicy = previous;
    });
    final rendered = find.byType(rive.RiveWidget);
    rive.RiveWidgetController painter() =>
        tester.widget<rive.RiveWidget>(rendered).controller;
    Future<void> waitForPortrait() async {
      for (var frame = 0; frame < 150 && rendered.evaluate().isEmpty; frame++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
      expect(rendered, findsOneWidget, reason: '実際の .riv を描画する');
      expect(painter().artboard.name, 'Mina');
      expect(painter().stateMachine.name, 'Portrait');
    }

    Future<void> tap(Finder finder) async {
      await tester.ensureVisible(finder);
      await tester.tap(finder);
      await tester.pump();
    }

    Future<void> measure(
      String name, {
      Future<void> Function()? perform,
    }) async {
      // 初回描画と操作の波紋が収まった後、撮影用の surface 変換を行う前に計測する。
      await tester.pump(const Duration(seconds: 2));
      final timings = <FrameTiming>[];
      void collect(List<FrameTiming> frames) => timings.addAll(frames);
      binding.addTimingsCallback(collect);
      try {
        // 呼吸2周期。最も長い待ち時間でも自動瞬きが入る長さ。
        if (perform == null) {
          await tester.pump(const Duration(seconds: 8));
        } else {
          await perform();
        }
      } finally {
        binding.removeTimingsCallback(collect);
      }
      expect(timings.length, greaterThan(1), reason: '計測中も描画が進むこと');
      int p95(Duration Function(FrameTiming) metric) {
        final values =
            timings.map((frame) => metric(frame).inMicroseconds).toList()
              ..sort();
        return values[((values.length - 1) * .95).round()];
      }

      final vsync = timings
          .map((frame) => frame.timestampInMicroseconds(FramePhase.vsyncStart))
          .toList();
      final elapsed = vsync.last - vsync.first;
      expect(elapsed, greaterThan(0));
      final gaps = [
        for (var i = 1; i < vsync.length; i++) vsync[i] - vsync[i - 1],
      ];
      final stats = {
        'size': tester.getSize(rendered).width,
        'frames': timings.length,
        'elapsedUs': elapsed,
        'fps': (timings.length - 1) * Duration.microsecondsPerSecond / elapsed,
        'gapsOver25ms': gaps.where((gap) => gap > 25000).length,
        'maxGapUs': gaps.reduce((a, b) => a > b ? a : b),
        'buildP95Us': p95((frame) => frame.buildDuration),
        'rasterP95Us': p95((frame) => frame.rasterDuration),
        'overBudget': timings
            .where(
              (frame) =>
                  frame.buildDuration.inMicroseconds > 16667 ||
                  frame.rasterDuration.inMicroseconds > 16667,
            )
            .length,
      };
      debugPrint('MINA_FRAME_TIMINGS $name $stats');
      (binding.reportData ??= <String, dynamic>{})[name] = stats;
    }

    final cue = ValueNotifier((MinaExpression.neutral, true));
    addTearDown(cue.dispose);
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: ValueListenableBuilder(
              valueListenable: cue,
              builder: (_, value, _) =>
                  MinaLivePortrait(expression: value.$1, isTalking: value.$2),
            ),
          ),
        ),
      ),
    );
    await waitForPortrait();
    await measure('dialogueSize');
    // 実際の会話寸法で、同じ表情の第一声と感情の変化を含めて8秒計測する。
    final portrait = painter();
    await measure(
      'expressionChanges',
      perform: () async {
        for (final next in const [
          (MinaExpression.neutral, false),
          (MinaExpression.neutral, true),
          (MinaExpression.joy, true),
          (MinaExpression.delight, false),
          (MinaExpression.sorrow, true),
          (MinaExpression.anger, true),
          (MinaExpression.joy, false),
          (MinaExpression.neutral, true),
        ]) {
          cue.value = next;
          await tester.pump(const Duration(seconds: 1));
          expect(painter(), same(portrait));
        }
      },
    );
    await tester.pumpWidget(const MinaPreview());
    await waitForPortrait();
    await tap(find.text('口パク'));
    await measure('previewSize');
    await tap(find.text('口パク'));
    if (defaultTargetPlatform == TargetPlatform.android) {
      await binding.convertFlutterSurfaceToImage();
      await tester.pump();
    }
    final original = painter();
    final model = original.stateMachine.boundRuntimeViewModelInstance!;
    final expression = model.number('expression')!;
    final talking = model.boolean('isTalking')!;
    final mouth = model.number('mouthOpenness')!;
    final idle = model.boolean('idle')!;
    final automatic = model.boolean('autoBlink')!;
    try {
      expect(expression.value, 0);
      expect(idle.value && automatic.value, isTrue);
      await tester.pump(const Duration(seconds: 2));
      await binding.takeScreenshot('mina-live-preview');
      await tap(find.text('自動瞬き'));
      await tap(find.text('呼吸と揺れ'));
      expect(idle.value || automatic.value, isFalse);
      final blink = find.byKey(const Key('manual-blink'));
      await tap(blink);
      await tester.pump(const Duration(milliseconds: 250));
      for (final id in [1, 2, 3, 4, 0, 2, 1, 4, 3]) {
        await tap(find.byKey(Key('expression-$id')));
        expect(painter(), same(original));
        expect(expression.value, id);
        expect(tester.widget<FilledButton>(blink).onPressed == null, id == 4);
        if (id == 4) {
          await tester.pump(const Duration(milliseconds: 550));
        }
      }
      await tester.pump(const Duration(milliseconds: 560));
      await tap(find.byTooltip('背景の明暗を切り替え'));
      await tester.pump(const Duration(milliseconds: 400));
      await binding.takeScreenshot('mina-live-joy');
      final slider = find.byType(Slider);
      await tap(slider);
      expect(mouth.value, closeTo(.5, .04));
      await tap(find.text('口パク'));
      expect(mouth.value, 0);
      expect(talking.value, isTrue);
      await tap(find.text('呼吸と揺れ'));
      await tap(find.text('自動瞬き'));
      await tester.pump(const Duration(milliseconds: 200));
      await tap(find.text('口パク'));
      expect(talking.value, isFalse);
      expect(mouth.value, closeTo(.5, .04));
      expect(painter(), same(original));
      expect(tester.takeException(), isNull);
    } finally {
      for (final value in [expression, talking, mouth, idle, automatic]) {
        value.dispose();
      }
    }

    Widget dialogue({bool visible = true, bool reduced = false}) => MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: ThemeData(brightness: Brightness.dark, fontFamily: 'NotoSansJP'),
      home: Scaffold(
        body: MediaQuery(
          data: MediaQueryData.fromView(tester.view)
              .copyWith(disableAnimations: reduced),
          child: TickerMode(
            enabled: visible,
            child: const SafeArea(
              minimum: EdgeInsets.all(16),
              child: Center(
                child: MissionDialogue(
                  expression: MinaExpression.joy,
                  text: 'おかえりなさい。新しい調査結果が届きました。一緒に火星の様子を見てみましょう。',
                ),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpWidget(dialogue());
    await waitForPortrait();
    final adviser = painter();
    expect(adviser, isNot(same(original)));
    await tester.pump(const Duration(milliseconds: 1500));
    await binding.takeScreenshot('mina-live-dialogue');
    await tester.pumpWidget(dialogue(visible: false));
    expect(adviser.active, isFalse);
    await tester.pumpWidget(dialogue());
    expect(adviser.active, isTrue);
    expect(painter(), same(adviser));
    await tester.pumpWidget(dialogue(reduced: true));
    expect(rendered, findsNothing);
    expect(find.byKey(const Key('mina-portrait')), findsOneWidget);
    await tester.pumpWidget(dialogue());
    await waitForPortrait();
    expect(painter(), isNot(same(adviser)));
    expect(tester.takeException(), isNull);
  });
}
