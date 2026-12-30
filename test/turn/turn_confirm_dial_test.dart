import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/turn/turn_confirm_dial.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_top_right_controls.dart';

import 'turn_test_support.dart';

const dial = Key('turn-confirm');
const badge = Key('turn-confirm-attention-badge');

void main() {
  late List<String> calls;
  setUp(() => calls = []);

  TurnConfirmAttention attention([int count = 1]) => TurnConfirmAttention(
    count: count,
    dialLabel: '方針',
    semanticHint: 'ドクトリンを選ぶ',
    tooltip: 'ドクトリンを選ぶと確定できます',
    onTap: () => calls.add('attention'),
  );

  Future<void> show(
    WidgetTester tester, {
    TurnConfirmAttention? attention,
    TurnPlanIssue? issue,
    bool enabled = true,
    TurnHudPreferences preferences = TurnHudPreferences.defaults,
    double scale = 1,
    Key? dialKey,
  }) {
    // The forecast has a place of its own, away from the dial.
    final layout = TurnHudLayout(
      viewport: const Size(800, 600),
      padding: EdgeInsets.zero,
      textScaler: TextScaler.linear(scale),
      size: preferences.size,
      side: preferences.side,
    );
    return tester.pumpWidget(
      MaterialApp(
        theme: buildTurnTheme(),
        home: MediaQuery(
          data: MediaQueryData(textScaler: TextScaler.linear(scale)),
          child: Scaffold(
            body: Stack(
              children: [
                Positioned.fromRect(
                  rect: layout.dock,
                  child: TurnConfirmDock(
                    state: newWorld(),
                    issue: issue,
                    enabled: enabled,
                    preferences: preferences,
                    attention: attention,
                    dialKey: dialKey,
                    onConfirm: () => calls.add('confirm'),
                    onResult: () => calls.add('result'),
                  ),
                ),
                Positioned.fromRect(
                  rect: layout.forecast,
                  child: TurnForecastTrigger(
                    enabled: enabled,
                    onPressed: () => calls.add('forecast'),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  testWidgets('要対応がなければ、これまでどおりターンを確定する', (tester) async {
    final semantics = tester.ensureSemantics();
    await show(tester);
    expect(find.text('確定'), findsOneWidget);
    expect(find.byIcon(Icons.play_arrow_rounded), findsOneWidget);
    expect(find.byIcon(Icons.priority_high_rounded), findsNothing);
    expect(find.byKey(badge), findsNothing);
    expect(
      tester.getSemantics(find.byKey(dial)),
      isSemantics(label: '25ターン目を確定', isButton: true, hasTapAction: true),
    );
    await tester.tap(find.byKey(dial));
    expect(calls, ['confirm']);
    semantics.dispose();
  });

  testWidgets('案内のない未完了の計画では、確定できない', (tester) async {
    await show(tester, issue: TurnPlanIssue.doctrineRequired);
    expect(tester.widget<FilledButton>(find.byKey(dial)).onPressed, isNull);
  });

  for (final (count, mark) in [(1, '!'), (2, '2')]) {
    testWidgets('要対応が$count件あると「!」に変わり、確定せずに案内する', (tester) async {
      final semantics = tester.ensureSemantics();
      await show(
        tester,
        attention: attention(count),
        issue: TurnPlanIssue.doctrineRequired,
      );
      expect(find.text('確定'), findsNothing);
      expect(find.text('方針'), findsOneWidget);
      expect(find.byIcon(Icons.priority_high_rounded), findsOneWidget);
      expect(
        find.descendant(of: find.byKey(badge), matching: find.text(mark)),
        findsOneWidget,
      );
      final label = '25ターン目、要対応が$count件あります。ドクトリンを選ぶ。操作ガイドを開く';
      expect(
        tester.getSemantics(find.byKey(dial)),
        isSemantics(
          label: label,
          isButton: true,
          isEnabled: true,
          hasTapAction: true,
        ),
      );
      // One button is read aloud, not its texts and mark as well.
      expect(find.semantics.byLabel(RegExp('方針|T25|^!')), findsNothing);
      expect(find.byTooltip('ドクトリンを選ぶと確定できます'), findsOneWidget);
      tester.semantics.tap(find.semantics.byLabel(label));
      await tester.tap(find.byKey(dial));
      // The mark lies above the dial and passes taps on.
      await tester.tapAt(
        tester.getRect(find.byKey(badge)).bottomLeft + const Offset(3, -3),
      );
      expect(calls, ['attention', 'attention', 'attention']);
      semantics.dispose();
    });
  }

  testWidgets('保存中は、どちらの表示でも押せない', (tester) async {
    for (final value in [null, attention()]) {
      await show(tester, attention: value, enabled: false);
      expect(tester.widget<FilledButton>(find.byKey(dial)).onPressed, isNull);
      expect(find.byKey(badge), findsNothing);
      await tester.tap(find.byKey(dial), warnIfMissed: false);
    }
    expect(calls, isEmpty);
  });

  testWidgets('外から渡したキーで、ダイヤルの位置を測れる', (tester) async {
    final dialKey = GlobalKey();
    for (final value in [null, attention()]) {
      await show(tester, attention: value, dialKey: dialKey);
      expect(
        tester.getRect(find.byKey(dialKey)),
        tester.getRect(find.byKey(dial)),
      );
    }
  });

  testWidgets('どの大きさ・左右・文字倍率でも、44以上で重ならず収まる', (tester) async {
    for (final size in TurnHudSize.values) {
      for (final side in TurnHudSide.values) {
        for (final scale in [1.0, 1.3, 2.0]) {
          for (final value in [null, attention(), attention(2)]) {
            await show(
              tester,
              attention: value,
              preferences: TurnHudPreferences(size: size, side: side),
              scale: scale,
            );
            final reason = '${size.name} ${side.name} $scale ${value?.count}';
            final rect = tester.getRect(find.byKey(dial));
            final forecast = tester.getRect(
              find.byKey(const Key('turn-forecast')),
            );
            expect(rect.shortestSide, greaterThanOrEqualTo(44), reason: reason);
            expect(
              forecast.shortestSide,
              greaterThanOrEqualTo(44),
              reason: reason,
            );
            expect(rect.overlaps(forecast), isFalse, reason: reason);
            expect(
              find.descendant(
                of: find.byType(TurnConfirmDock),
                matching: find.byKey(const Key('turn-forecast')),
              ),
              findsNothing,
              reason: reason,
            );
            expect(
              rect.size,
              Size.square(TurnHudMetrics.of(size).dialSize),
              reason: reason,
            );
            expect(rect.top - forecast.bottom, greaterThan(44), reason: reason);
            expect(
              rect.center.dx > 400,
              side == TurnHudSide.left,
              reason: reason,
            );
            expect(tester.takeException(), isNull, reason: reason);
          }
        }
      }
    }
  });
}
