import 'package:flutter/material.dart';

import '../../application/turn/turn_game_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import '../../rendering/city_scene.dart';
import '../mission_adviser.dart';
import '../strategy_widgets.dart';
import 'turn_city_scene_data.dart';
import 'turn_doctrine_map.dart';
import 'turn_format.dart';
import 'turn_panels.dart';

enum _Dialog { none, forecast, restart }

/// The city stays mounted under every report and dialog, so the 3D scene is
/// never initialized twice.
class TurnCityScreen extends StatefulWidget {
  const TurnCityScreen({
    super.key,
    required this.controller,
    this.renderScene = true,
  });
  final TurnGameController controller;
  final bool renderScene;

  @override
  State<TurnCityScreen> createState() => _TurnCityScreenState();
}

class _TurnCityScreenState extends State<TurnCityScreen> {
  int _selectedPlot = 12;
  TurnPanelTab _tab = TurnPanelTab.plot;
  bool _showMap = false;
  bool _viewingEndedCity = false;
  late bool _recoveryNotice = widget.controller.recovered;
  _Dialog _dialog = _Dialog.none;

  /// Repeats the command whose save failed, with its original arguments.
  VoidCallback? _retry;

  TurnGameState? _calculatedFor;
  late CityMultipliers _current;
  late TurnForecast _forecast;
  late TurnLedger _ledger;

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
    setState(() => _retry = null);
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
      _dialog = _Dialog.none;
      _viewingEndedCity = false;
    },
  );

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.controller,
    builder: (context, _) {
      final state = widget.controller.state;
      if (state == null) return const SizedBox.shrink();
      _calculate(state);
      final overlay = _overlay(state);
      return Scaffold(
        body: Stack(
          fit: StackFit.expand,
          children: [
            ExcludeFocus(
              excluding: overlay != null,
              child: SafeArea(child: _city(state, covered: overlay != null)),
            ),
            if (overlay != null)
              // The city below is neither reachable nor read aloud.
              BlockSemantics(
                child: Stack(
                  fit: StackFit.expand,
                  children: [
                    const ModalBarrier(
                      dismissible: false,
                      color: Color(0xe6040c16),
                    ),
                    SafeArea(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: overlay,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      );
    },
  );

  TurnSaveNotice get _notice =>
      TurnSaveNotice(busy: widget.controller.busy, onRetry: _retry);

  Widget _city(TurnGameState state, {required bool covered}) {
    final enabled = !widget.controller.busy && !state.isEnded;
    final scaler = MediaQuery.textScalerOf(context);
    return Column(
      children: [
        Container(
          height: 14 + scaler.scale(10) * 1.2 + scaler.scale(13) * 1.3,
          constraints: const BoxConstraints(minHeight: 48),
          decoration: const BoxDecoration(
            color: strategyPanel,
            border: Border(bottom: BorderSide(color: strategyLine)),
          ),
          child: Row(
            children: [
              Expanded(
                child: TurnStatusBar(state: state, ledger: _ledger),
              ),
              TextButton(
                key: const Key('turn-toggle-map'),
                onPressed: () => setState(() => _showMap = !_showMap),
                child: Text(_showMap ? '3D表示' : '配置図'),
              ),
            ],
          ),
        ),
        Expanded(
          child: LayoutBuilder(
            builder: (context, constraints) {
              final portrait =
                  constraints.maxWidth < 600 &&
                  constraints.maxHeight > constraints.maxWidth;
              final panel = TurnSidePanel(
                state: state,
                current: _current,
                forecast: _forecast,
                tab: _tab,
                selectedPlot: _selectedPlot,
                enabled: enabled,
                onTab: (tab) => setState(() => _tab = tab),
                onPlan: (plan) => _plan(state, plan),
                onRestart: widget.controller.busy
                    ? null
                    : () => setState(() {
                        _retry = null;
                        _dialog = _Dialog.restart;
                      }),
              );
              return Flex(
                direction: portrait ? Axis.vertical : Axis.horizontal,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Expanded(child: _maps(state)),
                  SizedBox(
                    width: portrait
                        ? null
                        : (constraints.maxWidth * .42).clamp(280.0, 380.0),
                    height: portrait ? constraints.maxHeight * .5 : null,
                    child: panel,
                  ),
                ],
              );
            },
          ),
        ),
        TurnPlanBar(
          state: state,
          issue: _forecast.issue,
          // An open dialog shows the same notice itself.
          notice: covered
              ? const TurnSaveNotice(busy: false, onRetry: null)
              : _notice,
          enabled: enabled,
          onClear: () => _plan(state, TurnPlan.empty),
          onForecast: () => setState(() {
            _retry = null;
            _dialog = _Dialog.forecast;
          }),
          // Passing a turn without building is always shown once more.
          onConfirm: state.plan.construction == null
              ? () => setState(() {
                  _retry = null;
                  _dialog = _Dialog.forecast;
                })
              : () => _confirm(state),
          onResult: () => setState(() => _viewingEndedCity = false),
        ),
      ],
    );
  }

  Widget _maps(TurnGameState state) {
    final city = state.city.definition;
    final planned = state.plan.construction;
    void select(int plot) => setState(() {
      _selectedPlot = plot;
      // Choosing a compact center needs the doctrine tab to stay open.
      if (_tab == TurnPanelTab.balance) _tab = TurnPanelTab.plot;
    });
    return IndexedStack(
      index: _showMap ? 1 : 0,
      sizing: StackFit.expand,
      children: [
        Stack(
          fit: StackFit.expand,
          children: [
            CityScene(
              cityId: city.id,
              cityName: city.name,
              earth: false,
              columns: city.width,
              rows: city.height,
              plots: scenePlotsForTurn(state, _current),
              selectedPlot: _selectedPlot,
              adjacentPlots: city.adjacentPlots(_selectedPlot).toSet(),
              onPlotSelected: select,
              renderScene: widget.renderScene,
              gestureHintTop: 10,
            ),
            if (planned != null)
              Positioned(
                left: 10,
                right: 10,
                bottom: 68,
                child: IgnorePointer(
                  child: Align(
                    alignment: Alignment.bottomLeft,
                    child: ExcludeSemantics(
                      child: Container(
                        key: const Key('turn-scene-plan'),
                        color: strategySelected.withValues(alpha: .92),
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        child: Text(
                          '計画：${constructionText(planned, replaced: state.city.districts[planned.plotIndex])}',
                          style: const TextStyle(fontSize: 12),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
        TurnDoctrineMap(
          state: state,
          multipliers: _forecast.after ?? _current,
          previous: _current,
          selectedPlot: _selectedPlot,
          onPlotSelected: select,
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
    if (_dialog == _Dialog.restart) {
      return TurnDialogCard(
        title: 'はじめからやり直しますか？',
        notice: _notice,
        actions: [
          OutlinedButton(
            key: const Key('turn-restart-cancel'),
            onPressed: free
                ? () => setState(() {
                    _retry = null;
                    _dialog = _Dialog.none;
                  })
                : null,
            child: const Text('やめる'),
          ),
          FilledButton(
            key: const Key('turn-restart-confirm'),
            onPressed: free
                ? () => _run(
                    () => controller.restart(expectedWorldId: state.worldId),
                    onSaved: () {
                      _dialog = _Dialog.none;
                      _viewingEndedCity = false;
                      _selectedPlot = 12;
                      _tab = TurnPanelTab.plot;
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
        title: '${state.city.definition.name}の街づくり',
        text:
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
                    onSaved: () => _tab = TurnPanelTab.doctrine,
                  )
                : null,
            child: const Text('街づくりを始める'),
          ),
        ],
      );
    }
    final report = state.report;
    if (report != null && !state.reportAcknowledged) {
      final first = state.goalFirstMetTurn == report.turn;
      return TurnLunaOverlay(
        title: '${report.turn}ターン目の報告',
        text: reportText(report, goalFirstMet: first),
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
                    onSaved: () => _tab =
                        TurnResolver.doctrineCandidates(controller.state!)
                            .isEmpty
                        ? TurnPanelTab.plot
                        : TurnPanelTab.doctrine,
                  )
                : null,
            child: Text(state.isEnded ? '結果を見る' : '次の計画へ'),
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
        title: '${state.scenario.lastTurn}ターン目までの結果',
        text: resultText(state, gaps),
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
                ? () => setState(() => _dialog = _Dialog.restart)
                : null,
            child: const Text('はじめからやり直す'),
          ),
        ],
      );
    }
    if (_dialog == _Dialog.forecast && _forecast.projection != null) {
      return TurnForecastDialog(
        state: state,
        forecast: _forecast,
        notice: _notice,
        enabled: free,
        onClose: () => setState(() {
          _retry = null;
          _dialog = _Dialog.none;
        }),
        onConfirm: () => _confirm(state),
      );
    }
    return null;
  }
}
