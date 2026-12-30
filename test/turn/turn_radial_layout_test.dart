import 'package:flutter/painting.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_radial_layout.dart';

void expectSound(TurnRadialLayout layout, {double minSize = 44}) {
  final bounds = layout.safeBounds.inflate(.001);
  final rects = [layout.hub, ...layout.nodes];
  for (final (index, rect) in rects.indexed) {
    expect(bounds.contains(rect.topLeft), isTrue, reason: '$rect / $bounds');
    expect(bounds.contains(rect.bottomRight), isTrue, reason: '$rect');
    expect(rect.shortestSide, greaterThanOrEqualTo(minSize - .001));
    for (final other in rects.skip(index + 1)) {
      expect(
        rect.deflate(.01).overlaps(other),
        isFalse,
        reason: '$rect $other',
      );
    }
  }
}

void main() {
  for (final viewport in const [
    Size(667, 375),
    Size(844, 390),
    Size(1280, 800),
    Size(390, 844),
    Size(915, 412),
  ]) {
    for (final size in TurnHudSize.values) {
      for (final side in TurnHudSide.values) {
        test('$viewport ${size.name} ${side.name}', () {
          for (final padding in const [
            EdgeInsets.zero,
            EdgeInsets.fromLTRB(47, 0, 47, 21),
            // A Pixel 8a with its camera on the left, then with system bars.
            EdgeInsets.fromLTRB(48, 0, 12, 12),
            EdgeInsets.fromLTRB(48, 24, 24, 24),
          ]) {
            for (final count in [6, 7]) {
              for (final x in [0.0, .5, 1.0]) {
                for (final y in [0.0, .5, 1.0]) {
                  final layout = TurnRadialLayout.compute(
                    anchor: Offset(viewport.width * x, viewport.height * y),
                    viewport: viewport,
                    safePadding: padding,
                    metrics: TurnHudMetrics.of(size),
                    side: side,
                    actionCount: count,
                  );
                  expect(layout.nodes, hasLength(count));
                  expectSound(layout);
                  if (padding == EdgeInsets.zero) {
                    expect(layout.mode, TurnRadialMode.fullCircle);
                  }
                  if (x != .5 || y != .5) {
                    expect(layout.showsLeader, isTrue);
                  }
                }
              }
            }
          }
        });
      }
    }
  }

  test('上と反対側の余白を渡すと、その内側だけを使う', () {
    const viewport = Size(915, 412);
    const padding = EdgeInsets.fromLTRB(48, 0, 12, 12);
    for (final size in TurnHudSize.values) {
      for (final side in TurnHudSide.values) {
        final hud = TurnHudLayout(
          viewport: viewport,
          padding: padding,
          textScaler: TextScaler.noScaling,
          size: size,
          side: side,
        );
        for (final anchor in [Offset.zero, viewport.bottomRight(Offset.zero)]) {
          final layout = TurnRadialLayout.compute(
            anchor: anchor,
            viewport: viewport,
            safePadding: padding,
            metrics: hud.metrics,
            side: side,
            actionCount: 7,
            topInset: hud.radialTopInset,
            oppositeInset: hud.radialOppositeInset,
            bottomDockHeight: hud.bottomReserve + hud.metrics.edgeMargin,
          );
          expect(layout.safeBounds.bottom, closeTo(hud.free.bottom, .001));
          expectSound(layout);
          expect(layout.mode, TurnRadialMode.fullCircle);
          for (final part in [
            hud.topBar,
            hud.topRightControls,
            hud.rail,
            hud.forecast,
            hud.dock,
            hud.lunaSlot,
          ]) {
            expect(layout.safeBounds.overlaps(part), isFalse, reason: '$part');
          }
        }
      }
    }
  });

  test('余裕のある場所では、タイルの真上に開く', () {
    const anchor = Offset(640, 400);
    final layout = TurnRadialLayout.compute(
      anchor: anchor,
      viewport: const Size(1280, 800),
      safePadding: EdgeInsets.zero,
      metrics: TurnHudMetrics.standard,
      side: TurnHudSide.left,
      actionCount: 6,
    );
    expect(layout.center, anchor);
    expect(layout.showsLeader, isFalse);
    expect(layout.nodes.first.center.dx, closeTo(anchor.dx, .001));
    expect(layout.nodes.first.center.dy, lessThan(anchor.dy));
  });

  test('高さが足りない窓では2行の格子にし、はみ出さない', () {
    for (final count in [6, 7]) {
      for (final anchor in const [Offset.zero, Offset(568, 260)]) {
        final layout = TurnRadialLayout.compute(
          anchor: anchor,
          viewport: const Size(568, 260),
          safePadding: EdgeInsets.zero,
          metrics: TurnHudMetrics.standard,
          side: TurnHudSide.right,
          actionCount: count,
        );
        expect(layout.mode, TurnRadialMode.compactGrid);
        expect({for (final node in layout.nodes) node.top}, hasLength(2));
        expectSound(layout);
      }
    }
  });

  test('HUDより小さい窓でも例外を出さず、範囲内に縮める', () {
    TurnRadialLayout at(Size viewport) => TurnRadialLayout.compute(
      anchor: const Offset(50, 50),
      viewport: viewport,
      safePadding: EdgeInsets.zero,
      metrics: TurnHudMetrics.large,
      side: TurnHudSide.left,
      actionCount: 7,
    );
    expect(at(const Size(60, 60)).nodes, hasLength(7));
    expectSound(at(const Size(200, 220)), minSize: 1);
  });
}
