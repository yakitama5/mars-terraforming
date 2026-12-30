import 'dart:math' as math;

import 'package:flutter/painting.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import 'turn_hud_theme.dart';

enum TurnRadialMode { fullCircle, compactGrid }

/// Where a tile's menu goes. Every node stays inside [safeBounds], which no
/// resident HUD part enters, however close to the edge the tile is.
class TurnRadialLayout {
  const TurnRadialLayout._({
    required this.mode,
    required this.safeBounds,
    required this.anchor,
    required this.center,
    required this.radius,
    required this.hub,
    required this.nodes,
  });

  /// [topBarHeight] and [bottomDockHeight] replace the metrics where large
  /// text made those parts taller; the latter includes its distance to
  /// [safePadding]. [topInset] and [oppositeInset] replace the
  /// whole distance to [safePadding], above and opposite the rail.
  factory TurnRadialLayout.compute({
    required Offset anchor,
    required Size viewport,
    required EdgeInsets safePadding,
    required TurnHudMetrics metrics,
    required TurnHudSide side,
    required int actionCount,
    double? topBarHeight,
    double? bottomDockHeight,
    double? topInset,
    double? oppositeInset,
  }) {
    final railInset = metrics.edgeMargin + metrics.railWidth + 8;
    final otherInset = oppositeInset ?? metrics.edgeMargin + 8;
    final railLeft = side == TurnHudSide.left;
    final left = safePadding.left + (railLeft ? railInset : otherInset);
    final top =
        safePadding.top +
        (topInset ?? (topBarHeight ?? metrics.topBarHeight) + 8);
    final bounds = Rect.fromLTRB(
      left,
      top,
      math.max(
        left,
        viewport.width -
            safePadding.right -
            (railLeft ? otherInset : railInset),
      ),
      math.max(
        top,
        viewport.height -
            safePadding.bottom -
            (bottomDockHeight ?? metrics.bottomDockHeight) -
            8,
      ),
    );
    final hit = metrics.radialNodeHit;
    // Four pixels between neighbouring circles are not enough for diagonal
    // neighbours: their square targets must be apart on one axis as well.
    var minRadius = (hit + 4) / (2 * math.sin(math.pi / actionCount));
    // The same holds between the hub and each node: the least reach is the
    // shortest way, along one axis, from the center to a node.
    var reach = 1.0;
    for (var i = 0; i < actionCount; i++) {
      final node = _direction(i, actionCount);
      reach = math.min(reach, math.max(node.dx.abs(), node.dy.abs()));
      final step = _direction(i + 1, actionCount) - _direction(i, actionCount);
      minRadius = math.max(
        minRadius,
        (hit + .1) / math.max(step.dx.abs(), step.dy.abs()),
      );
    }
    minRadius = math.max(minRadius, (hit + hudMinTouch) / 2 / reach + .1);
    final fitRadius = (bounds.shortestSide - hit - 8) / 2;
    if (fitRadius >= minRadius) {
      final radius = math.max(
        minRadius,
        math.min(metrics.radialRadius, fitRadius),
      );
      final outer = radius + hit / 2 + 2;
      final center = Offset(
        anchor.dx.clamp(bounds.left + outer, bounds.right - outer),
        anchor.dy.clamp(bounds.top + outer, bounds.bottom - outer),
      );
      return TurnRadialLayout._(
        mode: TurnRadialMode.fullCircle,
        safeBounds: bounds,
        anchor: anchor,
        center: center,
        radius: radius,
        hub: Rect.fromCircle(
          center: center,
          radius: math.min(30, radius * reach - hit / 2),
        ),
        nodes: [
          for (var i = 0; i < actionCount; i++)
            Rect.fromCenter(
              center: center + _direction(i, actionCount) * radius,
              width: hit,
              height: hit,
            ),
        ],
      );
    }
    return _grid(anchor, bounds, hit, actionCount);
  }

  /// Clockwise from twelve o'clock.
  static Offset _direction(int index, int count) =>
      Offset.fromDirection(-math.pi / 2 + 2 * math.pi * index / count);

  /// The hub and the actions in two rows, or more on a very narrow window.
  static TurnRadialLayout _grid(
    Offset anchor,
    Rect bounds,
    double hit,
    int actionCount,
  ) {
    const gap = 4.0;
    final cells = actionCount + 1;
    final columns = math.max(
      1,
      math.min(
        (cells / 2).ceil(),
        ((bounds.width + gap) / (hit + gap)).floor(),
      ),
    );
    final rows = (cells / columns).ceil();
    // Only a window too small for the HUD itself shrinks the cells.
    final cell = math.max(
      0.0,
      math.min(
        hit,
        math.min(
          (bounds.width - (columns - 1) * gap) / columns,
          (bounds.height - (rows - 1) * gap) / rows,
        ),
      ),
    );
    final width = columns * cell + (columns - 1) * gap;
    final height = rows * cell + (rows - 1) * gap;
    double place(double at, double from, double to, double extent) =>
        (at - extent / 2).clamp(from, math.max(from, to - extent));
    final origin = Offset(
      place(anchor.dx, bounds.left, bounds.right, width),
      place(anchor.dy, bounds.top, bounds.bottom, height),
    );
    Rect at(int index) =>
        (origin +
            Offset(
              index % columns * (cell + gap),
              index ~/ columns * (cell + gap),
            )) &
        Size.square(cell);
    return TurnRadialLayout._(
      mode: TurnRadialMode.compactGrid,
      safeBounds: bounds,
      anchor: anchor,
      center: origin + Offset(width / 2, height / 2),
      radius: 0,
      hub: at(0),
      nodes: [for (var i = 1; i < cells; i++) at(i)],
    );
  }

  final TurnRadialMode mode;
  final Rect safeBounds;
  final Offset anchor, center;
  final double radius;

  /// The middle, which names the tile and closes the menu.
  final Rect hub;
  final List<Rect> nodes;

  /// Whether the menu had to move, so that a line has to name its tile.
  bool get showsLeader => (center - anchor).distance > 12;
}
