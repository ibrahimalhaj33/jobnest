/*
 * Choosing a new password from an emailed link.
 *
 * The link carries `uid` and `token` in the query string. There is no router
 * in this project, so the shell checks for those parameters on load and shows
 * this screen instead of the sign-in form when they are present.
 */

import { useState } from 'react';
import { ArrowLeft, CheckCircle2, KeyRound } from 'lucide-react';

import { authApi } from '../api/services';
import { useLanguage } from '../i18n';
import { useAction } from '../useApi';
import { Button, Card, ErrorNote, Field, Logo, styles } from '../ui';

/** Read the reset parameters from the address bar, if this is a reset link. */
export function readResetLink(): { uid: string; token: string } | null {
  const params = new URLSearchParams(window.location.search);
  const uid = params.get('uid');
  const token = params.get('token');
  return uid && token ? { uid, token } : null;
}

/** Drop the parameters from the address bar once they have been used. */
function clearResetLink() {
  window.history.replaceState({}, '', window.location.pathname);
}

export function ResetPasswordScreen({
  uid,
  token,
  onDone,
}: {
  uid: string;
  token: string;
  onDone: () => void;
}) {
  const { t } = useLanguage();
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [done, setDone] = useState(false);
  const { pending, error, setError, run } = useAction();

  const submit = () => {
    if (password !== confirm) {
      setError(t('reset.mismatch'));
      return;
    }
    run(async () => {
      await authApi.confirmPasswordReset(uid, token, password);
      clearResetLink();
      setDone(true);
    });
  };

  return (
    <div
      className="min-h-screen bg-[#F5F6F2] flex items-center justify-center p-6"
      style={styles.body}
    >
      <div className="w-full max-w-sm">
        <div className="flex justify-center mb-6">
          <Logo size="text-3xl" />
        </div>

        <Card className="p-7">
          {done ? (
            <>
              <div className="w-10 h-10 rounded-full bg-[#E4F6ED] flex items-center justify-center mb-3">
                <CheckCircle2 size={20} className="text-[#0F8F56]" />
              </div>
              <h1
                className="text-lg font-bold text-[#12141C] mb-1"
                style={styles.display}
              >
                {t('reset.doneTitle')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">{t('reset.doneSubtitle')}</p>
              <Button variant="green" className="w-full" onClick={onDone}>
                {t('auth.signIn')}
              </Button>
            </>
          ) : (
            <>
              <button
                onClick={() => {
                  clearResetLink();
                  onDone();
                }}
                className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
              >
                <ArrowLeft size={13} /> {t('auth.backToLogin')}
              </button>

              <h1
                className="text-lg font-bold text-[#12141C] mb-1"
                style={styles.display}
              >
                {t('reset.title')}
              </h1>
              <p className="text-sm text-[#8B8F82] mb-6">{t('reset.subtitle')}</p>

              <form
                className="space-y-3"
                onSubmit={(e) => {
                  e.preventDefault();
                  submit();
                }}
              >
                <Field
                  icon={KeyRound}
                  type="password"
                  autoComplete="new-password"
                  placeholder={t('settings.newPassword')}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
                <Field
                  icon={KeyRound}
                  type="password"
                  autoComplete="new-password"
                  placeholder={t('settings.confirmNewPassword')}
                  value={confirm}
                  onChange={(e) => setConfirm(e.target.value)}
                />
                {error && <ErrorNote message={error} />}
                <p className="text-xs text-[#A6AA9C]">{t('reset.hint')}</p>
                <Button
                  variant="green"
                  className="w-full mt-1"
                  type="submit"
                  disabled={pending || !password || !confirm}
                >
                  {pending ? t('action.saving') : t('reset.submit')}
                </Button>
              </form>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}
