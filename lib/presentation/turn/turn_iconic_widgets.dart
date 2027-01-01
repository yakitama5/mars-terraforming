import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';

/// Icons, chips and diagrams that stand in for sentences. Each of them keeps
/// its meaning in grayscale and says the whole of it to a screen reader.

const _sky = Color(0xFF38BDF8);
const _violet = Color(0xFFC4B5FD);
const _yellow = Color(0xFFFDE047);

enum TurnResourceKind {
  residents,
  capacity,
  workers,
  water,
  food,
  equipment,
  power,
}

IconData turnResourceIcon(TurnResourceKind kind) => switch (kind) {
  TurnResourceKind.residents => Icons.people_outline,
  TurnResourceKind.capacity => Icons.home_work_outlined,
  TurnResourceKind.workers => Icons.engineering_outlined,
  TurnResourceKind.water => Icons.water_drop_outlined,
  TurnResourceKind.food => Icons.eco_outlined,
  TurnResourceKind.equipment => Icons.precision_manufacturing_outlined,
  TurnResourceKind.power => Icons.bolt_outlined,
};

Color turnResourceColor(TurnResourceKind kind) => switch (kind) {
  TurnResourceKind.residents => hudTitanium,
  TurnResourceKind.capacity || TurnResourceKind.workers => hudTitaniumSub,
  TurnResourceKind.water => _sky,
  TurnResourceKind.food => const Color(0xFF4ADE80),
  TurnResourceKind.equipment => hudAmberBright,
  TurnResourceKind.power => _yellow,
};

String turnResourceName(TurnResourceKind kind) => switch (kind) {
  TurnResourceKind.residents => '住民',
  TurnResourceKind.capacity => '定員',
  TurnResourceKind.workers => '働き手',
  TurnResourceKind.water => '水',
  TurnResourceKind.food => '食料',
  TurnResourceKind.equipment => '機材',
  TurnResourceKind.power => '電力',
};

TurnResourceKind ledgerFieldResource(TurnLedgerField field) => switch (field) {
  TurnLedgerField.capacity => TurnResourceKind.capacity,
  TurnLedgerField.water => TurnResourceKind.water,
  TurnLedgerField.food => TurnResourceKind.food,
  TurnLedgerField.equipment => TurnResourceKind.equipment,
  TurnLedgerField.power => TurnResourceKind.power,
};

TurnResourceKind shortageResource(TurnShortageKind kind) => switch (kind) {
  TurnShortageKind.workers => TurnResourceKind.workers,
  TurnShortageKind.power => TurnResourceKind.power,
  TurnShortageKind.water => TurnResourceKind.water,
  TurnShortageKind.food => TurnResourceKind.food,
  TurnShortageKind.equipment => TurnResourceKind.equipment,
};

