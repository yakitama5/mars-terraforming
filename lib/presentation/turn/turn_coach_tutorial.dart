import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import '../../rendering/city_scene.dart' show CitySceneController;
import '../mission_adviser.dart';
import 'turn_bottom_left_slot.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_iconic_widgets.dart';
import 'turn_top_status_strip.dart' show HudBadge;

/// Luna's guidance from her corner below the rail. Nothing here blocks the city:
/// steps follow from the game state, so any way of doing them moves her on.
abstract final class TurnCoachKeys {
  static const dock = Key('turn-luna-coach-dock');
  static const avatar = Key('turn-luna-coach-avatar');
  static const bubble = Key('turn-luna-coach-bubble');
  static const tips = Key('turn-luna-coach-tips');
  static const closeBubble = Key('turn-luna-coach-close');
  static const toggleTips = Key('turn-luna-coach-toggle-tips');
  static const primaryAction = Key('turn-luna-coach-primary');
  static const skipBuild = Key('turn-luna-coach-skip-build');
  static const dismissTutorial = Key('turn-luna-coach-dismiss');
  static const resumeTutorial = Key('turn-luna-coach-resume');
  static const openAdvisor = Key('turn-luna-coach-open-advisor');
  static const coachOverlay = Key('turn-coach-overlay');
  static const coachFrame = Key('turn-coach-frame');
  static const coachStaticFrame = Key('turn-coach-static-frame');
  static const coachPointer = Key('turn-coach-pointer');
  static const confirmAttentionBadge = Key('turn-confirm-attention-badge');
  static const settingsCoachToggle = Key('turn-hud-coach-toggle');
}

enum TurnTutorialStep {
  selectDoctrine,
  selectCompactCenter,
  planFirstConstruction,
  confirmFirstTurn,
  completed,
}

enum TurnAttentionKind {
  unreadReport,
  doctrineRequired,
  compactCenterRequired,
  tutorialFirstConstruction,
}

/// What the highlight surrounds.
enum TurnCoachTarget {
  none,
  doctrineTab,
  doctrinePanel,
  compactCenterButton,
  cityMapPlot,
  plotTab,
  confirmDial,
  balanceTab,
}

/// One thing to do before the turn is confirmed.
@immutable
class TurnAttentionAction {
  const TurnAttentionAction({
    required this.kind,
    required this.title,
    required this.summary,
    required this.tips,
    required this.dialLabel,
    required this.tooltip,
    required this.target,
    required this.primaryActionLabel,
    required this.actionIcon,
    required this.actionChipLabel,
  });
  final TurnAttentionKind kind;
  final String title, summary;
  final List<String> tips;
  final String dialLabel, tooltip;
  final TurnCoachTarget target;

  /// Null when the place to act is already open.
  final String? primaryActionLabel;

  /// Where or what to act on, as a chip below the call.
  final IconData actionIcon;
  final String actionChipLabel;
}

/// Everything Luna shows for one state of the game and the screen.
@immutable
class TurnCoachGuide {
  const TurnCoachGuide({
    required this.step,
    required this.attentions,
    required this.badgeTitle,
    required this.message,
    required this.tips,
    required this.expression,
    required this.target,
    required this.actionIcon,
    required this.actionChipLabel,
    this.shortage,
    this.targetHint,
    this.primaryActionLabel,
    this.canSkipBuild = false,
    this.suggestedPlot,
  });
  final TurnTutorialStep step;

  /// Most important first.
  final List<TurnAttentionAction> attentions;
  final String badgeTitle, message;
  final List<String> tips;
  final MinaExpression expression;
  final TurnCoachTarget target;

  /// The chip below [message], and the shortage it is about.
  final IconData actionIcon;
  final String actionChipLabel;
  final TurnShortage? shortage;

  /// Names the highlighted place in words; only read aloud.
  final String? targetHint;
  final String? primaryActionLabel;
  final bool canSkipBuild;
  final int? suggestedPlot;

  TurnAttentionAction? get topAttention => attentions.firstOrNull;

  /// The call with everything its chips stand for.
  String get spokenMessage => [
    message,
    if (shortage case final shortage?) '${shortageText(shortage)}。',
    if (targetHint case final hint?) '印の場所：$hint' else actionChipLabel,
  ].join('\n');
}

TurnTutorialStep resolveTurnTutorialStep({
  required TurnGameState state,
  required TurnPlanIssue? issue,
  required bool tutorialDismissed,
  required bool skipFirstBuildPrompt,
}) {
  if (state.isEnded ||
      tutorialDismissed ||
      state.turn > state.scenario.firstTurn) {
    return TurnTutorialStep.completed;
  }
  return switch (issue) {
    TurnPlanIssue.doctrineRequired => TurnTutorialStep.selectDoctrine,
    TurnPlanIssue.compactCenterRequired => TurnTutorialStep.selectCompactCenter,
    _ when state.plan.construction == null && !skipFirstBuildPrompt =>
      TurnTutorialStep.planFirstConstruction,
    _ => TurnTutorialStep.confirmFirstTurn,
  };
}

