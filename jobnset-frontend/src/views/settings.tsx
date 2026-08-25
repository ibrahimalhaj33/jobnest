/*
 * Settings, shared by every role.
 *
 * The notification section is driven by the profile that matches the signed-in
 * role, so a seeker and an employer see the alerts that actually apply to them
 * without the screen being written twice.
 */

import { useCallback, useEffect, useState } from 'react';
import { KeyRound, Lock, ShieldCheck, Trash2 } from 'lucide-react';

import { authApi, profileApi } from '../api/services';
import { setToken } from '../api/client';
import { useAuth } from '../auth';
import { LanguageToggle, useLanguage } from '../i18n';
import { useAction, useLoad } from '../useApi';
import {
  Badge,
  Button,
  Card,
  ErrorNote,
  Field,
  Loading,
  SectionTitle,
  formatDate,
  styles,
} from '../ui';

/* --------------------------- account summary --------------------------- */

function AccountDetails() {
  const { user } = useAuth();
  const { t } = useLanguage();
  if (!user) return null;

  const rows = [
    [t('settings.name'), user.full_name],
    [t('settings.email'), user.email],
    [t('settings.memberSince'), formatDate(user.date_joined)],
  ];

  return (
    <div>
      <SectionTitle sub={t('settings.accountSubtitle')}>
        {t('settings.account')}
      </SectionTitle>
      <Card className="p-5 space-y-3">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-center justify-between gap-3">
            <span className="text-xs text-[#8B8F82]">{label}</span>
            <span className="text-sm text-[#12141C] truncate">{value}</span>
          </div>
        ))}
        <div className="flex items-center justify-between gap-3 pt-1">
          <span className="text-xs text-[#8B8F82]">{t('settings.role')}</span>
          <Badge tone="blue">
            {user.role === 'SEEKER'
              ? t('role.seeker')
              : user.role === 'EMPLOYER'
              ? t('role.employer')
              : t('role.admin')}
          </Badge>
        </div>
        <p className="text-xs text-[#A6AA9C] pt-1">{t('settings.emailFixed')}</p>
      </Card>
    </div>
  );
}

/* ---------------------------- change password -------------------------- */

function ChangePassword({ notify }: { notify: (m: string) => void }) {
  const { t } = useLanguage();
  const [form, setForm] = useState({
    current_password: '',
    new_password: '',
    new_password_confirm: '',
  });
  const { pending, error, run } = useAction();

  const submit = () =>
    run(async () => {
      const { token } = await authApi.changePassword(form);
      // Changing the password invalidates every token, so keep the new one.
      setToken(token);
      setForm({ current_password: '', new_password: '', new_password_confirm: '' });
      notify(t('settings.passwordChanged'));
    });

  const filled =
    form.current_password && form.new_password && form.new_password_confirm;

  return (
    <div>
      <SectionTitle sub={t('settings.passwordSubtitle')}>
        {t('settings.password')}
      </SectionTitle>
      <Card className="p-5 space-y-3">
        <Field
          icon={Lock}
          type="password"
          autoComplete="current-password"
          placeholder={t('settings.currentPassword')}
          value={form.current_password}
          onChange={(e) => setForm({ ...form, current_password: e.target.value })}
        />
        <Field
          icon={KeyRound}
          type="password"
          autoComplete="new-password"
          placeholder={t('settings.newPassword')}
          value={form.new_password}
          onChange={(e) => setForm({ ...form, new_password: e.target.value })}
        />
        <Field
          icon={KeyRound}
          type="password"
          autoComplete="new-password"
          placeholder={t('settings.confirmNewPassword')}
          value={form.new_password_confirm}
          onChange={(e) =>
            setForm({ ...form, new_password_confirm: e.target.value })
          }
        />
        {error && <ErrorNote message={error} />}
        <p className="text-xs text-[#A6AA9C]">{t('settings.passwordHint')}</p>
        <Button
          variant="blue"
          className="!py-2 text-xs"
          disabled={pending || !filled}
          onClick={submit}
        >
          {pending ? t('action.saving') : t('settings.changePassword')}
        </Button>
      </Card>
    </div>
  );
}

/* ------------------------------- two-factor ---------------------------- */

