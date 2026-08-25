/*
 * Interface language.
 *
 * Every visible string is looked up by key, so switching language re-renders
 * the whole interface without a reload. Arabic also flips the document to
 * right-to-left, which Tailwind's logical properties handle for spacing.
 *
 * The choice is kept in localStorage so it survives a refresh.
 */

import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';

export type Language = 'en' | 'ar';

const STORAGE_KEY = 'jobnest_language';

type Dictionary = Record<string, string>;

const en: Dictionary = {
  // Shell and navigation
  'nav.recommendations': 'AI Recommendations',
  'nav.saved': 'Saved Jobs',
  'nav.resume': 'Resume Builder',
  'nav.applications': 'My Applications',
  'nav.assessment': 'Skill Assessment',
  'nav.courses': 'Training Courses',
  'nav.interviews': 'Interviews',
  'nav.messages': 'Messages',
  'nav.assistant': 'Career Assistant',
  'nav.profile': 'My Profile',
  'nav.companyProfile': 'Company Profile',
  'nav.support': 'Help & Support',
  'nav.supportQueue': 'Support Requests',
  'nav.reports': 'Reported Content',
  'nav.settings': 'Settings',
  'nav.dashboard': 'Dashboard',
  'nav.postJob': 'Post a Job',
  'nav.reviewApplicants': 'Review Applicants',
  'nav.supervisorReview': 'Supervisor Review',
  'nav.analytics': 'Analytics',
  'nav.logout': 'Log out',

  'role.seeker': 'Job Seeker',
  'role.employer': 'Employer',
  'role.admin': 'Administrator',

  'title.seeker': 'Find your next step',
  'title.employer': 'Manage your hiring',
  'title.admin': 'Moderate the platform',

  // Authentication
  'auth.welcomeBack': 'Welcome back',
  'auth.loginSubtitle': 'Log in to continue your career trail.',
  'auth.email': 'Enter your email',
  'auth.password': 'Enter your password',
  'auth.rememberMe': 'Remember me',
  'auth.forgotPassword': 'Forgot password?',
  'auth.signIn': 'Sign In',
  'auth.signingIn': 'Signing in…',
  'auth.noAccount': 'No account?',
  'auth.signUpHere': 'Sign up here',
  'auth.startJourney': 'Start your journey',
  'auth.signupSubtitle': 'Create an account to find your next role.',
  'auth.fullName': 'Full name',
  'auth.companyName': 'Company name',
  'auth.emailPlain': 'Email',
  'auth.passwordPlain': 'Password',
  'auth.confirmPassword': 'Confirm password',
  'auth.signUp': 'Sign Up',
  'auth.creatingAccount': 'Creating account…',
  'auth.haveAccount': 'Already have an account?',
  'auth.loginHere': 'Log in here',
  'auth.backToLogin': 'Back to login',
  'auth.forgotTitle': 'Forgot password?',
  'auth.forgotSubtitle':
    "We'll send a single-use reset link, valid for 24 hours, to your email.",
  'auth.sendResetLink': 'Send Reset Link',
  'auth.sending': 'Sending…',
  'auth.resetSent': 'If that email is registered, a reset link has been sent.',

  // Common actions
  'action.save': 'Save',
  'action.saving': 'Saving…',
  'action.cancel': 'Cancel',
  'action.apply': 'Apply',
  'action.applied': 'Applied',
  'action.applying': 'Applying…',
  'action.search': 'Search',
  'action.clear': 'Clear',
  'action.retry': 'Retry',
  'action.send': 'Send',
  'action.back': 'Back',
  'action.loading': 'Loading…',

  // Jobs
  'jobs.title': 'AI Job Recommendations',
  'jobs.subtitle': 'Based on your profile, ranked by fit',
  'jobs.searchPlaceholder': 'Search by title, company or location',
  'jobs.match': '% match',
  'jobs.none': 'No jobs have been published yet.',
  'jobs.finding': 'Finding roles that match your resume…',
  'saved.title': 'Saved Jobs',
  'saved.subtitle': 'Jobs you bookmarked to come back to',
  'saved.none': 'You have not saved any jobs yet. Use the Save button on a recommendation.',

  // Applications
  'applications.title': 'My Applications',
  'applications.subtitle': 'Track every step of your applications',
  'applications.none': 'You have not applied to any jobs yet.',
  'applications.submitted': 'Application submitted',
  'applications.underReview': 'Under review',
  'applications.accepted': 'Accepted',
  'applications.rejected': 'Rejected',
  'applications.pending': 'Decision pending',
  'applications.withdrawn': 'Withdrawn',

  // Resume
  'resume.title': 'Create Your Resume',
  'resume.subtitle': 'Fill in your details — you can edit or download this anytime',
  'resume.fullName': 'Full Name',
  'resume.jobTitle': 'Job Title',
  'resume.experience': 'Experience',
  'resume.education': 'Education',
  'resume.training': 'Training and Courses',
  'resume.projects': 'Projects',
  'resume.languages': 'Languages',
  'resume.interests': 'Interests',
  'resume.skills': 'Skills',
  'resume.skillsHint':
    'Separate skills with commas — these are what your job match score is calculated from.',
  'resume.save': 'Save Resume',
  'resume.template': 'PDF template',
  'resume.download': 'Download PDF',
  'resume.preparing': 'Preparing…',
  'resume.importGitHub': 'Import from GitHub',
  'resume.githubUsername': 'GitHub username',
  'resume.import': 'Import',
  'resume.fetching': 'Fetching…',
  'resume.useDetails': 'Use these details',
  'resume.discard': 'Discard',

  // Settings
  'settings.notifications': 'Email Notifications',
  'settings.notificationsSubtitle': 'Manage when you receive job-related alerts',
  'settings.newJob': 'New job posted in your field',
  'settings.applicationUpdate': 'An update on a job you applied to',
  'settings.weekly': 'Weekly summary',
  'settings.savePreferences': 'Save Preferences',
  'settings.deleteAccount': 'Delete Account',
  'settings.deleteSubtitle': 'This action is permanent and cannot be undone',
  'settings.deleteButton': 'Delete My Account',
  'settings.confirmDelete': "Are you sure? This can't be reversed.",
  'settings.yesDelete': 'Yes, delete',
  'settings.reason': 'Reason for leaving (optional)',
  'settings.language': 'Language',
  'settings.languageSubtitle': 'Choose the language of the interface',
  'settings.languageNote': 'Your choice is remembered on this device.',
  'settings.account': 'Account',
  'settings.accountSubtitle': 'The details this account was created with',
  'settings.name': 'Name',
  'settings.email': 'Email',
  'settings.role': 'Account type',
  'settings.memberSince': 'Member since',
  'settings.emailFixed': 'Your email is your sign-in name and cannot be changed here.',
  'settings.password': 'Password',
  'settings.passwordSubtitle': 'Change the password you sign in with',
  'settings.currentPassword': 'Current password',
  'settings.newPassword': 'New password',
  'settings.confirmNewPassword': 'Confirm new password',
  'settings.changePassword': 'Change Password',
  'settings.passwordChanged': 'Password changed',
  'settings.passwordHint':
    'At least 8 characters. Changing it signs out your other devices.',
  'settings.newApplicant': 'Someone applied to one of your jobs',
  'settings.jobReviewed': 'A supervisor reviewed one of your postings',
  'settings.emailNote':
    'Alerts appear under the bell, and are emailed to you as well.',
  'settings.preferencesSaved': 'Preferences saved',
  'settings.accountDeleted': 'Account deleted',

  // Misc
'auth.twoFactorTitle': 'Check your email',
  'auth.twoFactorSubtitle': 'We sent a six-digit code to',
  'auth.verify': 'Verify',
  'auth.verifying': 'Verifying…',
  'auth.codeExpires': 'The code expires in 10 minutes.',
  'settings.twoFactor': 'Two-Factor Authentication',
  'settings.twoFactorSubtitle': 'Ask for an emailed code as well as your password',
  'settings.twoFactorOn': 'Two-factor authentication is on',
  'settings.twoFactorOff': 'Two-factor authentication is off',
  'settings.on': 'On',
  'settings.off': 'Off',
  'settings.twoFactorHint': 'You will be sent a code by email each time you sign in.',
  'settings.twoFactorEnable': 'Turn On',
  'settings.twoFactorDisable': 'Turn Off',
  'settings.codeSentTo': 'Code sent to',
  'settings.confirmPassword': 'Enter your password to turn this off.',
  'settings.twoFactorSmsNote': 'Codes are sent by email. SMS delivery is not available.',
'reset.title': 'Choose a new password',
  'reset.subtitle': 'Enter a new password for your account.',
  'reset.submit': 'Set New Password',
  'reset.hint': 'At least 8 characters, and not something easy to guess.',
  'reset.mismatch': 'The two passwords do not match.',
  'reset.doneTitle': 'Password updated',
  'reset.doneSubtitle': 'You can now sign in with your new password.',
  'notifications.title': 'Notifications',
  'notifications.empty': 'No notifications yet.',
  'notifications.markAllRead': 'Mark all read',
  'support.title': 'Contact Support',
};