/// What has to be looked at before confirming, most important first. Only the
/// last kind belongs to the tutorial and goes away with it.
List<TurnAttentionAction> resolveTurnAttentionActions({
  required TurnGameState state,
  required TurnPlanIssue? issue,
  required bool tutorialDismissed,
  required bool skipFirstBuildPrompt,
  TurnHudPopout popout = TurnHudPopout.none,
  bool radialMenuEnabled = true,
}) {
  final choosing = popout == TurnHudPopout.doctrine;
  final building = popout == TurnHudPopout.plot;
  return [
    if (state.report != null && !state.reportAcknowledged)
      const TurnAttentionAction(
        kind: TurnAttentionKind.unreadReport,
        title: '新しい報告',
        summary: '報告を確認しよう！',
        tips: ['前のターンの住民・備蓄・不足の結果を確認してから次へ進めます。'],
        dialLabel: '報告',
        tooltip: '前のターンの報告を確認する',
        target: TurnCoachTarget.none,
        primaryActionLabel: null,
        actionIcon: Icons.assignment_outlined,
        actionChipLabel: '報告',
      ),
    if (!state.isEnded && issue == TurnPlanIssue.doctrineRequired)
      TurnAttentionAction(
        kind: TurnAttentionKind.doctrineRequired,
        title: 'ドクトリンを選ぶ',
        summary: choosing ? 'パネルから方針を選択！' : '方針を1つ選ぼう！',
        tips: const [
          '地区の並べ方の条件です。条件に合う地区は生産が伸びます。',
          '確定後は変更できません。電力・働き手の増加も確認しましょう。',
        ],
        dialLabel: '方針',
        tooltip: 'ドクトリンを選ぶと確定できます',
        target: choosing
            ? TurnCoachTarget.doctrinePanel
            : TurnCoachTarget.doctrineTab,
        primaryActionLabel: choosing ? null : '方針を開く',
        actionIcon: Icons.auto_awesome_outlined,
        actionChipLabel: choosing ? '選択' : '方針',
      ),
    if (!state.isEnded && issue == TurnPlanIssue.compactCenterRequired)
      TurnAttentionAction(
        kind: TurnAttentionKind.compactCenterRequired,
        title: '中心の区画を選ぶ',
        summary: choosing ? '地図で選び★中心を決定！' : '★中心の区画を決めよう！',
        tips: const ['中心の区画と、そのとなりの区画が満額になります。', '地区が集まっている場所がおすすめです。'],
        dialLabel: '中心',
        tooltip: '中心の区画を決めると確定できます',
        target: choosing
            ? TurnCoachTarget.compactCenterButton
            : TurnCoachTarget.doctrineTab,
        primaryActionLabel: choosing ? null : '方針を開く',
        actionIcon: Icons.stars_rounded,
        actionChipLabel: choosing ? '決定' : '中心',
      ),
    if (!state.isEnded &&
        state.turn == state.scenario.firstTurn &&
        issue == null &&
        state.plan.construction == null &&
        !tutorialDismissed &&
        !skipFirstBuildPrompt)
      TurnAttentionAction(
        kind: TurnAttentionKind.tutorialFirstConstruction,
        title: '最初の建設を決める',
        summary: building
            ? '建てる地区を選ぼう！'
            : radialMenuEnabled
            ? '区画をタップして建設！'
            : '区画ボタンから建設！',
        tips: [
          '1ターンに1地区建設できます。',
          building || !radialMenuEnabled
              ? '収支チップで変化を確認してから選べます。'
              : '印の付いた空き区画以外でも選べます。',
        ],
        dialLabel: '建設',
        tooltip: '最初に建てる地区を選びましょう',
        target: building
            ? TurnCoachTarget.none
            : radialMenuEnabled
            ? TurnCoachTarget.cityMapPlot
            : TurnCoachTarget.plotTab,
        primaryActionLabel: building
            ? null
            : !radialMenuEnabled
            ? '区画を開く'
            : popout == TurnHudPopout.none
            ? null
            : '地図へ戻る',
        actionIcon: building
            ? Icons.construction
            : radialMenuEnabled
            ? Icons.hexagon_outlined
            : Icons.apartment_outlined,
        actionChipLabel: building
            ? '建設'
            : radialMenuEnabled
            ? '地図'
            : '区画',
      ),
  ];
}

/// Empty plots next to the first districts; then any other empty plot.
const _suggestedPlots = [11, 10, 17, 6, 18, 16, 14, 2, 3, 4];

/// Every empty plot, the best place for a first district first.
List<int> resolveSuggestedPlots(TurnGameState state) => {
  ..._suggestedPlots,
  for (var plot = 0; plot < state.city.definition.plotCount; plot++) plot,
}.where((plot) => state.city.districts[plot] == null).toList();

int? resolveSuggestedPlot(TurnGameState state) =>
    resolveSuggestedPlots(state).firstOrNull;