/// The surface of every chip. Its text gives way before the chip gets wider
/// than its parent, however large the text is.
class _ChipFrame extends StatelessWidget {
  const _ChipFrame({
    required this.tone,
    required this.semanticLabel,
    required this.leading,
    required this.text,
  });
  final HudMetricTone tone;
  final String semanticLabel;
  final List<Widget> leading;
  final InlineSpan text;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    label: semanticLabel,
    child: ExcludeSemantics(
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: switch (tone) {
            HudMetricTone.neutral => hudGlassDeep,
            HudMetricTone.positive => hudEmeraldFill,
            HudMetricTone.warning => hudCoralFill,
          },
          border: Border.all(
            color: switch (tone) {
              HudMetricTone.neutral => hudGlassBorder,
              HudMetricTone.positive => hudEmerald.withValues(alpha: .45),
              HudMetricTone.warning => hudCoral.withValues(alpha: .75),
            },
          ),
          borderRadius: BorderRadius.circular(6),
        ),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              for (final part in leading)
                Padding(padding: const EdgeInsets.only(right: 3), child: part),
              Flexible(
                child: Text.rich(
                  text,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    fontSize: 12,
                    height: 1.3,
                    fontWeight: FontWeight.w700,
                    color: hudToneColor(tone),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

Widget _warningIcon() =>
    const Icon(Icons.warning_amber_rounded, size: 14, color: hudCoral);

Widget _resourceIcon(TurnResourceKind kind, HudMetricTone tone) => Icon(
  turnResourceIcon(kind),
  size: 14,
  color: tone == HudMetricTone.warning ? hudCoral : turnResourceColor(kind),
);

/// A few characters, usually beside an icon.
class TurnTagChip extends StatelessWidget {
  const TurnTagChip(
    this.text, {
    super.key,
    this.icon,
    this.iconColor,
    this.tone = HudMetricTone.neutral,
    this.semanticLabel,
  });
  final String text;
  final IconData? icon;
  final Color? iconColor;
  final HudMetricTone tone;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) => _ChipFrame(
    tone: tone,
    semanticLabel: semanticLabel ?? text,
    leading: [
      if (tone == HudMetricTone.warning) _warningIcon(),
      if (icon != null)
        Icon(
          icon,
          size: 14,
          color: tone == HudMetricTone.neutral
              ? iconColor ?? hudTitaniumSub
              : hudToneColor(tone),
        ),
    ],
    text: TextSpan(text: text),
  );
}

/// One figure of a resource, with an optional second one.
class TurnResourceChip extends StatelessWidget {
  const TurnResourceChip({
    super.key,
    required this.kind,
    required this.value,
    this.subValue,
    this.tone = HudMetricTone.neutral,
    this.semanticLabel,
  });

  /// A shortage; the whole sentence is read aloud.
  TurnResourceChip.shortage(TurnShortage shortage, {super.key})
    : kind = shortageResource(shortage.kind),
      value = shortShortageTag(shortage),
      subValue = null,
      tone = HudMetricTone.warning,
      semanticLabel = shortageText(shortage);

  final TurnResourceKind kind;
  final String value;
  final String? subValue;
  final HudMetricTone tone;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) => _ChipFrame(
    tone: tone,
    semanticLabel:
        semanticLabel ?? [turnResourceName(kind), value, ?subValue].join(' '),
    leading: [
      if (tone == HudMetricTone.warning) _warningIcon(),
      _resourceIcon(kind, tone),
    ],
    text: TextSpan(
      text: value,
      children: [
        if (subValue != null)
          TextSpan(
            text: ' $subValue',
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w400,
              color: hudTitaniumSub,
            ),
          ),
      ],
    ),
  );
}

/// A figure before and after. Without a warning, its mark is ▲ for a gain and
/// ▼ for a loss; [showTrendMark] leaves it out where neither applies.
class TurnResourceDeltaChip extends StatelessWidget {
  const TurnResourceDeltaChip({
    super.key,
    required this.kind,
    required this.before,
    required this.after,
    required this.tone,
    this.showTrendMark = true,
    this.semanticLabel,
  });

  /// One line of `ledgerChanges`.
  TurnResourceDeltaChip.change(LedgerChange change, {super.key})
    : kind = ledgerFieldResource(change.field),
      before = change.before,
      after = change.after,
      tone = change.isDeficit
          ? HudMetricTone.warning
          : change.isRise
          ? HudMetricTone.positive
          : HudMetricTone.neutral,
      showTrendMark = true,
      semanticLabel = null;

  final TurnResourceKind kind;
  final String before, after;
  final HudMetricTone tone;
  final bool showTrendMark;
  final String? semanticLabel;

  @override
  Widget build(BuildContext context) => _ChipFrame(
    tone: tone,
    semanticLabel:
        semanticLabel ??
        '${turnResourceName(kind)} $before → $after'
            '${tone == HudMetricTone.warning ? '、不足' : ''}',
    leading: [
      if (tone == HudMetricTone.warning)
        _warningIcon()
      else if (showTrendMark)
        Text(
          tone == HudMetricTone.positive ? '▲' : '▼',
          style: TextStyle(fontSize: 9, color: hudToneColor(tone)),
        ),
      _resourceIcon(kind, tone),
    ],
    text: TextSpan(text: '$before→$after'),
  );
}

