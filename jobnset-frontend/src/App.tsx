import { useCallback, useEffect, useState } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  BarChart3,
  Bell,
  BellOff,
  Bookmark,
  Briefcase,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  Eye,
  EyeOff,
  FileText,
  Flag,
  GraduationCap,
  LifeBuoy,
  Lock,
  LogOut,
  Mail,
  Menu,
  MessageCircle,
  MessageSquare,
  Plus,
  Settings as SettingsIcon,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
  Users,
  Video,
  X,
  type LucideIcon,
} from 'lucide-react';

import { AuthProvider, useAuth } from './auth';
import { LanguageProvider, LanguageToggle, useLanguage } from './i18n';
import { authApi, notificationsApi } from './api/services';
import { useAction } from './useApi';
import type { Notification, Role, TwoFactorChallenge, User } from './types';
import {
  Button,
  Card,
  ErrorNote,
  Field,
  Logo,
  useFonts,
  styles,
  extractLink,
  relativeTime,
} from './ui';
import {
  ApplicationsView,
  AssessmentsView,
  ChatAI,
  CoursesView,
  RecommendationsView,
  ResumeBuilder,
  SavedJobsView,
} from './views/seeker';
import { SettingsView } from './views/settings';
import { EmployerProfileView, SeekerProfileView } from './views/profile';
import { DashboardView } from './views/dashboard';
import { InterviewsView, MessagesView, SupportView } from './views/messages';
import { CompanyView } from './views/company';
import { ReportsQueueView } from './views/report';
import { ResetPasswordScreen, readResetLink } from './views/resetPassword';
import {
  PostJobView,
  ReviewApplicantsView,
  SupervisorReviewView,
} from './views/employer';

/* ============================== APP ============================== */

export default function JobnestApp() {
  return (
    <LanguageProvider>
      <AuthProvider>
        <Root />
      </AuthProvider>
    </LanguageProvider>
  );
}

function Root() {
  useFonts();
  const { user, initialising } = useAuth();
  const [authScreen, setAuthScreen] = useState<AuthScreen>('login');
  // A reset link arrives as ?uid=…&token=…, which stands in for a route.
  const [resetLink, setResetLink] = useState(readResetLink);

  if (resetLink) {
    return (
      <ResetPasswordScreen
        uid={resetLink.uid}
        token={resetLink.token}
        onDone={() => setResetLink(null)}
      />
    );
  }

  if (initialising) {
    return (
      <div
        className="min-h-screen bg-[#F5F6F2] flex items-center justify-center"
        style={styles.body}
      >
        <Logo size="text-3xl" />
      </div>
    );
  }

  if (!user) {
    return <AuthScreens screen={authScreen} setScreen={setAuthScreen} />;
  }

  return <Dashboard user={user} />;
}

/* ============================ AUTH ============================ */

type AuthScreen = 'login' | 'signup' | 'forgot';