TurnCoachGuide buildTurnCoachGuide({
  required TurnGameState state,
  required TurnPlanIssue? issue,
  required TurnLedger ledger,
  required TurnHudPopout popout,
  required bool radialMenuEnabled,
  required bool tutorialDismissed,
  required bool skipFirstBuildPrompt,
  bool plotInSight = true,
}) {
  final step = resolveTurnTutorialStep(
    state: state,
    issue: issue,
    tutorialDismissed: tutorialDismissed,
    skipFirstBuildPrompt: skipFirstBuildPrompt,
  );
  final attentions = resolveTurnAttentionActions(
    state: state,
    issue: issue,
    tutorialDismissed: tutorialDismissed,
    skipFirstBuildPrompt: skipFirstBuildPrompt,
    popout: popout,
    radialMenuEnabled: radialMenuEnabled,
  );
  final progress = switch (step) {
    TurnTutorialStep.selectDoctrine ||
    TurnTutorialStep.selectCompactCenter => 'ガイド 1/3',
    TurnTutorialStep.planFirstConstruction => 'ガイド 2/3',
    TurnTutorialStep.confirmFirstTurn => 'ガイド 3/3',
    TurnTutorialStep.completed => null,
  };
  if (attentions.firstOrNull case final top?) {
    final build = top.kind == TurnAttentionKind.tutorialFirstConstruction;
    // Without a mark on the map, the words must not point to one.
    final searching = top.target == TurnCoachTarget.cityMapPlot && !plotInSight;
    return TurnCoachGuide(
      step: step,
      attentions: attentions,
      badgeTitle: progress ?? '要対応 !',
      message: searching ? '地図を動かして空地を探そう！' : top.summary,
      tips: searching ? const ['画面をドラッグして空き区画を表示し、タップして建てる地区を選びます。'] : top.tips,
      expression: MinaExpression.normal,
      target: top.target,
      actionIcon: searching ? Icons.search : top.actionIcon,
      actionChipLabel: searching ? '空地' : top.actionChipLabel,
      targetHint: searching ? null : _targetHint(top.target),
      primaryActionLabel: top.primaryActionLabel,
      canSkipBuild: build,
      suggestedPlot: build ? resolveSuggestedPlot(state) : null,
    );
  }
  if (step == TurnTutorialStep.confirmFirstTurn) {
    return TurnCoachGuide(
      step: step,
      attentions: attentions,
      badgeTitle: progress!,
      message: '準備OK！確定を押そう！',
      tips: const ['確定前に「予測」で変化を確認できます。', '計画は確定まで何度でも変更できます。'],
      expression: MinaExpression.joy,
      target: TurnCoachTarget.confirmDial,
      actionIcon: Icons.play_arrow_rounded,
      actionChipLabel: '確定',
      targetHint: _targetHint(TurnCoachTarget.confirmDial),
      primaryActionLabel: '予測',
    );
  }
  if (!state.isEnded && ledger.shortages.isNotEmpty) {
    final shortage = ledger.shortages.first;
    final target = popout == TurnHudPopout.balance
        ? TurnCoachTarget.none
        : TurnCoachTarget.balanceTab;
    return TurnCoachGuide(
      step: step,
      attentions: attentions,
      badgeTitle: 'ルナ',
      message: shortShortageHeadline(shortage.kind),
      tips: [
        '${shortageText(shortage)}。不足する資源の地区を建てると改善できます。',
        if (ledger.shortages.length > 1)
          'ほかの不足も${ledger.shortages.length - 1}件あります。収支パネルで確認しましょう。',
      ],
      expression: MinaExpression.sorrow,
      target: target,
      actionIcon: Icons.analytics_outlined,
      actionChipLabel: '収支',
      shortage: shortage,
      targetHint: _targetHint(target),
      primaryActionLabel: target == TurnCoachTarget.none ? null : '収支',
    );
  }
  final met = state.goalFirstMetTurn != null;
  return TurnCoachGuide(
    step: step,
    attentions: attentions,
    badgeTitle: 'ルナ',
    message: state.isEnded
        ? '最終ターン完了！お疲れさま！'
        : met
        ? '目標達成済み！続けよう！'
        : '街は安定！次を建てよう！',
    tips: [
      if (state.isEnded)
        '「結果を見る」から最終ステータスをいつでも確認できます。'
      else if (met)
        '試作目標は達成済みです。残りターンも自由に街を伸ばせます。'
      else
        '試作目標は、$goalTextにすることです。',
    ],
    actionIcon: state.isEnded || met ? Icons.flag_rounded : Icons.construction,
    actionChipLabel: state.isEnded
        ? '結果'
        : met
        ? '達成 ✓'
        : '建設',
    expression: met ? MinaExpression.delight : MinaExpression.normal,
    target: TurnCoachTarget.none,
  );
}