function TwoFactor({ notify }: { notify: (m: string) => void }) {
  const { user, refresh } = useAuth();
  const { t } = useLanguage();

  const [challenge, setChallenge] = useState<{ challenge: string; sent_to: string } | null>(null);
  const [code, setCode] = useState('');
  const [password, setPassword] = useState('');
  const [disabling, setDisabling] = useState(false);
  const { pending, error, run } = useAction();

  const enabled = user?.two_factor_enabled ?? false;

  const start = () =>
    run(async () => {
      setChallenge(await authApi.enableTwoFactor());
    });

  const confirm = () =>
    run(async () => {
      await authApi.confirmTwoFactor(challenge!.challenge, code);
      setChallenge(null);
      setCode('');
      await refresh();
      notify(t('settings.twoFactorOn'));
    });

  const disable = () =>
    run(async () => {
      await authApi.disableTwoFactor(password);
      setPassword('');
      setDisabling(false);
      await refresh();
      notify(t('settings.twoFactorOff'));
    });

  return (
    <div>
      <SectionTitle sub={t('settings.twoFactorSubtitle')}>
        {t('settings.twoFactor')}
      </SectionTitle>
      <Card className="p-5 space-y-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <ShieldCheck
              size={18}
              className={enabled ? 'text-[#0F8F56]' : 'text-[#A6AA9C]'}
            />
            <span className="text-sm text-[#12141C]">
              {enabled ? t('settings.twoFactorOn') : t('settings.twoFactorOff')}
            </span>
          </div>
          <Badge tone={enabled ? 'green' : 'slate'}>
            {enabled ? t('settings.on') : t('settings.off')}
          </Badge>
        </div>

        {error && <ErrorNote message={error} />}

        {/* Turning it on: send a code, then confirm it. */}
        {!enabled && !challenge && (
          <>
            <p className="text-xs text-[#8B8F82]">{t('settings.twoFactorHint')}</p>
            <Button
              variant="blue"
              className="!py-2 text-xs"
              disabled={pending}
              onClick={start}
            >
              {pending ? t('action.saving') : t('settings.twoFactorEnable')}
            </Button>
          </>
        )}

        {!enabled && challenge && (
          <div className="space-y-2 rounded-lg bg-[#F5F6F2] p-3">
            <p className="text-xs text-[#5B5F52]">
              {t('settings.codeSentTo')}{' '}
              <span className="font-semibold text-[#12141C]">{challenge.sent_to}</span>
            </p>
            <input
              inputMode="numeric"
              maxLength={6}
              placeholder="000000"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
              className="w-full text-center tracking-[0.4em] font-bold px-3 py-2 rounded-lg border border-[#DCDFD6] bg-white outline-none focus:border-[#2049E0]"
              style={styles.mono}
            />
            <div className="flex gap-2">
              <Button
                variant="blue"
                className="flex-1 !py-2 text-xs"
                disabled={pending || code.length < 6}
                onClick={confirm}
              >
                {pending ? t('auth.verifying') : t('auth.verify')}
              </Button>
              <Button
                variant="outline"
                className="!py-2 text-xs"
                onClick={() => {
                  setChallenge(null);
                  setCode('');
                }}
              >
                {t('action.cancel')}
              </Button>
            </div>
          </div>
        )}

        {/* Turning it off asks for the password. */}
        {enabled && !disabling && (
          <Button
            variant="outline"
            className="!py-2 text-xs"
            onClick={() => setDisabling(true)}
          >
            {t('settings.twoFactorDisable')}
          </Button>
        )}

        {enabled && disabling && (
          <div className="space-y-2 rounded-lg bg-[#F5F6F2] p-3">
            <p className="text-xs text-[#5B5F52]">{t('settings.confirmPassword')}</p>
            <Field
              type="password"
              autoComplete="current-password"
              placeholder={t('settings.currentPassword')}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <div className="flex gap-2">
              <Button
                variant="danger"
                className="flex-1 !py-2 text-xs"
                disabled={pending || !password}
                onClick={disable}
              >
                {pending ? t('action.saving') : t('settings.twoFactorDisable')}
              </Button>
              <Button
                variant="outline"
                className="!py-2 text-xs"
                onClick={() => {
                  setDisabling(false);
                  setPassword('');
                }}
              >
                {t('action.cancel')}
              </Button>
            </div>
          </div>
        )}

        <p className="text-xs text-[#A6AA9C]">{t('settings.twoFactorSmsNote')}</p>
      </Card>
    </div>
  );
}

/* ------------------------ notification preferences --------------------- */

const seekerPrefs = [
  { key: 'notify_new_job', labelKey: 'settings.newJob' },
  { key: 'notify_application_update', labelKey: 'settings.applicationUpdate' },
  { key: 'notify_weekly_summary', labelKey: 'settings.weekly' },
] as const;

const employerPrefs = [
  { key: 'notify_new_applicant', labelKey: 'settings.newApplicant' },
  { key: 'notify_job_reviewed', labelKey: 'settings.jobReviewed' },
  { key: 'notify_weekly_summary', labelKey: 'settings.weekly' },
] as const;