function AuthScreens({
  screen,
  setScreen,
}: {
  screen: AuthScreen;
  setScreen: (s: AuthScreen) => void;
}) {
  const { login, completeTwoFactor, register } = useAuth();
  const { t } = useLanguage();
  const [showPw, setShowPw] = useState(false);

  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const loginAction = useAction();

  // Set once the password is accepted but a code is still needed.
  const [pendingTwoFactor, setPendingTwoFactor] = useState<TwoFactorChallenge | null>(null);
  const [code, setCode] = useState('');
  const codeAction = useAction();

  const [signupForm, setSignupForm] = useState({
    full_name: '',
    email: '',
    password: '',
    password_confirm: '',
    role: 'SEEKER' as Role,
    company_name: '',
  });
  const signupAction = useAction();

  const [resetEmail, setResetEmail] = useState('');
  const [resetSent, setResetSent] = useState(false);
  const resetAction = useAction();

  const submitLogin = () =>
    loginAction.run(async () => {
      const challenge = await login(loginForm.email, loginForm.password);
      // A challenge means the account needs a code before a session exists.
      if (challenge) setPendingTwoFactor(challenge);
    });

  const submitCode = () =>
    codeAction.run(() => completeTwoFactor(pendingTwoFactor!.challenge, code));

  const submitSignup = () =>
    signupAction.run(() =>
      register({
        ...signupForm,
        company_name:
          signupForm.role === 'EMPLOYER' ? signupForm.company_name : undefined,
      }),
    );

  const submitReset = () =>
    resetAction.run(async () => {
      await authApi.requestPasswordReset(resetEmail);
      setResetSent(true);
    });

  return (
    <div
      className="min-h-screen bg-[#F5F6F2] flex items-center justify-center p-6"
      style={styles.body}
    >
      <div className="w-full max-w-sm">
        <div className="flex justify-center mb-4">
          <Logo size="text-3xl" />
        </div>
        <div className="flex justify-center mb-6">
          <LanguageToggle compact />
        </div>
        <Card className="p-7">
          {/* Second step of signing in, shown instead of the password form. */}
          {pendingTwoFactor && (
            <>
              <button
                onClick={() => {
                  setPendingTwoFactor(null);
                  setCode('');
                }}
                className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
              >
                <ArrowLeft size={13} /> {t('auth.backToLogin')}
              </button>
              <div className="w-10 h-10 rounded-full bg-[#E9EEFD] flex items-center justify-center mb-3">
                <ShieldCheck size={20} className="text-[#2049E0]" />
              </div>
              <h1 className="text-lg font-bold text-[#12141C] mb-1" style={styles.display}>
                {t('auth.twoFactorTitle')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">
                {t('auth.twoFactorSubtitle')}{' '}
                <span className="font-semibold text-[#12141C]">
                  {pendingTwoFactor.sent_to}
                </span>
              </p>
              <form
                className="space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  submitCode();
                }}
              >
                <input
                  autoFocus
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  maxLength={6}
                  placeholder="000000"
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                  className="w-full text-center tracking-[0.5em] text-xl font-bold px-3 py-3 rounded-lg border border-[#DCDFD6] bg-white text-[#12141C] outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15"
                  style={styles.mono}
                />
                {codeAction.error && <ErrorNote message={codeAction.error} />}
                <Button
                  variant="green"
                  className="w-full mt-2"
                  type="submit"
                  disabled={codeAction.pending || code.length < 6}
                >
                  {codeAction.pending ? t('auth.verifying') : t('auth.verify')}
                </Button>
              </form>
              <p className="text-center text-xs text-[#A6AA9C] mt-4">
                {t('auth.codeExpires')}
              </p>
            </>
          )}

          {!pendingTwoFactor && screen === 'login' && (
            <>
              <h1 className="text-lg font-bold text-[#12141C] mb-1" style={styles.display}>
                {t('auth.welcomeBack')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">{t('auth.loginSubtitle')}</p>
              <form
                className="space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  submitLogin();
                }}
              >
                <Field
                  icon={Mail}
                  placeholder={t('auth.email')}
                  type="email"
                  autoComplete="email"
                  value={loginForm.email}
                  onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })}
                />
                <div className="relative">
                  <Field
                    icon={Lock}
                    placeholder={t('auth.password')}
                    type={showPw ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={loginForm.password}
                    onChange={(e) =>
                      setLoginForm({ ...loginForm, password: e.target.value })
                    }
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw(!showPw)}
                    className="absolute end-3 top-1/2 -translate-y-1/2 text-[#A6AA9C]"
                  >
                    {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <div className="flex items-center justify-between text-xs">
                  <label className="flex items-center gap-1.5 text-[#5B5F52]">
                    <input type="checkbox" className="accent-[#2049E0]" />{' '}
                    {t('auth.rememberMe')}
                  </label>
                  <button
                    type="button"
                    onClick={() => setScreen('forgot')}
                    className="text-[#2049E0] font-semibold"
                  >
                    {t('auth.forgotPassword')}
                  </button>
                </div>
                {loginAction.error && <ErrorNote message={loginAction.error} />}
                <Button
                  variant="green"
                  className="w-full mt-2"
                  type="submit"
                  disabled={loginAction.pending}
                >
                  {loginAction.pending ? t('auth.signingIn') : t('auth.signIn')}{' '}
                  <ArrowRight size={15} />
                </Button>
              </form>
              <p className="text-center text-xs text-[#8B8F82] mt-5">
                {t('auth.noAccount')}{' '}
                <button
                  onClick={() => setScreen('signup')}
                  className="text-[#2049E0] font-semibold"
                >
                  {t('auth.signUpHere')}
                </button>
              </p>
            </>
          )}

          {!pendingTwoFactor && screen === 'signup' && (
            <>
              <h1 className="text-lg font-bold text-[#12141C] mb-1" style={styles.display}>
                {t('auth.startJourney')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">{t('auth.signupSubtitle')}</p>
              <form
                className="space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  submitSignup();
                }}
              >
                {/* The account type decides which side of the platform you see. */}
                <div className="bg-[#F5F6F2] rounded-lg p-1 flex text-xs font-semibold">
                  {(['SEEKER', 'EMPLOYER'] as const).map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => setSignupForm({ ...signupForm, role: r })}
                      className={`flex-1 py-1.5 rounded-md transition ${
                        signupForm.role === r
                          ? 'bg-white shadow text-[#12141C]'
                          : 'text-[#8B8F82]'
                      }`}
                    >
                      {r === 'SEEKER' ? t('role.seeker') : t('role.employer')}
                    </button>
                  ))}
                </div>
                <Field
                  icon={UserIcon}
                  placeholder={t('auth.fullName')}
                  value={signupForm.full_name}
                  onChange={(e) =>
                    setSignupForm({ ...signupForm, full_name: e.target.value })
                  }
                />
                {signupForm.role === 'EMPLOYER' && (
                  <Field
                    icon={Briefcase}
                    placeholder={t('auth.companyName')}
                    value={signupForm.company_name}
                    onChange={(e) =>
                      setSignupForm({ ...signupForm, company_name: e.target.value })
                    }
                  />
                )}
                <Field
                  icon={Mail}
                  placeholder={t('auth.emailPlain')}
                  type="email"
                  autoComplete="email"
                  value={signupForm.email}
                  onChange={(e) => setSignupForm({ ...signupForm, email: e.target.value })}
                />
                <Field
                  icon={Lock}
                  placeholder={t('auth.passwordPlain')}
                  type="password"
                  autoComplete="new-password"
                  value={signupForm.password}
                  onChange={(e) =>
                    setSignupForm({ ...signupForm, password: e.target.value })
                  }
                />
                <Field
                  icon={Lock}
                  placeholder={t('auth.confirmPassword')}
                  type="password"
                  autoComplete="new-password"
                  value={signupForm.password_confirm}
                  onChange={(e) =>
                    setSignupForm({ ...signupForm, password_confirm: e.target.value })
                  }
                />
                {signupAction.error && <ErrorNote message={signupAction.error} />}
                <Button
                  variant="green"
                  className="w-full mt-2"
                  type="submit"
                  disabled={signupAction.pending}
                >
                  {signupAction.pending ? t('auth.creatingAccount') : t('auth.signUp')}{' '}
                  <ArrowRight size={15} />
                </Button>
              </form>
              <p className="text-center text-xs text-[#8B8F82] mt-5">
                {t('auth.haveAccount')}{' '}
                <button
                  onClick={() => setScreen('login')}
                  className="text-[#2049E0] font-semibold"
                >
                  {t('auth.loginHere')}
                </button>
              </p>
            </>
          )}

          {!pendingTwoFactor && screen === 'forgot' && (
            <>
              <button
                onClick={() => setScreen('login')}
                className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
              >
                <ArrowLeft size={13} /> {t('auth.backToLogin')}
              </button>
              <h1 className="text-lg font-bold text-[#12141C] mb-1" style={styles.display}>
                {t('auth.forgotTitle')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">{t('auth.forgotSubtitle')}</p>
              {resetSent ? (
                <p className="text-sm text-[#0F8F56] bg-[#E4F6ED] rounded-lg px-3 py-2.5">
                  {t('auth.resetSent')}
                </p>
              ) : (
                <form
                  className="space-y-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    submitReset();
                  }}
                >
                  <Field
                    icon={Mail}
                    placeholder={t('auth.email')}
                    type="email"
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                  />
                  {resetAction.error && <ErrorNote message={resetAction.error} />}
                  <Button
                    variant="green"
                    className="w-full mt-2"
                    type="submit"
                    disabled={resetAction.pending}
                  >
                    {resetAction.pending ? t('auth.sending') : t('auth.sendResetLink')}
                  </Button>
                </form>
              )}
            </>
          )}
        </Card>
      </div>
    </div>
  );
}

