import 'package:flutter/material.dart';
import 'screens/home_screen.dart';
import 'lang.dart';
/// main.dart - نقطة البداية لتشغيل التطبيق
/// الدالة main هي أول دالة يتم تنفيذها عند تشغيل التطبيق
/// ومن خلالها يتم استدعاء واجهة المستخدم الأساسية
void main() {
  /// runApp تقوم بتهيئة التطبيق وتشغيل أول Widget
  runApp(const MyApp());
}

/// هذا الكلاس يمثل الجذر الأساسي للتطبيق بالكامل
/// تم استخدام StatelessWidget لأن إعدادات التطبيق ثابتة
class MyApp extends StatelessWidget {
  const MyApp({super.key});

  /// دالة build مسؤولة عن بناء واجهة التطبيق العامة
  @override
  Widget build(BuildContext context) {
        /// ValueListenableBuilder: يعيد بناء التطبيق لما تتغير اللغة
    /// عشان نبدّل اتجاه الصفحة (عربي من اليمين ، English من اليسار)
    return ValueListenableBuilder<bool>(
      valueListenable: AppLang.isArabic,
      builder: (context, isArabic, _) {
        return MaterialApp(
          /// اسم التطبيق (يستخدم في النظام مثل قائمة التطبيقات)
          title: 'Fake Store Detector',

          /// إخفاء علامة DEBUG أثناء التطوير لتحسين المظهر
          debugShowCheckedModeBanner: false,

          /// تعريف الثيم العام للتطبيق (الألوان والخطوط)
          theme: ThemeData(
            /// استخدام ColorScheme لتوحيد ألوان التطبيق
            colorScheme: ColorScheme.fromSeed(
              seedColor: const Color(0xFF0A84FF),
              brightness: Brightness.dark,
            ),

            /// تفعيل Material Design 3 لتحسين تجربة المستخدم
            useMaterial3: true,
          ),

          /// اتجاه الصفحة حسب اللغة
          builder: (context, child) => Directionality(
            textDirection: isArabic ? TextDirection.rtl : TextDirection.ltr,
            child: child!,
          ),

          /// تحديد الشاشة الأولى التي تظهر عند تشغيل التطبيق
          home: const HomeScreen(),
        );
      },
    );
  }
}