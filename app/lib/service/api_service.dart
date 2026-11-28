import 'dart:convert';
import 'package:http/http.dart' as http;
import '../lang.dart';

/// api_service.dart - طبقة التواصل مع السيرفر (Backend API)
/// نموذج البيانات - يمثّل النتيجة اللي ترجعها من السيرفر
/// مثل: هل الموقع مزيف؟ وش درجة الثقة؟

class AnalysisResult {
  final bool isFake; // يحدد إذا كان الموقع مزيف أو لا
  final double trustScore; // درجة الثقة كنسبة مئوية (0 - 100)
  final String verdict; // الحكم النهائي كنص
  final Map<String, dynamic> features; // الخصائص التي اعتمد عليها التحليل

  /// يتم استخدام هذا الـ Constructor لإنشاء كائن من هذا النموذج
  const AnalysisResult({
    required this.isFake,
    required this.trustScore,
    required this.verdict,
    required this.features,
  });

  /// هذه الدالة تقوم بتحويل البيانات القادمة من السيرفر (JSON)
  /// إلى كائن من نوع AnalysisResult لاستخدامه داخل التطبيق
  factory AnalysisResult.fromJson(Map<String, dynamic> json) {
    return AnalysisResult(
      isFake: json['is_fake'] ?? false,
      trustScore: (json['trust_score'] ?? 0).toDouble(),
      verdict: json['verdict'] ?? 'Unknown',
      features: json['features'] ?? {},
    );
  }
}

/// هذا الكلاس مسؤول عن تنفيذ جميع عمليات الاتصال مع السيرفر
class ApiService {

  /// عنوان السيرفر الذي يحتوي على نموذج التحليل
  /// في مرحلة التطوير يتم استخدام localhost
  /// ملاحظة: في حالة تشغيل التطبيق على محاكي Android
  /// يتم استخدام 10.0.2.2 للوصول إلى السيرفر المحلي
  ///
  /// عند النشر على الإنترنت نبني نسخة الويب بـ:
  ///   flutter build web --dart-define=API_URL=
  /// فيصير العنوان فاضي، والتطبيق يكلّم نفس السيرفر اللي فتح منه الصفحة
  static const String _baseUrl =
      String.fromEnvironment('API_URL', defaultValue: 'http://localhost:8000');

  /// هذه الدالة تمثل العملية الأساسية في النظام،
  /// حيث تقوم بإرسال رابط المتجر إلى السيرفر
  /// واستقبال نتيجة التحليل
  
  /// تم استخدام async/await لأن العملية تعتمد على الشبكة
  /// وبالتالي تحتاج إلى وقت حتى يتم تنفيذها
  static Future<AnalysisResult> analyzeStore(String url) async {
    try {

      /// تحديد مسار الـ API المسؤول عن عملية التحليل
      /// endpoint
      /// لو العنوان فاضي (نسخة الإنترنت) نستخدم نفس عنوان الموقع الحالي
      final uri = _baseUrl.isEmpty
          ? Uri.base.resolve('/analyze')
          : Uri.parse('$_baseUrl/analyze');

      /// إرسال طلب POST إلى السيرفر مع تمرير الرابط بصيغة JSON
      final response = await http.post(
        uri,

        /// تحديد نوع البيانات المرسلة (JSON)
        headers: {'Content-Type': 'application/json'},

        /// تحويل الرابط إلى JSON قبل الإرسال
        body: jsonEncode({'url': url}),
      );

      /// التحقق من حالة الاستجابة القادمة من السيرفر
      /// الكود 200 يدل على نجاح العملية
      if (response.statusCode == 200) {

        ///  تحويل البيانات من JSON to Map عشان نفك التشفير
        final data = jsonDecode(response.body);

        /// تحويل البيانات إلى كائن من نوع AnalysisResult
        return AnalysisResult.fromJson(data);
      } else {

        /// في حال رجع السيرفر كود خطأ (مثل 404 أو 500)
        throw Exception(tr('فشل التحليل: كود ${response.statusCode}', 'Analysis failed: code ${response.statusCode}'));
      }
    } catch (e) {

      /// معالجة الأخطاء مثل:
      /// - عدم توفر اتصال بالإنترنت
      /// - توقف السيرفر
      /// - خطأ في الإرسال أو الاستقبال
      throw Exception(tr('خطأ في الاتصال: $e', 'Connection error: $e'));
    }
  }
} 