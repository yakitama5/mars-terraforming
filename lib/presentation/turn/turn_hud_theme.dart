import 'dart:math' as math;
import 'dart:ui' show ImageFilter;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../mars_theme.dart';
import 'turn_hud_slots.dart' show hudNavSlots;

// Indigo glass, titanium lines, amber for choices and emerald for gains. An
// outcome always carries a sign or symbol as well, never the color alone.
const hudBackground = Color(0xFF080F1F);
const hudGlassDeep = Color(0xD90A1224);
const hudGlassPanel = Color(0xE6111D35);
const hudGlassCard = Color(0xB8172542);
const hudGlassHighlight = Color(0x2E94A3B8);
const hudGlassBorder = Color(0x52CBD5E1);
const hudGlassBorderStrong = Color(0x8FE2E8F0);
const hudScrim = Color(0xD9050B18);
const hudTitanium = Color(0xFFE2E8F0);
const hudTitaniumSub = Color(0xFFCBD5E1);
const hudSteelMuted = Color(0xFF94A3B8);
const hudAmber = Color(0xFFF59E0B);
const hudAmberBright = Color(0xFFFBBF24);
const hudAmberFill = Color(0x2BF59E0B);
const hudAmberTextOnFill = Color(0xFF0A1224);
const hudEmerald = Color(0xFF34D399);
const hudEmeraldDeep = Color(0xFF10B981);
const hudEmeraldFill = Color(0x2610B981);
const hudCoral = Color(0xFFF87171);
const hudCoralFill = Color(0x29EF4444);

/// Every control is at least this large, whatever its visible size.
const hudMinTouch = 44.0;