/// The only way chips are put side by side: they wrap and never overflow.
class TurnResourceChipWrap extends StatelessWidget {
  const TurnResourceChipWrap({super.key, required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Wrap(
    spacing: 4,
    runSpacing: 4,
    crossAxisAlignment: WrapCrossAlignment.center,
    children: children,
  );
}

/// How far the city is from the prototype goal: a gauge for the residents and
/// one mark for each supply.
class TurnGoalGaugeChip extends StatelessWidget {
  const TurnGoalGaugeChip({
    super.key,
    required this.residents,
    required this.outlook,
    this.scenario = TurnGameContent.scenario,
    this.goalFirstMetTurn,
    this.compact = false,
    this.projected = false,
  });
  final int residents;

  /// Where the goal of both the gauge and the marks comes from.
  final ScenarioDefinition scenario;

  /// The flows the goal is judged by.
  final TurnLedger outlook;
  final int? goalFirstMetTurn;
  final bool compact;

  /// The figures hold only once the plan is confirmed.
  final bool projected;

  @override
  Widget build(BuildContext context) {
    final gaps = TurnResolver.goalGaps(
      scenario: scenario,
      residents: residents,
      outlook: outlook,
    );
    final met = goalFirstMetTurn != null || gaps.isEmpty;
    final color = met ? hudEmerald : hudAmberBright;
    final label = [
      '試作目標、${goalTextFor(scenario)}。${projected ? '確定後' : '現在'}'
          '、住民${formatPeople(residents)}',
      gaps.isEmpty
          ? '条件を満たしています'
          : '未達：${gaps.map((gap) => goalGapText(gap, scenario)).join('、')}',
      if (goalFirstMetTurn != null) '$goalFirstMetTurnターン目に達成済み',
    ].join('、');
    return Semantics(
      container: true,
      label: label,
      child: ExcludeSemantics(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: compact ? 240 : 360),
          child: DecoratedBox(
            decoration: BoxDecoration(
              color: met ? hudEmeraldFill : hudGlassDeep,
              border: Border.all(
                color: met ? hudEmerald.withValues(alpha: .45) : hudGlassBorder,
              ),
              borderRadius: BorderRadius.circular(6),
            ),
            child: Padding(
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 6 : 8,
                vertical: compact ? 3 : 6,
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Wrap(
                    spacing: 8,
                    runSpacing: 2,
                    alignment: WrapAlignment.spaceBetween,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Icon(
                            met ? Icons.flag_rounded : Icons.outlined_flag,
                            size: 15,
                            color: color,
                          ),
                          const SizedBox(width: 3),
                          Flexible(
                            child: Text(
                              !met
                                  ? '${formatTenths(residents)}/'
                                        '${formatTenths(scenario.goalResidents)}万'
                                  : projected && goalFirstMetTurn == null
                                  ? '達成見込 ✓'
                                  : '達成 ✓',
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                              style: TextStyle(
                                fontSize: 12,
                                height: 1.3,
                                fontWeight: FontWeight.w700,
                                color: met ? hudEmerald : hudTitanium,
                              ),
                            ),
                          ),
                        ],
                      ),
                      Wrap(
                        children: [
                          for (final (kind, gap) in const [
                            (TurnResourceKind.water, TurnGoalGap.water),
                            (TurnResourceKind.food, TurnGoalGap.food),
                            (TurnResourceKind.equipment, TurnGoalGap.equipment),
                            (TurnResourceKind.power, TurnGoalGap.power),
                          ])
                            _supply(kind, short: gaps.contains(gap)),
                        ],
                      ),
                    ],
                  ),
                  SizedBox(height: compact ? 2 : 4),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(3),
                    child: LinearProgressIndicator(
                      value: (residents / scenario.goalResidents).clamp(
                        0.0,
                        1.0,
                      ),
                      minHeight: 5,
                      color: color,
                      backgroundColor: hudGlassHighlight,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _supply(TurnResourceKind kind, {required bool short}) => SizedBox(
    key: Key('turn-goal-${kind.name}-${short ? 'short' : 'ok'}'),
    width: 24,
    height: 18,
    child: Stack(
      children: [
        Positioned(
          left: 1,
          bottom: 0,
          child: Icon(
            turnResourceIcon(kind),
            size: 15,
            color: short ? hudCoral : turnResourceColor(kind),
          ),
        ),
        Positioned(
          right: 0,
          top: 0,
          child: Icon(
            short ? Icons.priority_high_rounded : Icons.check_rounded,
            size: 11,
            color: short ? hudCoral : hudEmerald,
          ),
        ),
      ],
    ),
  );
}

/// A 24-pixel `?` inside a full touch target. It only folds the details; the
/// card around it never takes the tap.
class TurnInfoToggleButton extends StatelessWidget {
  TurnInfoToggleButton({
    required this.id,
    required this.subject,
    required this.expanded,
    required this.onToggle,
  }) : super(key: Key('turn-info-toggle-$id'));
  final String id, subject;
  final bool expanded;
  final VoidCallback onToggle;

  @override
  Widget build(BuildContext context) => HudTouchTarget(
    onTap: onToggle,
    toggled: expanded,
    semanticLabel: '$subjectの詳細を${expanded ? '閉じる' : '見る'}',
    child: TurnInfoIcon(expanded: expanded),
  );
}

/// The face of every control that opens details.
class TurnInfoIcon extends StatelessWidget {
  const TurnInfoIcon({super.key, required this.expanded});
  final bool expanded;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      shape: BoxShape.circle,
      color: expanded ? hudAmberFill : null,
    ),
    child: Icon(
      expanded ? Icons.help_rounded : Icons.help_outline_rounded,
      size: 24,
      color: expanded ? hudAmberBright : hudTitaniumSub,
    ),
  );
}

/// The sentences behind a `?`. While folded, they are neither built nor read.
class TurnExpandableDetail extends StatelessWidget {
  const TurnExpandableDetail({
    super.key,
    required this.id,
    required this.expanded,
    this.lines = const [],
    this.child,
  });
  final String id;
  final bool expanded;
  final List<String> lines;
  final Widget? child;

  @override
  Widget build(BuildContext context) => !expanded
      ? const SizedBox.shrink()
      : Semantics(
          key: Key('turn-info-detail-$id'),
          container: true,
          child: Container(
            margin: const EdgeInsets.only(top: 6),
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: hudGlassDeep,
              border: Border.all(color: hudGlassBorder),
              borderRadius: BorderRadius.circular(6),
            ),
            child: DefaultTextStyle.merge(
              style: const TextStyle(
                fontSize: 12,
                height: 1.4,
                color: hudTitaniumSub,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [for (final line in lines) Text(line), ?child],
              ),
            ),
          ),
        );
}

/// The layout a doctrine asks for, as a small honeycomb. Every doctrine has
/// marks of its own, so that none depends on its colors.
class DoctrineHexDiagram extends StatelessWidget {
  const DoctrineHexDiagram({
    super.key,
    required this.doctrine,
    this.size = 48,
    this.selected = false,
    this.excludeSemantics = true,
  });
  final DoctrineId doctrine;
  final double size;
  final bool selected;

