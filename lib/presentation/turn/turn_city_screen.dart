import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../../application/turn/turn_game_controller.dart';
import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import '../../rendering/city_scene.dart';
import '../mission_adviser.dart';
import 'turn_bottom_left_slot.dart';
import 'turn_city_scene_data.dart';
import 'turn_coach_tutorial.dart';
import 'turn_confirm_dial.dart';
import 'turn_doctrine_map.dart';
import 'turn_edge_rail.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_panels.dart';
import 'turn_popout_panel.dart';
import 'turn_radial_menu.dart';
import 'turn_top_right_controls.dart';
import 'turn_top_status_strip.dart';

enum TurnHudModal { none, forecast, restart, lunaAdvisor }

/// The city fills the whole screen and stays mounted under every panel, report
/// and dialog, so the 3D scene is never initialized twice.
class TurnCityScreen extends StatefulWidget {
  const TurnCityScreen({
    super.key,
    required this.controller,
    required this.hudPreferences,
    this.onOpenScenarioSelector,
    this.renderScene = true,
  });
  final TurnGameController controller;
  final TurnHudPreferencesController hudPreferences;

  /// Offered in the settings where there is another scenario to choose.
  final VoidCallback? onOpenScenarioSelector;
  final bool renderScene;

  @override
  State<TurnCityScreen> createState() => _TurnCityScreenState();
}

class _TurnCityScreenState extends State<TurnCityScreen> {
  final _camera = CitySceneController();
  final _keyboard = FocusNode(debugLabel: 'turn-city', skipTraversal: true);
  int _selectedPlot = 12;
  TurnHudPopout _popout = TurnHudPopout.none;
  bool _showMap = false;

  /// The two panels above every other part. At most one of them, a popout and
  /// a tile menu is open at a time.
  bool _statusExpanded = false, _settingsOpen = false;
  bool _viewingEndedCity = false;
  late bool _recoveryNotice = widget.controller.recovered;
  TurnHudModal _modal = TurnHudModal.none;

  /// The tile whose menu is open, its center on the screen, and the screen
  /// size that center belongs to.
  int? _radialPlot;
  Offset _radialAnchor = Offset.zero;
  Size? _radialViewport;

  /// The answer to a tap on something that cannot be used: a reserved place,
  /// or with an open tile menu a district that cannot be built there.
  String? _hint;

  /// Repeats the command whose save failed, with its original arguments.
  VoidCallback? _retry;

  /// Luna's guidance measures these places instead of changing their widgets.
  final _cityStackKey = GlobalKey();
  final _railKey = GlobalKey();
  final _popoutKey = GlobalKey();
  final _confirmDialKey = GlobalKey();
  final _mapKey = GlobalKey();
  final _inlineCoachKey = GlobalKey();

  /// Moves only the highlight, without rebuilding the city.
  final _coachRefresh = ValueNotifier(0);

  /// Also decides about the highlight: a closed bubble keeps Luna quiet.
  bool _coachBubbleExpanded = false;
  bool _coachTipsExpanded = false;

  /// Whether an empty plot could be marked when the map was last measured.
  bool _plotInSight = true;

  /// The player chose to pass the first turn without building.
  bool _skipFirstBuildPrompt = false;
  int _coachPulseToken = 0;
  TurnTutorialStep? _lastTutorialStep;
  bool? _lastDismissed;

  TurnGameState? _calculatedFor;
  late CityMultipliers _current;
  late TurnForecast _forecast;
  late TurnLedger _ledger;

  @override
  void dispose() {
    _keyboard.dispose();
    _coachRefresh.dispose();
    super.dispose();
  }

  /// Domain results are reused until another state is published.
  void _calculate(TurnGameState state) {
    if (identical(state, _calculatedFor)) return;
    _calculatedFor = state;
    _current = TurnResolver.multipliers(state.city);
    _forecast = TurnResolver.forecast(state, state.plan);
    _ledger = _forecast.report?.ledger ?? TurnResolver.outlook(state.city);
  }

  Future<void> _run(
    Future<TurnCommandResult> Function() command, {
    VoidCallback? onSaved,
  }) async {
    if (widget.controller.busy) return;
    setState(() {
      _retry = null;
      _radialPlot = null;
      _hint = null;
    });
    final result = await command();
    if (!mounted) return;
    setState(() {
      if (result == TurnCommandResult.saved) onSaved?.call();
      if (result == TurnCommandResult.saveFailed) {
        _retry = () => _run(command, onSaved: onSaved);
      }
    });
  }