ThemeData buildTurnTheme() {
  final base = buildMarsTheme();
  const shape = WidgetStatePropertyAll<OutlinedBorder>(
    RoundedRectangleBorder(borderRadius: BorderRadius.all(Radius.circular(8))),
  );
  return base.copyWith(
    // The shared compact density would shrink 44-pixel controls to 40.
    visualDensity: VisualDensity.standard,
    materialTapTargetSize: MaterialTapTargetSize.padded,
    scaffoldBackgroundColor: hudBackground,
    colorScheme: base.colorScheme.copyWith(
      primary: hudAmberBright,
      onPrimary: hudAmberTextOnFill,
      secondary: hudEmerald,
      error: hudCoral,
      surface: const Color(0xFF111D35),
      onSurface: hudTitanium,
      onSurfaceVariant: hudTitaniumSub,
      outline: hudGlassBorderStrong,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: base.filledButtonTheme.style!.copyWith(shape: shape),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: base.outlinedButtonTheme.style!.copyWith(
        shape: shape,
        foregroundColor: WidgetStateProperty.resolveWith(
          (states) => states.contains(WidgetState.disabled)
              ? hudSteelMuted
              : hudTitanium,
        ),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: base.textButtonTheme.style!.copyWith(shape: shape),
    ),
  );
}

/// Every length that depends on the chosen HUD size.
class TurnHudMetrics {
  const TurnHudMetrics._({
    required this.topBarHeight,
    required this.chipVisualHeight,
    required this.chipHitHeight,
    required this.chipFont,
    required this.chipSubFont,
    required this.lunaVisual,
    required this.lunaHit,
    required this.railWidth,
    required this.railVisual,
    required this.railHit,
    required this.railIcon,
    required this.railGap,
    required this.railPadding,
    required this.railLabels,
    required this.dialSize,
    required this.dialGap,
    required this.dialDockWidth,
    required this.bottomDockHeight,
    required this.popoutPreferredWidth,
    required this.popoutMinWidth,
    required this.radialRadius,
    required this.radialNodeVisual,
    required this.radialNodeHit,
    required this.edgeMargin,
  });

  static const compact = TurnHudMetrics._(
    topBarHeight: 44,
    chipVisualHeight: 32,
    chipHitHeight: 44,
    chipFont: 11,
    chipSubFont: 9.5,
    lunaVisual: 36,
    lunaHit: 44,
    railWidth: 46,
    railVisual: Size(34, 34),
    railHit: Size(44, 44),
    railIcon: 18,
    railGap: 2,
    railPadding: 4,
    railLabels: false,
    dialSize: 52,
    dialGap: 6,
    dialDockWidth: 148,
    bottomDockHeight: 56,
    popoutPreferredWidth: 272,
    popoutMinWidth: 240,
    radialRadius: 64,
    radialNodeVisual: 42,
    radialNodeHit: 44,
    edgeMargin: 6,
  );
  static const standard = TurnHudMetrics._(
    topBarHeight: 48,
    chipVisualHeight: 36,
    chipHitHeight: 44,
    chipFont: 12.5,
    chipSubFont: 10,
    lunaVisual: 40,
    lunaHit: 44,
    railWidth: 54,
    railVisual: Size(42, 42),
    railHit: Size(46, 46),
    railIcon: 21,
    railGap: 4,
    railPadding: 5,
    railLabels: false,
    dialSize: 60,
    dialGap: 8,
    dialDockWidth: 164,
    bottomDockHeight: 64,
    popoutPreferredWidth: 320,
    popoutMinWidth: 264,
    radialRadius: 72,
    radialNodeVisual: 44,
    radialNodeHit: 46,
    edgeMargin: 8,
  );
  static const large = TurnHudMetrics._(
    topBarHeight: 52,
    chipVisualHeight: 42,
    chipHitHeight: 48,
    chipFont: 14,
    chipSubFont: 11,
    lunaVisual: 46,
    lunaHit: 48,
    railWidth: 64,
    railVisual: Size(52, 48),
    railHit: Size(54, 50),
    railIcon: 24,
    railGap: 4,
    railPadding: 6,
    railLabels: true,
    dialSize: 68,
    dialGap: 8,
    dialDockWidth: 180,
    bottomDockHeight: 72,
    popoutPreferredWidth: 364,
    popoutMinWidth: 280,
    radialRadius: 78,
    radialNodeVisual: 48,
    radialNodeHit: 50,
    edgeMargin: 8,
  );

  static TurnHudMetrics of(TurnHudSize size) => switch (size) {
    TurnHudSize.compact => compact,
    TurnHudSize.standard => standard,
    TurnHudSize.large => large,
  };

  final double topBarHeight, chipVisualHeight, chipHitHeight;
  final double chipFont, chipSubFont, lunaVisual, lunaHit;
  final double railWidth, railIcon, railGap, railPadding;
  final Size railVisual, railHit;

  /// Whether rail icons carry a short label.
  final bool railLabels;
  final double dialSize, dialGap, dialDockWidth, bottomDockHeight;
  final double popoutPreferredWidth, popoutMinWidth;
  final double radialRadius, radialNodeVisual, radialNodeHit, edgeMargin;

  /// Fits an icon and two lines into a node without scaling them down.
  double get radialFont => radialNodeVisual * .225;
  double get radialIcon => radialNodeVisual / 3;

  double railHeight(int slots) =>
      slots * railHit.height + (slots - 1) * railGap + 2 * railPadding;
}

/// The one place that decides where resident HUD parts go. Parts that can be
/// open together never overlap; the right side is a mirror of the left.
class TurnHudLayout {
  factory TurnHudLayout({
    required Size viewport,
    required EdgeInsets padding,
    required TextScaler textScaler,
    required TurnHudSize size,
    required TurnHudSide side,
    bool popoutOpen = false,
    bool futureSlots = false,
  }) {
    final m = TurnHudMetrics.of(size);
    final safe = padding.deflateRect(Offset.zero & viewport);
    final railLeft = side == TurnHudSide.left;
    final edge = m.edgeMargin;
    final topHeight = math
        .max(
          m.topBarHeight,
          14 +
              textScaler.scale(m.chipSubFont) * 1.2 +
              textScaler.scale(m.chipFont) * 1.3,
        )
        .ceilToDouble();
    final topBar = Rect.fromLTWH(
      safe.left + edge,
      safe.top,
      math.max(0, safe.width - 2 * edge),
      topHeight,
    );
    final top = topBar.bottom + 6;
    final bottom = safe.bottom - edge;

    /// A box of [width] touching the rail's side, [inset] away from it.
    Rect atRail(double inset, double width, double from, double to) =>
        Rect.fromLTWH(
          railLeft ? safe.left + inset : safe.right - inset - width,
          from,
          width,
          math.max(0, to - from),
        );
    Rect opposite(double width, double from, double to) =>
        atRail(safe.width - edge - width, width, from, to);

    final dock = opposite(m.dialDockWidth, bottom - m.bottomDockHeight, bottom);
    // Beside the rail, a popout needs its least width and must leave out the
    // confirm dock. Otherwise it becomes a sheet above the dock.
    final inset = edge + m.railWidth + 8;
    final reserved = m.dialDockWidth + (safe.width < 700 ? edge + 8 : 24);
    final sheet = safe.width < inset + reserved + m.popoutMinWidth;
    final railContent =
        m.railHeight(hudNavSlots(includeFuture: futureSlots).length) +
        (futureSlots ? 9 : 0);
    var railBottom = sheet ? dock.top - 8 : bottom;
    var popout = Rect.zero;
    if (sheet) {
      final sheetBottom = dock.top - 8;
      final sheetTop = math.min(
        math.max(
          sheetBottom - (viewport.height * .48).floorToDouble(),
          top + m.railHeight(hudNavSlots(includeFuture: false).length) + 8,
        ),
        sheetBottom - 160,
      );
      popout = Rect.fromLTRB(
        safe.left + 8,
        sheetTop,
        safe.right - 8,
        sheetBottom,
      );
      if (popoutOpen) railBottom = sheetTop - 8;
    } else {
      popout = atRail(
        inset,
        math.min(m.popoutPreferredWidth, safe.width - inset - reserved),
        top,
        bottom,
      );
    }
    final rail = atRail(
      edge,
      m.railWidth,
      top,
      math.min(top + railContent, railBottom),
    );
    // The free band between the rail (or popout) and the opposite edge.
    final beside = popoutOpen && !sheet ? popout : rail;
    final free = Rect.fromLTRB(
      railLeft ? beside.right + 8 : safe.left + edge,
      top,
      railLeft ? safe.right - edge : beside.left - 8,
      popoutOpen && sheet ? popout.top - 8 : dock.top - 8,
    );
    final pillFrom = sheet ? safe.left + edge : free.left;
    final pillTo = sheet ? safe.right - edge : free.right;
    final pill = Rect.fromLTRB(
      railLeft ? pillFrom : dock.right + 8,
      dock.top,
      railLeft ? dock.left - 8 : pillTo,
      dock.bottom,
    );
    final camera = opposite(
      hudMinTouch,
      dock.top - 6 - 3 * hudMinTouch,
      dock.top - 6,
    );
    return TurnHudLayout._(
      metrics: m,
      viewport: viewport,
      side: side,
      topBar: topBar,
      rail: rail,
      dock: dock,
      popout: popout,
      isSheet: sheet,
      pill: pill,
      planInPopout: popoutOpen && (sheet || pill.width < 240),
      camera: camera,
      showsCamera: !(popoutOpen && sheet) && camera.top >= topBar.bottom,
      free: free,
      // Two lines of the plan may need more than the dock itself.
      bottomReserve: math
          .max(m.bottomDockHeight, 10 + 2 * textScaler.scale(13) * 1.25)
          .ceilToDouble(),
    );
  }

  const TurnHudLayout._({
    required this.metrics,
    required this.viewport,
    required this.side,
    required this.topBar,
    required this.rail,
    required this.dock,
    required this.popout,
    required this.isSheet,
    required this.pill,
    required this.planInPopout,
    required this.camera,
    required this.showsCamera,
    required this.free,
    required this.bottomReserve,
  });

  final TurnHudMetrics metrics;
  final Size viewport;
  final TurnHudSide side;
  final Rect topBar, rail, dock, camera;

  /// The largest area a popout may take. On narrow screens it is a sheet.
  final Rect popout;
  final bool isSheet;

  /// Where the plan summary goes unless [planInPopout] moves it.
  final Rect pill;
  final bool planInPopout, showsCamera;

  /// The part of the city no HUD part covers.
  final Rect free;
  final double bottomReserve;

  EdgeInsets get freeInsets => EdgeInsets.fromLTRB(
    math.max(0, free.left),
    math.max(0, free.top),
    math.max(0, viewport.width - free.right),
    math.max(0, viewport.height - free.bottom),
  );
}

/// Translucent instrument glass. Resident parts never blur what is behind
/// them; only a single open panel does, and not on the web.
class HudGlassSurface extends StatelessWidget {
  const HudGlassSurface({
    super.key,
    required this.child,
    this.radius = 12,
    this.panel = false,
    this.blurred = false,
    this.borderColor = hudGlassBorder,
  });
  final Widget child;
  final double radius;

  /// Open panels are denser, so that text stays readable over the city.
  final bool panel;

  /// Softens the city behind; for at most one surface at a time.
  final bool blurred;
  final Color borderColor;

  @override
  Widget build(BuildContext context) {
    final blur = blurred && !kIsWeb && !MediaQuery.disableAnimationsOf(context);
    final lift = panel && !blur ? .04 : 0.0;
    final corners = BorderRadius.circular(radius);
    Widget body = DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: corners,
        border: Border.all(color: borderColor),
        gradient: LinearGradient(
          begin: Alignment.topCenter,
          end: Alignment.bottomCenter,
          colors: panel
              ? [
                  const Color(0xFF1B2A4A).withValues(alpha: .90 + lift),
                  hudGlassPanel.withValues(alpha: .90 + lift),
                ]
              : const [Color(0xD61B2A4A), Color(0xE00A1224)],
        ),
      ),
      child: DecoratedBox(
        // One bright pixel along the upper edge.
        decoration: BoxDecoration(
          borderRadius: corners,
          gradient: const LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment(0, -.9),
            colors: [hudGlassHighlight, Color(0x0094A3B8)],
          ),
        ),
        child: child,
      ),
    );
    if (blur) {
      body = BackdropFilter(
        filter: ImageFilter.blur(sigmaX: 8, sigmaY: 8),
        child: body,
      );
    }
    return DecoratedBox(
      decoration: BoxDecoration(
        borderRadius: corners,
        boxShadow: const [BoxShadow(color: Color(0x66020612), blurRadius: 12)],
      ),
      child: blur ? ClipRRect(borderRadius: corners, child: body) : body,
    );
  }
}