  /// On where the surrounding card already tells the condition.
  final bool excludeSemantics;

  @override
  Widget build(BuildContext context) {
    final diagram = Container(
      key: Key('doctrine-hex-${doctrine.name}'),
      width: size,
      height: size,
      decoration: BoxDecoration(
        color: hudGlassDeep,
        borderRadius: BorderRadius.circular(8),
      ),
      foregroundDecoration: BoxDecoration(
        border: Border.all(color: selected ? hudAmberBright : hudGlassBorder),
        borderRadius: BorderRadius.circular(8),
      ),
      child: CustomPaint(painter: _DoctrineHexPainter(doctrine)),
    );
    return excludeSemantics
        ? ExcludeSemantics(child: diagram)
        : Semantics(
            container: true,
            image: true,
            label:
                '${doctrineName(doctrine)}の配置図、${doctrineCondition(doctrine)}',
            child: diagram,
          );
  }
}

class _DoctrineHexPainter extends CustomPainter {
  const _DoctrineHexPainter(this.doctrine);
  final DoctrineId doctrine;

  // Neighbours of a pointy-top hexagon in units of its radius.
  static const _half = 0.8660254037844386;
  static const _right = Offset(2 * _half, 0), _left = Offset(-2 * _half, 0);
  static const _upRight = Offset(_half, -1.5), _upLeft = Offset(-_half, -1.5);
  static const _downRight = Offset(_half, 1.5), _downLeft = Offset(-_half, 1.5);
  static const _around = [
    _upRight,
    _right,
    _downRight,
    _downLeft,
    _left,
    _upLeft,
  ];

