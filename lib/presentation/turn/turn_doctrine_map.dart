import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';

/// A flat map of how each owned doctrine applies. The 3D scene cannot carry
/// this overlay, so tiers are written here as symbols, never as color alone.
class TurnDoctrineMap extends StatelessWidget {
  const TurnDoctrineMap({
    super.key,
    required this.state,
    required this.multipliers,
    required this.previous,
    required this.selectedPlot,
    required this.onPlotSelected,
    this.insets = EdgeInsets.zero,
  });
  final TurnGameState state;

  /// The city with the current plan applied, and the city as it is now.
  final CityMultipliers multipliers, previous;
  final int selectedPlot;
  final ValueChanged<int> onPlotSelected;

  /// Kept free for the HUD above; only the background extends below it.
  final EdgeInsets insets;

  /// Keeps every row at least 44 logical pixels apart.
  static const minCellWidth = 54.0;

  static double _cellWidth(CityDefinition city, Size area) => math.max(
    minCellWidth,
    math.min(
      (area.width - 16) / (city.width + .5),
      (area.height - 40) / ((city.height - 1) * .75 + 1) * _ratio,
    ),
  );

  /// The part of [area] whose cells must stay free of other controls.
  static Rect boardIn(CityDefinition city, Rect area) => Rect.fromCenter(
    center: area.center,
    width: math.min(
      area.width,
      _cellWidth(city, area.size) * (city.width + .5),
    ),
    height: area.height,
  );