String? _targetHint(TurnCoachTarget target) => switch (target) {
  TurnCoachTarget.none => null,
  TurnCoachTarget.doctrineTab => '画面端のドクトリンのボタン',
  TurnCoachTarget.doctrinePanel => '開いているドクトリンのパネル',
  TurnCoachTarget.compactCenterButton => 'パネルの「中心にする」ボタン',
  TurnCoachTarget.cityMapPlot => '地図の空いている区画',
  TurnCoachTarget.plotTab => '画面端の区画のボタン',
  TurnCoachTarget.confirmDial => '画面下の「確定」ボタン',
  TurnCoachTarget.balanceTab => '画面端の収支のボタン',
};

/// Where Luna and her bubble go. She keeps her corner; the bubble takes a part
/// of [TurnHudLayout.free], which no other HUD part covers and which lies
/// inside the safe area. Where there is no room, the bubble is left out.
@immutable
class TurnLunaCoachLayout {
  const TurnLunaCoachLayout._({
    required this.avatarRect,
    required this.bubbleRect,
  });

  factory TurnLunaCoachLayout({
    required TurnHudLayout layout,
    required bool popoutOpen,
    required bool radialOpen,
    required bool bubbleExpanded,
    required bool tipsExpanded,
    bool choosingOnMap = false,
  }) => TurnLunaCoachLayout._(
    avatarRect: layout.lunaSlot,
    bubbleRect: !bubbleExpanded || radialOpen
        ? null
        : _bubble(
            layout,
            popoutOpen,
            !tipsExpanded
                ? 144
                // Low screens keep a row of tiles in sight; Tips scroll.
                : choosingOnMap
                ? (layout.free.height * .55).clamp(144, 240)
                : 240,
          ),
  );

  final Rect avatarRect;

  /// The largest area of the bubble, which shrinks towards Luna's corner.
  final Rect? bubbleRect;

  static Rect? _bubble(
    TurnHudLayout layout,
    bool popoutOpen,
    double maxHeight,
  ) {
    final free = layout.free;
    // An open panel can show the guide itself, better than a narrow bubble.
    if (free.width < (popoutOpen ? 220 : 180) || free.height < 96) return null;
    final width = math.min(
      layout.viewport.width >= 900 ? 340.0 : 280.0,
      free.width,
    );
    return Rect.fromLTWH(
      layout.side == TurnHudSide.left ? free.left : free.right - width,
      free.bottom - math.min(maxHeight, free.height),
      width,
      math.min(maxHeight, free.height),
    );
  }
}

/// What the bubble and the card inside a panel have in common.
@immutable
class TurnCoachContent {
  const TurnCoachContent({
    required this.guide,
    required this.tipsExpanded,
    required this.canDismiss,
    required this.canResume,
    required this.enabled,
    required this.onClose,
    required this.onToggleTips,
    required this.onPrimary,
    required this.onSkipBuild,
    required this.onDismiss,
    required this.onResume,
    required this.onAdvisor,
  });
  final TurnCoachGuide guide;
  final bool tipsExpanded, canDismiss, canResume;

  /// False while saving.
  final bool enabled;
  final VoidCallback onClose, onToggleTips, onPrimary;
  final VoidCallback onSkipBuild, onDismiss, onResume, onAdvisor;
}

/// Luna as a guide, in her own corner. A tap opens and closes her bubble.
class TurnCoachAvatar extends StatelessWidget {
  const TurnCoachAvatar({
    required this.guide,
    required this.metrics,
    required this.shortages,
    required this.goalMet,
    required this.open,
    required this.onTap,
  }) : super(key: TurnCoachKeys.avatar);
  final TurnCoachGuide guide;
  final TurnHudMetrics metrics;
  final int shortages;
  final bool goalMet;

  /// Whether the guide is readable, in the bubble or inside a panel.
  final bool open;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final waiting = guide.attentions.length;
    final summary = [
      if (waiting > 0) '要対応が$waiting件あります',
      if (shortages > 0) '不足が$shortages件あります',
      if (goalMet) '試作目標を達成済みです',
      if (waiting == 0 && shortages == 0 && !goalMet) '街は安定しています',
    ].join('、');
    return TurnLunaButton(
      metrics: metrics,
      onTap: onTap,
      selected: open,
      tooltip: open ? '吹き出しを閉じる' : 'ルナの操作ガイド',
      semanticLabel:
          '操作ガイドのルナ、$summary。'
          '${open ? '吹き出しを開いています。閉じる' : '吹き出しを開く'}',
      ring: waiting > 0
          ? hudAmberBright
          : shortages > 0
          ? hudCoral
          : goalMet
          ? hudEmerald
          : hudGlassBorderStrong,
      expression: guide.expression,
      badge: waiting > 0 || shortages > 0
          ? HudBadge(
              text: waiting > 1 ? '$waiting' : '!',
              tone: waiting > 0 ? HudBadgeTone.amber : HudBadgeTone.coral,
            )
          : null,
    );
  }
}

/// Luna's speech bubble beside her corner. She herself stays in
/// `TurnBottomLeftSlot`, so that she is never on the screen twice.
class TurnLunaCoachDock extends StatelessWidget {
  const TurnLunaCoachDock({
    super.key,
    required this.content,
    required this.rect,
    required this.layout,
    required this.covered,
  });
  final TurnCoachContent content;

