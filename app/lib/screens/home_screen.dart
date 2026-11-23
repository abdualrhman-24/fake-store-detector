import 'package:flutter/material.dart';
import 'package:flutter_application_1/service/api_service.dart';
import 'result_screen.dart';
import '../lang.dart';

/// في هذه الشاشة يبدأ تفاعل المستخدم مع النظام، حيث يقوم
/// بإدخال رابط المتجر الإلكتروني ومن ثم طلب تحليله.
/// تعتمد الشاشة على StatefulWidget لأن عناصر الواجهة
/// تتغير ديناميكياً مثل حالة التحميل وظهور الأخطاء.
/// StatelessWidget --> (نص ثابت لا يتغير)
/// StatefulWidget--> (يتغير مع التفاعل مثل زر (loading))
class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  /// هذه الدالة مسؤولة عن إنشاء كائن الـ State المرتبط بالشاشة،
  /// والذي يحتوي على جميع البيانات المتغيرة والمنطق الخاص بها.
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

/// هذا الكلاس يمثل الحالة الفعلية للشاشة ويحتوي على
/// المتغيرات والدوال التي تدير التفاعل مع المستخدم.
class _HomeScreenState extends State<HomeScreen>
    with SingleTickerProviderStateMixin {

  /// يستخدم للتحكم في حقل إدخال الرابط، مثل قراءة القيمة أو تعديلها.
  final TextEditingController _urlController = TextEditingController();

  /// مفتاح يُستخدم لإدارة حالة الـ Form والتحقق من صحة البيانات المدخلة.
  final GlobalKey<FormState> _formKey = GlobalKey<FormState>();

  /// متغير لتتبع حالة الزر (هل النظام في وضع تحميل أم لا).
  bool _isLoading = false;

  /// مسؤول عن التحكم في الأنيميشن داخل الشاشة.
  late AnimationController _animationController;

  /// يمثل حركة الظهور التدريجي لعناصر الواجهة.
  late Animation<double> _fadeAnimation;

  /// يتم تنفيذ هذه الدالة مرة واحدة عند إنشاء الشاشة،
  /// ونستخدمها لتهيئة القيم الأولية مثل الأنيميشن.
  @override
  void initState() {
    super.initState();

    /// تهيئة الـ AnimationController مع تحديد مدة الحركة.
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 1200),
      vsync: this,
    );

    /// تعريف حركة الظهور من شفاف إلى واضح بشكل تدريجي.
    _fadeAnimation = Tween<double>(begin: 0.0, end: 1.0).animate(
      CurvedAnimation(
        parent: _animationController,
        curve: Curves.easeInOut,
      ),
    );

    /// بدء تنفيذ الأنيميشن عند فتح الشاشة.
    _animationController.forward();
  }

  /// يتم استدعاء هذه الدالة عند إغلاق الشاشة،
  /// ويتم استخدامها لتحرير الموارد ومنع تسرب الذاكرة.
  @override
  void dispose() {
    _urlController.dispose();
    _animationController.dispose();
    super.dispose();
  }

  /// دالة مخصصة للتحقق من صحة الرابط المدخل من المستخدم.
  /// تعيد رسالة خطأ في حال كان الإدخال غير صحيح،
  /// أو null إذا كان الإدخال سليم.
  String? _validateUrl(String? value) {
    if (value == null || value.isEmpty) {
      return tr('الرجاء إدخال رابط المتجر', 'Please enter the store URL');
    }

    if (!value.startsWith('http://') && !value.startsWith('https://')) {
      return tr('الرابط لازم يبدأ بـ https:// أو http://', 'URL must start with https:// or http://');
    }

    final uri = Uri.tryParse(value);
    if (uri == null || uri.host.isEmpty) {
      return tr('الرابط غير صحيح', 'Invalid URL');
    }

    return null;
  }

  /// هذه هي الدالة الأساسية في الشاشة،
  /// حيث يتم استدعاؤها عند ضغط المستخدم على زر "تحليل".
  /// تقوم بإرسال الرابط إلى الـ API واستقبال نتيجة التحليل.
  Future<void> _analyzeStore() async {

    /// التحقق أولاً من صحة بيانات النموذج قبل الإرسال.
    if (!_formKey.currentState!.validate()) return;

    /// تحديث الواجهة لإظهار حالة التحميل.
    setState(() => _isLoading = true);

    try {
      final url = _urlController.text.trim();/// يحذف المسافات الزايده

      /// استدعاء خدمة الـ API لتحليل الرابط باستخدام الذكاء الاصطناعي.
      final result = await ApiService.analyzeStore(url);

      /// التأكد من أن الشاشة لا تزال موجودة قبل الانتقال.
      if (!mounted) return;

      /// الانتقال إلى شاشة عرض النتيجة مع تمرير البيانات.
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (context) => ResultScreen(url: url, result: result),
        ),
      );
    } catch (e) {

      /// في حال حدوث خطأ، يتم عرض رسالة للمستخدم.
      if (!mounted) return;
      _showErrorSnackBar(e.toString());
    } finally {

      /// إعادة الزر إلى حالته الطبيعية بعد انتهاء العملية.
      if (mounted) setState(() => _isLoading = false);
    }
  }

  /// تستخدم هذه الدالة لعرض رسالة خطأ للمستخدم
  /// على شكل SnackBar في أسفل الشاشة.
  void _showErrorSnackBar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(message),
        backgroundColor: Colors.red.shade800,
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    );
  }

  /// هذه الدالة مسؤولة عن بناء واجهة المستخدم،
  /// ويتم استدعاؤها في كل مرة تتغير فيها حالة الشاشة.
  @override
  Widget build(BuildContext context) {

    /// الحصول على أبعاد الشاشة لاستخدامها في التصميم.
    final size = MediaQuery.of(context).size;
    /// لون خلفية الشاشه
    return Scaffold( 
      backgroundColor: const Color(0xFF0D1117),
      
      /// شريط علوي شفاف فيه زر تبديل اللغة 🌐
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          TextButton.icon(
            /// setState: يعيد رسم الشاشة بالنصوص الجديدة بعد تبديل اللغة
            onPressed: () => setState(AppLang.toggle),
            icon: const Icon(Icons.language_rounded, color: Colors.white70),
            label: Text(
              tr('English', 'عربي'),
              style: const TextStyle(color: Colors.white70),
            ),
          ),
          const SizedBox(width: 8),
        ],
      ),

      body: SafeArea(
        child: FadeTransition(
          opacity: _fadeAnimation,

          child: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),

            child: Column(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                SizedBox(height: size.height * 0.06),

                /// عرض أيقونة الحماية (تعبر عن فكرة التطبيق).
                _buildShieldIcon(),

                const SizedBox(height: 24),

                /// عنوان التطبيق مع وصف مختصر للفكرة.
                _buildHeader(),

                const SizedBox(height: 48),

                /// نموذج إدخال رابط المتجر.
                _buildInputForm(),

                const SizedBox(height: 24),

                /// زر بدء عملية التحليل.
                _buildAnalyzeButton(),

                const SizedBox(height: 32),

                /// نص توضيحي بسيط للمستخدم عن آلية العمل.
                _buildHintText(),
              ],
            ),
          ),
        ),
      ),
    );
  }

  /// بناء أيقونة الدرع التي تمثل عنصر الأمان في النظام.
  Widget _buildShieldIcon() {
    return Container(
      width: 100,
      height: 100,
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFF0A84FF), Color(0xFF5E5CE6)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        shape: BoxShape.circle,
        boxShadow: [
          BoxShadow(
            color: const Color(0xFF0A84FF).withOpacity(0.4),
            blurRadius: 20,
            spreadRadius: 5,
          ),
        ],
      ),
      child: const Icon(Icons.security_rounded, size: 52, color: Colors.white),
    );
  }

  /// بناء العنوان الرئيسي مع الوصف.
  Widget _buildHeader() {
    return Column(
      children: [
        const Text(
          'Fake Store Detector',
          style: TextStyle(
            fontSize: 28,
            fontWeight: FontWeight.bold,
            color: Colors.white,
            letterSpacing: 0.5,
          ),
        ),
        const SizedBox(height: 10),
        Text(
          tr('ادخل رابط المتجر لنتحقق من صحته\nبالذكاء الاصطناعي',
              'Enter a store URL and let AI\ncheck if it can be trusted'),
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 15,
            color: Colors.white.withOpacity(0.55),
            height: 1.6,
          ),
        ),
      ],
    );
  }

  /// إنشاء حقل إدخال الرابط مع التحقق من صحته.
  Widget _buildInputForm() {
    return Form(
      key: _formKey,
      child: TextFormField(
        controller: _urlController,
        validator: _validateUrl,
        keyboardType: TextInputType.url,
        
        /// زر "انتقال" في الكيبورد (في الجوال) بدل "التالي"
        textInputAction: TextInputAction.go,

        /// لما يضغط المستخدم Enter يبدأ التحليل مباشرة
        /// بدون ما يحتاج يضغط زر "تحليل المتجر"
        onFieldSubmitted: (_) {
          if (!_isLoading) _analyzeStore();
        },
        style: const TextStyle(color: Colors.white, fontSize: 15),
        decoration: InputDecoration(
          hintText: 'https://example.com',
          hintStyle: TextStyle(color: Colors.white.withOpacity(0.3)),
          prefixIcon: Icon(
            Icons.link_rounded,
            color: const Color(0xFF0A84FF).withOpacity(0.8),
          ),
          filled: true,
          fillColor: const Color(0xFF161B22),
          border: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
          ),
          enabledBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
          ),
          focusedBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: const BorderSide(color: Color(0xFF0A84FF), width: 1.5),
          ),
          errorBorder: OutlineInputBorder(
            borderRadius: BorderRadius.circular(14),
            borderSide: BorderSide(color: Colors.red.shade400),
          ),
          contentPadding: const EdgeInsets.symmetric(
            horizontal: 16,
            vertical: 18,
          ),
        ),
      ),
    );
  }

  /// إنشاء زر التحليل مع تغيير حالته حسب عملية التنفيذ.
  Widget _buildAnalyzeButton() {
    return SizedBox(
      width: double.infinity,
      height: 56,
      child: ElevatedButton(
        onPressed: _isLoading ? null : _analyzeStore,

        style: ElevatedButton.styleFrom(
          backgroundColor: const Color(0xFF0A84FF),
          disabledBackgroundColor: const Color(0xFF0A84FF).withOpacity(0.5),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
          elevation: 0,
        ),

        /// عرض مؤشر تحميل أثناء التنفيذ أو النص في الحالة العادية.
        child: _isLoading
            ? const SizedBox(
                width: 24,
                height: 24,
                child: CircularProgressIndicator(
                  color: Colors.white,
                  strokeWidth: 2.5,
                ),
              )
            : Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  const Icon(Icons.search_rounded, color: Colors.white, size: 22),
                  const SizedBox(width: 10),
                  Text(
                    tr('تحليل المتجر', 'Analyze Store'),
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 17,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ],
              ),
      ),
    );
  }

  /// عرض نص إرشادي بسيط يوضح فكرة التحليل للمستخدم.
  Widget _buildHintText() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Icon(
          Icons.info_outline_rounded,
          size: 14,
          color: Colors.white.withOpacity(0.35),
        ),
        const SizedBox(width: 6),
        Text(
          tr('يستخدم الذكاء الاصطناعي لتحليل أكثر من 20 ميزة',
              'AI analyzes more than 20 features of the website'),
          style: TextStyle(fontSize: 12, color: Colors.white.withOpacity(0.35)),
        ),
      ],
    );
  }
}