/* ============================ SHELL ============================ */

interface NavItem {
  id: string;
  /** Translation key, resolved at render time so the language can change. */
  labelKey: string;
  icon: LucideIcon;
}

const navByRole: Record<Role, NavItem[]> = {
  SEEKER: [
    { id: 'home', labelKey: 'nav.recommendations', icon: Sparkles },
    { id: 'saved', labelKey: 'nav.saved', icon: Bookmark },
    { id: 'resume', labelKey: 'nav.resume', icon: FileText },
    { id: 'applications', labelKey: 'nav.applications', icon: Briefcase },
    { id: 'assessment', labelKey: 'nav.assessment', icon: ClipboardCheck },
    { id: 'courses', labelKey: 'nav.courses', icon: GraduationCap },
    { id: 'interviews', labelKey: 'nav.interviews', icon: Video },
    { id: 'messages', labelKey: 'nav.messages', icon: MessageSquare },
    { id: 'chat', labelKey: 'nav.assistant', icon: MessageCircle },
    { id: 'profile', labelKey: 'nav.profile', icon: UserIcon },
    { id: 'support', labelKey: 'nav.support', icon: LifeBuoy },
    { id: 'settings', labelKey: 'nav.settings', icon: SettingsIcon },
  ],
  EMPLOYER: [
    { id: 'dashboard', labelKey: 'nav.dashboard', icon: BarChart3 },
    { id: 'post', labelKey: 'nav.postJob', icon: Plus },
    { id: 'applicants', labelKey: 'nav.reviewApplicants', icon: Users },
    { id: 'interviews', labelKey: 'nav.interviews', icon: Video },
    { id: 'messages', labelKey: 'nav.messages', icon: MessageSquare },
    { id: 'profile', labelKey: 'nav.companyProfile', icon: Building2 },
    { id: 'support', labelKey: 'nav.support', icon: LifeBuoy },
    { id: 'settings', labelKey: 'nav.settings', icon: SettingsIcon },
  ],
  // Moderation belongs to administrators: an employer must not be able to
  // approve their own postings.
  ADMIN: [
    { id: 'supervisor', labelKey: 'nav.supervisorReview', icon: CheckCircle2 },
    { id: 'analytics', labelKey: 'nav.analytics', icon: BarChart3 },
    { id: 'reports', labelKey: 'nav.reports', icon: Flag },
    { id: 'support', labelKey: 'nav.supportQueue', icon: LifeBuoy },
    { id: 'settings', labelKey: 'nav.settings', icon: SettingsIcon },
  ],
};