  void _plan(TurnGameState state, TurnPlan plan) => _run(
    () => widget.controller.updatePlan(expectedTurn: state.turn, plan: plan),
  );

  void _confirm(TurnGameState state) => _run(
    () => widget.controller.confirmTurn(expectedTurn: state.turn),
    onSaved: () {
      // One may have been opened while the turn was being saved.
      _closePanels();
      _modal = TurnHudModal.none;
      _popout = TurnHudPopout.none;
      _viewingEndedCity = false;
      _skipFirstBuildPrompt = false;
      _coachTipsExpanded = false;
      final next = widget.controller.state!;
      if (next.turn > next.scenario.firstTurn) _coachBubbleExpanded = false;
    },
  );

  /// A turn starts with the bare city unless a doctrine has to be chosen.
  void _openForTurn() => _popout =
      TurnResolver.doctrineCandidates(widget.controller.state!).isEmpty
      ? TurnHudPopout.none
      : TurnHudPopout.doctrine;

  void _closePanels() {
    _statusExpanded = false;
    _settingsOpen = false;
    _radialPlot = null;
    _hint = null;
  }

  void _open(TurnHudPopout popout) => setState(() {
    _closePanels();
    _popout = popout;
  });

  void _toggleStatus() => setState(() {
    final expand = !_statusExpanded;
    _closePanels();
    _statusExpanded = expand;
    if (expand) _popout = TurnHudPopout.none;
  });

  void _toggleSettings() => setState(() {
    final open = !_settingsOpen;
    _closePanels();
    _settingsOpen = open;
    if (open) _popout = TurnHudPopout.none;
  });

  void _toggleMap() => setState(() {
    _closePanels();
    _showMap = !_showMap;
  });

  void _openModal(TurnHudModal modal) => setState(() {
    _retry = null;
    _closePanels();
    _modal = modal;
  });

  void _closeModal() => setState(() {
    _retry = null;
    _modal = TurnHudModal.none;
  });

  void _closeRadial() {
    if (_radialPlot != null || _hint != null) {
      setState(() {
        _radialPlot = null;
        _hint = null;
      });
    }
  }

  void _onCameraInteraction() {
    _closeRadial();
    _coachRefresh.value++;
  }

  /// The scene reports only the start of a drag or pinch, not its course.
  void _refreshCoachOnMap() {
    if (_coachBubbleExpanded && !_showMap) _coachRefresh.value++;
  }

  /// Follows the game without a frame of its own: called while building, it
  /// only sets what the same build shows.
  TurnCoachGuide _guide(TurnGameState state) {
    final dismissed = widget.hudPreferences.coachTutorialDismissed;
    if (_lastDismissed != null && _lastDismissed != dismissed) {
      // Turned off or on again, by her own buttons or in the settings.
      _coachBubbleExpanded = !dismissed;
      _coachTipsExpanded = false;
      _skipFirstBuildPrompt = false;
    }
    _lastDismissed = dismissed;
    final guide = buildTurnCoachGuide(
      state: state,
      issue: _forecast.issue,
      ledger: _ledger,
      popout: _popout,
      radialMenuEnabled: widget.hudPreferences.radialMenuEnabled,
      tutorialDismissed: dismissed,
      skipFirstBuildPrompt: _skipFirstBuildPrompt,
      plotInSight: _plotInSight,
    );
    if (_lastTutorialStep != null && _lastTutorialStep != guide.step) {
      _coachTipsExpanded = false;
      _coachPulseToken++;
      if (guide.step == TurnTutorialStep.completed) {
        _coachBubbleExpanded = false;
      }
    }
    _lastTutorialStep = guide.step;
    return guide;
  }

  void _closeCoach() => setState(() {
    _coachBubbleExpanded = false;
    _coachTipsExpanded = false;
  });

  /// Opens or closes the bubble. A panel that leaves no room for it gives way.
  void _onLuna({required bool visible, required bool fits}) {
    if (visible || (_coachBubbleExpanded && _popout == TurnHudPopout.none)) {
      _closeCoach();
      return;
    }
    setState(() {
      if (!fits) _popout = TurnHudPopout.none;
      _openCoach();
    });
  }

  void _openCoach() {
    _closePanels();
    _coachBubbleExpanded = true;
    _coachTipsExpanded = false;
    _coachPulseToken++;
  }

