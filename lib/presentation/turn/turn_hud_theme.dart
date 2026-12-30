import 'dart:math' as math;
import 'dart:ui' show ImageFilter, SemanticsHitTestBehavior;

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
    required this.bottomDockHeight,
    required this.popoutPreferredWidth,
    required this.popoutMinWidth,
    required this.radialRadius,
    required this.radialNodeVisual,
    required this.radialNodeHit,
    required this.edgeMargin,
    required this.topRightControlsWidth,
    required this.forecastSize,
    required this.endedDockWidth,
  });

  static const compact = TurnHudMetrics._(
    topBarHeight: 44,
    chipVisualHeight: 28,
    chipHitHeight: 44,
    chipFont: 11.5,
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
    bottomDockHeight: 52,
    popoutPreferredWidth: 272,
    popoutMinWidth: 240,
    radialRadius: 64,
    radialNodeVisual: 42,
    radialNodeHit: 44,
    edgeMargin: 6,
    topRightControlsWidth: 96,
    forecastSize: Size(76, 44),
    endedDockWidth: 96,
  );
  static const standard = TurnHudMetrics._(
    topBarHeight: 44,
    chipVisualHeight: 32,
    chipHitHeight: 44,
    chipFont: 12.5,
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
    bottomDockHeight: 60,
    popoutPreferredWidth: 320,
    popoutMinWidth: 264,
    radialRadius: 72,
    radialNodeVisual: 44,
    radialNodeHit: 46,
    edgeMargin: 8,
    topRightControlsWidth: 100,
    forecastSize: Size(84, 44),
    endedDockWidth: 104,
  );
  static const large = TurnHudMetrics._(
    topBarHeight: 48,
    chipVisualHeight: 36,
    chipHitHeight: 48,
    chipFont: 14,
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
    bottomDockHeight: 68,
    popoutPreferredWidth: 364,
    popoutMinWidth: 280,
    radialRadius: 78,
    radialNodeVisual: 48,
    radialNodeHit: 50,
    edgeMargin: 8,
    topRightControlsWidth: 108,
    forecastSize: Size(94, 48),
    endedDockWidth: 112,
  );

  static TurnHudMetrics of(TurnHudSize size) => switch (size) {
    TurnHudSize.compact => compact,
    TurnHudSize.standard => standard,
    TurnHudSize.large => large,
  };

  final double topBarHeight, chipVisualHeight, chipHitHeight;
  final double chipFont, lunaVisual, lunaHit;
  final double railWidth, railIcon, railGap, railPadding;
  final Size railVisual, railHit;

  /// Whether rail icons carry a short label.
  final bool railLabels;
  final double dialSize, bottomDockHeight, topRightControlsWidth;
  final double endedDockWidth;
  final Size forecastSize;
  final double popoutPreferredWidth, popoutMinWidth;
  final double radialRadius, radialNodeVisual, radialNodeHit, edgeMargin;

  /// Fits an icon and two lines into a node without scaling them down.
  double get radialFont => radialNodeVisual * .225;
  double get radialIcon => radialNodeVisual / 3;

  double railHeight(int slots) =>
      slots * railHit.height + (slots - 1) * railGap + 2 * railPadding;
}