const titleKeyByRole: Record<Role, string> = {
  SEEKER: 'title.seeker',
  EMPLOYER: 'title.employer',
  ADMIN: 'title.admin',
};

const roleKeyByRole: Record<Role, string> = {
  SEEKER: 'role.seeker',
  EMPLOYER: 'role.employer',
  ADMIN: 'role.admin',
};

function Dashboard({ user }: { user: User }) {
  const nav = navByRole[user.role];
  const [tab, setTab] = useState(nav[0].id);
  const [menuOpen, setMenuOpen] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  // Set when a company name is clicked; overlays the current tab.
  const [companyId, setCompanyId] = useState<number | null>(null);

  const notify = useCallback((msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 2600);
  }, []);

  return (
    <div className="min-h-screen bg-[#F5F6F2] flex" style={styles.body}>
      <Sidebar
        nav={nav}
        tab={tab}
        setTab={(next) => {
          setCompanyId(null);
          setTab(next);
        }}
        menuOpen={menuOpen}
        setMenuOpen={setMenuOpen}
      />
      <main className="flex-1 min-h-screen">
        <TopBar user={user} onMenuClick={() => setMenuOpen(true)} />
        <div className="max-w-5xl mx-auto px-6 py-8">
          {companyId !== null ? (
            <CompanyView employerId={companyId} onBack={() => setCompanyId(null)} />
          ) : (
            <Views
              role={user.role}
              tab={tab}
              notify={notify}
              onOpenCompany={setCompanyId}
            />
          )}
        </div>
      </main>
      {toast && (
        <div className="fixed bottom-6 end-6 bg-[#12141C] text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-2 text-sm z-50 animate-[fadeIn_.2s_ease]">
          <CheckCircle2 size={16} className="text-[#14A866]" /> {toast}
        </div>
      )}
    </div>
  );
}

