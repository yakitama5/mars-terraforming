import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/mina_preview.dart';
import 'package:mars_terraforming/widgets/mina_live_portrait.dart';

class _DeferredBundle extends CachingAssetBundle {
  final loadResult = Completer<ByteData>();
  int loads = 0;

  @override
  Future<ByteData> load(String key) {
    if (key != MinaLivePortrait.asset) return rootBundle.load(key);
    loads++;
    return loadResult.future;
  }
}

class _Controller extends MinaLivePortraitController {
  bool get listening => hasListeners;
}

Widget _host(
  _DeferredBundle bundle,
  MinaLivePortraitController controller, {
  bool reduced = false,
  MinaExpression expression = MinaExpression.normal,
}) => DefaultAssetBundle(
  bundle: bundle,
  child: MediaQuery(
    data: MediaQueryData(disableAnimations: reduced),
    child: Directionality(
      textDirection: TextDirection.ltr,
      child: Center(
        child: MinaLivePortrait(
          expression: expression,
          controller: controller,
          semanticLabel: 'ルナ',
          fallback: Text(expression.name),
        ),
      ),
    ),
  ),
);

void main() {
  testWidgets('Flutter のアセットにランタイム版と代替用原画を同梱する', (tester) async {
    await tester.runAsync(() async {
      final assets = await AssetManifest.loadFromAssetBundle(rootBundle);
      expect(
        assets.listAssets(),
        containsAll([
          MinaLivePortrait.asset,
          for (final entry in MinaExpression.values) entry.assetPath,
          'assets/images/mina_blink.png',
        ]),
      );
      final data = await rootBundle.load(MinaLivePortrait.asset);
      expect(data.getUint32(0), 0x52495645);
    });
  });

  test('表示名の順序に依存せず Rive の表情番号を渡す', () {
    expect(MinaExpression.neutral, MinaExpression.normal);
    expect(
      [
        MinaExpression.neutral,
        MinaExpression.anger,
        MinaExpression.sorrow,
        MinaExpression.joy,
        MinaExpression.delight,
      ].map((entry) => entry.riveId),
      [0, 1, 2, 3, 4],
    );
  });

  testWidgets('読み込み中と動きの抑制時の原画は同じ位置で、跳ねるための余白を取る', (tester) async {
    final bundle = _DeferredBundle();
    final controller = _Controller();
    addTearDown(controller.dispose);
    for (final reduced in [false, true]) {
      await tester.pumpWidget(_host(bundle, controller, reduced: reduced));
      final stage = tester.getRect(find.byType(MinaLivePortrait));
      final still = tester.getRect(find.text('normal'));
      final unit = stage.width / 1280;
      expect(still.left - stage.left, closeTo(38 * unit, .01));
      expect(still.top - stage.top, closeTo(61 * unit, .01));
      expect(still.width, closeTo(1254 * .96 * unit, .01));
      expect(still.height, closeTo(still.width, .01));
    }
    bundle.loadResult.complete(ByteData(0));
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('読込中の表情変更とコントローラ交換、破棄後の完了', (tester) async {
    final bundle = _DeferredBundle();
    final first = _Controller();
    final second = _Controller();
    addTearDown(first.dispose);
    addTearDown(second.dispose);
    await tester.pumpWidget(_host(bundle, first));
    expect(first.listening, isTrue);
    expect(
      tester.getSize(find.byType(MinaLivePortrait)),
      const Size.square(220),
    );
    first.blink();
    for (final expression in MinaExpression.values) {
      await tester.pumpWidget(_host(bundle, second, expression: expression));
      expect(find.text(expression.name), findsOneWidget);
      second.blink();
    }
    expect(first.listening, isFalse);
    expect(second.listening, isTrue);
    expect(bundle.loads, 1);
    await tester.pumpWidget(const SizedBox.shrink());
    expect(second.listening, isFalse);
    bundle.loadResult.complete(ByteData(4)..setUint32(0, 0x52495645));
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('ネイティブ描画を利用できない環境でも更新された表情を表示する', (tester) async {
    final bundle = _DeferredBundle();
    final controller = _Controller();
    final previous = MinaLivePortrait.initializeRuntime;
    addTearDown(() {
      controller.dispose();
      MinaLivePortrait.initializeRuntime = previous;
    });
    var starts = 0;
    MinaLivePortrait.initializeRuntime = () async {
      starts++;
      return false;
    };
    await tester.pumpWidget(_host(bundle, controller));
    bundle.loadResult.complete(ByteData(4)..setUint32(0, 0x52495645));
    await tester.pump();
    await tester.pumpWidget(
      _host(bundle, controller, expression: MinaExpression.joy),
    );
    expect(find.text('joy'), findsOneWidget);
    expect(starts, 1);
    expect(bundle.loads, 1);
    expect(tester.takeException(), isNull);
  });

  testWidgets('動きの抑制中は未読込、アセットの不正・欠損時も表示とラベルを維持', (tester) async {
    final bundle = _DeferredBundle();
    final controller = _Controller();
    addTearDown(controller.dispose);
    await tester.pumpWidget(_host(bundle, controller, reduced: true));
    expect(controller.listening, isFalse);
    expect(bundle.loads, 0);
    expect(find.bySemanticsLabel('ルナ'), findsOneWidget);
    await tester.pumpWidget(_host(bundle, controller));
    bundle.loadResult.complete(ByteData(3));
    await tester.pump();
    expect(find.text('normal'), findsOneWidget);
    final next = _DeferredBundle();
    await tester.pumpWidget(
      _host(next, controller, expression: MinaExpression.anger),
    );
    next.loadResult.completeError(FlutterError('missing'));
    await tester.pump();
    expect(next.loads, 1);
    expect(find.text('anger'), findsOneWidget);
    expect(find.bySemanticsLabel('ルナ'), findsOneWidget);
    await tester.pumpWidget(_host(next, controller, reduced: true));
    expect(controller.listening, isFalse);
    expect(tester.binding.hasScheduledFrame, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('プレビューの手動開口と自動発話を切り替え、大喜びの瞬きを止める', (tester) async {
    final bundle = _DeferredBundle();
    await tester.pumpWidget(
      DefaultAssetBundle(bundle: bundle, child: const MinaPreview()),
    );
    MinaLivePortrait options() =>
        tester.widget<MinaLivePortrait>(find.byType(MinaLivePortrait));
    Future<void> choose(Finder finder) async {
      await tester.ensureVisible(finder);
      await tester.tap(finder);
      await tester.pump();
    }

    await choose(find.text('大喜び'));
    expect(options().expression, MinaExpression.delight);
    expect(
      tester
          .widget<FilledButton>(find.byKey(const Key('manual-blink')))
          .onPressed,
      isNull,
    );
    await choose(find.text('悲しみ'));
    await choose(find.text('呼吸と揺れ'));
    await choose(find.text('自動瞬き'));
    expect(options().idle, isFalse);
    expect(options().autoBlink, isFalse);
    await choose(find.byType(Slider));
    expect(options().mouthOpenness, closeTo(.5, .03));
    await choose(find.text('口パク'));
    expect(options().mouthOpenness, 0);
    expect(options().isTalking, isTrue);
    await choose(find.text('口パク'));
    expect(options().mouthOpenness, closeTo(.5, .03));
    expect(bundle.loads, 1);
    addTearDown(() => tester.binding.setSurfaceSize(null));
    await tester.binding.setSurfaceSize(const Size(320, 580));
    await tester.pump();
    expect(find.byType(MinaLivePortrait), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