/// The one place that decides where resident HUD parts go. Parts that can be
/// open together never overlap. The right side mirrors the left, except for
/// the status bar and the settings, which keep the upper corners.
class TurnHudLayout {
  factory TurnHudLayout({
    required Size viewport,
    required EdgeInsets padding,
    required TextScaler textScaler,
    required TurnHudSize size,
    required TurnHudSide side,
    bool popoutOpen = false,
    bool futureSlots = false,
    bool isEnded = false,
  }) {
    final m = TurnHudMetrics.of(size);
    final safe = padding.deflateRect(Offset.zero & viewport);
    final railLeft = side == TurnHudSide.left;
    final edge = m.edgeMargin;
    final topY = safe.top + edge;
    final topHeight = math
        .max(
          m.topBarHeight,
          // One line of a chip, inside a surface slimmer than its targets.
          m.topBarHeight -
              m.chipVisualHeight +
              6 +
              textScaler.scale(m.chipFont) * 1.3,
        )
        .ceilToDouble();
    final topRightControls = Rect.fromLTWH(
      safe.right - edge - m.topRightControlsWidth,
      topY,
      m.topRightControlsWidth,
      topHeight,
    );
    final topBar = Rect.fromLTWH(
      safe.left + edge,
      topY,
      math.max(0, topRightControls.left - 8 - safe.left - edge),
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

    final dockSize = isEnded
        ? Size(m.endedDockWidth, math.max(hudMinTouch, m.bottomDockHeight * .8))
        : Size.square(m.dialSize);
    final dock = opposite(dockSize.width, bottom - dockSize.height, bottom);
    final lunaSlot = atRail(edge, m.lunaHit, bottom - m.lunaHit, bottom);
    final coachReserved = atRail(
      edge,
      math.max(0, math.min(360, safe.width - 2 * edge - dockSize.width - 16)),
      bottom - math.max(m.lunaHit, 64),
      bottom,
    );
    final forecastWidth = math
        .max(m.forecastSize.width, 42 + 2 * textScaler.scale(14))
        .ceilToDouble();
    final forecast = opposite(
      forecastWidth,
      top,
      top + math.max(m.forecastSize.height, textScaler.scale(14) * 1.5),
    );
    // Once the prototype has ended there is nothing left to forecast.
    final oppositeWidth = math.max(
      dockSize.width,
      isEnded ? 0.0 : forecastWidth,
    );
    final oppositeTop = isEnded ? top : forecast.bottom + 6;

    // Beside the rail, a popout needs its least width and must leave out the
    // column with the forecast and the dial. Otherwise it becomes a sheet
    // between them.
    final inset = edge + m.railWidth + 8;
    final reserved = oppositeWidth + (safe.width < 700 ? edge + 8 : 24);
    final sheet = safe.width < inset + reserved + m.popoutMinWidth;
    final railContent =
        m.railHeight(hudNavSlots(includeFuture: futureSlots).length) +
        (futureSlots ? 9 : 0);
    var railBottom = lunaSlot.top - 8;
    final Rect popout;
    if (sheet) {
      final sheetBottom = math.min(dock.top, lunaSlot.top) - 8;
      final sheetTop = math.min(
        sheetBottom,
        math.max(
          oppositeTop + 2,
          math.min(
            math.max(
              sheetBottom - (viewport.height * .48).floorToDouble(),
              top + m.railHeight(hudNavSlots(includeFuture: false).length) + 8,
            ),
            sheetBottom - 160,
          ),
        ),
      );
      popout = Rect.fromLTRB(
        safe.left + 8,
        sheetTop,
        safe.right - 8,
        sheetBottom,
      );
      if (popoutOpen) railBottom = math.min(railBottom, sheetTop - 8);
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
    // Two lines of the plan may need more than the dock itself.
    final bottomReserve = math
        .max(m.bottomDockHeight, 10 + 2 * textScaler.scale(13) * 1.25)
        .ceilToDouble();
    // What stays between the rail (or popout) and the opposite column.
    final beside = popoutOpen && !sheet ? inset + popout.width + 8 : inset;
    final freeWidth = math.max(
      0.0,
      safe.width - beside - edge - oppositeWidth - 8,
    );
    final free = atRail(
      beside,
      freeWidth,
      top,
      popoutOpen && sheet ? popout.top - 8 : bottom - bottomReserve - 8,
    );
    // The rail is at least as wide as Luna, so this keeps clear of both.
    final pill = atRail(
      beside,
      math.max(0, safe.width - beside - edge - dockSize.width - 8),
      dock.top,
      dock.bottom,
    );
    final camera = opposite(
      hudMinTouch,
      dock.top - 6 - 3 * hudMinTouch,
      dock.top - 6,
    );
    final panelHeight = math.max(0.0, bottom - top);
    final panelWidth = math.max(0.0, safe.width - 2 * edge);
    final settingsWidth = math.min(panelWidth, 300.0);
    // Upright screens have no width to spare beside the forecast, but plenty
    // of height below it.
    final upright = safe.width < safe.height;
    return TurnHudLayout._(
      metrics: m,
      viewport: viewport,
      side: side,
      safeRect: safe,
      topBar: topBar,
      topRightControls: topRightControls,
      rail: rail,
      dock: dock,
      lunaSlot: lunaSlot,
      coachReserved: coachReserved,
      forecast: forecast,
      popout: popout,
      isSheet: sheet,
      pill: pill,
      planInPopout: popoutOpen && (sheet || pill.width < 220),
      camera: camera,
      showsCamera: !(popoutOpen && sheet) && camera.top >= oppositeTop,
      statusDetail: Rect.fromLTWH(
        safe.left + edge,
        top,
        math.min(panelWidth, 440),
        panelHeight,
      ),
      settingsPopover: Rect.fromLTWH(
        safe.right - edge - settingsWidth,
        top,
        settingsWidth,
        panelHeight,
      ),
      free: free,
      bottomReserve: bottomReserve,
      radialTopInset: (upright ? oppositeTop : top) + 2 - safe.top,
      radialOppositeInset: upright ? edge + 8 : edge + oppositeWidth + 8,
    );
  }

  const TurnHudLayout._({
    required this.metrics,
    required this.viewport,
    required this.side,
    required this.safeRect,
    required this.topBar,
    required this.topRightControls,
    required this.rail,
    required this.dock,
    required this.lunaSlot,
    required this.coachReserved,
    required this.forecast,
    required this.popout,
    required this.isSheet,
    required this.pill,
    required this.planInPopout,
    required this.camera,
    required this.showsCamera,
    required this.statusDetail,
    required this.settingsPopover,
    required this.free,
    required this.bottomReserve,
    required this.radialTopInset,
    required this.radialOppositeInset,
  });

  /// The most of a system gesture area that controls keep clear of. A swipe
  /// starts at the very edge, so more would only waste the screen.
  static const gestureEdgeFloor = 12.0;

  /// What system bars, camera holes and gesture edges take from the screen.
  ///
  /// `padding` normally equals `viewPadding`, also for a cutout in immersive
  /// mode, but shrinks where something like the keyboard covers that edge.
  /// The larger of both keeps controls in place through such changes and
  /// while system bars come and go. Gesture areas count up to
  /// [gestureEdgeFloor], except at the top. The layout then adds
  /// [TurnHudMetrics.edgeMargin] on all four sides, which is what keeps the
  /// top clear of rounded corners when no inset is reported there.
  static EdgeInsets resolveSafePadding(MediaQueryData data) {
    final p = data.padding, vp = data.viewPadding;
    final gi = data.systemGestureInsets;
    double side(double padding, double view, double gesture) =>
        math.max(padding, math.max(view, math.min(gesture, gestureEdgeFloor)));
    return EdgeInsets.fromLTRB(
      side(p.left, vp.left, gi.left),
      math.max(p.top, vp.top),
      side(p.right, vp.right, gi.right),
      side(p.bottom, vp.bottom, gi.bottom),
    );
  }

  final TurnHudMetrics metrics;
  final Size viewport;
  final TurnHudSide side;

  /// The screen without the padding; every other part stays inside.
  final Rect safeRect;
  final Rect topBar, topRightControls, rail, camera;

  /// The confirm dial alone, or the wider button to the result.
  final Rect dock;

  /// Luna's corner below the rail, and the space her advice may take there
  /// later (Issue #89). The plan summary shares that space.
  final Rect lunaSlot, coachReserved;

  /// Unused once the prototype has ended.
  final Rect forecast;

  /// The largest area a popout may take. On narrow screens it is a sheet.
  final Rect popout;
  final bool isSheet;

  /// Where the plan summary goes unless [planInPopout] moves it.
  final Rect pill;
  final bool planInPopout, showsCamera;

  /// The largest areas of the two panels that open above the other parts.
  final Rect statusDetail, settingsPopover;

  /// The part of the city no HUD part covers.
  final Rect free;
  final double bottomReserve;

  /// Where the tile menu starts, from the top of [safeRect] and from the side
  /// opposite the rail.
  final double radialTopInset, radialOppositeInset;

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
      child: HudSilentSemantics(child: body),
    );
  }
}