const ar: Dictionary = {
  // Shell and navigation
  'nav.recommendations': 'توصيات الذكاء الاصطناعي',
  'nav.saved': 'الوظائف المحفوظة',
  'nav.resume': 'منشئ السيرة الذاتية',
  'nav.applications': 'طلباتي',
  'nav.assessment': 'تقييم المهارات',
  'nav.courses': 'الدورات التدريبية',
  'nav.interviews': 'المقابلات',
  'nav.messages': 'الرسائل',
  'nav.assistant': 'المساعد المهني',
  'nav.profile': 'ملفي الشخصي',
  'nav.companyProfile': 'ملف الشركة',
  'nav.support': 'المساعدة والدعم',
  'nav.supportQueue': 'طلبات الدعم',
  'nav.reports': 'المحتوى المُبلّغ عنه',
  'nav.settings': 'الإعدادات',
  'nav.dashboard': 'لوحة التحكم',
  'nav.postJob': 'نشر وظيفة',
  'nav.reviewApplicants': 'مراجعة المتقدمين',
  'nav.supervisorReview': 'مراجعة المشرف',
  'nav.analytics': 'التحليلات',
  'nav.logout': 'تسجيل الخروج',

  'role.seeker': 'باحث عن عمل',
  'role.employer': 'صاحب عمل',
  'role.admin': 'مسؤول',

  'title.seeker': 'ابحث عن خطوتك التالية',
  'title.employer': 'إدارة التوظيف',
  'title.admin': 'إدارة المنصة',

  // Authentication
  'auth.welcomeBack': 'مرحباً بعودتك',
  'auth.loginSubtitle': 'سجّل الدخول لمتابعة مسارك المهني.',
  'auth.email': 'أدخل بريدك الإلكتروني',
  'auth.password': 'أدخل كلمة المرور',
  'auth.rememberMe': 'تذكرني',
  'auth.forgotPassword': 'نسيت كلمة المرور؟',
  'auth.signIn': 'تسجيل الدخول',
  'auth.signingIn': 'جارٍ تسجيل الدخول…',
  'auth.noAccount': 'ليس لديك حساب؟',
  'auth.signUpHere': 'سجّل هنا',
  'auth.startJourney': 'ابدأ رحلتك',
  'auth.signupSubtitle': 'أنشئ حساباً للعثور على وظيفتك القادمة.',
  'auth.fullName': 'الاسم الكامل',
  'auth.companyName': 'اسم الشركة',
  'auth.emailPlain': 'البريد الإلكتروني',
  'auth.passwordPlain': 'كلمة المرور',
  'auth.confirmPassword': 'تأكيد كلمة المرور',
  'auth.signUp': 'إنشاء حساب',
  'auth.creatingAccount': 'جارٍ إنشاء الحساب…',
  'auth.haveAccount': 'لديك حساب بالفعل؟',
  'auth.loginHere': 'سجّل الدخول هنا',
  'auth.backToLogin': 'العودة لتسجيل الدخول',
  'auth.forgotTitle': 'نسيت كلمة المرور؟',
  'auth.forgotSubtitle':
    'سنرسل رابط إعادة تعيين صالحاً لمرة واحدة ولمدة ٢٤ ساعة إلى بريدك الإلكتروني.',
  'auth.sendResetLink': 'إرسال رابط إعادة التعيين',
  'auth.sending': 'جارٍ الإرسال…',
  'auth.resetSent': 'إذا كان البريد مسجلاً، فقد تم إرسال رابط إعادة التعيين.',

  // Common actions
  'action.save': 'حفظ',
  'action.saving': 'جارٍ الحفظ…',
  'action.cancel': 'إلغاء',
  'action.apply': 'تقديم',
  'action.applied': 'تم التقديم',
  'action.applying': 'جارٍ التقديم…',
  'action.search': 'بحث',
  'action.clear': 'مسح',
  'action.retry': 'إعادة المحاولة',
  'action.send': 'إرسال',
  'action.back': 'رجوع',
  'action.loading': 'جارٍ التحميل…',

  // Jobs
  'jobs.title': 'وظائف موصى بها',
  'jobs.subtitle': 'بناءً على ملفك الشخصي، مرتبة حسب التوافق',
  'jobs.searchPlaceholder': 'ابحث بالمسمى أو الشركة أو الموقع',
  'jobs.match': '٪ توافق',
  'jobs.none': 'لم يتم نشر أي وظائف بعد.',
  'jobs.finding': 'جارٍ البحث عن وظائف تناسب سيرتك الذاتية…',
  'saved.title': 'الوظائف المحفوظة',
  'saved.subtitle': 'الوظائف التي حفظتها للرجوع إليها',
  'saved.none': 'لم تحفظ أي وظيفة بعد. استخدم زر الحفظ على أي توصية.',

  // Applications
  'applications.title': 'طلباتي',
  'applications.subtitle': 'تابع كل خطوة من خطوات طلباتك',
  'applications.none': 'لم تتقدم لأي وظيفة بعد.',
  'applications.submitted': 'تم إرسال الطلب',
  'applications.underReview': 'قيد المراجعة',
  'applications.accepted': 'مقبول',
  'applications.rejected': 'مرفوض',
  'applications.pending': 'بانتظار القرار',
  'applications.withdrawn': 'تم السحب',

  // Resume
  'resume.title': 'أنشئ سيرتك الذاتية',
  'resume.subtitle': 'املأ بياناتك — يمكنك تعديلها أو تنزيلها في أي وقت',
  'resume.fullName': 'الاسم الكامل',
  'resume.jobTitle': 'المسمى الوظيفي',
  'resume.experience': 'الخبرة',
  'resume.education': 'التعليم',
  'resume.training': 'الدورات والشهادات',
  'resume.projects': 'المشاريع',
  'resume.languages': 'اللغات',
  'resume.interests': 'الاهتمامات',
  'resume.skills': 'المهارات',
  'resume.skillsHint': 'افصل بين المهارات بفواصل — تُحتسب نسبة التوافق منها.',
  'resume.save': 'حفظ السيرة الذاتية',
  'resume.template': 'قالب PDF',
  'resume.download': 'تنزيل PDF',
  'resume.preparing': 'جارٍ التحضير…',
  'resume.importGitHub': 'استيراد من GitHub',
  'resume.githubUsername': 'اسم المستخدم في GitHub',
  'resume.import': 'استيراد',
  'resume.fetching': 'جارٍ الجلب…',
  'resume.useDetails': 'استخدم هذه البيانات',
  'resume.discard': 'تجاهل',

  // Settings
  'settings.notifications': 'إشعارات البريد الإلكتروني',
  'settings.notificationsSubtitle': 'تحكم في وقت استلام التنبيهات',
  'settings.newJob': 'وظيفة جديدة في مجالك',
  'settings.applicationUpdate': 'تحديث على وظيفة تقدمت لها',
  'settings.weekly': 'الملخص الأسبوعي',
  'settings.savePreferences': 'حفظ التفضيلات',
  'settings.deleteAccount': 'حذف الحساب',
  'settings.deleteSubtitle': 'هذا الإجراء نهائي ولا يمكن التراجع عنه',
  'settings.deleteButton': 'حذف حسابي',
  'settings.confirmDelete': 'هل أنت متأكد؟ لا يمكن التراجع عن هذا.',
  'settings.yesDelete': 'نعم، احذف',
  'settings.reason': 'سبب المغادرة (اختياري)',
  'settings.language': 'اللغة',
  'settings.languageSubtitle': 'اختر لغة الواجهة',
  'settings.languageNote': 'يتم حفظ اختيارك على هذا الجهاز.',
  'settings.account': 'الحساب',
  'settings.accountSubtitle': 'البيانات التي أُنشئ بها هذا الحساب',
  'settings.name': 'الاسم',
  'settings.email': 'البريد الإلكتروني',
  'settings.role': 'نوع الحساب',
  'settings.memberSince': 'عضو منذ',
  'settings.emailFixed': 'بريدك الإلكتروني هو اسم الدخول ولا يمكن تغييره هنا.',
  'settings.password': 'كلمة المرور',
  'settings.passwordSubtitle': 'غيّر كلمة المرور التي تسجّل الدخول بها',
  'settings.currentPassword': 'كلمة المرور الحالية',
  'settings.newPassword': 'كلمة المرور الجديدة',
  'settings.confirmNewPassword': 'تأكيد كلمة المرور الجديدة',
  'settings.changePassword': 'تغيير كلمة المرور',
  'settings.passwordChanged': 'تم تغيير كلمة المرور',
  'settings.passwordHint':
    'ثمانية أحرف على الأقل. تغييرها يسجّل خروج أجهزتك الأخرى.',
  'settings.newApplicant': 'تقدّم شخص إلى إحدى وظائفك',
  'settings.jobReviewed': 'راجع المشرف إحدى وظائفك',
  'settings.emailNote': 'تظهر التنبيهات تحت الجرس وتُرسل إلى بريدك أيضاً.',
  'settings.preferencesSaved': 'تم حفظ التفضيلات',
  'settings.accountDeleted': 'تم حذف الحساب',

  // Misc
'auth.twoFactorTitle': 'تحقق من بريدك الإلكتروني',
  'auth.twoFactorSubtitle': 'أرسلنا رمزاً من ستة أرقام إلى',
  'auth.verify': 'تحقق',
  'auth.verifying': 'جارٍ التحقق…',
  'auth.codeExpires': 'تنتهي صلاحية الرمز خلال ١٠ دقائق.',
  'settings.twoFactor': 'المصادقة الثنائية',
  'settings.twoFactorSubtitle': 'اطلب رمزاً عبر البريد بالإضافة إلى كلمة المرور',
  'settings.twoFactorOn': 'المصادقة الثنائية مفعّلة',
  'settings.twoFactorOff': 'المصادقة الثنائية غير مفعّلة',
  'settings.on': 'مفعّل',
  'settings.off': 'غير مفعّل',
  'settings.twoFactorHint': 'سيصلك رمز عبر البريد في كل مرة تسجّل فيها الدخول.',
  'settings.twoFactorEnable': 'تفعيل',
  'settings.twoFactorDisable': 'إيقاف',
  'settings.codeSentTo': 'أُرسل الرمز إلى',
  'settings.confirmPassword': 'أدخل كلمة المرور لإيقاف هذه الميزة.',
  'settings.twoFactorSmsNote': 'تُرسل الرموز عبر البريد الإلكتروني. الإرسال عبر الرسائل النصية غير متاح.',
'reset.title': 'اختر كلمة مرور جديدة',
  'reset.subtitle': 'أدخل كلمة مرور جديدة لحسابك.',
  'reset.submit': 'تعيين كلمة المرور',
  'reset.hint': 'ثمانية أحرف على الأقل، وليست سهلة التخمين.',
  'reset.mismatch': 'كلمتا المرور غير متطابقتين.',
  'reset.doneTitle': 'تم تحديث كلمة المرور',
  'reset.doneSubtitle': 'يمكنك الآن تسجيل الدخول بكلمة المرور الجديدة.',
  'notifications.title': 'الإشعارات',
  'notifications.empty': 'لا توجد إشعارات بعد.',
  'notifications.markAllRead': 'تعليم الكل كمقروء',
  'support.title': 'تواصل مع الدعم',
};