/// Gives a slim visual at least a 44-pixel target and one spoken label.
class HudTouchTarget extends StatelessWidget {
  const HudTouchTarget({
    super.key,
    required this.onTap,
    required this.semanticLabel,
    required this.child,
    this.minHitSize = hudMinTouch,
    this.minHitWidth,
    this.selected = false,
    this.toggled,
    this.liveRegion = false,
    this.tooltip,
  });

  final VoidCallback? onTap;
  final String semanticLabel;
  final Widget child;
  final double minHitSize;

  /// Only when the target is wider than it is high.
  final double? minHitWidth;
  final bool selected;
  final bool? toggled;

  /// Announces the label once the target appears or changes.
  final bool liveRegion;
  final String? tooltip;

  @override
  Widget build(BuildContext context) {
    final height = math.max(hudMinTouch, minHitSize);
    Widget body = Material(
      type: MaterialType.transparency,
      child: InkResponse(
        onTap: onTap,
        radius: height * .6,
        child: ConstrainedBox(
          constraints: BoxConstraints(
            minWidth: math.max(hudMinTouch, minHitWidth ?? height),
            minHeight: height,
          ),
          child: Center(widthFactor: 1, heightFactor: 1, child: child),
        ),
      ),
    );
    if (tooltip != null) body = Tooltip(message: tooltip, child: body);
    return Semantics(
      container: true,
      button: true,
      enabled: onTap != null,
      selected: selected,
      toggled: toggled,
      liveRegion: liveRegion,
      label: semanticLabel,
      // The ink below is excluded, so its action has to be repeated here.
      onTap: onTap,
      excludeSemantics: true,
      child: body,
    );
  }
}

