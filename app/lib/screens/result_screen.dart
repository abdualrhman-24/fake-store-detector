import 'package:flutter/material.dart';
import 'package:flutter_application_1/service/api_service.dart';
import '../lang.dart';

/// result_screen.dart - شاشة عرض نتائج التحليل
/// في هذه الشاشة يتم عرض ناتج تحليل الرابط الذي أدخله المستخدم،
/// وتشمل النتيجة درجة الثقة (Trust Score)، الحكم النهائي،
/// بالإضافة إلى تفاصيل الخصائص التي اعتمد عليها النموذج.
class ResultScreen extends StatefulWidget {
  /// استقبال البيانات القادمة من الشاشة السابقة (HomeScreen)
  final String url; // الرابط الذي تم تحليله
  final AnalysisResult result; // نتيجة التحليل القادمة من الـ API

  /// يتم تمرير القيم بشكل إجباري لضمان توفر البيانات قبل عرض الشاشة
  const ResultScreen({super.key, required this.url, required this.result});

  @override
  State<ResultScreen> createState() => _ResultScreenState();
}

class _ResultScreenState extends State<ResultScreen>
    with SingleTickerProviderStateMixin {
  /// يستخدم للتحكم في حركة الأنيميشن الخاصة بدائرة التقييم
  late AnimationController _controller;

  /// يمثل التدرج في عرض قيمة Trust Score من 0 إلى القيمة الفعلية
  late Animation<double> _scoreAnimation;

  /// يتم استدعاء هذه الدالة عند فتح الشاشة لأول مرة
  /// ويتم فيها تهيئة الأنيميشن
  @override
  void initState() {
    super.initState();

    /// تحديد مدة الحركة الخاصة بعرض النتيجة
    _controller = AnimationController(
      duration: const Duration(milliseconds: 1500),
      vsync: this,
    );

    /// إنشاء حركة تدريجية لعرض درجة الثقة بشكل مرئي للمستخدم
    _scoreAnimation = Tween<double>(
      begin: 0,
      end: widget.result.trustScore,
    ).animate(CurvedAnimation(parent: _controller, curve: Curves.easeOutCubic));

    /// تشغيل الأنيميشن مباشرة عند تحميل الشاشة
    _controller.forward();
  }

  /// تحرير الموارد عند إغلاق الشاشة
  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  /// تحديد لون النتيجة بناءً على درجة الثقة
  /// 80 فأكثر = أخضر (موثوق) | 50 إلى 79 = أصفر (تحقق) | أقل من 50 = أحمر (مشبوه)
  Color _getScoreColor(double score) {
    if (score >= 80) return const Color(0xFF30D158);
    if (score >= 50) return const Color(0xFFFFD60A);
    return const Color(0xFFFF453A);
  }

  /// هل الموقع حجب الفحص الآلي؟ (مثل الحماية من Cloudflare)
  /// في هذي الحالة ما نقدر نحكم عليه، فنعرض "تعذّر التحليل" بدل حكم غلط
  bool get _isBlocked => widget.result.features['page_blocked'] == true;

  /// هل السيرفر استخدم الموديل الاحتياطي (معلومات الدومين والأمان فقط)؟
  /// يصير لما الصفحة محجوبة بس السيرفر قدر يعطي حكم من الدومين
  bool get _usedFallback => _isBlocked && widget.result.verdict != 'Unverified';

  /// الصفحة محجوبة وما قدرنا نعطي حكم أبداً
  bool get _noVerdict => _isBlocked && !_usedFallback;

  /// إرجاع نص الحكم النهائي حسب درجة الثقة
  String _getStatusText() {
    if (_noVerdict) return tr('تعذّر تحليل الموقع ⚠', 'Could not analyze site ⚠');
    final score = widget.result.trustScore;
    if (score >= 80) return tr('متجر موثوق ✓', 'Trusted store ✓');
    if (score >= 50) return tr('تحقق قبل الشراء ⚠', 'Verify before buying ⚠');
    return tr('متجر مشبوه ✗', 'Suspicious store ✗');
  }

  /// وصف إضافي يوضح نتيجة التحليل للمستخدم
  String _getStatusDescription() {
    if (_usedFallback) {
      return tr(
          'تم التحليل بناءً على معلومات الدومين والأمان فقط، لأننا ما قدرنا نقرأ محتوى الصفحة (محمية أو مبنية بالجافاسكربت)',
          'Analyzed using domain and security info only, because the page content could not be read (protected or built with JavaScript)');
    }
    if (_noVerdict) {
      return tr(
          'الموقع يمنع الفحص الآلي (حماية مثل Cloudflare) - تحقق بنفسك من وجود سجل تجاري أو توثيق "معروف"',
          'The site blocks automated checks (e.g. Cloudflare) - verify its commercial registration yourself');
    }
    final score = widget.result.trustScore;
    if (score >= 80) {
      return tr('يبدو أن هذا المتجر شرعي بناءً على التحليل',
          'This store appears legitimate based on the analysis');
    }
    if (score >= 50) {
      return tr(
          'لم نتأكد تماماً - تحقق من وجود سجل تجاري أو توثيق "معروف" قبل الشراء',
          'Not fully sure - check for a commercial registration or "Maroof" verification before buying');
    }
    return tr('تنبيه: هذا المتجر يُظهر علامات احتيال',
        'Warning: this store shows signs of fraud');
  }

  /// أيقونة الحكم حسب درجة الثقة
  IconData _getStatusIcon() {
    if (_noVerdict) return Icons.shield_outlined;
    final score = widget.result.trustScore;
    if (score >= 80) return Icons.verified_rounded;
    if (score >= 50) return Icons.help_outline_rounded;
    return Icons.warning_amber_rounded;
  }

  /// بناء واجهة المستخدم لعرض النتائج
  @override
  Widget build(BuildContext context) {
    final scoreColor = _getScoreColor(widget.result.trustScore);

    return Scaffold(
      backgroundColor: const Color(0xFF0D1117),

      /// شريط العنوان مع زر الرجوع
      appBar: AppBar(
        backgroundColor: const Color(0xFF0D1117),
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back_ios_rounded, color: Colors.white),

          /// الرجوع للشاشة السابقة
          onPressed: () => Navigator.pop(context),
        ),
        title: Text(
          tr('نتيجة التحليل', 'Analysis Result'),
          style: TextStyle(color: Colors.white, fontSize: 18),
        ),
        centerTitle: true,
      ),

      body: SingleChildScrollView(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            /// عرض دائرة تقييم Trust Score
            _buildScoreCircle(scoreColor),

            const SizedBox(height: 24),

            /// عرض الحكم النهائي
            _buildVerdictCard(scoreColor),

            const SizedBox(height: 20),

            /// عرض الرابط الذي تم تحليله
            _buildUrlCard(),

            const SizedBox(height: 20),

            /// عرض تفاصيل الخصائص المستخدمة في التحليل
            _buildFeaturesCard(),

            const SizedBox(height: 20),

            /// زر للعودة وتحليل رابط جديد
            _buildAnalyzeAgainButton(context),
          ],
        ),
      ),
    );
  }

  /// إنشاء دائرة تفاعلية لعرض درجة الثقة
  Widget _buildScoreCircle(Color scoreColor) {
    return Center(
      child: AnimatedBuilder(
        animation: _scoreAnimation,
        builder: (context, child) {
          return SizedBox(
            width: 200,
            height: 200,
            child: CustomPaint(
              /// استخدام CustomPainter لرسم الشكل بشكل مخصص
              painter: _ScoreRingPainter(
                progress: _scoreAnimation.value / 100, // 0.95
                color: scoreColor,
              ),
              child: Center(
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    /// عرض الرقم بشكل متحرك
                    Text(
                      '${_scoreAnimation.value.toInt()}',
                      style: TextStyle(
                        fontSize: 58,
                        fontWeight: FontWeight.w800,
                        color: scoreColor,
                        height: 1,
                      ),
                    ),
                    const SizedBox(height: 4),

                    /// عنوان توضيحي
                    Text(
                      tr('درجة الثقة', 'Trust Score'),
                      style: TextStyle(
                        fontSize: 12,
                        color: Colors.white.withOpacity(0.4),
                        letterSpacing: 1,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }

  /// بطاقة عرض الحكم النهائي
  Widget _buildVerdictCard(Color scoreColor) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: scoreColor.withOpacity(0.1),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: scoreColor.withOpacity(0.3)),
      ),
      child: Column(
        children: [
          Icon(_getStatusIcon(), color: scoreColor, size: 40),
          const SizedBox(height: 12),

          /// نص الحكم
          Text(
            _getStatusText(),
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: scoreColor,
            ),
          ),
          const SizedBox(height: 8),

          /// وصف إضافي
          Text(
            _getStatusDescription(),
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 14,
              color: Colors.white.withOpacity(0.65),
            ),
          ),
        ],
      ),
    );
  }

  /// بطاقة عرض الرابط
  Widget _buildUrlCard() {
    return _buildCard(
      title: tr('الرابط المحلَّل', 'Analyzed URL'),
      icon: Icons.link_rounded,
      child: Text(
        widget.url,
        /// الرابط دايماً يُكتب من اليسار لليمين حتى في الواجهة العربية
        /// (بدونها تنتقل الشرطة "/" لأول الرابط: /https://salla.com)
        textDirection: TextDirection.ltr,
        style: const TextStyle(
          fontSize: 13,
          color: Color(0xFF0A84FF),
          decoration: TextDecoration.underline,
          decorationColor: Color(0xFF0A84FF),
        ),
        overflow: TextOverflow.ellipsis,
        maxLines: 2,
      ),
    );
  }

  /// عرض تفاصيل الخصائص (Features)
  Widget _buildFeaturesCard() {
    final features = widget.result.features;

    /// في حال عدم وجود بيانات، لا يتم عرض البطاقة
    if (features.isEmpty) return const SizedBox.shrink();

    return _buildCard(
      title: tr('تفاصيل التحليل', 'Analysis Details'),
      icon: Icons.analytics_rounded,
      child: Column(
        /// تحويل البيانات من Map إلى عناصر واجهة
        children: features.entries.map((entry) {
          return _buildFeatureRow(entry.key, entry.value);
        }).toList(),
      ),
    );
  }

  /// بناء صف لكل خاصية
  Widget _buildFeatureRow(String key, dynamic value) {
    /// "domain_age_known" للاستخدام الداخلي فقط (نعرف منه هل العمر معروف) - ما نعرضه كسطر
    if (key == 'domain_age_known' || key == 'page_blocked') {
      return const SizedBox.shrink();
    }
    Color valueColor = Colors.white.withOpacity(0.75);

    /// تلوين القيمة حسب نوعها (Boolean)
    if (value is bool) {
      valueColor = value ? const Color(0xFF30D158) : const Color(0xFFFF453A);
    }

    /// الصفحة محجوبة: القيمة غير معروفة، فنعرضها بلون محايد
    if (_isBlocked && _pageKeys.contains(key)) {
      valueColor = Colors.white.withOpacity(0.4);
    }

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        children: [
          /// اسم الخاصية بالعربي
          /// Expanded: ياخذ المساحة الباقية عشان القيمة على اليمين ما تنقطع
          Expanded(
            child: Text(
              _formatKey(key),
              style: TextStyle(
                fontSize: 13,
                color: Colors.white.withOpacity(0.55),
              ),
            ),
          ),

          const SizedBox(width: 12),

          /// قيمة الخاصية
          Text(
            _formatValue(key, value),
            style: TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w500,
              color: valueColor,
            ),
          ),
        ],
      ),
    );
  }

  /// أسماء الخصائص بالعربي بدل الأسماء البرمجية
  /// مثال: "has_ssl" --> "شهادة الأمان (SSL)"
  String _formatKey(String key) {
    final labels = {
      'has_ssl': tr('شهادة الأمان (SSL)', 'SSL certificate'),
      'has_https': tr('اتصال آمن (HTTPS)', 'Secure connection (HTTPS)'),
      'domain_age_days': tr('عمر الدومين', 'Domain age'),
      'has_contact': tr('صفحة تواصل', 'Contact page'),
      'has_about': tr('صفحة "من نحن"', 'About page'),
      'has_privacy': tr('سياسة الخصوصية', 'Privacy policy'),
      'scam_words': tr('كلمات احتيال', 'Scam words'),
      'urgency_words': tr('كلمات استعجال', 'Urgency words'),
    };
    return labels[key] ?? key.replaceAll('_', ' ');
  }

  /// تنسيق القيمة حسب نوعها
  /// المزايا اللي تجي من محتوى الصفحة نفسها
  /// لو الموقع حجب الصفحة، ما نعرف قيمتها فعلاً
  static const _pageKeys = {'has_contact', 'has_about', 'has_privacy', 'scam_words', 'urgency_words'};

  String _formatValue(String key, dynamic value) {
    /// الصفحة محجوبة: ما شفنا المحتوى، فنعرض "—" بدل "لا ✗" الغلط
    if (_isBlocked && _pageKeys.contains(key)) return '—';

    if (value is bool) return value ? tr('نعم ✓', 'Yes ✓') : tr('لا ✗', 'No ✗');

    /// عمر الدومين: نعرضه بالسنين، أو "غير معروف" لو ما قدرنا نعرفه (مثل دومينات .sa)
    if (key == 'domain_age_days') {
      if (widget.result.features['domain_age_known'] == false) {
        return tr('غير معروف', 'Unknown');
      }
      return _formatAge((value as num).toInt());
    }

    /// في الويب كل الأرقام توصل عشرية (0.0) - نحوّلها لعدد صحيح (0)
    if (value is num) return value.toInt().toString();
    return value.toString();
  }

  /// تحويل عدد الأيام إلى سنين أو شهور أو أيام بصيغة عربية
  /// مثال: 3556 --> "9 سنوات" | 60 --> "شهرين" | 10 --> "10 أيام"
  String _formatAge(int days) {
    /// English: صيغة بسيطة (1 year / 9 years)
    if (!AppLang.isArabic.value) {
      if (days >= 365) {
        final years = days ~/ 365;
        return years == 1 ? '1 year' : '$years years';
      }
      if (days >= 30) {
        final months = days ~/ 30;
        return months == 1 ? '1 month' : '$months months';
      }
      return days == 1 ? '1 day' : '$days days';
    }

    /// عربي: صيغة المفرد والمثنى والجمع
    if (days >= 365) {
      final years = days ~/ 365;
      if (years == 1) return 'سنة';
      if (years == 2) return 'سنتين';
      if (years <= 10) return '$years سنوات';
      return '$years سنة';
    }
    if (days >= 30) {
      final months = days ~/ 30;
      if (months == 1) return 'شهر';
      if (months == 2) return 'شهرين';
      if (months <= 10) return '$months أشهر';
      return '$months شهر';
    }
    if (days == 1) return 'يوم';
    if (days == 2) return 'يومين';
    if (days <= 10) return '$days أيام';
    return '$days يوم';
  }

  /// تصميم بطاقة عامة لإعادة استخدامها (تطبيق مبدأ DRY) --> (Don't Repeat Yourself)
  Widget _buildCard({
    required String title,
    required IconData icon,
    required Widget child,
  }) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: const Color(0xFF161B22),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.white.withOpacity(0.08)),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          /// عنوان البطاقة
          Row(
            children: [
              Icon(icon, size: 18, color: const Color(0xFF0A84FF)),
              const SizedBox(width: 8),
              Text(
                title,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: Colors.white,
                ),
              ),
            ],
          ),

          const SizedBox(height: 14),

          /// فاصل بصري
          Divider(color: Colors.white.withOpacity(0.08), height: 1),

          const SizedBox(height: 14),

          /// محتوى البطاقة
          child,
        ],
      ),
    );
  }

  /// زر لإعادة التحليل
  Widget _buildAnalyzeAgainButton(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 52,
      child: OutlinedButton(
        onPressed: () => Navigator.pop(context),
        style: OutlinedButton.styleFrom(
          side: BorderSide(color: Colors.white.withOpacity(0.2)),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
        ),
        child: Text(
          tr('تحليل متجر آخر', 'Analyze another store'),
          style: TextStyle(fontSize: 16, color: Colors.white.withOpacity(0.75)),
        ),
      ),
    );
  }
}

