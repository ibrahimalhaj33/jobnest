import { useCallback, useEffect, useState } from 'react';
// lucide-react v1 dropped brand icons, so these are the closest generic ones.
import { Code2, Link2 } from 'lucide-react';

import { authApi, profileApi } from '../api/services';
import { useAuth } from '../auth';
import { useAction, useLoad } from '../useApi';
import {
  Button,
  Card,
  ErrorNote,
  Field,
  Loading,
  SectionTitle,
  TextArea,
} from '../ui';

function Labelled({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">{label}</label>
      {children}
    </div>
  );
}

/* ========================== Seeker profile ========================= */

export function SeekerProfileView({ notify }: { notify: (m: string) => void }) {
  const { user, refresh } = useAuth();
  const { data, loading, error, reload } = useLoad(
    useCallback(() => profileApi.getSeeker(), []),
  );

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [form, setForm] = useState({
    headline: '',
    phone: '',
    location: '',
    github_username: '',
    linkedin_url: '',
  });
  const { pending, error: saveError, run } = useAction();

  useEffect(() => {
    if (data) {
      setForm({
        headline: data.headline,
        phone: data.phone,
        location: data.location,
        github_username: data.github_username,
        linkedin_url: data.linkedin_url,
      });
    }
  }, [data]);

  const save = () =>
    run(async () => {
      await authApi.updateMe({ full_name: fullName });
      await profileApi.updateSeeker(form);
      await refresh();
      notify('Profile saved');
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Employers see this alongside your applications">
        My Profile
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}

      {!loading && !error && (
        <Card className="p-6 space-y-4">
          <Labelled label="Full Name">
            <Field
              placeholder="Your full name"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </Labelled>

          <Labelled label="Email">
            {/* The email identifies the account, so it cannot be edited here. */}
            <Field value={user?.email ?? ''} disabled readOnly />
          </Labelled>

          <Labelled label="Headline">
            <Field
              placeholder="e.g. Software Engineering Student at UJ"
              value={form.headline}
              onChange={(e) => setForm({ ...form, headline: e.target.value })}
            />
          </Labelled>

          <Labelled label="Phone">
            <Field
              placeholder="e.g. 07XXXXXXXX"
              value={form.phone}
              onChange={(e) => setForm({ ...form, phone: e.target.value })}
            />
          </Labelled>

          <Labelled label="Location">
            <Field
              placeholder="e.g. Amman, Jordan"
              value={form.location}
              onChange={(e) => setForm({ ...form, location: e.target.value })}
            />
          </Labelled>

          <Labelled label="GitHub username">
            <Field
              icon={Code2}
              placeholder="e.g. octocat"
              value={form.github_username}
              onChange={(e) => setForm({ ...form, github_username: e.target.value })}
            />
          </Labelled>

          <Labelled label="LinkedIn profile URL">
            <Field
              icon={Link2}
              placeholder="https://linkedin.com/in/…"
              value={form.linkedin_url}
              onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })}
            />
          </Labelled>

          {saveError && <ErrorNote message={saveError} />}
          <Button variant="blue" className="w-full" disabled={pending} onClick={save}>
            {pending ? 'Saving…' : 'Save Profile'}
          </Button>
        </Card>
      )}
    </div>
  );
}

/* ========================= Employer profile ======================== */

export function EmployerProfileView({ notify }: { notify: (m: string) => void }) {
  const { user, refresh } = useAuth();
  const { data, loading, error, reload } = useLoad(
    useCallback(() => profileApi.getEmployer(), []),
  );

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [form, setForm] = useState({
    company_name: '',
    company_location: '',
    company_website: '',
    about: '',
  });
  const { pending, error: saveError, run } = useAction();

  useEffect(() => {
    if (data) setForm(data);
  }, [data]);

  const save = () =>
    run(async () => {
      await authApi.updateMe({ full_name: fullName });
      await profileApi.updateEmployer(form);
      await refresh();
      notify('Company profile saved');
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Shown to job seekers on every posting you publish">
        Company Profile
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}

      {!loading && !error && (
        <Card className="p-6 space-y-4">
          <Labelled label="Your Name">
            <Field
              placeholder="Contact person"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </Labelled>

          <Labelled label="Company Name">
            <Field
              placeholder="Company name"
              value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
            />
          </Labelled>

          <Labelled label="Company Location">
            <Field
              placeholder="e.g. Amman, Jordan"
              value={form.company_location}
              onChange={(e) => setForm({ ...form, company_location: e.target.value })}
            />
          </Labelled>

          <Labelled label="Website">
            <Field
              placeholder="https://example.com"
              value={form.company_website}
              onChange={(e) => setForm({ ...form, company_website: e.target.value })}
            />
          </Labelled>

          <Labelled label="About the company">
            <TextArea
              rows={4}
              placeholder="What your company does, and what it is like to work there"
              value={form.about}
              onChange={(e) => setForm({ ...form, about: e.target.value })}
            />
          </Labelled>

          {saveError && <ErrorNote message={saveError} />}
          <Button variant="blue" className="w-full" disabled={pending} onClick={save}>
            {pending ? 'Saving…' : 'Save Profile'}
          </Button>
        </Card>
      )}
    </div>
  );
}