function Views({
  role,
  tab,
  notify,
  onOpenCompany,
}: {
  role: Role;
  tab: string;
  notify: (m: string) => void;
  onOpenCompany: (employerId: number) => void;
}) {
  // Screens every signed-in role shares.
  if (tab === 'messages') return <MessagesView />;
  if (tab === 'interviews') return <InterviewsView notify={notify} />;
  if (tab === 'support') return <SupportView notify={notify} />;
  if (tab === 'settings') return <SettingsView notify={notify} />;

  if (role === 'SEEKER') {
    if (tab === 'home')
      return <RecommendationsView notify={notify} onOpenCompany={onOpenCompany} />;
    if (tab === 'saved') return <SavedJobsView notify={notify} />;
    if (tab === 'resume') return <ResumeBuilder notify={notify} />;
    if (tab === 'applications') return <ApplicationsView notify={notify} />;
    if (tab === 'assessment') return <AssessmentsView />;
    if (tab === 'courses') return <CoursesView notify={notify} />;
    if (tab === 'chat') return <ChatAI />;
    if (tab === 'profile') return <SeekerProfileView notify={notify} />;
  }

  if (role === 'EMPLOYER') {
    if (tab === 'dashboard') return <DashboardView />;
    if (tab === 'post') return <PostJobView notify={notify} />;
    if (tab === 'applicants') return <ReviewApplicantsView notify={notify} />;
    if (tab === 'profile') return <EmployerProfileView notify={notify} />;
  }

  if (role === 'ADMIN') {
    if (tab === 'supervisor') return <SupervisorReviewView notify={notify} />;
    if (tab === 'analytics') return <DashboardView />;
    if (tab === 'reports') return <ReportsQueueView notify={notify} />;
  }

  return null;
}