  /// See [TurnLunaCoachLayout.bubbleRect].
  final Rect rect;
  final TurnHudLayout layout;

  /// Below a report, a dialog or an open panel, where nothing may move.
  final bool covered;

  Size get viewport => layout.viewport;
  TurnCoachGuide get guide => content.guide;

  @override
  Widget build(BuildContext context) => Stack(
    key: TurnCoachKeys.dock,
    children: [
      Positioned(
        left: rect.left,
        width: rect.width,
        bottom: viewport.height - rect.bottom,
        child: ConstrainedBox(
          constraints: BoxConstraints(maxHeight: rect.height),
          child: HudEntrance(
            alignment: layout.side == TurnHudSide.left
                ? Alignment.bottomLeft
                : Alignment.bottomRight,
            begin: .92,
            child: _bubble(context),
          ),
        ),
      ),
    ],
  );

  Widget _bubble(BuildContext context) => HudGlassSurface(
    key: TurnCoachKeys.bubble,
    panel: true,
    radius: 14,
    child: Material(
      type: MaterialType.transparency,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _CoachHeader(content),
          Flexible(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                if (viewport.height >= 460 &&
                    viewport.width >= 600 &&
                    rect.height >= 120)
                  Padding(
                    padding: const EdgeInsets.only(left: 6),
                    child: IgnorePointer(
                      child: ExcludeSemantics(
                        child: TickerMode(
                          enabled:
                              !covered &&
                              !MediaQuery.disableAnimationsOf(context),
                          child: MinaPortrait(
                            size: 68,
                            expression: guide.expression,
                          ),
                        ),
                      ),
                    ),
                  ),
                Expanded(
                  child: SingleChildScrollView(
                    padding: const EdgeInsets.fromLTRB(12, 0, 12, 10),
                    child: _CoachBody(content),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );
}

/// The same guide at the top of an open panel, where the screen has no room
/// for the bubble. It scrolls with the panel, so it never overflows.
class TurnCoachInlineCard extends StatelessWidget {
  const TurnCoachInlineCard({required this.content})
    : super(key: TurnCoachKeys.bubble);
  final TurnCoachContent content;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(bottom: 10),
    child: HudCard(
      selected: true,
      padding: EdgeInsets.zero,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _CoachHeader(content),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 0, 12, 8),
            child: _CoachBody(content),
          ),
        ],
      ),
    ),
  );
}

class _CoachHeader extends StatelessWidget {
  const _CoachHeader(this.content);
  final TurnCoachContent content;

  @override
  Widget build(BuildContext context) => SizedBox(
    height: hudMinTouch,
    child: Row(
      children: [
        const SizedBox(width: 12),
        Expanded(
          child: FittedBox(
            fit: BoxFit.scaleDown,
            alignment: Alignment.centerLeft,
            child: Text(
              content.guide.badgeTitle,
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w700,
                color: hudAmberBright,
              ),
            ),
          ),
        ),
        HudTouchTarget(
          key: TurnCoachKeys.toggleTips,
          onTap: content.onToggleTips,
          selected: content.tipsExpanded,
          semanticLabel: content.tipsExpanded ? 'Tipsを閉じる' : 'Tipsを開く',
          child: TurnInfoIcon(expanded: content.tipsExpanded),
        ),
        HudTouchTarget(
          key: TurnCoachKeys.closeBubble,
          onTap: content.onClose,
          semanticLabel: '吹き出しを閉じる',
          child: const Icon(Icons.close, size: 20, color: hudTitaniumSub),
        ),
      ],
    ),
  );
}

