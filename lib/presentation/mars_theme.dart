import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'strategy_colors.dart';

/// Shared visual theme for every Dear Mars entrypoint.
ThemeData buildMarsTheme() => ThemeData(
  fontFamily: kIsWeb ? 'NotoSansJP' : null,
  brightness: Brightness.dark,
  colorScheme: ColorScheme.fromSeed(
    seedColor: strategyBlue,
    brightness: Brightness.dark,
    surface: strategySurface,
    primary: strategyBlue,
    onPrimary: strategyBackground,
    secondary: strategyBenefit,
    error: strategyDanger,
    onSurface: strategyText,
  ),
  scaffoldBackgroundColor: strategyBackground,
  useMaterial3: true,
  textTheme: const TextTheme(
    bodyMedium: TextStyle(fontSize: 13, height: 1.45),
    bodySmall: TextStyle(fontSize: 11, height: 1.4, color: strategyMuted),
    titleMedium: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
  ),
  visualDensity: VisualDensity.compact,
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(44, 44),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(2)),
      ),
      // Component text styles replace the default style, so they must
      // carry the bundled Web font instead of triggering network fallback.
      textStyle: const TextStyle(
        fontFamily: kIsWeb ? 'NotoSansJP' : null,
        fontSize: 13,
        fontWeight: FontWeight.w700,
      ),
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size(44, 44),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(2)),
      ),
    ),
  ),
  textButtonTheme: TextButtonThemeData(
    style: TextButton.styleFrom(
      minimumSize: const Size(44, 44),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(2)),
      ),
    ),
  ),
  chipTheme: const ChipThemeData(
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.all(Radius.circular(2)),
    ),
    side: BorderSide(color: strategyLine),
    labelStyle: TextStyle(
      fontFamily: kIsWeb ? 'NotoSansJP' : null,
      fontSize: 12,
      color: strategyText,
    ),
    secondaryLabelStyle: TextStyle(
      fontFamily: kIsWeb ? 'NotoSansJP' : null,
      fontSize: 12,
      color: strategyText,
    ),
    backgroundColor: strategyPanel,
    selectedColor: strategySelected,
    padding: EdgeInsets.symmetric(horizontal: 5, vertical: 5),
  ),
  dialogTheme: const DialogThemeData(
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.all(Radius.circular(4)),
      side: BorderSide(color: strategyLine),
    ),
  ),
);