  /// The dial's exclamation mark explains what is missing and opens the place
  /// where it is done. It never ends the turn.
  void _onAttentionTap(TurnAttentionAction action) {
    _explain(action);
    // Inside a panel that is scrolled down, the Tips would be out of sight.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final card = _inlineCoachKey.currentContext;
      if (card != null) Scrollable.ensureVisible(card);
    });
  }

  void _explain(TurnAttentionAction action) => setState(() {
    _openCoach();
    _coachTipsExpanded = true;
    switch (action.kind) {
      case TurnAttentionKind.unreadReport:
        break; // The report itself already covers the city.
      case TurnAttentionKind.doctrineRequired:
      case TurnAttentionKind.compactCenterRequired:
        _popout = TurnHudPopout.doctrine;
      case TurnAttentionKind.tutorialFirstConstruction:
        if (!widget.hudPreferences.radialMenuEnabled) {
          _popout = TurnHudPopout.plot;
        } else if (_popout != TurnHudPopout.plot) {
          _popout = TurnHudPopout.none;
        }
    }
  });

  void _onCoachPrimary(TurnCoachGuide guide) {
    if (guide.topAttention case final action?) {
      _onAttentionTap(action);
    } else if (guide.step == TurnTutorialStep.confirmFirstTurn) {
      _openModal(TurnHudModal.forecast);
    } else {
      _open(TurnHudPopout.balance);
    }
  }

  void _onSlot(HudNavSlotId id) {
    final popout = switch (id) {
      HudNavSlotId.plot => TurnHudPopout.plot,
      HudNavSlotId.doctrine => TurnHudPopout.doctrine,
      HudNavSlotId.balance => TurnHudPopout.balance,
      // The reserved places have none yet.
      HudNavSlotId.research ||
      HudNavSlotId.diplomacy ||
      HudNavSlotId.transport ||
      HudNavSlotId.planets => null,
    };
    if (popout == null) return;
    _open(_popout == popout ? TurnHudPopout.none : popout);
  }

  /// Without an [anchor] the plot was chosen on the flat map, which has no
  /// tile menu.
  void _onPlot(
    TurnGameState state,
    int plot, [
    Offset? anchor,
    Size? viewport,
  ]) {
    setState(() {
      _selectedPlot = plot;
      _closePanels();
      if (_popout == TurnHudPopout.doctrine &&
          state.plan.doctrineId == DoctrineId.compactCore) {
        return; // The doctrine panel asks for exactly this choice.
      }
      if (_popout == TurnHudPopout.none &&
          anchor != null &&
          widget.hudPreferences.radialMenuEnabled &&
          !state.isEnded) {
        _radialPlot = plot;
        _radialAnchor = anchor;
        _radialViewport = viewport;
      } else {
        _popout = TurnHudPopout.plot;
      }
    });
  }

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

  /// Closes what is open, innermost first. The opening, a report and other
  /// notices need an answer, and nothing behind them may close unseen.
  void _onEscape() {
    final state = widget.controller.state;
    if (state == null ||
        (_modal == TurnHudModal.none && _overlay(state) != null)) {
      return;
    }
    if (_modal != TurnHudModal.none) {
      if (!widget.controller.busy) _closeModal();
    } else if (_settingsOpen) {
      _toggleSettings();
    } else if (_statusExpanded) {
      _toggleStatus();
    } else if (_radialPlot != null || _hint != null) {
      _closeRadial();
    } else if (_popout != TurnHudPopout.none) {
      _open(TurnHudPopout.none);
    } else if (_coachBubbleExpanded) {
      _closeCoach();
    }
  }

  /// Focus leaves with a closed panel or a covered city. Take it back, so
  /// that Escape keeps working, unless a menu route holds it.
  void _keepKeyboard() => WidgetsBinding.instance.addPostFrameCallback((_) {
    if (mounted &&
        !_keyboard.hasFocus &&
        (ModalRoute.isCurrentOf(context) ?? true)) {
      _keyboard.requestFocus();
    }
  });

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([widget.controller, widget.hudPreferences]),
    builder: (context, _) {
      final state = widget.controller.state;
      if (state == null) return const SizedBox.shrink();
      _calculate(state);
      _keepKeyboard();
      final overlay = _overlay(state);
      // The only source of insets for every part of the HUD.
      final safePadding = TurnHudLayout.resolveSafePadding(
        MediaQuery.of(context),
      );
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
                ExcludeFocus(
                  excluding: overlay != null,
                  child: _city(state, safePadding, covered: overlay != null),
                ),
                if (overlay != null)
                  // The city below is neither reachable nor read aloud.
                  BlockSemantics(
                    child: Stack(
                      fit: StackFit.expand,
                      children: [
                        const ModalBarrier(dismissible: false, color: hudScrim),
                        Padding(
                          padding: safePadding + const EdgeInsets.all(12),
                          child: overlay,
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ),
      );
    },
  );

  TurnSaveNotice get _notice =>
      TurnSaveNotice(busy: widget.controller.busy, onRetry: _retry);

  Widget _city(
    TurnGameState state,
    EdgeInsets safePadding, {
    required bool covered,
  }) {
    final preferences = widget.hudPreferences.preferences;
    final enabled = !widget.controller.busy && !state.isEnded;
    final viewport = MediaQuery.sizeOf(context);
    final popoutOpen = _popout != TurnHudPopout.none;
    final layout = TurnHudLayout(
      viewport: viewport,
      padding: safePadding,
      textScaler: MediaQuery.textScalerOf(context),
      size: preferences.size,
      side: preferences.side,
      popoutOpen: popoutOpen,
      futureSlots: preferences.showFutureSlots,
      isEnded: state.isEnded,
    );
    _followTile(viewport);
    final guide = _guide(state);
    // Beside a panel, the flat map needs the whole band to stay tappable. The
    // guide moves into the panel then, as wherever the bubble has no room.
    final bubbleAllowed = !(_showMap && popoutOpen);
    TurnLunaCoachLayout coachLayout({required bool expanded}) =>
        TurnLunaCoachLayout(
          layout: layout,
          popoutOpen: popoutOpen,
          radialOpen: _radialPlot != null,
          bubbleExpanded: expanded && bubbleAllowed,
          tipsExpanded: _coachTipsExpanded,
          choosingOnMap: guide.target == TurnCoachTarget.cityMapPlot,
        );
    final coach = coachLayout(expanded: _coachBubbleExpanded);
    final inlineCoach =
        popoutOpen && _coachBubbleExpanded && coach.bubbleRect == null;
    final coachOpen = coach.bubbleRect != null || inlineCoach;
    final firstTurn = state.turn == state.scenario.firstTurn;
    final canResume = firstTurn && widget.hudPreferences.coachTutorialDismissed;
    // Luna guides while there is something to do or her bubble is open. The
    // rest of the time, a tap opens her report and advice.
    final guiding =
        _coachBubbleExpanded ||
        guide.step != TurnTutorialStep.completed ||
        guide.attentions.isNotEmpty ||
        canResume;
    // Neither the keyboard nor any motion goes on below another surface.
    final behindSomething = covered || _statusExpanded || _settingsOpen;
    final coachContent = TurnCoachContent(
      guide: guide,
      tipsExpanded: _coachTipsExpanded,
      canDismiss: guide.step != TurnTutorialStep.completed,
      canResume: canResume,
      enabled: !widget.controller.busy,
      onClose: _closeCoach,
      onToggleTips: () =>
          setState(() => _coachTipsExpanded = !_coachTipsExpanded),
      onPrimary: () => _onCoachPrimary(guide),
      onSkipBuild: () => setState(() => _skipFirstBuildPrompt = true),
      onDismiss: () => widget.hudPreferences.setCoachTutorialDismissed(true),
      onResume: () => widget.hudPreferences.setCoachTutorialDismissed(false),
      onAdvisor: () => _openModal(TurnHudModal.lunaAdvisor),
    );
    void showFuture(String label) => setState(() {
      _closePanels();
      _hint = '$labelは、今後の開発で追加予定です';
    });
    final towardsDock = preferences.side == TurnHudSide.left
        ? Alignment.centerRight
        : Alignment.centerLeft;
    final plan = TurnPlanSummary(
      state: state,
      issue: _forecast.issue,
      // An open dialog shows the same notice itself.
      notice: covered
          ? const TurnSaveNotice(busy: false, onRetry: null)
          : _notice,
      enabled: enabled,
      expand: layout.planInPopout,
      onClear: () => _plan(state, TurnPlan.empty),
      onIssue: () => _open(TurnHudPopout.doctrine),
    );
    // Everything the scrim of an open panel covers.
    final behindPanels = Stack(
      key: _cityStackKey,
      fit: StackFit.expand,
      children: [
        _maps(state, layout, covered: covered),
        if (_hint == null) _tag(state, layout),
        if (coach.bubbleRect case final rect?)
          TurnLunaCoachDock(
            content: coachContent,
            rect: rect,
            layout: layout,
            covered: behindSomething,
          ),
        if (_radialPlot case final plot? when !_showMap)
          TurnRadialMenu(
            key: ValueKey('turn-radial-$plot'),
            state: state,
            current: _current,
            plotIndex: plot,
            anchor: _radialAnchor,
            preferences: preferences,
            safePadding: safePadding,
            topInset: layout.radialTopInset,
            oppositeInset: layout.radialOppositeInset,
            bottomDockHeight: layout.bottomReserve + layout.metrics.edgeMargin,
            enabled: enabled,
            onPlan: (plan) => _plan(state, plan),
            onDetail: () => _open(TurnHudPopout.plot),
            onClose: _closeRadial,
            onUnavailableTap: (reason) => setState(() => _hint = reason),
          ),
        // Above the menu, which may reach up to the status strip.
        if (_hint != null) _tag(state, layout),
        Positioned.fromRect(
          rect: layout.rail,
          child: KeyedSubtree(
            key: _railKey,
            child: TurnEdgeRail(
              key: const Key('turn-edge-rail'),
              slots: turnNavSlots(state, _forecast.issue, _ledger),
              preferences: preferences,
              popout: _popout,
              onSlot: _onSlot,
              onFuture: showFuture,
            ),
          ),
        ),
        // The tile menu may need this place; any camera move closes it anyway.
        if (!_showMap && _radialPlot == null && layout.showsCamera)
          Positioned.fromRect(
            rect: layout.camera,
            child: TurnCameraControls(
              camera: _camera,
              onUsed: _onCameraInteraction,
            ),
          ),
        if (popoutOpen)
          Positioned.fromRect(
            rect: layout.popout,
            child: Align(
              key: _popoutKey,
              alignment: layout.isSheet
                  ? Alignment.bottomCenter
                  : Alignment.topCenter,
              child: HudEntrance(
                key: ValueKey(_popout),
                begin: .96,
                child: TurnPopoutPanel(
                  key: const Key('turn-popout'),
                  popout: _popout,
                  state: state,
                  current: _current,
                  forecast: _forecast,
                  selectedPlot: _selectedPlot,
                  enabled: enabled,
                  onPlan: (plan) => _plan(state, plan),
                  onClose: () => _open(TurnHudPopout.none),
                  header: inlineCoach
                      ? KeyedSubtree(
                          key: _inlineCoachKey,
                          child: TurnCoachInlineCard(content: coachContent),
                        )
                      : null,
                  footer: layout.planInPopout ? plan : null,
                  blurred: !covered,
                ),
              ),
            ),
          ),
        if (!layout.planInPopout)
          Positioned(
            left: layout.pill.left,
            width: layout.pill.width,
            bottom: viewport.height - layout.pill.bottom,
            child: Align(
              alignment: towardsDock,
              heightFactor: 1,
              child: ConstrainedBox(
                constraints: BoxConstraints(
                  maxWidth: 420,
                  minHeight: layout.pill.height,
                ),
                child: HudGlassSurface(
                  radius: 20,
                  child: Align(widthFactor: 1, heightFactor: 1, child: plan),
                ),
              ),
            ),
          ),
        Positioned.fromRect(
          rect: layout.lunaSlot,
          child: TurnBottomLeftSlot(
            state: state,
            ledger: _ledger,
            metrics: layout.metrics,
            onLuna: () => _openModal(TurnHudModal.lunaAdvisor),
            coach: guiding
                ? TurnCoachAvatar(
                    guide: guide,
                    metrics: layout.metrics,
                    shortages: _ledger.shortages.length,
                    goalMet: state.goalFirstMetTurn != null,
                    open: coachOpen,
                    onTap: () => _onLuna(
                      visible: coachOpen,
                      fits: coachLayout(expanded: true).bubbleRect != null,
                    ),
                  )
                : null,
          ),
        ),
        Positioned.fromRect(
          rect: layout.dock,
          child: TurnConfirmDock(
            state: state,
            issue: _forecast.issue,
            enabled: enabled,
            preferences: preferences,
            // Passing a turn without building is always shown once more.
            onConfirm: state.plan.construction == null
                ? () => _openModal(TurnHudModal.forecast)
                : () => _confirm(state),
            onResult: () => setState(() => _viewingEndedCity = false),
            dialKey: _confirmDialKey,
            attention: switch (guide.topAttention) {
              null => null,
              final action => TurnConfirmAttention(
                count: guide.attentions.length,
                dialLabel: action.dialLabel,
                semanticHint: action.title,
                tooltip: action.tooltip,
                onTap: () => _onAttentionTap(action),
              ),
            },
          ),
        ),
        if (!state.isEnded)
          Positioned.fromRect(
            rect: layout.forecast,
            child: TurnForecastTrigger(
              enabled: enabled,
              onPressed: () => _openModal(TurnHudModal.forecast),
            ),
          ),
        TurnCoachHighlightOverlay(
          target: _coachBubbleExpanded ? guide.target : TurnCoachTarget.none,
          suggestedPlots: guide.suggestedPlot == null
              ? const []
              : resolveSuggestedPlots(state),
          bubble: coach.bubbleRect,
          avatar: coach.avatarRect,
          popoutOpen: popoutOpen,
          layout: layout,
          camera: _camera,
          showMap: _showMap,
          radialOpen: _radialPlot != null,
          covered: behindSomething,
          pulseToken: _coachPulseToken,
          refresh: _coachRefresh,
          stackKey: _cityStackKey,
          railKey: _railKey,
          popoutKey: _popoutKey,
          mapKey: _mapKey,
          confirmDialKey: _confirmDialKey,
          onPlotInSight: (value) {
            if (value != _plotInSight) setState(() => _plotInSight = value);
          },
        ),
      ],
    );
    final city = Stack(
      fit: StackFit.expand,
      children: [
        // The scrim stops taps; the keyboard must not get behind it either.
        ExcludeFocus(excluding: behindSomething, child: behindPanels),
        // The strip and the buttons above it close their panels again.
        if (_statusExpanded)
          _scrim('turn-status-scrim', _toggleStatus)
        else if (_settingsOpen)
          _scrim('turn-settings-scrim', _toggleSettings),
        Positioned.fromRect(
          rect: layout.topBar,
          child: TurnTopStatusStrip(
            state: state,
            ledger: _ledger,
            preferences: preferences,
            expanded: _statusExpanded,
            onToggleExpanded: _toggleStatus,
            onFuture: showFuture,
          ),
        ),
        Positioned.fromRect(
          rect: layout.topRightControls,
          child: TurnTopRightControls(
            key: const Key('turn-top-right-controls'),
            showMap: _showMap,
            settingsOpen: _settingsOpen,
            onToggleMap: _toggleMap,
            onToggleSettings: _toggleSettings,
          ),
        ),
        if (_statusExpanded)
          _panel(
            layout.statusDetail,
            Alignment.topLeft,
            TurnStatusDetailPanel(
              key: const Key('turn-status-detail'),
              state: state,
              ledger: _ledger,
              onClose: _toggleStatus,
              onOpenBalance: () => _open(TurnHudPopout.balance),
              blurred: !covered,
            ),
          )
        else if (_settingsOpen)
          _panel(
            layout.settingsPopover,
            Alignment.topRight,
            TurnSettingsPopover(
              key: const Key('turn-settings-popover'),
              preferences: widget.hudPreferences,
              onRestart: widget.controller.busy
                  ? null
                  : () => _openModal(TurnHudModal.restart),
              onClose: _toggleSettings,
              onOpenScenarioSelector: widget.onOpenScenarioSelector,
              blurred: !covered,
            ),
          ),
      ],
    );
    // A scrolled rail or panel takes the highlighted control along.
    return NotificationListener<ScrollNotification>(
      onNotification: (_) {
        _coachRefresh.value++;
        return false;
      },
      child: city,
    );
  }

  /// Takes every tap beside an open panel, which closes it. What it covers is
  /// not read aloud either.
  Widget _scrim(String name, VoidCallback onTap) => BlockSemantics(
    child: GestureDetector(
      key: Key(name),
      behavior: HitTestBehavior.opaque,
      excludeFromSemantics: true,
      onTap: onTap,
      child: const ColoredBox(color: Color(0x59050B18)),
    ),
  );

  Widget _panel(Rect rect, Alignment alignment, Widget child) =>
      Positioned.fromRect(
        rect: rect,
        child: Align(
          alignment: alignment,
          child: HudEntrance(alignment: alignment, begin: .96, child: child),
        ),
      );

  /// One line below the status strip: the planned building, or the answer to
  /// a tapped reserved place.
  Widget _tag(TurnGameState state, TurnHudLayout layout) {
    final planned = state.plan.construction;
    final hint = _hint;
    final unavailable = hint != null && _radialPlot != null;
    if (hint == null && (planned == null || _showMap)) {
      return const SizedBox.shrink();
    }
    final text = Text(
      hint ??
          '計画：${constructionText(planned, replaced: state.city.districts[planned!.plotIndex])}',
      maxLines: hint == null ? 1 : 2,
      overflow: TextOverflow.ellipsis,
      style: const TextStyle(fontSize: 12, color: hudAmberBright),
    );
    return Padding(
      padding: layout.freeInsets,
      child: IgnorePointer(
        child: Align(
          // Beside the tile menu where the screen is wide enough.
          alignment: !unavailable
              ? Alignment.topCenter
              : _radialAnchor.dx < layout.free.center.dx
              ? Alignment.topRight
              : Alignment.topLeft,
          child: HudGlassSurface(
            key: Key(switch (hint) {
              null => 'turn-scene-plan',
              _ when unavailable => 'turn-unavailable-hint',
              _ => 'turn-future-hint',
            }),
            radius: hint == null ? 999 : 14,
            borderColor: hudAmber,
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
              // The summary beside the dial already reads the plan aloud.
              child: hint == null
                  ? ExcludeSemantics(child: text)
                  : Semantics(liveRegion: true, child: text),
            ),
          ),
        ),
      ),
    );
  }

  Widget _maps(
    TurnGameState state,
    TurnHudLayout layout, {
    required bool covered,
  }) {
    final city = state.city.definition;
    final insets = layout.freeInsets;
    return IndexedStack(
      index: _showMap ? 1 : 0,
      sizing: StackFit.expand,
      children: [
        Listener(
          behavior: HitTestBehavior.translucent,
          onPointerMove: (_) => _refreshCoachOnMap(),
          onPointerUp: (_) => _refreshCoachOnMap(),
          onPointerCancel: (_) => _refreshCoachOnMap(),
          child: CityScene(
            cityId: city.id,
            cityName: city.name,
            earth: false,
            columns: city.width,
            rows: city.height,
            plots: scenePlotsForTurn(state, _current),
            selectedPlot: _selectedPlot,
            adjacentPlots: city.adjacentPlots(_selectedPlot).toSet(),
            onPlotSelected: (_) {},
            onPlotTapWithPosition: (plot, position, size) =>
                _onPlot(state, plot, position, size),
            onBackgroundTap: _closeRadial,
            onCameraInteraction: _onCameraInteraction,
            cameraController: _camera,
            showCameraControls: false,
            showGestureHint: false,
            // Notices of the scene go below the line of the planned building,
            // which grows with the text.
            overlayPadding: insets.copyWith(
              top:
                  insets.top +
                  math.max(32, 8 + MediaQuery.textScalerOf(context).scale(18)),
              bottom: 0,
            ),
            renderScene: widget.renderScene,
            // Confirmed work is built in sight, once the report is closed.
            pauseConstructionAnimation: covered,
            sceneResetKey: state.worldId,
          ),
        ),
        TurnDoctrineMap(
          key: _mapKey,
          state: state,
          multipliers: _forecast.after ?? _current,
          previous: _current,
          selectedPlot: _selectedPlot,
          insets: insets,
          onPlotSelected: (plot) => _onPlot(state, plot),
        ),
      ],
    );
  }

  Widget? _overlay(TurnGameState state) {
    final controller = widget.controller;
    final free = !controller.busy;
    if (controller.hasConflict) {
      return TurnDialogCard(
        title: '別の画面で保存データが更新されました',
        notice: const TurnSaveNotice(busy: false, onRetry: null),
        actions: const [],
        children: const [
          Text('古い内容で上書きしないように、この画面の操作を止めました。ページを読み込み直すか、アプリを開き直してください。'),
        ],
      );
    }
    if (_recoveryNotice) {
      return TurnDialogCard(
        title: 'ひとつ前の記録から再開します',
        notice: _notice,
        actions: [
          FilledButton(
            key: const Key('turn-recovery-close'),
            onPressed: () => setState(() => _recoveryNotice = false),
            child: const Text('続ける'),
          ),
        ],
        children: const [Text('最新の保存データを読み込めなかったため、その前に保存した状態に戻っています。')],
      );
    }
    if (_modal == TurnHudModal.restart) {
      return TurnDialogCard(
        title: 'はじめからやり直しますか？',
        notice: _notice,
        actions: [
          OutlinedButton(
            key: const Key('turn-restart-cancel'),
            onPressed: free ? _closeModal : null,
            child: const Text('やめる'),
          ),
          FilledButton(
            key: const Key('turn-restart-confirm'),
            onPressed: free
                ? () => _run(
                    () => controller.restart(expectedWorldId: state.worldId),
                    onSaved: () {
                      _modal = TurnHudModal.none;
                      _viewingEndedCity = false;
                      _selectedPlot = 12;
                      _coachBubbleExpanded = false;
                      _coachTipsExpanded = false;
                      _skipFirstBuildPrompt = false;
                      _openForTurn();
                    },
                  )
                : null,
            child: const Text('はじめからやり直す'),
          ),
        ],
        children: [
          Text(
            '今の街は消えて、${state.scenario.firstTurn}ターン目に戻ります。'
            'ターン制の試作だけが対象です。',
          ),
        ],
      );
    }
    if (!state.openingSeen) {
      final scenario = state.scenario;
      return TurnLunaOverlay(
        title: '${state.city.definition.name}開発',
        text: '秘書のルナです！街を育てよう！',
        summary: TurnOpeningSummary(state: state),
        detailText:
            'はじめまして、指揮官。秘書のルナです。\n'
            'この街を${scenario.firstTurn}ターン目から${scenario.lastTurn}ターン目まで育てます。'
            '1ターンに建てられる地区は1つです。地図で区画を選び、建てる地区を決めてください。\n'
            'まずはドクトリンを1つ選びましょう。街の並べ方の方針で、条件に合う地区の生産が伸びます。\n'
            '試作目標は、$goalTextにすることです。',
        expression: MinaExpression.joy,
        notice: _notice,
        actions: [
          FilledButton(
            key: const Key('turn-opening-finish'),
            onPressed: free
                ? () => _run(
                    controller.finishOpening,
                    onSaved: () {
                      _openForTurn();
                      if (!widget.hudPreferences.coachTutorialDismissed) {
                        _openCoach();
                      }
                    },
                  )
                : null,
            child: const Text('始める'),
          ),
        ],
      );
    }
    final report = state.report;
    if (report != null && !state.reportAcknowledged) {
      final first = state.goalFirstMetTurn == report.turn;
      return TurnLunaOverlay(
        title: '${report.turn}ターン目の報告',
        text: reportHeadline(report, goalFirstMet: first),
        summary: TurnReportSummary(report: report, goalFirstMet: first),
        detailText: reportText(report, goalFirstMet: first),
        expression: first
            ? MinaExpression.delight
            : report.ledger.shortages.isEmpty
            ? MinaExpression.joy
            : MinaExpression.sorrow,
        notice: _notice,
        actions: [
          FilledButton(
            key: const Key('turn-report-acknowledge'),
            onPressed: free
                ? () => _run(
                    () => controller.acknowledgeReport(reportTurn: report.turn),
                    onSaved: _openForTurn,
                  )
                : null,
            child: Text(state.isEnded ? '結果へ' : '次へ'),
          ),
        ],
      );
    }
    if (state.isEnded && !_viewingEndedCity) {
      final gaps = TurnResolver.goalGaps(
        scenario: state.scenario,
        residents: state.city.residents,
        outlook: TurnResolver.outlook(state.city),
      );
      return TurnLunaOverlay(
        title: '${state.scenario.lastTurn}ターン目の結果',
        text: resultHeadline(state),
        summary: TurnResultSummary(state: state),
        detailText: resultText(state, gaps),
        expression: state.goalFirstMetTurn == null
            ? MinaExpression.normal
            : MinaExpression.delight,
        notice: _notice,
        actions: [
          OutlinedButton(
            key: const Key('turn-result-city'),
            onPressed: () => setState(() => _viewingEndedCity = true),
            child: const Text('街を見る'),
          ),
          FilledButton(
            key: const Key('turn-result-restart'),
            onPressed: free
                ? () => setState(() => _modal = TurnHudModal.restart)
                : null,
            child: const Text('やり直す'),
          ),
        ],
      );
    }
    if (_modal == TurnHudModal.forecast && _forecast.projection != null) {
      return TurnForecastDialog(
        state: state,
        forecast: _forecast,
        notice: _notice,
        enabled: free,
        onClose: _closeModal,
        onConfirm: () => _confirm(state),
      );
    }
    if (_modal == TurnHudModal.lunaAdvisor) {
      return TurnLunaOverlay(
        title: 'ルナの助言',
        text: advisorHeadline(state, _forecast, _ledger),
        summary: TurnAdvisorSummary(
          state: state,
          forecast: _forecast,
          ledger: _ledger,
        ),
        detailText: advisorText(state, _forecast, _ledger),
        expression: _ledger.shortages.isEmpty
            ? MinaExpression.joy
            : MinaExpression.sorrow,
        notice: _notice,
        actions: [
          // The way to her bubble when a tap on Luna opens this advice.
          if (!_coachBubbleExpanded)
            OutlinedButton(
              key: const Key('turn-luna-advisor-guide'),
              onPressed: () => setState(() {
                _retry = null;
                _modal = TurnHudModal.none;
                _openCoach();
              }),
              child: const Text('ガイドを開く'),
            ),
          FilledButton(
            key: const Key('turn-luna-advisor-close'),
            onPressed: _closeModal,
            child: const Text('戻る'),
          ),
        ],
      );
    }
    return null;
  }
}