class _CoachBody extends StatelessWidget {
  const _CoachBody(this.content);
  final TurnCoachContent content;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    mainAxisSize: MainAxisSize.min,
    children: [
      Semantics(
        container: true,
        liveRegion: true,
        label: content.guide.spokenMessage,
        child: ExcludeSemantics(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                content.guide.message,
                style: const TextStyle(
                  fontSize: 14,
                  height: 1.35,
                  fontWeight: FontWeight.w700,
                  color: hudTitanium,
                ),
              ),
              const SizedBox(height: 4),
              TurnResourceChipWrap(
                children: [
                  if (content.guide.shortage case final shortage?)
                    TurnResourceChip.shortage(shortage),
                  TurnTagChip(
                    content.guide.actionChipLabel,
                    icon: content.guide.actionIcon,
                    iconColor: hudAmberBright,
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
      if (content.tipsExpanded)
        Column(
          key: TurnCoachKeys.tips,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            const Divider(height: 14, color: hudGlassBorder),
            for (final tip in content.guide.tips)
              Padding(
                padding: const EdgeInsets.only(bottom: 4),
                child: Text(
                  '・$tip',
                  style: const TextStyle(
                    fontSize: 12,
                    height: 1.35,
                    color: hudTitaniumSub,
                  ),
                ),
              ),
            if (content.guide.primaryActionLabel case final label?)
              FilledButton(
                key: TurnCoachKeys.primaryAction,
                onPressed: content.enabled ? content.onPrimary : null,
                child: Text(label),
              ),
            if (content.guide.canSkipBuild)
              OutlinedButton(
                key: TurnCoachKeys.skipBuild,
                onPressed: content.enabled ? content.onSkipBuild : null,
                child: const Text('建設せず次へ'),
              ),
            if (content.canResume)
              OutlinedButton(
                key: TurnCoachKeys.resumeTutorial,
                onPressed: content.onResume,
                child: const Text('ガイド再開'),
              ),
            TextButton(
              key: TurnCoachKeys.openAdvisor,
              onPressed: content.onAdvisor,
              child: const Text('報告・助言'),
            ),
            if (content.canDismiss)
              TextButton(
                key: TurnCoachKeys.dismissTutorial,
                onPressed: content.onDismiss,
                child: const Text('ガイド非表示'),
              ),
          ],
        ),
    ],
  );
}

/// The render box of the first widget below [root] that carries [key].
RenderBox? findRenderBoxByKey(BuildContext root, Key key) {
  RenderBox? found;
  void visit(Element element) {
    if (found != null) return;
    if (element.widget.key == key) {
      final object = element.findRenderObject();
      if (object is RenderBox && object.attached && object.hasSize) {
        found = object;
        return;
      }
    }
    element.visitChildElements(visit);
  }

  root.visitChildElements(visit);
  return found;
}

/// The first preferred side of [target] with room for the arrow, or null when
/// it would cover something to read; the frame alone is enough then. The arrow
/// stands there and points back at the target.
({Rect rect, AxisDirection side})? placeCoachPointer(
  Rect target,
  Rect bounds,
  List<AxisDirection> preferred, {
  double size = 28,
  List<Rect> avoid = const [],
}) {
  final distance = size / 2 + 6;
  for (final side in preferred) {
    final center = switch (side) {
      AxisDirection.right => target.centerRight + Offset(distance, 0),
      AxisDirection.left => target.centerLeft - Offset(distance, 0),
      AxisDirection.up => target.topCenter - Offset(0, distance),
      AxisDirection.down => target.bottomCenter + Offset(0, distance),
    };
    final rect = Rect.fromCenter(center: center, width: size, height: size);
    if (rect.left >= bounds.left &&
        rect.top >= bounds.top &&
        rect.right <= bounds.right &&
        rect.bottom <= bounds.bottom &&
        !avoid.any(rect.overlaps)) {
      return (rect: rect, side: side);
    }
  }
  return null;
}

/// Surrounds the next place to act. It is only paint: taps reach what is below
/// and screen readers use the bubble instead. A short pulse repeats every few
/// seconds; between pulses, and always with reduced motion, no frame runs.
class TurnCoachHighlightOverlay extends StatefulWidget {
  const TurnCoachHighlightOverlay({
    super.key,
    required this.target,
    required this.suggestedPlots,
    required this.layout,
    this.bubble,
    this.avatar,
    required this.popoutOpen,
    required this.camera,
    required this.showMap,
    required this.radialOpen,
    required this.covered,
    required this.pulseToken,
    required this.refresh,
    required this.stackKey,
    required this.railKey,
    required this.popoutKey,
    required this.mapKey,
    required this.confirmDialKey,
    this.onPlotInSight,
  });
  final TurnCoachTarget target;

  /// Best first; the first one that is in sight gets marked.
  final List<int> suggestedPlots;
  final TurnHudLayout layout;

  /// Where Luna and her bubble are, so that nothing is marked below them.
  final Rect? bubble, avatar;
  final bool popoutOpen;
  final CitySceneController camera;
  final bool showMap, radialOpen, covered;

  /// Another value plays the pulse once more.
  final int pulseToken;

  /// Tells that a target may have moved without a rebuild.
  final Listenable refresh;
  final GlobalKey stackKey, railKey, popoutKey, mapKey, confirmDialKey;

  /// Told after a frame whether any plot could be marked, once and then with
  /// every change. Without one, the guide has to ask for a look around.
  final ValueChanged<bool>? onPlotInSight;

  @override
  State<TurnCoachHighlightOverlay> createState() =>
      _TurnCoachHighlightOverlayState();
}

class _TurnCoachHighlightOverlayState extends State<TurnCoachHighlightOverlay>
    with SingleTickerProviderStateMixin, WidgetsBindingObserver {
  static const _interval = Duration(seconds: 4);
  late final AnimationController _pulse;
  Timer? _timer;
  bool _foreground = true;
  bool _motionAllowed = false;
  bool _measuring = false;
  Rect? _rect;
  bool? _plotInSight;

  bool get _hidden =>
      widget.covered ||
      widget.target == TurnCoachTarget.none ||
      (widget.target == TurnCoachTarget.cityMapPlot && widget.radialOpen);

  @override
  void initState() {
    super.initState();
    // Parts that are still opening settle within the pulse.
    _pulse = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 420),
    )..addListener(_measureLater);
    final lifecycle = WidgetsBinding.instance.lifecycleState;
    _foreground = lifecycle == null || lifecycle == AppLifecycleState.resumed;
    WidgetsBinding.instance.addObserver(this);
    widget.refresh.addListener(_measureLater);
    _measureLater();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _motionAllowed =
        TickerMode.valuesOf(context).enabled &&
        // An open menu lies above the city as a route of its own.
        (ModalRoute.isCurrentOf(context) ?? true) &&
        !MediaQuery.disableAnimationsOf(context);
    _syncPulse();
  }