function NotificationPreferences({ notify }: { notify: (m: string) => void }) {
  const { user } = useAuth();
  const { t } = useLanguage();
  const isEmployer = user?.role === 'EMPLOYER';

  // Both profiles are read as a plain record, since this section only ever
  // touches their boolean alert flags.
  const load = useCallback(async (): Promise<Record<string, unknown>> => {
    const profile = isEmployer
      ? await profileApi.getEmployer()
      : await profileApi.getSeeker();
    return { ...profile };
  }, [isEmployer]);
  const { data, loading, error, reload } = useLoad(load);

  const fields = isEmployer ? employerPrefs : seekerPrefs;
  const [prefs, setPrefs] = useState<Record<string, boolean>>({});
  const { pending, error: saveError, run } = useAction();

  useEffect(() => {
    if (!data) return;
    const next: Record<string, boolean> = {};
    for (const field of fields) {
      next[field.key] = Boolean(data[field.key]);
    }
    setPrefs(next);
  }, [data, fields]);

  const save = () =>
    run(async () => {
      if (isEmployer) await profileApi.updateEmployer(prefs);
      else await profileApi.updateSeeker(prefs);
      notify(t('settings.preferencesSaved'));
    });

  return (
    <div>
      <SectionTitle sub={t('settings.notificationsSubtitle')}>
        {t('settings.notifications')}
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}

      {!loading && !error && (
        <Card className="p-5 space-y-3">
          {fields.map((field) => (
            <label
              key={field.key}
              className="flex items-center gap-2.5 text-sm text-[#12141C]"
            >
              <input
                type="checkbox"
                checked={prefs[field.key] ?? false}
                onChange={() =>
                  setPrefs({ ...prefs, [field.key]: !prefs[field.key] })
                }
                className="accent-[#2049E0]"
              />
              {t(field.labelKey)}
            </label>
          ))}
          {saveError && <ErrorNote message={saveError} />}
          <p className="text-xs text-[#A6AA9C]">{t('settings.emailNote')}</p>
          <Button
            variant="blue"
            className="!py-2 text-xs mt-1"
            disabled={pending}
            onClick={save}
          >
            {pending ? t('action.saving') : t('settings.savePreferences')}
          </Button>
        </Card>
      )}
    </div>
  );
}

/* ------------------------------ delete account ------------------------- */

function DeleteAccount({ notify }: { notify: (m: string) => void }) {
  const { logout } = useAuth();
  const { t } = useLanguage();
  const [reason, setReason] = useState('');
  const [confirming, setConfirming] = useState(false);
  const { pending, error, run } = useAction();

  const remove = () =>
    run(async () => {
      await authApi.deleteAccount(reason);
      notify(t('settings.accountDeleted'));
      await logout();
    });

  return (
    <div>
      <SectionTitle sub={t('settings.deleteSubtitle')}>
        {t('settings.deleteAccount')}
      </SectionTitle>
      <Card className="p-5">
        <Field
          className="mb-3"
          placeholder={t('settings.reason')}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        {error && <ErrorNote message={error} />}
        {!confirming ? (
          <Button variant="danger" className="w-full" onClick={() => setConfirming(true)}>
            <Trash2 size={14} /> {t('settings.deleteButton')}
          </Button>
        ) : (
          <div className="space-y-2">
            <p className="text-xs text-[#C23A3A]">{t('settings.confirmDelete')}</p>
            <div className="flex gap-2">
              <Button
                variant="dangerSolid"
                className="flex-1 !py-2 text-xs"
                disabled={pending}
                onClick={remove}
              >
                {pending ? t('action.saving') : t('settings.yesDelete')}
              </Button>
              <Button
                variant="outline"
                className="flex-1 !py-2 text-xs"
                onClick={() => setConfirming(false)}
              >
                {t('action.cancel')}
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}

/* -------------------------------- screen ------------------------------- */

export function SettingsView({ notify }: { notify: (m: string) => void }) {
  const { user } = useAuth();
  const { t } = useLanguage();

  return (
    <div className="max-w-lg space-y-6">
      <AccountDetails />

      <div>
        <SectionTitle sub={t('settings.languageSubtitle')}>
          {t('settings.language')}
        </SectionTitle>
        <Card className="p-5">
          <LanguageToggle />
          <p className="text-xs text-[#A6AA9C] mt-2" style={styles.body}>
            {t('settings.languageNote')}
          </p>
        </Card>
      </div>

      <ChangePassword notify={notify} />
      <TwoFactor notify={notify} />

      {/* Administrators have no profile record, so no alert preferences. */}
      {user?.role !== 'ADMIN' && <NotificationPreferences notify={notify} />}

      <DeleteAccount notify={notify} />
    </div>
  );
}
