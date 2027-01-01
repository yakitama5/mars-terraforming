import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../application/turn/turn_sandbox_controller.dart';
import '../../domain/turn/turn_sandbox_state.dart';
import '../../rendering/city_scene.dart';
import 'turn_confirm_dial.dart' show TurnCameraControls;
import 'turn_hud_theme.dart';
import 'turn_radial_layout.dart';
import 'turn_sandbox_scene_data.dart';

const _metrics = TurnHudMetrics.standard;
const _edge = 8.0;
const _initialPlot = 12;

enum _BoardAction { sample, clear }

/// Free building on three bodies. One scene stays mounted for all of them: a
/// new body replaces its terrain, light and models instead of a second scene.
class TurnSandboxScreen extends StatefulWidget {
  const TurnSandboxScreen({
    super.key,
    required this.controller,
    required this.onOpenScenarioSelector,
    this.renderScene = true,
  });
  final TurnSandboxController controller;
  final VoidCallback onOpenScenarioSelector;
  final bool renderScene;

  @override
  State<TurnSandboxScreen> createState() => _TurnSandboxScreenState();
}

class _TurnSandboxScreenState extends State<TurnSandboxScreen> {
  final _camera = CitySceneController();
  final _keyboard = FocusNode(debugLabel: 'turn-sandbox', skipTraversal: true);
  int _selectedPlot = _initialPlot;
  bool _paletteOpen = false;
  SandboxBuildKind _paletteKind = SandboxBuildKind.district;

  /// The tile whose menu is open, its center on the screen, and the screen
  /// size that center belongs to.
  int? _radialPlot;
  Offset _radialAnchor = Offset.zero;
  Size? _radialViewport;

  TurnSandboxController get _controller => widget.controller;

  @override
  void dispose() {
    _keyboard.dispose();
    super.dispose();
  }

  void _closeRadial() {
    if (_radialPlot != null) setState(() => _radialPlot = null);
  }

  void _selectPlanet(SandboxPlanet planet) {
    if (planet == _controller.activePlanet) return;
    setState(() {
      _radialPlot = null;
      _selectedPlot = _initialPlot;
    });
    _controller.selectPlanet(planet);
  }

  void _onPlot(int plot, Offset anchor, Size viewport) => setState(() {
    _selectedPlot = plot;
    // An open palette already offers everything for the chosen plot.
    if (_paletteOpen) return;
    _radialPlot = plot;
    _radialAnchor = anchor;
    _radialViewport = viewport;
  });

  /// Closes the menu first, so that the building work is in plain sight.
  void _run(Future<void> Function() command) {
    _closeRadial();
    command();
  }

  void _openPalette(SandboxBuildKind kind) => setState(() {
    _radialPlot = null;
    _paletteKind = kind;
    _paletteOpen = true;
  });

  void _togglePalette() => setState(() {
    _radialPlot = null;
    _paletteOpen = !_paletteOpen;
  });

  void _onBoardAction(_BoardAction action) => _run(switch (action) {
    _BoardAction.sample => _controller.resetToSample,
    _BoardAction.clear => _controller.clearAllPlots,
  });

  void _onEscape() {
    if (_radialPlot != null) {
      _closeRadial();
    } else if (_paletteOpen) {
      _togglePalette();
    }
  }

  /// Focus leaves with a closed panel. Take it back, so that Escape keeps
  /// working, unless a menu route holds it.
  void _keepKeyboard() => WidgetsBinding.instance.addPostFrameCallback((_) {
    if (mounted &&
        !_keyboard.hasFocus &&
        (ModalRoute.isCurrentOf(context) ?? true)) {
      _keyboard.requestFocus();
    }
  });

