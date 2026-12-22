import 'package:flutter/material.dart';

/// Earthy palettes only. Each app picks ONE main colour and ONE accent, so no two apps look alike.
class HubPalette {
  static const terracotta = Color(0xFFC4572E);
  static const navy = Color(0xFF14233C);
  static const forest = Color(0xFF2F6B4F);
  static const saffron = Color(0xFFE39A2D);
  static const offWhite = Color(0xFFFAF7F2);
  static const charcoal = Color(0xFF15171B);
}

enum HubHeadingFont { spaceGrotesk, plusJakartaSans }

/// Dark by default with a light option. Flat cards, 8-point spacing, Inter for body text.
ThemeData hubTheme({
  required Color main,
  required Color accent,
  Brightness brightness = Brightness.dark,
  HubHeadingFont heading = HubHeadingFont.spaceGrotesk,
}) {
  final dark = brightness == Brightness.dark;
  final scheme = ColorScheme.fromSeed(
    seedColor: main,
    brightness: brightness,
    primary: main,
    secondary: accent,
    surface: dark ? HubPalette.charcoal : HubPalette.offWhite,
  );
  final body = ThemeData(brightness: brightness).textTheme.apply(fontFamily: 'Inter', package: 'hub_core');
  TextStyle? h(TextStyle? s) => heading == HubHeadingFont.spaceGrotesk
      ? s?.copyWith(fontFamily: 'SpaceGrotesk', package: 'hub_core', fontWeight: FontWeight.w700)
      : s?.copyWith(fontFamily: 'PlusJakartaSans', package: 'hub_core', fontWeight: FontWeight.w800);
  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    fontFamily: 'Inter',
    package: 'hub_core',
    scaffoldBackgroundColor: scheme.surface,
    textTheme: body.copyWith(
      displaySmall: h(body.displaySmall),
      headlineMedium: h(body.headlineMedium),
      headlineSmall: h(body.headlineSmall),
      titleLarge: h(body.titleLarge),
    ),
    cardTheme: CardThemeData(
      elevation: 0,
      margin: const EdgeInsets.symmetric(vertical: 8),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(8),
        side: BorderSide(color: scheme.outlineVariant),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        side: BorderSide(color: main, width: 2),
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
      ),
    ),
  );
}