function Sidebar({
  nav,
  tab,
  setTab,
  menuOpen,
  setMenuOpen,
}: {
  nav: NavItem[];
  tab: string;
  setTab: (t: string) => void;
  menuOpen: boolean;
  setMenuOpen: (o: boolean) => void;
}) {
  const { user, logout } = useAuth();
  const { t } = useLanguage();

  const content = (
    <>
      <div className="p-5 border-b border-[#E4E6DE] flex items-center justify-between">
        <Logo />
        <button onClick={() => setMenuOpen(false)} className="md:hidden text-[#8B8F82]">
          <X size={18} />
        </button>
      </div>
      <div className="p-3">
        <div className="bg-[#F5F6F2] rounded-lg p-1 text-center">
          <p className="text-xs font-semibold text-[#12141C] py-1">
            {user ? t(roleKeyByRole[user.role]) : ''}
          </p>
        </div>
      </div>
      <nav className="flex-1 px-3 space-y-1">
        {nav.map((n) => (
          <button
            key={n.id}
            onClick={() => {
              setTab(n.id);
              setMenuOpen(false);
            }}
            className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium transition ${
              tab === n.id
                ? 'bg-[#12141C] text-white'
                : 'text-[#5B5F52] hover:bg-[#F5F6F2]'
            }`}
          >
            <n.icon size={16} /> {t(n.labelKey)}
          </button>
        ))}
      </nav>
      <div className="p-3 border-t border-[#E4E6DE] space-y-2">
        <LanguageToggle />
        <button
          onClick={() => logout()}
          className="w-full flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-sm font-medium text-[#8B8F82] hover:bg-[#F5F6F2]"
        >
          <LogOut size={16} /> {t('nav.logout')}
        </button>
      </div>
    </>
  );

  return (
    <>
      <aside className="w-64 shrink-0 border-e border-[#E4E6DE] bg-white min-h-screen hidden md:flex flex-col">
        {content}
      </aside>
      {menuOpen && (
        <div className="fixed inset-0 z-50 md:hidden">
          <div
            className="absolute inset-0 bg-black/40"
            onClick={() => setMenuOpen(false)}
          />
          <aside className="absolute start-0 top-0 bottom-0 w-64 bg-white flex flex-col shadow-xl">
            {content}
          </aside>
        </div>
      )}
    </>
  );
}

function TopBar({ user, onMenuClick }: { user: User; onMenuClick: () => void }) {
  const { t } = useLanguage();
  const initials = user.full_name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase())
    .join('');

  return (
    <div className="bg-white border-b border-[#E4E6DE] px-6 py-4 flex items-center justify-between">
      <div className="flex items-center gap-3 md:hidden">
        <button onClick={onMenuClick} className="text-[#12141C]">
          <Menu size={20} />
        </button>
        <Logo />
      </div>
      <h2
        className="text-base font-bold text-[#12141C] hidden md:block"
        style={styles.display}
      >
        {t(titleKeyByRole[user.role])}
      </h2>
      <div className="flex items-center gap-3">
        <NotificationBell />
        <div
          className="w-8 h-8 rounded-full bg-[#E9EEFD] flex items-center justify-center text-xs font-bold text-[#2049E0]"
          title={user.full_name}
        >
          {initials || '?'}
        </div>
      </div>
    </div>
  );
}

function NotificationBell() {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [unread, setUnread] = useState(0);
  const [items, setItems] = useState<Notification[]>([]);

  const refreshCount = useCallback(() => {
    notificationsApi
      .unreadCount()
      .then((r) => setUnread(r.unread))
      .catch(() => {
        /* the badge is not important enough to surface an error for */
      });
  }, []);

  // Poll so alerts appear without a reload. True server push would need
  // WebSockets and a channel layer, which this project deliberately avoids.
  useEffect(() => {
    refreshCount();
    const timer = setInterval(refreshCount, 30_000);
    return () => clearInterval(timer);
  }, [refreshCount]);

  const toggle = async () => {
    const next = !open;
    setOpen(next);
    if (!next) return;

    setLoading(true);
    try {
      const page = await notificationsApi.list();
      setItems(page.results);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  // Reading is deliberate: opening the panel no longer clears the badge, so a
  // glance does not silently mark everything as seen.
  const markAllRead = async () => {
    try {
      await notificationsApi.markAllRead();
      setItems((current) => current.map((n) => ({ ...n, is_read: true })));
      setUnread(0);
    } catch {
      /* the badge will correct itself on the next poll */
    }
  };

  return (
    <div className="relative">
      <button
        onClick={toggle}
        className="relative text-[#5B5F52] hover:text-[#12141C] transition p-1"
        title={t('notifications.title')}
      >
        <Bell size={18} />
        {unread > 0 && (
          <span className="absolute top-0 -end-0.5 min-w-[16px] h-[16px] px-1 rounded-full bg-[#D64545] text-white text-[9px] font-bold flex items-center justify-center ring-2 ring-white">
            {unread > 9 ? '9+' : unread}
          </span>
        )}
      </button>

      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute end-0 top-9 w-[336px] max-w-[calc(100vw-2rem)] bg-white border border-[#E4E6DE] rounded-xl shadow-[0_8px_28px_rgba(18,20,28,0.14)] z-50 overflow-hidden">
            <div className="px-4 py-3 border-b border-[#E4E6DE] flex items-center justify-between gap-2">
              <p className="text-sm font-bold text-[#12141C]" style={styles.display}>
                {t('notifications.title')}
                {unread > 0 && (
                  <span className="ms-1.5 text-[#D64545]">({unread})</span>
                )}
              </p>
              {unread > 0 && (
                <button
                  onClick={markAllRead}
                  className="text-[11px] font-semibold text-[#2049E0] hover:underline shrink-0"
                >
                  {t('notifications.markAllRead')}
                </button>
              )}
            </div>

            <div className="max-h-[380px] overflow-y-auto">
              {loading && (
                <p className="px-4 py-6 text-xs text-[#8B8F82] text-center">
                  {t('action.loading')}
                </p>
              )}

              {!loading && items.length === 0 && (
                <div className="px-4 py-8 text-center">
                  <BellOff size={22} className="mx-auto text-[#DCDFD6]" />
                  <p className="text-xs text-[#8B8F82] mt-2">
                    {t('notifications.empty')}
                  </p>
                </div>
              )}

              {!loading &&
                items.map((n) => <NotificationRow key={n.id} notification={n} />)}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

/* How each kind of alert is presented. */
const notificationLooks: Record<
  string,
  { icon: LucideIcon; fg: string; bg: string }
> = {
  INTERVIEW: { icon: Video, fg: 'text-[#0F8F56]', bg: 'bg-[#E4F6ED]' },
  MESSAGE: { icon: MessageSquare, fg: 'text-[#2049E0]', bg: 'bg-[#E9EEFD]' },
  NEW_JOB: { icon: Sparkles, fg: 'text-[#B4790E]', bg: 'bg-[#FCEFD9]' },
  NEW_APPLICANT: { icon: Users, fg: 'text-[#2049E0]', bg: 'bg-[#E9EEFD]' },
  APPLICATION_UPDATE: { icon: Briefcase, fg: 'text-[#0F8F56]', bg: 'bg-[#E4F6ED]' },
  JOB_REVIEWED: { icon: CheckCircle2, fg: 'text-[#0F8F56]', bg: 'bg-[#E4F6ED]' },
  SUPPORT: { icon: LifeBuoy, fg: 'text-[#C23A3A]', bg: 'bg-[#FBE7E7]' },
  SYSTEM: { icon: Bell, fg: 'text-[#5B5F52]', bg: 'bg-[#EDEEE7]' },
};

function NotificationRow({
  notification,
}: {
  notification: { id: number; kind: string; title: string; message: string; is_read: boolean; created_at: string };
}) {
  const look = notificationLooks[notification.kind] ?? notificationLooks.SYSTEM;
  const Icon = look.icon;
  // A meeting link is far more useful as a button than as wrapped raw text.
  const { text, url } = extractLink(notification.message || '');

  return (
    <div
      className={`px-4 py-3 border-b border-[#F0F1EC] last:border-0 flex gap-3 ${
        notification.is_read ? '' : 'bg-[#F8F9FB]'
      }`}
    >
      <div
        className={`w-7 h-7 rounded-full ${look.bg} flex items-center justify-center shrink-0 mt-0.5`}
      >
        <Icon size={14} className={look.fg} />
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex items-start gap-2">
          <p
            className={`text-xs leading-snug flex-1 ${
              notification.is_read
                ? 'text-[#5B5F52] font-medium'
                : 'text-[#12141C] font-semibold'
            }`}
          >
            {notification.title}
          </p>
          {!notification.is_read && (
            <span className="w-1.5 h-1.5 rounded-full bg-[#2049E0] shrink-0 mt-1" />
          )}
        </div>

        {text && (
          <p className="text-xs text-[#8B8F82] mt-1 leading-snug line-clamp-2">
            {text}
          </p>
        )}

        {url && (
          <button
            onClick={() => window.open(url, '_blank', 'noopener')}
            className="mt-1.5 inline-flex items-center gap-1 text-[11px] font-semibold text-[#0F8F56] hover:underline"
          >
            <Video size={12} /> Join interview
          </button>
        )}

        <p className="text-[10px] text-[#A6AA9C] mt-1.5">
          {relativeTime(notification.created_at)}
        </p>
      </div>
    </div>
  );
}
