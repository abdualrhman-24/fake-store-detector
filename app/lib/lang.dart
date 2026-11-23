import 'package:flutter/material.dart';

/// lang.dart - إدارة لغة التطبيق (عربي / English)
/// فكرة بسيطة بدون مكتبات: متغير واحد يحفظ اللغة الحالية،
/// ودالة tr() ترجع النص المناسب حسب اللغة
class AppLang {
  /// اللغة الحالية (true = عربي ، false = English)
  /// ValueNotifier: لما تتغير قيمته، أي واجهة "تسمع" له تعيد رسم نفسها
  static final ValueNotifier<bool> isArabic = ValueNotifier<bool>(true);

  /// تبديل اللغة بين العربي والإنجليزي
  static void toggle() {
    isArabic.value = !isArabic.value;
  }
}

/// ترجع النص حسب اللغة الحالية
/// مثال: tr('تحليل المتجر', 'Analyze Store')
String tr(String ar, String en) {
  return AppLang.isArabic.value ? ar : en;
}