/// Fades and grows a newly opened part once; instant with reduced motion.
class HudEntrance extends StatelessWidget {
  const HudEntrance({
    super.key,
    required this.child,
    this.alignment = Alignment.center,
    this.begin = .85,
  });
  final Widget child;
  final Alignment alignment;
  final double begin;

  @override
  Widget build(BuildContext context) => TweenAnimationBuilder<double>(
    tween: Tween(begin: 0, end: 1),
    duration: MediaQuery.disableAnimationsOf(context)
        ? Duration.zero
        : const Duration(milliseconds: 160),
    builder: (context, value, child) => Opacity(
      opacity: value,
      child: Transform.scale(
        scale: begin + (1 - begin) * Curves.easeOutBack.transform(value),
        alignment: alignment,
        child: child,
      ),
    ),
    child: child,
  );
}

class HudCard extends StatelessWidget {
  const HudCard({
    super.key,
    required this.child,
    this.selected = false,
    this.padding = const EdgeInsets.all(10),
  });
  final Widget child;
  final bool selected;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) => Container(
    padding: padding,
    decoration: BoxDecoration(
      color: selected
          ? Color.alphaBlend(hudAmberFill, hudGlassCard)
          : hudGlassCard,
      border: Border.all(color: selected ? hudAmberBright : hudGlassBorder),
      borderRadius: BorderRadius.circular(8),
    ),
    child: child,
  );
}