const dictionaries: Record<Language, Dictionary> = { en, ar };

interface LanguageContextValue {
  language: Language;
  setLanguage: (l: Language) => void;
  /** Look up a string by key, falling back to English then to the key. */
  t: (key: string) => string;
  isRTL: boolean;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

function readStoredLanguage(): Language {
  const stored = localStorage.getItem(STORAGE_KEY);
  return stored === 'ar' ? 'ar' : 'en';
}

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguageState] = useState<Language>(readStoredLanguage);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, language);
    // Direction and lang belong on the document so the browser handles text
    // direction, punctuation mirroring and form controls correctly.
    document.documentElement.lang = language;
    document.documentElement.dir = language === 'ar' ? 'rtl' : 'ltr';
  }, [language]);

  const setLanguage = useCallback((next: Language) => setLanguageState(next), []);

  const t = useCallback(
    (key: string) => dictionaries[language][key] ?? en[key] ?? key,
    [language],
  );

  return (
    <LanguageContext.Provider
      value={{ language, setLanguage, t, isRTL: language === 'ar' }}
    >
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error('useLanguage must be used inside a LanguageProvider');
  return context;
}

/** Switches the interface between English and Arabic. */
export function LanguageToggle({ compact = false }: { compact?: boolean }) {
  const { language, setLanguage } = useLanguage();
  return (
    <div className="bg-[#F5F6F2] rounded-lg p-1 flex text-xs font-semibold">
      {(['en', 'ar'] as const).map((code) => (
        <button
          key={code}
          type="button"
          onClick={() => setLanguage(code)}
          className={`${compact ? 'px-2.5' : 'flex-1'} py-1.5 rounded-md transition ${
            language === code ? 'bg-white shadow text-[#12141C]' : 'text-[#8B8F82]'
          }`}
        >
          {code === 'en' ? 'English' : 'العربية'}
        </button>
      ))}
    </div>
  );
}