  @override
  Widget build(BuildContext context) {
    final city = state.city.definition;
    final doctrines = {
      for (final doctrine in state.city.doctrines) doctrine.id,
      // A compact core without a center is not applied to any district yet.
      if (multipliers.fullCounts.containsKey(state.plan.doctrineId))
        ?state.plan.doctrineId,
    };
    final centers = {
      ...state.city.doctrineCenters.values.nonNulls,
      ?state.plan.compactCenter,
    };
    return ColoredBox(
      color: hudBackground,
      child: Padding(
        padding: insets,
        child: LayoutBuilder(
          builder: (context, constraints) {
            final legend = _legend(doctrines);
            final columns = city.width + .5;
            final rows = (city.height - 1) * .75 + 1;
            final width = _cellWidth(city, constraints.biggest);
            final height = width / _ratio;
            return SingleChildScrollView(
              key: const Key('turn-doctrine-map-scroll'),
              padding: const EdgeInsets.fromLTRB(8, 4, 8, 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  legend,
                  const SizedBox(height: 4),
                  Center(
                    child: SingleChildScrollView(
                      scrollDirection: Axis.horizontal,
                      child: SizedBox(
                        width: width * columns,
                        height: height * rows,
                        child: Stack(
                          children: [
                            for (var plot = 0; plot < city.plotCount; plot++)
                              Positioned(
                                left:
                                    (plot % city.width +
                                        (plot ~/ city.width).isOdd.offset) *
                                    width,
                                top: plot ~/ city.width * height * .75,
                                width: width,
                                height: height,
                                child: _cell(
                                  plot,
                                  centers.contains(plot),
                                  (width / 90).clamp(1.0, 1.4),
                                ),
                              ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            );
          },
        ),
      ),
    );
  }

  /// Width of a pointy-top hexagon relative to its height.
  static const _ratio = .8660254;

  Widget _legend(Set<DoctrineId> doctrines) => Text(
    [
      if (state.plan.doctrineId case final id? when !doctrines.contains(id))
        '${doctrineName(id)}は、中心を選ぶと記号が出ます'
      else if (doctrines.isEmpty)
        'ドクトリンはまだありません',
      if (doctrines.isNotEmpty)
        '左から ${doctrines.map(doctrineName).join('・')}\n'
            '◎ 満額　△ 途中　－ 不成立　★ 中心',
    ].join('\n'),
    style: const TextStyle(fontSize: 11, color: hudSteelMuted, height: 1.35),
  );

  Widget _cell(int plot, bool isCenter, double enlarge) {
    final city = state.city.definition;
    final multiplier = multipliers.plots[plot];
    final selected = plot == selectedPlot;
    final planned = state.plan.construction?.plotIndex == plot;
    // Effects are listed in declaration order; show them in the legend order.
    final effects = {
      for (final effect in multiplier?.effects ?? const <DoctrineEffect>[])
        effect.id: effect,
    };
    final ordered = [
      for (final doctrine in state.city.doctrines) ?effects[doctrine.id],
      ?effects[state.plan.doctrineId],
    ];
    final before = previous.plots[plot]?.outputPpm;
    final change = multiplier == null || before == null
        ? ''
        : multiplier.outputPpm > before
        ? '▲'
        : multiplier.outputPpm < before
        ? '▼'
        : '';
    final terrain = terrainName(city, plot);
    return Semantics(
      container: true,
      button: true,
      selected: selected,
      label: [
        plotName(plot),
        terrain,
        if (multiplier == null)
          '空き地'
        else ...[
          districtName(multiplier.type),
          '倍率${formatMultiplier(multiplier.outputPpm)}',
          for (final effect in ordered)
            '${doctrineName(effect.id)} ${tierName(effect.tier)}',
          if (change == '▲') '計画で上昇',
          if (change == '▼') '計画で低下',
        ],
        if (isCenter) 'コンパクトの中心',
        if (planned) '計画中',
      ].join('、'),
      onTap: () => onPlotSelected(plot),
      excludeSemantics: true,
      child: ClipPath(
        clipper: const _HexClipper(),
        child: GestureDetector(
          key: Key('turn-map-plot-$plot'),
          behavior: HitTestBehavior.opaque,
          onTap: () => onPlotSelected(plot),
          child: CustomPaint(
            painter: _HexPainter(
              fill: multiplier == null
                  ? const Color(0xFF0D182E)
                  : const Color(0xFF1B2A4A),
              border: selected
                  ? hudAmberBright
                  : planned
                  ? hudEmerald
                  : hudGlassBorder,
              width: selected || planned ? 5 : 2,
            ),
            child: Center(
              child: FractionallySizedBox(
                widthFactor: .92,
                heightFactor: .72,
                child: FittedBox(
                  fit: BoxFit.scaleDown,
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        '${planned ? '計画 ' : ''}${isCenter ? '★' : ''}'
                        '${plot + 1} $terrain',
                        style: TextStyle(
                          fontSize: 10 * enlarge,
                          color: hudSteelMuted,
                          height: 1.2,
                        ),
                      ),
                      if (multiplier != null) ...[
                        Text(
                          '${districtName(multiplier.type).replaceAll('地区', '')}'
                          ' ${formatMultiplier(multiplier.outputPpm)}$change',
                          style: TextStyle(
                            fontSize: 12 * enlarge,
                            fontWeight: FontWeight.w700,
                            color: hudTitanium,
                            height: 1.25,
                          ),
                        ),
                        if (ordered.isNotEmpty)
                          Text(
                            ordered.map((e) => tierSymbol(e.tier)).join(' '),
                            style: TextStyle(
                              fontSize: 13 * enlarge,
                              color: hudTitaniumSub,
                              height: 1.2,
                            ),
                          ),
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

extension on bool {
  double get offset => this ? .5 : 0;
}

Path _hexagon(Size size) => Path()
  ..addPolygon([
    Offset(size.width / 2, 0),
    Offset(size.width, size.height / 4),
    Offset(size.width, size.height * 3 / 4),
    Offset(size.width / 2, size.height),
    Offset(0, size.height * 3 / 4),
    Offset(0, size.height / 4),
  ], true);

class _HexClipper extends CustomClipper<Path> {
  const _HexClipper();
  @override
  Path getClip(Size size) => _hexagon(size);
  @override
  bool shouldReclip(_HexClipper oldClipper) => false;
}

class _HexPainter extends CustomPainter {
  const _HexPainter({
    required this.fill,
    required this.border,
    required this.width,
  });
  final Color fill, border;
  final double width;

  @override
  void paint(Canvas canvas, Size size) {
    final path = _hexagon(size);
    canvas
      ..drawPath(path, Paint()..color = fill)
      ..drawPath(
        path,
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = width
          ..color = border,
      );
  }

  @override
  bool shouldRepaint(_HexPainter oldDelegate) =>
      oldDelegate.fill != fill ||
      oldDelegate.border != border ||
      oldDelegate.width != width;
}
