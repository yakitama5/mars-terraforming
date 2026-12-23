import 'package:flutter/material.dart';

import '../domain/game_state.dart';
import 'mission_adviser.dart';
import 'mission_speech.dart';
import 'strategy_colors.dart';

/// The dialogue reserves its own space; the portrait cannot intercept map input.
class FirstRunCoach extends StatelessWidget {
  const FirstRunCoach({
    super.key,
    required this.step,
    required this.instruction,
    this.portraitVisible = true,
    this.legacyResearchRunning = false,
    this.constructionAwaitingStart = false,
  });

  final FirstRunTutorialStep step;
  final String instruction;
  final bool portraitVisible;
  final bool legacyResearchRunning;
  final bool constructionAwaitingStart;

  static String speech(
    FirstRunTutorialStep step, {
    bool legacyResearchRunning = false,
    bool constructionAwaitingStart = false,
  }) => switch (step) {
    FirstRunTutorialStep.placeHousing => 'まずは住宅地区です。施設、空地、着工の順に選びましょう。',
    FirstRunTutorialStep.finishConstruction =>
      constructionAwaitingStart
          ? '以前の住宅計画を保持しています。着工する計画を確認してから、建設を始めましょう。'
          : '今回は私が建設をお手伝いします。「ルナに完成を頼む」を押してください。',
    FirstRunTutorialStep.income =>
      '完成です！ 住宅の税収が毎分入ります。維持費を引いた収支を、上の数字で確認しましょう。',
    FirstRunTutorialStep.startResearch =>
      '次は共通の研究ポイントで、最初の居住技術を解放しましょう。研究施設がRPを生み、必要量がそろえば必ず解放できます。',
    FirstRunTutorialStep.researchStarted =>
      legacyResearchRunning
          ? '着手済みの研究は、支払済みの残り時間から続きます。その間も街づくりを進められます。続きはガイドでご案内します。'
          : '技術を解放できました！ 次は居住キットを製造して火星へ届けましょう。新しい施設は通常の費用と工期で建設します。続きはガイドでご案内します。',
    FirstRunTutorialStep.completed => '',
  };

  static String summary(
    FirstRunTutorialStep step, {
    bool legacyResearchRunning = false,
    bool constructionAwaitingStart = false,
  }) => switch (step) {
    FirstRunTutorialStep.placeHousing => '海沿いの住宅は税収が増えます。',
    FirstRunTutorialStep.finishConstruction =>
      constructionAwaitingStart ? '着工した工事は離れている間も進みます。' : '最初の1棟だけ、私が即完成！',
    FirstRunTutorialStep.income => '税収−維持費が毎分の収支です。',
    FirstRunTutorialStep.startResearch => '街の研究施設が、共通RPを生み出します。',
    FirstRunTutorialStep.researchStarted =>
      legacyResearchRunning ? '着手済みの研究は、残り時間から続きます。' : '技術を解放。次は設備へ投資します。',
    FirstRunTutorialStep.completed => '',
  };

  @override
  Widget build(BuildContext context) {
    final enlarged = MediaQuery.textScalerOf(context).scale(13) > 17;
    final portraitSize = FirstRunPortrait.sizeFor(context);
    return MissionSpeech(
      // Recorded research narration predates common RP. Keep new text usable
      // offline without playing contradictory narration from that old step.
      audioId:
          constructionAwaitingStart ||
              step == FirstRunTutorialStep.startResearch ||
              (step == FirstRunTutorialStep.researchStarted &&
                  !legacyResearchRunning)
          ? 'first_run_rp_${step.name}'
          : 'first_run_${step.name}',
      child: SizedBox(
        key: const Key('first-run-coach'),
        height: portraitVisible
            ? (enlarged ? 132 : 104)
            : (enlarged ? 116 : 92),
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            if (portraitVisible)
              Positioned(
                left: 0,
                bottom: 0,
                width: portraitSize,
                height: portraitSize,
                child: FirstRunPortrait(step: step, size: portraitSize),
              ),
            Positioned.fill(
              left: portraitVisible ? portraitSize : 0,
              child: Container(
                margin: const EdgeInsets.fromLTRB(0, 4, 8, 6),
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 8,
                ),
                decoration: BoxDecoration(
                  color: strategyPanel.withValues(alpha: .86),
                  borderRadius: BorderRadius.circular(12),
                  border: Border.all(color: strategyBlue.withValues(alpha: .7)),
                ),
                child: Semantics(
                  key: ValueKey('first-run-announcement-${step.name}'),
                  liveRegion: true,
                  label:
                      'ルナ。${speech(step, legacyResearchRunning: legacyResearchRunning, constructionAwaitingStart: constructionAwaitingStart)} $instruction',
                  excludeSemantics: true,
                  child: AnimatedSwitcher(
                    duration: MediaQuery.disableAnimationsOf(context)
                        ? Duration.zero
                        : const Duration(milliseconds: 180),
                    child: Column(
                      key: ValueKey('$step:$instruction'),
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'ルナ · ${step.index + 1}/5',
                          style: const TextStyle(
                            fontSize: 11,
                            color: strategyBlue,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Expanded(
                          child: SingleChildScrollView(
                            key: const Key('first-run-instruction-scroll'),
                            child: Text(
                              '${summary(step, legacyResearchRunning: legacyResearchRunning, constructionAwaitingStart: constructionAwaitingStart)}\n$instruction',
                              key: const Key('first-run-instruction'),
                              style: const TextStyle(
                                fontSize: 13,
                                height: 1.25,
                              ),
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Reuses the same portrait motion and lifecycle without intercepting map taps.
class FirstRunPortrait extends StatelessWidget {
  const FirstRunPortrait({super.key, required this.step, required this.size});
  final FirstRunTutorialStep step;
  final double size;

  static bool isCompact(BuildContext context) {
    // 地図の下に立ち絵と案内を並べると、狭い画面では文末が折り返し、低い画面では地図が隠れる。
    final size = MediaQuery.sizeOf(context);
    return size.width < 680 || size.height < 350;
  }

  static double sizeFor(BuildContext context) => isCompact(context) ? 130 : 160;

  static MinaExpression _expression(FirstRunTutorialStep step) =>
      switch (step) {
        FirstRunTutorialStep.income ||
        FirstRunTutorialStep.researchStarted => MinaExpression.joy,
        _ => MinaExpression.normal,
      };

  static Future<void> precache(
    BuildContext context,
    FirstRunTutorialStep step,
  ) => precacheImage(
    MinaPortrait.imageProvider(
      context,
      _expression(step).assetPath,
      sizeFor(context),
    ),
    context,
    // 表示側で原画の代替と読み込みエラーを扱う。
    onError: (_, _) {},
  );

  @override
  Widget build(BuildContext context) => IgnorePointer(
    child: ExcludeSemantics(
      child: MinaPortrait(size: size, expression: _expression(step)),
    ),
  );
}