/// Leaves [child] out of the semantics of the button around it, and on the
/// web keeps that button's label out of the page's layout.
///
/// Flutter Web writes the label of a button without child nodes as DOM text.
/// Such text wraps inside a 44-pixel button, runs out below it and takes the
/// clicks meant for whatever is there. No clip helps: the engine never passes
/// one on to the DOM. A button with a child node gets an `aria-label`
/// instead, which has no size, so the web adds a node that says nothing and
/// lets clicks through to the button.
class HudSilentSemantics extends StatelessWidget {
  const HudSilentSemantics({
    super.key,
    required this.child,
    this.childNode = kIsWeb,
  });
  final Widget child;

  /// Whether to add the node. Other platforms have no use for it.
  final bool childNode;

  @override
  Widget build(BuildContext context) {
    final silent = ExcludeSemantics(child: child);
    if (!childNode) return silent;
    return Semantics(
      container: true,
      hitTestBehavior: SemanticsHitTestBehavior.transparent,
      child: silent,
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

/// The frame of every open panel: a title, a way to close it and content that
/// scrolls, so that small screens and large text never overflow.
class HudPanelFrame extends StatefulWidget {
  const HudPanelFrame({
    super.key,
    required this.icon,
    required this.title,
    required this.closeLabel,
    required this.closeKey,
    required this.onClose,
    required this.scrollKey,
    required this.children,
    this.footer,
    this.blurred = true,
  });
  final IconData icon;
  final String title, closeLabel;
  final Key closeKey, scrollKey;
  final VoidCallback onClose;
  final List<Widget> children;

  /// Stays visible below the scrolling content.
  final Widget? footer;

  /// Off while a dialog covers the panel: only the front surface may blur.
  final bool blurred;

  @override
  State<HudPanelFrame> createState() => _HudPanelFrameState();
}

class _HudPanelFrameState extends State<HudPanelFrame> {
  /// Keeps the scroll position when the blur around the content changes.
  final _content = GlobalKey();

  @override
  Widget build(BuildContext context) => HudGlassSurface(
    panel: true,
    blurred: widget.blurred,
    child: Material(
      key: _content,
      type: MaterialType.transparency,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            height: hudMinTouch,
            child: Row(
              children: [
                const SizedBox(width: 12),
                Icon(widget.icon, size: 18, color: hudAmberBright),
                const SizedBox(width: 8),
                Expanded(
                  child: FittedBox(
                    fit: BoxFit.scaleDown,
                    alignment: Alignment.centerLeft,
                    child: Semantics(
                      header: true,
                      child: Text(
                        widget.title,
                        style: const TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w700,
                          color: hudTitanium,
                        ),
                      ),
                    ),
                  ),
                ),
                HudTouchTarget(
                  key: widget.closeKey,
                  onTap: widget.onClose,
                  semanticLabel: widget.closeLabel,
                  child: const Icon(
                    Icons.close,
                    size: 20,
                    color: hudTitaniumSub,
                  ),
                ),
              ],
            ),
          ),
          const Divider(height: 1, color: hudGlassBorder),
          Flexible(
            child: SingleChildScrollView(
              key: widget.scrollKey,
              padding: const EdgeInsets.all(10),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: widget.children,
              ),
            ),
          ),
          if (widget.footer case final footer?) ...[
            const Divider(height: 1, color: hudGlassBorder),
            footer,
          ],
        ],
      ),
    ),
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