  /// A resized city shows the tile elsewhere, but only once it is laid out.
  void _followTile(Size viewport) {
    if (_radialPlot == null || _radialViewport == viewport) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final plot = _radialPlot;
      if (!mounted || plot == null || _radialViewport == viewport) return;
      final projected = _camera.projectPlot(plot);
      setState(() {
        _radialViewport = viewport;
        if (projected != null) _radialAnchor = projected.center;
      });
    });
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _controller,
    builder: (context, _) {
      final viewport = MediaQuery.sizeOf(context);
      final padding = TurnHudLayout.resolveSafePadding(MediaQuery.of(context));
      final layout = _SandboxLayout(
        viewport: viewport,
        padding: padding,
        textScaler: MediaQuery.textScalerOf(context),
        paletteOpen: _paletteOpen,
      );
      _followTile(viewport);
      _keepKeyboard();
      return Scaffold(
        body: CallbackShortcuts(
          bindings: {
            const SingleActivator(LogicalKeyboardKey.escape): _onEscape,
          },
          child: Focus(
            focusNode: _keyboard,
            autofocus: true,
            child: Stack(
              fit: StackFit.expand,
              children: [
                _city(layout),
                Positioned.fromRect(
                  rect: layout.planets,
                  child: _planetSwitcher(showCount: layout.showsCount),
                ),
                Positioned.fromRect(rect: layout.actions, child: _actions()),
                if (_radialPlot == null && layout.showsCamera)
                  Positioned.fromRect(
                    rect: layout.camera,
                    child: TurnCameraControls(
                      camera: _camera,
                      onUsed: _closeRadial,
                    ),
                  ),
                if (_paletteOpen)
                  Positioned.fromRect(
                    rect: layout.palette,
                    child: Align(
                      alignment: layout.isSheet
                          ? Alignment.bottomCenter
                          : Alignment.topCenter,
                      child: HudEntrance(
                        begin: .96,
                        child: _SandboxPalette(
                          key: const Key('turn-sandbox-palette'),
                          board: _controller.currentBoard,
                          plotIndex: _selectedPlot,
                          kind: _paletteKind,
                          onKind: (kind) => setState(() => _paletteKind = kind),
                          onBuild: (id) => _run(
                            () => _controller.placeOnPlot(_selectedPlot, id),
                          ),
                          onUpgrade: () => _run(
                            () => _controller.upgradePlot(_selectedPlot),
                          ),
                          onClear: () =>
                              _run(() => _controller.clearPlot(_selectedPlot)),
                          onClose: _togglePalette,
                        ),
                      ),
                    ),
                  ),
                if (_radialPlot case final plot?)
                  _SandboxRadialMenu(
                    key: ValueKey('turn-sandbox-radial-$plot'),
                    board: _controller.currentBoard,
                    plotIndex: plot,
                    anchor: _radialAnchor,
                    safePadding: padding,
                    topInset: layout.top - padding.top,
                    onBuild: (id) =>
                        _run(() => _controller.placeOnPlot(plot, id)),
                    onUpgrade: () => _run(() => _controller.upgradePlot(plot)),
                    onClear: () => _run(() => _controller.clearPlot(plot)),
                    onMore: () => _openPalette(SandboxBuildKind.facility),
                    onClose: _closeRadial,
                  ),
              ],
            ),
          ),
        ),
      );
    },
  );

  Widget _city(_SandboxLayout layout) {
    final planet = _controller.activePlanet;
    final city = planet.definition;
    return CityScene(
      cityId: planet.cityId,
      cityName: planet.cityName,
      earth: planet.isEarth,
      moon: planet.isMoon,
      columns: city.width,
      rows: city.height,
      plots: scenePlotsForSandbox(_controller.currentBoard),
      selectedPlot: _selectedPlot,
      adjacentPlots: city.adjacentPlots(_selectedPlot).toSet(),
      onPlotSelected: (_) {},
      onPlotTapWithPosition: _onPlot,
      onBackgroundTap: _closeRadial,
      onCameraInteraction: _closeRadial,
      cameraController: _camera,
      showCameraControls: false,
      showGestureHint: false,
      overlayPadding: layout.sceneInsets,
      renderScene: widget.renderScene,
      sceneResetKey: _controller.sceneResetKey,
    );
  }

  Widget _planetSwitcher({required bool showCount}) {
    final active = _controller.activePlanet;
    final built = _controller.currentBoard.builtCount;
    final plots = active.definition.plotCount;
    return HudGlassSurface(
      key: const Key('turn-sandbox-planet-switcher'),
      radius: 999,
      child: Row(
        children: [
          for (final planet in SandboxPlanet.values)
            Expanded(
              child: HudTouchTarget(
                key: Key('turn-sandbox-planet-${planet.name}'),
                onTap: () => _selectPlanet(planet),
                selected: planet == active,
                semanticLabel: '${planet.shortLabel}、${planet.cityName}',
                tooltip: planet.cityName,
                child: _planetFace(planet, selected: planet == active),
              ),
            ),
          if (showCount)
            SizedBox(
              width: _SandboxLayout.countWidth,
              child: Semantics(
                container: true,
                label: '$plots区画中$built区画を開発済み',
                child: HudSilentSemantics(
                  child: Padding(
                    padding: const EdgeInsets.only(left: 2, right: 10),
                    child: FittedBox(
                      fit: BoxFit.scaleDown,
                      child: Text(
                        '$built/$plots',
                        key: const Key('turn-sandbox-built-count'),
                        style: const TextStyle(
                          fontSize: 12,
                          color: hudTitaniumSub,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _planetFace(SandboxPlanet planet, {required bool selected}) =>
      Container(
        height: 34,
        margin: const EdgeInsets.symmetric(horizontal: 3),
        padding: const EdgeInsets.symmetric(horizontal: 6),
        decoration: BoxDecoration(
          color: selected ? hudAmberFill : null,
          border: Border.all(
            color: selected ? hudAmberBright : Colors.transparent,
          ),
          borderRadius: BorderRadius.circular(999),
        ),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Row(
            children: [
              Icon(
                sandboxPlanetIcon(planet),
                size: 18,
                color: sandboxPlanetColor(planet),
              ),
              const SizedBox(width: 4),
              Text(
                planet.shortLabel,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w700,
                  color: selected ? hudAmberBright : hudTitaniumSub,
                ),
              ),
            ],
          ),
        ),
      );

  Widget _actions() => HudGlassSurface(
    key: const Key('turn-sandbox-top-actions'),
    radius: 999,
    child: Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: [
        HudTouchTarget(
          key: const Key('turn-sandbox-palette-toggle'),
          onTap: _togglePalette,
          selected: _paletteOpen,
          semanticLabel: _paletteOpen ? '建設パレットを閉じる' : '建設パレットを開く',
          tooltip: '建設パレット',
          child: Icon(
            Icons.grid_view_rounded,
            size: 21,
            color: _paletteOpen ? hudAmberBright : hudTitaniumSub,
          ),
        ),
        SizedBox.square(
          dimension: hudMinTouch,
          child: PopupMenuButton<_BoardAction>(
            key: const Key('turn-sandbox-board-menu'),
            tooltip: '街をまとめて変える',
            padding: EdgeInsets.zero,
            icon: const HudSilentSemantics(
              child: Icon(
                Icons.auto_fix_high_outlined,
                size: 21,
                color: hudTitaniumSub,
              ),
            ),
            onOpened: _closeRadial,
            onSelected: _onBoardAction,
            itemBuilder: (_) => [
              _boardItem(
                'turn-sandbox-action-sample',
                _BoardAction.sample,
                Icons.location_city_rounded,
                'サンプル都市を配置',
              ),
              _boardItem(
                'turn-sandbox-action-clear',
                _BoardAction.clear,
                Icons.layers_clear_outlined,
                'すべて更地にする',
              ),
            ],
          ),
        ),
        HudTouchTarget(
          key: const Key('turn-sandbox-scenario-button'),
          onTap: widget.onOpenScenarioSelector,
          semanticLabel: 'シナリオ選択へ',
          tooltip: 'シナリオ選択へ',
          child: const Icon(
            Icons.swap_horiz_rounded,
            size: 21,
            color: hudTitaniumSub,
          ),
        ),
      ],
    ),
  );

  PopupMenuItem<_BoardAction> _boardItem(
    String name,
    _BoardAction action,
    IconData icon,
    String label,
  ) => PopupMenuItem(
    key: Key(name),
    value: action,
    child: Row(
      children: [
        HudSilentSemantics(child: Icon(icon, size: 18, color: hudTitaniumSub)),
        const SizedBox(width: 10),
        Flexible(child: Text(label)),
      ],
    ),
  );
}

/// Places every part inside the safe area. Parts shown together never overlap.
class _SandboxLayout {
  factory _SandboxLayout({
    required Size viewport,
    required EdgeInsets padding,
    required TextScaler textScaler,
    required bool paletteOpen,
  }) {
    final safe = padding.deflateRect(Offset.zero & viewport);
    const height = hudMinTouch;
    const actionsWidth = 3 * hudMinTouch + 8;
    final actions = Rect.fromLTWH(
      safe.right - _edge - actionsWidth,
      safe.top + _edge,
      actionsWidth,
      height,
    );
    final available = actions.left - 8 - safe.left - _edge;
    // Labels grow with the text until the row is full, then shrink to fit.
    final button = math.max(hudMinTouch, 44 + 2 * textScaler.scale(13));
    final showsCount = available >= 3 * hudMinTouch + countWidth;
    final planets = Rect.fromLTWH(
      safe.left + _edge,
      safe.top + _edge,
      math.max(
        0,
        math.min(available, 3 * button + (showsCount ? countWidth : 0)),
      ),
      height,
    );
    final top = planets.bottom + 8;
    final bottom = safe.bottom - _edge;
    final sheet = safe.width < 600;
    final Rect palette;
    if (sheet) {
      palette = Rect.fromLTRB(
        safe.left + _edge,
        math.max(top, bottom - viewport.height * .48),
        safe.right - _edge,
        bottom,
      );
    } else {
      palette = Rect.fromLTWH(
        safe.left + _edge,
        top,
        (safe.width * .3).clamp(256, 276),
        math.max(0, bottom - top),
      );
    }
    final camera = Rect.fromLTWH(
      safe.right - _edge - hudMinTouch,
      bottom - 3 * hudMinTouch,
      hudMinTouch,
      3 * hudMinTouch,
    );
    return _SandboxLayout._(
      planets: planets,
      actions: actions,
      palette: palette,
      camera: camera,
      top: top,
      isSheet: sheet,
      showsCount: showsCount,
      showsCamera: camera.top >= top && !(paletteOpen && sheet),
      // Notices of the scene stay below the bars and beside the palette.
      sceneInsets: EdgeInsets.only(
        top: top,
        left: paletteOpen && !sheet ? palette.right + 8 : padding.left + _edge,
        right: padding.right + _edge,
      ),
    );
  }

  const _SandboxLayout._({
    required this.planets,
    required this.actions,
    required this.palette,
    required this.camera,
    required this.top,
    required this.isSheet,
    required this.showsCount,
    required this.showsCamera,
    required this.sceneInsets,
  });

  static const countWidth = 52.0;

  final Rect planets, actions, palette, camera;

  /// Below both bars.
  final double top;

  /// On narrow screens the palette rises from the bottom.
  final bool isSheet, showsCount, showsCamera;
  final EdgeInsets sceneInsets;
}

/// The main choices around a tapped tile. Only the hub and the nodes take
/// taps; the city between them stays reachable.
class _SandboxRadialMenu extends StatelessWidget {
  const _SandboxRadialMenu({
    super.key,
    required this.board,
    required this.plotIndex,
    required this.anchor,
    required this.safePadding,
    required this.topInset,
    required this.onBuild,
    required this.onUpgrade,
    required this.onClear,
    required this.onMore,
    required this.onClose,
  });
  final SandboxBoard board;
  final int plotIndex;

  /// The tile's center in this widget's own coordinates.
  final Offset anchor;
  final EdgeInsets safePadding;
  final double topInset;
  final ValueChanged<String> onBuild;
  final VoidCallback onUpgrade, onClear, onMore, onClose;

  @override
  Widget build(BuildContext context) {
    final placement = board.placementAt(plotIndex);
    final plot = sandboxPlotName(board.planet, plotIndex);
    final nodes = [
      for (final item in SandboxCatalog.radialFor(board.planet))
        _node(
          'turn-sandbox-radial-build-${item.id}',
          sandboxBuildableIcon(item),
          item.shortLabel,
          item.fullLabel,
          selected: placement?.buildableId == item.id,
          onTap: () => onBuild(item.id),
        ),
      if (placement != null && placement.canUpgrade)
        _node(
          'turn-sandbox-radial-upgrade',
          Icons.keyboard_double_arrow_up_rounded,
          'Lv+',
          'レベル${placement.level + 1}に上げる',
          color: hudEmerald,
          onTap: onUpgrade,
        ),
      if (placement != null)
        _node(
          'turn-sandbox-radial-clear',
          Icons.layers_clear_outlined,
          '更地',
          '更地にする',
          color: hudCoral,
          onTap: onClear,
        ),
      _node(
        'turn-sandbox-radial-more',
        Icons.more_horiz_rounded,
        '施設…',
        '施設の一覧を開く',
        onTap: onMore,
      ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final viewport = constraints.biggest;
        final layout = TurnRadialLayout.compute(
          anchor: anchor,
          viewport: viewport,
          // This screen has no rail, so the room kept for one is given back.
          safePadding: safePadding.copyWith(
            left: safePadding.left - _metrics.railWidth,
          ),
          metrics: _metrics,
          side: TurnHudSide.left,
          actionCount: nodes.length,
          topInset: topInset,
          bottomDockHeight: 0,
        );
        return HudEntrance(
          alignment: viewport.isEmpty
              ? Alignment.center
              : Alignment(
                  2 * layout.center.dx / viewport.width - 1,
                  2 * layout.center.dy / viewport.height - 1,
                ),
          child: Stack(
            children: [
              if (layout.showsLeader)
                Positioned.fill(
                  child: IgnorePointer(
                    child: CustomPaint(
                      painter: _LeaderPainter(layout.anchor, layout.center),
                    ),
                  ),
                ),
              Positioned.fromRect(
                rect: layout.hub,
                child: _hub(plot, placement),
              ),
              for (final (index, node) in nodes.indexed)
                Positioned.fromRect(rect: layout.nodes[index], child: node),
            ],
          ),
        );
      },
    );
  }

  Widget _hub(String plot, SandboxPlotPlacement? placement) => HudTouchTarget(
    key: const Key('turn-sandbox-radial-close'),
    onTap: onClose,
    // Tells that the menu opened, and for which tile.
    liveRegion: true,
    semanticLabel: '$plot、${sandboxPlacementName(placement)}。メニューを閉じる',
    child: _disc(
      double.infinity,
      hudGlassBorderStrong,
      Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(plot, style: const TextStyle(fontSize: 10, height: 1.25)),
          Text(
            sandboxPlacementName(placement, short: true),
            style: const TextStyle(
              fontSize: 10,
              height: 1.25,
              fontWeight: FontWeight.w700,
            ),
          ),
          const Icon(Icons.close, size: 12, color: hudSteelMuted),
        ],
      ),
    ),
  );

  Widget _node(
    String name,
    IconData icon,
    String label,
    String semanticLabel, {
    required VoidCallback onTap,
    bool selected = false,
    Color color = hudTitanium,
  }) {
    final shown = selected ? hudAmberBright : color;
    return HudTouchTarget(
      key: Key(name),
      // What already stands here cannot be built once more.
      onTap: selected ? null : onTap,
      selected: selected,
      minHitSize: _metrics.radialNodeHit,
      tooltip: semanticLabel,
      semanticLabel: semanticLabel,
      child: _disc(
        _metrics.radialNodeVisual,
        shown == hudTitanium ? hudGlassBorder : shown,
        Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              selected ? Icons.check_rounded : icon,
              size: _metrics.radialIcon,
              color: shown,
            ),
            Text(
              label,
              style: TextStyle(
                fontSize: _metrics.radialFont,
                height: 1.15,
                fontWeight: FontWeight.w700,
                color: shown,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _disc(double size, Color border, Widget child) => SizedBox.square(
    dimension: size,
    child: HudGlassSurface(
      radius: 999,
      panel: true,
      borderColor: border,
      child: Padding(
        padding: const EdgeInsets.all(4),
        child: FittedBox(fit: BoxFit.scaleDown, child: child),
      ),
    ),
  );
}

/// Ties a displaced menu to its tile.
class _LeaderPainter extends CustomPainter {
  const _LeaderPainter(this.anchor, this.center);
  final Offset anchor, center;

  @override
  void paint(Canvas canvas, Size size) => canvas
    ..drawLine(
      anchor,
      center,
      Paint()
        ..color = hudAmberBright.withValues(alpha: .6)
        ..strokeWidth = 2,
    )
    ..drawCircle(anchor, 4, Paint()..color = hudAmberBright);

  @override
  bool shouldRepaint(_LeaderPainter oldDelegate) =>
      oldDelegate.anchor != anchor || oldDelegate.center != center;
}

/// Everything that can stand on the chosen plot of this body.
class _SandboxPalette extends StatelessWidget {
  const _SandboxPalette({
    super.key,
    required this.board,
    required this.plotIndex,
    required this.kind,
    required this.onKind,
    required this.onBuild,
    required this.onUpgrade,
    required this.onClear,
    required this.onClose,
  });
  final SandboxBoard board;
  final int plotIndex;
  final SandboxBuildKind kind;
  final ValueChanged<SandboxBuildKind> onKind;
  final ValueChanged<String> onBuild;
  final VoidCallback onUpgrade, onClear, onClose;

  @override
  Widget build(BuildContext context) {
    final placement = board.placementAt(plotIndex);
    // Two columns leave too little room for enlarged names.
    final columns = MediaQuery.textScalerOf(context).scale(13) > 18 ? 1 : 2;
    final items = SandboxCatalog.ofKind(board.planet, kind);
    return HudPanelFrame(
      icon: Icons.grid_view_rounded,
      title: sandboxPlotName(board.planet, plotIndex),
      closeLabel: '建設パレットを閉じる',
      closeKey: const Key('turn-sandbox-palette-close'),
      onClose: onClose,
      scrollKey: const Key('turn-sandbox-palette-scroll'),
      // The city behind keeps moving while it is being built.
      blurred: false,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                sandboxPlacementName(placement),
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(
                  fontWeight: FontWeight.w700,
                  color: placement == null ? hudSteelMuted : hudTitanium,
                ),
              ),
            ),
            const SizedBox(width: 4),
            _action(
              'turn-sandbox-palette-upgrade',
              Icons.keyboard_double_arrow_up_rounded,
              'Lv+',
              'レベルを上げる',
              hudEmerald,
              placement != null && placement.canUpgrade ? onUpgrade : null,
            ),
            const SizedBox(width: 4),
            _action(
              'turn-sandbox-palette-clear',
              Icons.layers_clear_outlined,
              '更地',
              '更地にする',
              hudCoral,
              placement != null ? onClear : null,
            ),
          ],
        ),
        const SizedBox(height: 8),
        Row(
          children: [
            _tab(SandboxBuildKind.district, '地区'),
            const SizedBox(width: 6),
            _tab(SandboxBuildKind.facility, '施設'),
          ],
        ),
        const SizedBox(height: 8),
        for (var row = 0; row < items.length; row += columns)
          Padding(
            padding: const EdgeInsets.only(bottom: 6),
            child: Row(
              children: [
                for (var column = 0; column < columns; column++) ...[
                  if (column > 0) const SizedBox(width: 6),
                  Expanded(
                    child: row + column < items.length
                        ? _card(items[row + column], placement)
                        : const SizedBox.shrink(),
                  ),
                ],
              ],
            ),
          ),
      ],
    );
  }

  Widget _action(
    String name,
    IconData icon,
    String label,
    String semanticLabel,
    Color color,
    VoidCallback? onTap,
  ) {
    final shown = onTap == null ? hudSteelMuted : color;
    return HudTouchTarget(
      key: Key(name),
      onTap: onTap,
      semanticLabel: semanticLabel,
      tooltip: semanticLabel,
      child: Opacity(
        opacity: onTap == null ? .5 : 1,
        child: Container(
          width: hudMinTouch,
          height: 40,
          padding: const EdgeInsets.all(3),
          decoration: BoxDecoration(
            border: Border.all(color: shown.withValues(alpha: .6)),
            borderRadius: BorderRadius.circular(8),
          ),
          child: FittedBox(
            fit: BoxFit.scaleDown,
            child: Column(
              children: [
                Icon(icon, size: 18, color: shown),
                Text(
                  label,
                  style: TextStyle(
                    fontSize: 10,
                    height: 1.15,
                    fontWeight: FontWeight.w700,
                    color: shown,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _tab(SandboxBuildKind value, String label) => Expanded(
    child: HudTouchTarget(
      key: Key('turn-sandbox-tab-${value.name}'),
      onTap: () => onKind(value),
      selected: value == kind,
      semanticLabel: label,
      child: HudCard(
        selected: value == kind,
        padding: const EdgeInsets.symmetric(vertical: 10),
        child: Center(heightFactor: 1, child: Text(label)),
      ),
    ),
  );

  Widget _card(SandboxBuildable item, SandboxPlotPlacement? placement) {
    final selected = placement?.buildableId == item.id;
    final color = selected ? hudAmberBright : hudTitanium;
    return HudTouchTarget(
      key: Key('turn-sandbox-build-${item.id}'),
      onTap: selected ? null : () => onBuild(item.id),
      selected: selected,
      minHitSize: 48,
      tooltip: item.fullLabel,
      semanticLabel: item.maxLevel == 1
          ? item.fullLabel
          : '${item.fullLabel}、最大レベル${item.maxLevel}',
      child: HudCard(
        selected: selected,
        padding: const EdgeInsets.symmetric(horizontal: 7, vertical: 10),
        child: Row(
          children: [
            Icon(sandboxBuildableIcon(item), size: 20, color: color),
            const SizedBox(width: 5),
            Expanded(
              child: FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: Text(
                  item.shortLabel,
                  style: TextStyle(fontWeight: FontWeight.w700, color: color),
                ),
              ),
            ),
            if (item.maxLevel > 1)
              Text(
                'Lv${item.maxLevel}',
                style: const TextStyle(fontSize: 10, color: hudSteelMuted),
              ),
          ],
        ),
      ),
    );
  }
}