/// ======================================================
/// كلاس مسؤول عن رسم دائرة Trust Score بشكل مخصص
/// ======================================================
/// تم استخدام CustomPainter للحصول على تحكم كامل
/// في شكل الدائرة بدلاً من استخدام عناصر جاهزة.
/// ======================================================
class _ScoreRingPainter extends CustomPainter {
  final double progress;
  final Color color;

  _ScoreRingPainter({required this.progress, required this.color});

  @override
  void paint(Canvas canvas, Size size) {
    /// تحديد مركز الدائرة ونصف القطر
    final center = Offset(size.width / 2, size.height / 2);
    final radius = size.width / 2 - 14;
    const strokeWidth = 14.0;

    /// رسم الخلفية (الحلقة الرمادية)
    final bgPaint = Paint()
      ..color = Colors.white.withOpacity(0.07)
      ..strokeWidth = strokeWidth
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    canvas.drawCircle(center, radius, bgPaint);

    /// رسم الجزء الملون الذي يمثل نسبة التقدم
    final fgPaint = Paint()
      ..shader = SweepGradient(
        startAngle: -3.14159 / 2,
        endAngle: -3.14159 / 2 + 2 * 3.14159,
        colors: [color.withOpacity(0.5), color],
      ).createShader(Rect.fromCircle(center: center, radius: radius))
      ..strokeWidth = strokeWidth
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.round;

    /// رسم القوس حسب نسبة التقدم
    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      -3.14159 / 2,
      progress * 2 * 3.14159,
      false,
      fgPaint,
    );
  }

  /// إعادة الرسم فقط عند تغير القيم لتحسين الأداء
  @override
  bool shouldRepaint(_ScoreRingPainter oldDelegate) {
    return oldDelegate.progress != progress || oldDelegate.color != color;
  }
}