  @override
  void didUpdateWidget(covariant TurnCoachHighlightOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.refresh != widget.refresh) {
      oldWidget.refresh.removeListener(_measureLater);
      widget.refresh.addListener(_measureLater);
    }
    _syncPulse(
      restart:
          oldWidget.target != widget.target ||
          oldWidget.pulseToken != widget.pulseToken,
    );
    _measureLater();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    _foreground = state == AppLifecycleState.resumed;
    _syncPulse();
  }

  void _syncPulse({bool restart = false}) {
    if (!_motionAllowed || !_foreground || _hidden) {
      _timer?.cancel();
      _timer = null;
      _pulse.stop();
      return;
    }
    if (_timer != null && !restart) return;
    _timer?.cancel();
    _pulse.forward(from: 0);
    _timer = Timer.periodic(_interval, (_) => _pulse.forward(from: 0));
  }

  /// Positions are known only after the frame that lays the targets out.
  void _measureLater() {
    if (_measuring || (_hidden && _rect == null)) return;
    _measuring = true;
    WidgetsBinding.instance
      ..addPostFrameCallback((_) {
        _measuring = false;
        if (!mounted) return;
        final box = _boxOf(widget.stackKey);
        final rect = box == null || _hidden ? null : _measure(box);
        if (box != null &&
            !_hidden &&
            widget.target == TurnCoachTarget.cityMapPlot &&
            _plotInSight != (rect != null)) {
          _plotInSight = rect != null;
          widget.onPlotInSight?.call(rect != null);
        }
        if (rect != _rect) setState(() => _rect = rect);
      })
      ..ensureVisualUpdate();
  }

  static Rect _tileRect(Offset center) =>
      Rect.fromCenter(center: center, width: 56, height: 56);

  static RenderBox? _boxOf(GlobalKey key) {
    final object = key.currentContext?.findRenderObject();
    return object is RenderBox && object.attached && object.hasSize
        ? object
        : null;
  }

  /// The plan summary beside the dial, as high as it may get.
  Rect? get _pill {
    final layout = widget.layout;
    final pill = layout.pill;
    return layout.planInPopout || pill.width <= 0
        ? null
        : Rect.fromLTRB(
            pill.left,
            pill.bottom - layout.bottomReserve,
            pill.right,
            pill.bottom,
          );
  }

  Rect? get _camera => !widget.showMap && widget.layout.showsCamera
      ? widget.layout.camera
      : null;

  Rect? _measure(RenderBox stack) {
    Rect? rectOf(RenderBox? box) => box == null || box.size.isEmpty
        ? null
        : MatrixUtils.transformRect(
            box.getTransformTo(stack),
            Offset.zero & box.size,
          );

    /// A keyed control, unless it is scrolled out of its container.
    Rect? inside(GlobalKey container, Key key) {
      final context = container.currentContext;
      if (context == null) return null;
      final rect = rectOf(findRenderBoxByKey(context, key));
      final clip = rectOf(_boxOf(container));
      if (rect == null || clip == null) return null;
      final visible = rect.intersect(clip);
      return visible.width < 12 || visible.height < 12 ? null : visible;
    }

    Rect? panel() => inside(widget.popoutKey, const Key('turn-popout'));

    /// The button counts only while its panel is not scrolled past it.
    Rect? button() {
      final context = widget.popoutKey.currentContext;
      final button = inside(widget.popoutKey, const Key('turn-set-center'));
      final view = context == null
          ? null
          : rectOf(
              findRenderBoxByKey(context, const Key('turn-panel-doctrine')),
            );
      if (button == null || view == null) return null;
      final visible = button.intersect(view);
      return visible.width < 12 || visible.height < 12 ? null : visible;
    }

    /// The best empty plot that can be tapped, or null when none is in sight.
    Rect? plot() {
      final avatar = widget.avatar;
      final tiles = widget.suggestedPlots
          .map(
            (plot) => widget.showMap
                ? inside(widget.mapKey, Key('turn-map-plot-$plot'))?.center
                : widget.camera.projectPlot(plot)?.center,
          )
          .nonNulls
          .where(widget.layout.free.contains)
          .map(_tileRect)
          // Luna stays where she is, unlike her bubble.
          .where((tile) => avatar == null || !tile.overlaps(avatar))
          .toList();
      final covered = [
        ?widget.bubble,
        ?_camera,
        ?_pill,
        widget.layout.forecast,
      ];
      return tiles.where((tile) => !covered.any(tile.overlaps)).firstOrNull ??
          // On small screens, at least the middle of the tile can be tapped.
          tiles
              .where((tile) => !covered.any((it) => it.contains(tile.center)))
              .firstOrNull;
    }

    return switch (widget.target) {
      TurnCoachTarget.none => null,
      TurnCoachTarget.doctrineTab => inside(
        widget.railKey,
        const Key('turn-tab-doctrine'),
      ),
      TurnCoachTarget.plotTab => inside(
        widget.railKey,
        const Key('turn-tab-plot'),
      ),
      TurnCoachTarget.balanceTab => inside(
        widget.railKey,
        const Key('turn-tab-balance'),
      ),
      TurnCoachTarget.doctrinePanel => panel(),
      // Further down the panel, the button may have to be scrolled to first.
      TurnCoachTarget.compactCenterButton => button() ?? panel(),
      TurnCoachTarget.confirmDial => rectOf(_boxOf(widget.confirmDialKey)),
      TurnCoachTarget.cityMapPlot => plot(),
    };
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.refresh.removeListener(_measureLater);
    _timer?.cancel();
    _pulse.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final rect = _rect;
    if (_hidden || rect == null || rect.isEmpty) {
      return const IgnorePointer(child: SizedBox.shrink());
    }
    final still = MediaQuery.disableAnimationsOf(context);
    final radius = widget.target == TurnCoachTarget.confirmDial
        ? rect.longestSide
        : 12.0;
    final frame = rect.inflate(4);
    final pointer = placeCoachPointer(
      frame,
      widget.layout.safeRect,
      // Towards the middle of the screen, where nothing else is resident.
      switch (widget.target) {
        TurnCoachTarget.confirmDial || TurnCoachTarget.cityMapPlot => const [
          AxisDirection.up,
          AxisDirection.down,
        ],
        _ when widget.layout.side == TurnHudSide.left => const [
          AxisDirection.right,
          AxisDirection.up,
          AxisDirection.down,
          AxisDirection.left,
        ],
        _ => const [
          AxisDirection.left,
          AxisDirection.up,
          AxisDirection.down,
          AxisDirection.right,
        ],
      },
      avoid: [
        ?widget.bubble,
        ?widget.avatar,
        ?_camera,
        ?_pill,
        widget.layout.topBar,
        widget.layout.topRightControls,
        widget.layout.forecast,
        widget.layout.rail,
        widget.layout.dock,
        if (widget.popoutOpen) widget.layout.popout,
      ],
    );
    return IgnorePointer(
      key: TurnCoachKeys.coachOverlay,
      child: ExcludeSemantics(
        // The growing pulse ends at the safe area as well.
        child: ClipRect(
          clipper: _SafeAreaClipper(widget.layout.safeRect),
          child: Stack(
            fit: StackFit.expand,
            clipBehavior: Clip.none,
            children: [
              Positioned.fromRect(
                rect: frame,
                child: _outline(
                  key: still
                      ? TurnCoachKeys.coachStaticFrame
                      : TurnCoachKeys.coachFrame,
                  radius: radius,
                  width: 3,
                  color: hudAmberBright,
                  // Without motion, a second line makes up for the pulse.
                  child: still
                      ? Padding(
                          padding: const EdgeInsets.all(2),
                          child: _outline(
                            radius: math.max(0, radius - 5),
                            width: 1.5,
                            color: hudTitanium,
                          ),
                        )
                      : null,
                ),
              ),
              if (!still)
                AnimatedBuilder(
                  animation: _pulse,
                  builder: (context, _) => Positioned.fromRect(
                    rect: frame.inflate(14 * _pulse.value),
                    child: _outline(
                      radius: radius + 14 * _pulse.value,
                      width: 3,
                      color: hudAmberBright.withValues(
                        alpha: _pulse.isAnimating ? 1 - _pulse.value : 0,
                      ),
                    ),
                  ),
                ),
              if (pointer != null)
                Positioned.fromRect(
                  rect: pointer.rect,
                  child: Icon(
                    key: TurnCoachKeys.coachPointer,
                    switch (pointer.side) {
                      AxisDirection.right => Icons.arrow_back_rounded,
                      AxisDirection.left => Icons.arrow_forward_rounded,
                      AxisDirection.up => Icons.arrow_downward_rounded,
                      AxisDirection.down => Icons.arrow_upward_rounded,
                    },
                    size: pointer.rect.width,
                    color: hudAmberBright,
                    shadows: const [
                      Shadow(color: hudBackground, blurRadius: 6),
                    ],
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }

  Widget _outline({
    Key? key,
    required double radius,
    required double width,
    required Color color,
    Widget? child,
  }) => Container(
    key: key,
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(radius),
      border: Border.all(color: color, width: width),
    ),
    child: child,
  );
}

class _SafeAreaClipper extends CustomClipper<Rect> {
  const _SafeAreaClipper(this.safe);
  final Rect safe;
  @override
  Rect getClip(Size size) => safe;
  @override
  bool shouldReclip(_SafeAreaClipper oldClipper) => oldClipper.safe != safe;
}