  @override
  void paint(Canvas canvas, Size size) {
    final corridor = doctrine == DoctrineId.corridor;
    canvas
      ..save()
      ..translate(size.width / 2, size.height / 2)
      // From here on, the radius of a cell is the unit of length.
      ..scale(size.shortestSide / (corridor ? 9.4 : 6.2));
    switch (doctrine) {
      case DoctrineId.zoning:
        _zoning(canvas);
      case DoctrineId.mixedUse:
        _mixedUse(canvas);
      case DoctrineId.greenBelt:
        _greenBelt(canvas);
      case DoctrineId.pipeline:
        _pipeline(canvas);
      case DoctrineId.geoFit:
        _geoFit(canvas);
      case DoctrineId.compactCore:
        _compactCore(canvas);
      case DoctrineId.corridor:
        _corridor(canvas);
    }
    canvas.restore();
  }

  static Path _hex(Offset center, [double radius = .9]) => Path()
    ..addPolygon([
      for (var i = 0; i < 6; i++)
        center + Offset.fromDirection(math.pi / 6 + i * math.pi / 3, radius),
    ], true);

  static Paint _fill(Color color, [double alpha = 1]) =>
      Paint()..color = color.withValues(alpha: alpha);

  static Paint _stroke(Color color, double width, [double alpha = 1]) => Paint()
    ..style = PaintingStyle.stroke
    ..strokeWidth = width
    ..strokeCap = StrokeCap.round
    ..strokeJoin = StrokeJoin.round
    ..color = color.withValues(alpha: alpha);

  static void _cell(
    Canvas canvas,
    Offset center,
    Color color, {
    double alpha = .35,
    double width = .16,
  }) => canvas
    ..drawPath(_hex(center), _fill(color, alpha))
    ..drawPath(_hex(center), _stroke(color, width));

  static void _ghosts(Canvas canvas, Iterable<Offset> centers) {
    for (final center in centers) {
      canvas.drawPath(_hex(center), _stroke(hudTitaniumSub, .1, .32));
    }
  }

  static Iterable<Offset> _except(List<Offset> used) =>
      _around.where((cell) => !used.contains(cell));

  static Path _polygon(List<Offset> points) => Path()..addPolygon(points, true);

  /// Equal dots, tied together.
  static void _zoning(Canvas canvas) {
    const same = [_upRight, _right, _downRight];
    _ghosts(canvas, _except(same));
    for (final cell in [Offset.zero, ...same]) {
      _cell(canvas, cell, hudAmberBright);
    }
    for (final cell in same) {
      canvas.drawLine(Offset.zero, cell, _stroke(hudTitanium, .24));
    }
    for (final cell in [Offset.zero, ...same]) {
      canvas.drawCircle(cell, .4, _fill(hudTitanium));
    }
  }

  /// Four different signs: ◆ ● ▲ ■.
  static void _mixedUse(Canvas canvas) {
    const others = [_upRight, _downRight, _left];
    _ghosts(canvas, _except(others));
    _cell(canvas, Offset.zero, hudAmberBright);
    _cell(canvas, _upRight, _sky);
    _cell(canvas, _downRight, hudEmerald);
    _cell(canvas, _left, _violet);
    final sign = _fill(hudTitanium);
    canvas
      ..drawPath(
        _polygon(const [
          Offset(0, -.6),
          Offset(.48, 0),
          Offset(0, .6),
          Offset(-.48, 0),
        ]),
        sign,
      )
      ..drawCircle(_upRight, .44, sign)
      ..drawPath(
        _polygon([
          _downRight + const Offset(0, -.54),
          _downRight + const Offset(.54, .4),
          _downRight + const Offset(-.54, .4),
        ]),
        sign,
      )
      ..drawRect(Rect.fromCenter(center: _left, width: .8, height: .8), sign);
  }

  /// A solid district beside hollow, dashed and hatched ground.
  static void _greenBelt(Canvas canvas) {
    const empty = [_upRight, _downRight, _left];
    _ghosts(canvas, _except(empty));
    _cell(canvas, Offset.zero, hudAmberBright, alpha: .9, width: .2);
    for (final cell in empty) {
      final outline = _hex(cell);
      canvas
        ..save()
        ..clipPath(outline);
      for (var x = -1.5; x <= 1.5; x += .6) {
        canvas.drawLine(
          cell + Offset(x - .9, .9),
          cell + Offset(x + .9, -.9),
          _stroke(hudEmerald, .1, .6),
        );
      }
      canvas.restore();
      for (final side in outline.computeMetrics()) {
        // Two dashes on each of the six sides.
        final step = side.length / 12;
        for (var i = 0; i < 12; i++) {
          canvas.drawPath(
            side.extractPath((i + .2) * step, (i + .8) * step),
            _stroke(hudEmerald, .2)..strokeCap = StrokeCap.butt,
          );
        }
      }
    }
  }