class HudHeading extends StatelessWidget {
  const HudHeading(this.title, this.subtitle, {super.key});
  final String title, subtitle;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          title,
          style: const TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.w700,
            color: hudTitanium,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          subtitle,
          style: const TextStyle(color: hudSteelMuted, fontSize: 12),
        ),
      ],
    ),
  );
}

class HudFact extends StatelessWidget {
  const HudFact(this.icon, this.label, this.value, {super.key, this.color});
  final IconData icon;
  final String label, value;
  final Color? color;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, size: 16, color: color ?? hudTitaniumSub),
        const SizedBox(width: 6),
        Flexible(
          flex: 2,
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: SizedBox(
              width: MediaQuery.textScalerOf(context).scale(48),
              child: Text(
                label,
                maxLines: 1,
                softWrap: false,
                style: const TextStyle(color: hudSteelMuted, fontSize: 12),
              ),
            ),
          ),
        ),
        const SizedBox(width: 6),
        Expanded(
          flex: 5,
          child: Text(
            value,
            style: TextStyle(color: color ?? hudTitanium, fontSize: 13),
          ),
        ),
      ],
    ),
  );
}

enum HudMetricTone { neutral, positive, warning }

Color hudToneColor(HudMetricTone tone) => switch (tone) {
  HudMetricTone.neutral => hudTitanium,
  HudMetricTone.positive => hudEmerald,
  HudMetricTone.warning => hudCoral,
};

/// A statement whose meaning also survives in grayscale.
class HudOutcome extends StatelessWidget {
  const HudOutcome(this.label, {super.key, required this.tone});
  final String label;
  final HudMetricTone tone;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 4),
    child: DecoratedBox(
      decoration: BoxDecoration(
        color: switch (tone) {
          HudMetricTone.neutral => null,
          HudMetricTone.positive => hudEmeraldFill,
          HudMetricTone.warning => hudCoralFill,
        },
        borderRadius: BorderRadius.circular(6),
      ),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              switch (tone) {
                HudMetricTone.neutral => Icons.remove,
                HudMetricTone.positive => Icons.check_circle_outline,
                HudMetricTone.warning => Icons.warning_amber_rounded,
              },
              color: hudToneColor(tone),
              size: 16,
            ),
            const SizedBox(width: 5),
            Expanded(
              child: Text(
                label,
                style: TextStyle(color: hudToneColor(tone), fontSize: 12),
              ),
            ),
          ],
        ),
      ),
    ),
  );
}