  /// Two earlier steps feed the district in the middle.
  static void _pipeline(Canvas canvas) {
    const upstream = [_upLeft, _downLeft];
    _ghosts(canvas, _except(upstream));
    _cell(canvas, _upLeft, _sky);
    _cell(canvas, _downLeft, _yellow);
    _cell(canvas, Offset.zero, hudAmberBright, alpha: .5, width: .2);
    for (final cell in upstream) {
      final back = cell / cell.distance;
      // Ends above and below the middle, so that both heads stay apart.
      _arrow(canvas, cell + back * .25, back * .3, hudTitanium);
    }
  }

  static void _arrow(Canvas canvas, Offset from, Offset tip, Color color) {
    final direction = (tip - from) / (tip - from).distance;
    final across = Offset(-direction.dy, direction.dx);
    final neck = tip - direction * .75;
    final head = _polygon([tip, neck + across * .5, neck - across * .5]);
    canvas
      // A dark edge keeps the arrow apart from the cells it crosses.
      ..drawLine(from, neck, _stroke(hudBackground, .56))
      ..drawPath(head, _stroke(hudBackground, .26))
      ..drawLine(from, neck, _stroke(color, .3))
      ..drawPath(head, _fill(color));
  }

  /// One band of ground: its lines run on from cell to cell.
  static void _geoFit(Canvas canvas) {
    const same = [_upLeft, _upRight, _right];
    const ground = Color(0xFFE2855B);
    _ghosts(canvas, _except(same));
    final cells = [Offset.zero, ...same];
    final band = Path();
    for (final cell in cells) {
      _cell(canvas, cell, ground, alpha: .3);
      band.addPath(_hex(cell, 1), Offset.zero);
    }
    canvas
      ..save()
      ..clipPath(band);
    for (var x = -6.0; x <= 6; x += .62) {
      canvas.drawLine(
        Offset(x - 3, 3),
        Offset(x + 3, -3),
        _stroke(ground, .1, .85),
      );
    }
    canvas.restore();
    for (final cell in cells) {
      final peak = Path()
        ..moveTo(cell.dx - .52, cell.dy + .34)
        ..lineTo(cell.dx, cell.dy - .36)
        ..lineTo(cell.dx + .52, cell.dy + .34);
      canvas
        ..drawPath(peak, _stroke(hudBackground, .5))
        ..drawPath(peak, _stroke(hudTitanium, .26));
    }
  }

  /// A starred center, all its neighbours and a ring around them.
  static void _compactCore(Canvas canvas) {
    for (final cell in _around) {
      _cell(canvas, cell, hudAmberBright, alpha: .16, width: .12);
    }
    canvas
      ..drawCircle(Offset.zero, 2.82, _stroke(hudAmberBright, .17))
      ..drawPath(_hex(Offset.zero, 1), _fill(hudBackground))
      ..drawPath(_hex(Offset.zero, 1), _stroke(hudAmberBright, .17))
      ..drawPath(_hex(Offset.zero, .74), _fill(hudAmber, .55))
      ..drawPath(_hex(Offset.zero, .74), _stroke(hudAmberBright, .1))
      ..drawPath(
        _polygon([
          for (var i = 0; i < 10; i++)
            Offset.fromDirection(
              -math.pi / 2 + i * math.pi / 5,
              i.isEven ? .66 : .28,
            ),
        ]),
        _fill(hudTitanium),
      );
  }

  /// Five in a row with one line through all of them.
  static void _corridor(Canvas canvas) {
    _ghosts(canvas, const [_upLeft, _downRight]);
    for (var i = -2; i <= 2; i++) {
      _cell(canvas, _right * i.toDouble(), hudEmerald, width: .18);
    }
    const end = Offset(4.45, 0);
    _arrow(canvas, Offset.zero, end, hudAmberBright);
    _arrow(canvas, Offset.zero, -end, hudAmberBright);
    // Closes the seam between both halves.
    canvas.drawLine(-_right, _right, _stroke(hudAmberBright, .3));
  }

  @override
  bool shouldRepaint(_DoctrineHexPainter oldDelegate) =>
      oldDelegate.doctrine != doctrine;
}
