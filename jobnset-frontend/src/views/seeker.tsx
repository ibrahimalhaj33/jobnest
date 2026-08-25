import { useCallback, useEffect, useState } from 'react';
import {
  ArrowLeft,
  Check,
  ClipboardCheck,
  Copy,
  Download,
  ExternalLink,
  GraduationCap,
  MapPin,
  MessageSquare,
  Search,
  Send,
  Share2,
  Star,
  Trash2,
  Wallet,
  X,
} from 'lucide-react';

import {
  applicationsApi,
  assessmentsApi,
  coursesApi,
  jobsApi,
  messagesApi,
  profileApi,
  resumeApi,
  savedJobsApi,
  authApi,
} from '../api/services';
import { useAuth } from '../auth';
import { LanguageToggle, useLanguage } from '../i18n';
import { errorMessage, useAction, useLoad } from '../useApi';
import type {
  Application,
  AssessmentDetail,
  AssessmentResult,
  Course,
  GitHubImport,
  Job,
  Resume,
} from '../types';
import {
  Badge,
  Button,
  Card,
  EmptyNote,
  ErrorNote,
  Field,
  Loading,
  SectionTitle,
  TextArea,
  Trail,
  copyToClipboard,
  formatDate,
  jobUrl,
  shareOnWhatsApp,
  styles,
  type TrailStep,
} from '../ui';

/* ===================== AI job recommendations ===================== */

export function RecommendationsView({
  notify,
  onOpenCompany,
}: {
  notify: (m: string) => void;
  onOpenCompany: (employerId: number) => void;
}) {
  const { t } = useLanguage();
  const [search, setSearch] = useState('');
  const [term, setTerm] = useState('');

  const load = useCallback(
    () => (term ? jobsApi.search(term) : jobsApi.recommended()),
    [term],
  );
  const { data, loading, error, reload } = useLoad(load);

  const [saved, setSaved] = useState<number[]>([]);
  const [applied, setApplied] = useState<number[]>([]);
  const [busyId, setBusyId] = useState<number | null>(null);

  // Bookmarks live on the server now, so they survive navigation.
  useEffect(() => {
    savedJobsApi
      .list()
      .then((page) => setSaved(page.results.map((s) => s.job.id)))
      .catch(() => {
        /* the save button still works; it will report its own errors */
      });
  }, []);

  useEffect(() => {
    applicationsApi
      .mine()
      .then((page) => setApplied(page.results.map((a) => a.job_id)))
      .catch(() => {
        /* falls back to letting the server reject a duplicate */
      });
  }, []);

  const apply = async (job: Job) => {
    setBusyId(job.id);
    try {
      await applicationsApi.apply(job.id);
      setApplied((ids) => [...ids, job.id]);
      notify(`Applied to ${job.title} at ${job.company}`);
    } catch (err) {
      notify(errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const save = async (job: Job) => {
    setBusyId(job.id);
    try {
      await savedJobsApi.save(job.id);
      setSaved((ids) => [...ids, job.id]);
      notify(`Saved ${job.title}`);
    } catch (err) {
      notify(errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const jobs = data?.results ?? [];

  return (
    <div>
      <SectionTitle sub={t('jobs.subtitle')}>{t('jobs.title')}</SectionTitle>

      <form
        className="flex gap-2 mb-5"
        onSubmit={(e) => {
          e.preventDefault();
          setTerm(search.trim());
        }}
      >
        <Field
          icon={Search}
          placeholder={t('jobs.searchPlaceholder')}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Button variant="blue" type="submit" className="!px-4 shrink-0">
          {t('action.search')}
        </Button>
        {term && (
          <Button
            variant="outline"
            type="button"
            className="!px-4 shrink-0"
            onClick={() => {
              setSearch('');
              setTerm('');
            }}
          >
            {t('action.clear')}
          </Button>
        )}
      </form>

      {loading && <Loading label={t('jobs.finding')} />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && jobs.length === 0 && (
        <EmptyNote>{term ? `No jobs matched "${term}".` : t('jobs.none')}</EmptyNote>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {jobs.map((j) => (
          <Card key={j.id} className="p-5">
            <div className="flex items-start justify-between">
              <div>
                <p className="font-bold text-[#12141C]" style={styles.display}>
                  {j.title}
                </p>
                <button
                  className="text-sm text-[#2049E0] font-medium hover:underline"
                  onClick={() => onOpenCompany(j.employer_id)}
                >
                  {j.company}
                </button>
              </div>
              {/* Hidden rather than faked when the resume lists no skills. */}
              {j.match !== null && (
                <Badge tone={j.match >= 70 ? 'green' : j.match >= 55 ? 'blue' : 'slate'}>
                  {j.match}% match
                </Badge>
              )}
            </div>

            {/* Show what the score is based on, so it is never a mystery. */}
            {j.match !== null && (
              <p className="text-xs text-[#8B8F82] mt-2">
                {j.matched_skills.length > 0 ? (
                  <>
                    Matches your{' '}
                    <span className="text-[#0F8F56] font-semibold">
                      {j.matched_skills.slice(0, 3).join(', ')}
                    </span>
                    {j.matched_skills.length > 3 &&
                      ` and ${j.matched_skills.length - 3} more`}
                  </>
                ) : (
                  'No overlap with the skills on your resume'
                )}
              </p>
            )}
            <div className="mt-3 space-y-1.5 text-sm text-[#5B5F52]">
              <p className="flex items-center gap-1.5">
                <MapPin size={13} /> {j.location}
              </p>
              <p className="flex items-center gap-1.5" style={styles.mono}>
                <Wallet size={13} /> {j.salary}
              </p>
            </div>
            <div className="flex gap-2 mt-4">
              <Button
                variant="blue"
                className="flex-1 !py-2 text-xs"
                disabled={busyId === j.id || applied.includes(j.id)}
                onClick={() => apply(j)}
              >
                {applied.includes(j.id)
                  ? t('action.applied')
                  : busyId === j.id
                  ? t('action.applying')
                  : t('action.apply')}
              </Button>
              <Button
                variant="outline"
                className="!py-2 text-xs px-3"
                disabled={busyId === j.id || saved.includes(j.id)}
                onClick={() => save(j)}
              >
                {saved.includes(j.id) ? <Check size={14} /> : t('action.save')}
              </Button>
              <ShareJobButton job={j} notify={notify} />
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* =========================== Saved jobs =========================== */

export function SavedJobsView({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => savedJobsApi.list(), []),
  );
  const [busyId, setBusyId] = useState<number | null>(null);

  const saved = data?.results ?? [];

  const remove = async (savedJobId: number, title: string) => {
    setBusyId(savedJobId);
    try {
      await savedJobsApi.remove(savedJobId);
      notify(`Removed ${title}`);
      reload();
    } catch (err) {
      notify(errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  const apply = async (jobId: number, title: string) => {
    setBusyId(jobId);
    try {
      await applicationsApi.apply(jobId);
      notify(`Applied to ${title}`);
    } catch (err) {
      notify(errorMessage(err));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <SectionTitle sub="Jobs you bookmarked to come back to">Saved Jobs</SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && saved.length === 0 && (
        <EmptyNote>
          You have not saved any jobs yet. Use the Save button on a recommendation.
        </EmptyNote>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {saved.map((s) => (
          <Card key={s.id} className="p-5">
            <p className="font-bold text-[#12141C]" style={styles.display}>
              {s.job.title}
            </p>
            <p className="text-sm text-[#8B8F82]">{s.job.company}</p>
            <div className="mt-3 space-y-1.5 text-sm text-[#5B5F52]">
              <p className="flex items-center gap-1.5">
                <MapPin size={13} /> {s.job.location}
              </p>
              <p className="flex items-center gap-1.5" style={styles.mono}>
                <Wallet size={13} /> {s.job.salary}
              </p>
              <p className="text-xs text-[#A6AA9C]" style={styles.mono}>
                Saved {formatDate(s.created_at)}
              </p>
            </div>
            <div className="flex gap-2 mt-4">
              <Button
                variant="blue"
                className="flex-1 !py-2 text-xs"
                disabled={busyId === s.job.id}
                onClick={() => apply(s.job.id, s.job.title)}
              >
                Apply
              </Button>
              <ShareJobButton job={s.job} notify={notify} />
              <Button
                variant="danger"
                className="!py-2 text-xs px-3"
                disabled={busyId === s.id}
                onClick={() => remove(s.id, s.job.title)}
              >
                <Trash2 size={13} />
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ------------------------- share one job -------------------------- */

export function ShareJobButton({
  job,
  notify,
}: {
  job: Job;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const url = jobUrl(job.id);
  const text = `${job.title} at ${job.company} on JOBNSET`;

  return (
    <div className="relative">
      <Button
        variant="outline"
        className="!py-2 text-xs px-3"
        title="Share this job"
        onClick={() => setOpen(!open)}
      >
        <Share2 size={13} />
      </Button>
      {open && (
        <>
          <div className="fixed inset-0 z-40" onClick={() => setOpen(false)} />
          <div className="absolute right-0 bottom-10 w-56 bg-white border border-[#E4E6DE] rounded-xl shadow-lg z-50 p-2">
            <button
              className="w-full text-left text-xs px-2 py-2 rounded hover:bg-[#F5F6F2] flex items-center gap-2"
              onClick={() => {
                shareOnWhatsApp(text, url);
                setOpen(false);
              }}
            >
              <Share2 size={13} /> Send via WhatsApp
            </button>
            <button
              className="w-full text-left text-xs px-2 py-2 rounded hover:bg-[#F5F6F2] flex items-center gap-2"
              onClick={async () => {
                notify(
                  (await copyToClipboard(url))
                    ? 'Link copied'
                    : 'Could not copy the link',
                );
                setOpen(false);
              }}
            >
              <Copy size={13} /> Copy link
            </button>
            <p
              className="text-[10px] text-[#A6AA9C] px-2 pt-1 truncate"
              style={styles.mono}
            >
              {url}
            </p>
          </div>
        </>
      )}
    </div>
  );
}

/* ========================= My applications ========================= */

function applicationSteps(a: Application, t: (k: string) => string): TrailStep[] {
  return [
    { title: t('applications.submitted'), subtitle: formatDate(a.created_at) },
    { title: t('applications.underReview'), subtitle: a.company },
    {
      title:
        a.status === 'ACCEPTED'
          ? t('applications.accepted')
          : a.status === 'REJECTED'
          ? t('applications.rejected')
          : t('applications.pending'),
      subtitle: a.decision_message || undefined,
    },
  ];
}

/** Rate the interview experience once a decision has been made. */
function LeaveFeedback({
  application,
  onDone,
  notify,
}: {
  application: Application;
  onDone: () => void;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');
  const [recommend, setRecommend] = useState(true);
  const { pending, error, run } = useAction();

  const submit = () =>
    run(async () => {
      await applicationsApi.leaveFeedback(application.id, {
        rating,
        comment,
        would_recommend: recommend,
      });
      notify('Thank you for your feedback');
      setOpen(false);
      onDone();
    });

  if (application.has_feedback) {
    return (
      <p className="text-xs text-[#8B8F82] mt-3">
        You already rated this experience.
      </p>
    );
  }

  if (!open) {
    return (
      <Button
        variant="outline"
        className="!py-2 text-xs mt-3"
        onClick={() => setOpen(true)}
      >
        <Star size={13} /> Rate this experience
      </Button>
    );
  }

  return (
    <div className="mt-3 space-y-2 rounded-lg bg-[#F5F6F2] p-3">
      <p className="text-xs font-semibold text-[#5B5F52]">
        How was the interview process?
      </p>
      <div className="flex items-center gap-1">
        {[1, 2, 3, 4, 5].map((value) => (
          <button key={value} type="button" onClick={() => setRating(value)}>
            <Star
              size={18}
              className={
                value <= rating ? 'text-[#F2A93B] fill-[#F2A93B]' : 'text-[#DCDFD6]'
              }
            />
          </button>
        ))}
      </div>
      <TextArea
        rows={2}
        className="!text-xs !py-2"
        placeholder="What went well, and what could be better?"
        value={comment}
        onChange={(e) => setComment(e.target.value)}
      />
      <label className="flex items-center gap-2 text-xs text-[#5B5F52]">
        <input
          type="checkbox"
          checked={recommend}
          onChange={() => setRecommend(!recommend)}
          className="accent-[#2049E0]"
        />
        I would recommend applying here
      </label>
      {error && <ErrorNote message={error} />}
      <div className="flex gap-2">
        <Button
          variant="blue"
          className="flex-1 !py-2 text-xs"
          disabled={pending || rating === 0}
          onClick={submit}
        >
          {pending ? 'Sending…' : 'Submit feedback'}
        </Button>
        <Button
          variant="outline"
          className="!py-2 text-xs"
          onClick={() => setOpen(false)}
        >
          Cancel
        </Button>
      </div>
    </div>
  );
}

/** Message the employer about an application. */
function MessageEmployer({
  application,
  notify,
}: {
  application: Application;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [body, setBody] = useState('');
  const { pending, error, run } = useAction();

  const send = () =>
    run(async () => {
      await messagesApi.start(application.employer_id, body, application.job_id);
      setBody('');
      setOpen(false);
      notify(`Message sent to ${application.company}`);
    });

  if (!open) {
    return (
      <Button
        variant="outline"
        className="!py-2 text-xs mt-3 ml-2"
        onClick={() => setOpen(true)}
      >
        <MessageSquare size={13} /> Message employer
      </Button>
    );
  }

  return (
    <div className="mt-3 space-y-2 rounded-lg bg-[#F5F6F2] p-3">
      <TextArea
        rows={3}
        className="!text-xs !py-2"
        placeholder={`Ask ${application.company} a question`}
        value={body}
        onChange={(e) => setBody(e.target.value)}
      />
      {error && <ErrorNote message={error} />}
      <div className="flex gap-2">
        <Button
          variant="blue"
          className="flex-1 !py-2 text-xs"
          disabled={pending || !body.trim()}
          onClick={send}
        >
          <Send size={13} /> {pending ? 'Sending…' : 'Send'}
        </Button>
        <Button
          variant="outline"
          className="!py-2 text-xs"
          onClick={() => setOpen(false)}
        >
          Cancel
        </Button>
      </div>
    </div>
  );
}

export function ApplicationsView({ notify }: { notify: (m: string) => void }) {
  const { t } = useLanguage();
  const { data, loading, error, reload } = useLoad(
    useCallback(() => applicationsApi.mine(), []),
  );

  const applications = data?.results ?? [];

  return (
    <div>
      <SectionTitle sub={t('applications.subtitle')}>
        {t('applications.title')}
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && applications.length === 0 && (
        <EmptyNote>{t('applications.none')}</EmptyNote>
      )}

      <div className="space-y-4">
        {applications.map((a) => {
          const decided = a.status === 'ACCEPTED' || a.status === 'REJECTED';
          return (
            <Card key={a.id} className="p-5">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <p className="font-bold text-[#12141C]" style={styles.display}>
                    {a.title}
                  </p>
                  <p className="text-sm text-[#8B8F82]">{a.company}</p>
                </div>
                <Badge
                  tone={
                    a.status === 'ACCEPTED'
                      ? 'green'
                      : a.status === 'REJECTED'
                      ? 'red'
                      : 'amber'
                  }
                >
                  {a.status.toLowerCase()}
                </Badge>
              </div>
              <Trail steps={applicationSteps(a, t)} activeIndex={decided ? 3 : 1} />
              <div className="flex flex-wrap items-start">
                {decided && (
                  <LeaveFeedback application={a} onDone={reload} notify={notify} />
                )}
                <MessageEmployer application={a} notify={notify} />
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}

/* ========================== Resume builder ========================= */

const emptyResume: Omit<Resume, 'updated_at'> = {
  full_name: '',
  job_title: '',
  experience: '',
  education: '',
  skills: '',
  training: '',
  projects: '',
  languages: '',
  interests: '',
};

/**
 * The resume sections that are free text, in the order they appear in the
 * exported PDF. Each line the user types becomes one bullet.
 */
const resumeSections = [
  {
    key: 'education',
    labelKey: 'resume.education',
    rows: 5,
    placeholder:
      'Bachelor of Science in Computer Information Systems\nUniversity of Jordan, Amman, Jordan\nGPA: Very Good\nSep 2022 - Jun 2026',
    hint: 'One qualification per block. Leave a blank line between qualifications.',
  },
  {
    key: 'experience',
    labelKey: 'resume.experience',
    rows: 4,
    placeholder: 'Describe your work or training experience, one point per line',
    hint: 'Each line becomes a bullet point.',
  },
  {
    key: 'training',
    labelKey: 'resume.training',
    rows: 4,
    placeholder: 'Linux Unhatched - Cisco Networking Academy\nJavaScript Essentials - Cisco',
    hint: 'One course or certificate per line.',
  },
  {
    key: 'projects',
    labelKey: 'resume.projects',
    rows: 3,
    placeholder: 'Student Advisory and Course Planning System\nTechnoSouq Website',
    hint: 'One project per line.',
  },
  {
    key: 'languages',
    labelKey: 'resume.languages',
    rows: 2,
    placeholder: 'Arabic: Native\nEnglish: Fluent',
    hint: 'One language per line.',
  },
  {
    key: 'interests',
    labelKey: 'resume.interests',
    rows: 3,
    placeholder: 'Continuous learning, especially in technology',
    hint: 'One interest per line. Optional.',
  },
] as const;

export function ResumeBuilder({ notify }: { notify: (m: string) => void }) {
  const { t } = useLanguage();
  const { data, loading, error, reload } = useLoad(useCallback(() => resumeApi.get(), []));
  const [form, setForm] = useState(emptyResume);
  const { pending, error: saveError, run } = useAction();
  const download = useAction();
  const importAction = useAction();

  const templates = useLoad(useCallback(() => resumeApi.templates(), []));
  const [template, setTemplate] = useState('modern');
  const [githubUser, setGithubUser] = useState('');
  const [imported, setImported] = useState<GitHubImport | null>(null);

  useEffect(() => {
    if (data) {
      const { updated_at: _ignored, ...rest } = data;
      setForm(rest);
    }
  }, [data]);

  const save = () =>
    run(async () => {
      await resumeApi.save(form);
      notify('Resume saved');
    });

  // Save first, so the PDF always reflects what is on screen.
  const downloadPdf = () =>
    download.run(async () => {
      await resumeApi.save(form);
      await resumeApi.downloadPdf(template);
      notify('Resume downloaded as PDF');
    });

  const importFromGitHub = () =>
    importAction.run(async () => {
      const result = await resumeApi.importGitHub(githubUser);
      setImported(result);
    });

  /** Copy the imported details into the form; nothing is saved until Save. */
  const applyImport = () => {
    if (!imported) return;
    setForm({
      ...form,
      job_title: form.job_title || imported.suggested.job_title,
      skills: imported.suggested.skills || form.skills,
      experience: imported.suggested.experience || form.experience,
    });
    setImported(null);
    notify('GitHub details copied in — review, then save');
  };

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Fill in your details — you can edit or download this anytime">
        Create Your Resume
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}

      {!loading && !error && (
        <Card className="p-6 space-y-4">
          {/* Import from GitHub before filling anything in by hand. */}
          <div className="rounded-lg bg-[#F5F6F2] p-3">
            <p className="text-xs font-semibold text-[#5B5F52] mb-2">
              Import from GitHub
            </p>
            <div className="flex gap-2">
              <Field
                className="flex-1"
                placeholder="GitHub username"
                value={githubUser}
                onChange={(e) => setGithubUser(e.target.value)}
              />
              <Button
                variant="outline"
                className="!py-2 text-xs shrink-0"
                disabled={importAction.pending || !githubUser.trim()}
                onClick={importFromGitHub}
              >
                {importAction.pending ? 'Fetching…' : 'Import'}
              </Button>
            </div>
            {importAction.error && (
              <div className="mt-2">
                <ErrorNote message={importAction.error} />
              </div>
            )}
            {imported && (
              <div className="mt-3 bg-white rounded-lg p-3 border border-[#E4E6DE]">
                <p className="text-xs font-semibold text-[#12141C]">
                  {imported.profile.name || imported.profile.username} ·{' '}
                  {imported.profile.public_repos} repositories
                </p>
                {imported.profile.languages.length > 0 && (
                  <p className="text-xs text-[#5B5F52] mt-1">
                    Languages: {imported.profile.languages.slice(0, 8).join(', ')}
                  </p>
                )}
                <div className="flex gap-2 mt-2">
                  <Button
                    variant="blue"
                    className="!py-1.5 text-xs"
                    onClick={applyImport}
                  >
                    Use these details
                  </Button>
                  <Button
                    variant="outline"
                    className="!py-1.5 text-xs"
                    onClick={() => setImported(null)}
                  >
                    Discard
                  </Button>
                </div>
              </div>
            )}
            <p className="text-[10px] text-[#A6AA9C] mt-2">
              LinkedIn cannot be imported automatically — add its link on your
              profile instead.
            </p>
          </div>

          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              Full Name
            </label>
            <Field
              placeholder="Enter your full name"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              Job Title
            </label>
            <Field
              placeholder="e.g. Software Engineering Student"
              value={form.job_title}
              onChange={(e) => setForm({ ...form, job_title: e.target.value })}
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              {t('resume.skills')}
            </label>
            <TextArea
              rows={2}
              placeholder="Python, Django, Teamwork, Systems analysis"
              value={form.skills}
              onChange={(e) => setForm({ ...form, skills: e.target.value })}
            />
            <p className="text-xs text-[#8B8F82] mt-1.5">{t('resume.skillsHint')}</p>
          </div>

          {resumeSections.map((section) => (
            <div key={section.key}>
              <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
                {t(section.labelKey)}
              </label>
              <TextArea
                rows={section.rows}
                placeholder={section.placeholder}
                value={form[section.key]}
                onChange={(e) => setForm({ ...form, [section.key]: e.target.value })}
              />
              <p className="text-xs text-[#8B8F82] mt-1.5">{section.hint}</p>
            </div>
          ))}
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              PDF template
            </label>
            <select
              value={template}
              onChange={(e) => setTemplate(e.target.value)}
              className="w-full px-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm text-[#12141C] outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15"
              style={styles.body}
            >
              {(templates.data ?? []).map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label} — {t.description}
                </option>
              ))}
            </select>
          </div>

          {saveError && <ErrorNote message={saveError} />}
          {download.error && <ErrorNote message={download.error} />}
          <div className="flex gap-2">
            <Button
              variant="blue"
              className="flex-1"
              disabled={pending || download.pending}
              onClick={save}
            >
              {pending ? 'Saving…' : 'Save Resume'}
            </Button>
            <Button
              variant="outline"
              disabled={pending || download.pending}
              onClick={downloadPdf}
            >
              <Download size={14} />
              {download.pending ? 'Preparing…' : 'Download PDF'}
            </Button>
          </div>
        </Card>
      )}
    </div>
  );
}

/* ========================= Training courses ======================== */

function CourseCard({
  course,
  notify,
}: {
  course: Course;
  notify: (m: string) => void;
}) {
  const { user } = useAuth();
  const [registered, setRegistered] = useState(course.is_registered);
  const [form, setForm] = useState({
    name: user?.full_name ?? '',
    email: user?.email ?? '',
  });
  const { pending, error, run } = useAction();

  const register = () =>
    run(async () => {
      await coursesApi.register(course.id, form.name, form.email);
      setRegistered(true);
      notify(`Registered for ${course.title}`);
    });

  return (
    <Card className="p-5">
      <div className="flex items-center gap-2 text-[#2049E0] mb-1">
        <GraduationCap size={16} />
        <p className="font-bold" style={styles.display}>
          {course.title}
        </p>
      </div>
      <p className="text-sm text-[#8B8F82] mb-3">{course.provider}</p>
      <div className="text-xs text-[#5B5F52] space-y-1 mb-4" style={styles.mono}>
        <p>
          {course.location} · {course.duration}
        </p>
        <p>Starts {formatDate(course.start_date)}</p>
      </div>
      {course.source === 'EXTERNAL' ? (
        // Hosted on another platform, so enrolment happens over there.
        <div className="space-y-2">
          <Badge tone="blue">External course</Badge>
          <Button
            variant="blue"
            className="w-full !py-2 text-xs"
            onClick={() => window.open(course.external_url, '_blank', 'noopener')}
          >
            <ExternalLink size={13} /> Open on {course.provider}
          </Button>
        </div>
      ) : registered ? (
        <Badge tone="green">Registered — confirmation pending</Badge>
      ) : (
        <div className="space-y-2">
          <Field
            placeholder="Full name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <Field
            placeholder="Email address"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
          />
          {error && <ErrorNote message={error} />}
          <Button
            variant="blue"
            className="w-full !py-2 text-xs"
            disabled={pending}
            onClick={register}
          >
            <Check size={14} /> {pending ? 'Registering…' : 'Register Now'}
          </Button>
        </div>
      )}
    </Card>
  );
}

export function CoursesView({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(useCallback(() => coursesApi.list(), []));
  const courses = data?.results ?? [];

  return (
    <div>
      <SectionTitle sub="Upgrade your skills with a training program">
        Training Courses
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && courses.length === 0 && (
        <EmptyNote>No courses are open for registration right now.</EmptyNote>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {courses.map((c) => (
          <CourseCard key={c.id} course={c} notify={notify} />
        ))}
      </div>
    </div>
  );
}

/* ========================= Skill assessment ======================== */

function AssessmentResultPanel({
  result,
  onRetake,
  onBack,
}: {
  result: AssessmentResult;
  onRetake: () => void;
  onBack: () => void;
}) {
  return (
    <Card className="p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <p className="text-3xl font-bold text-[#12141C]" style={styles.display}>
            {result.score}%
          </p>
          <p className="text-sm text-[#8B8F82]">
            {result.correct_count} of {result.total_questions} correct
          </p>
        </div>
        <Badge tone={result.passed ? 'green' : 'amber'}>
          {result.passed ? 'Passed' : 'Needs practice'}
        </Badge>
      </div>

      <div className="rounded-lg bg-[#F5F6F2] p-4 mb-4">
        <p className="text-xs font-bold text-[#12141C] mb-2">Suggestions</p>
        {result.suggestions.messages.map((m, i) => (
          <p key={i} className="text-sm text-[#5B5F52] mb-1">
            {m}
          </p>
        ))}
        {result.suggestions.recommended_courses.length > 0 && (
          <div className="mt-3">
            <p className="text-xs font-bold text-[#12141C] mb-1.5">
              Recommended training
            </p>
            {result.suggestions.recommended_courses.map((c) => (
              <p key={c.id} className="text-sm text-[#2049E0]">
                {c.title} — {c.provider}
              </p>
            ))}
          </div>
        )}
      </div>

      <p className="text-xs font-bold text-[#12141C] mb-2">Your answers</p>
      <div className="space-y-3">
        {result.results.map((r) => (
          <div
            key={r.question_id}
            className="border-l-2 pl-3"
            style={{ borderColor: r.is_correct ? '#14A866' : '#D64545' }}
          >
            <p className="text-sm text-[#12141C] flex items-start gap-1.5">
              {r.is_correct ? (
                <Check size={14} className="text-[#14A866] mt-0.5 shrink-0" />
              ) : (
                <X size={14} className="text-[#D64545] mt-0.5 shrink-0" />
              )}
              {r.question}
            </p>
            {!r.is_correct && (
              <p className="text-xs text-[#8B8F82] mt-1">
                You answered: {r.your_answer ?? 'nothing'} · Correct:{' '}
                <span className="text-[#0F8F56] font-semibold">{r.correct_answer}</span>
              </p>
            )}
            {!r.is_correct && r.explanation && (
              <p className="text-xs text-[#5B5F52] mt-1">{r.explanation}</p>
            )}
          </div>
        ))}
      </div>

      <div className="flex gap-2 mt-5">
        <Button variant="blue" className="flex-1 !py-2 text-xs" onClick={onRetake}>
          Retake
        </Button>
        <Button variant="outline" className="flex-1 !py-2 text-xs" onClick={onBack}>
          Back to assessments
        </Button>
      </div>
    </Card>
  );
}

function TakeAssessment({
  assessmentId,
  onBack,
}: {
  assessmentId: number;
  onBack: () => void;
}) {
  const load = useCallback(() => assessmentsApi.get(assessmentId), [assessmentId]);
  const { data, loading, error, reload } = useLoad<AssessmentDetail>(load);

  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [result, setResult] = useState<AssessmentResult | null>(null);
  const { pending, error: submitError, run } = useAction();

  const submit = () =>
    run(async () => {
      setResult(await assessmentsApi.submit(assessmentId, answers));
    });

  const restart = () => {
    setAnswers({});
    setResult(null);
  };

  if (loading) return <Loading />;
  if (error) return <ErrorNote message={error} onRetry={reload} />;
  if (!data) return null;

  const answeredCount = Object.keys(answers).length;

  return (
    <div className="max-w-lg">
      <button
        onClick={onBack}
        className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
      >
        <ArrowLeft size={13} /> All assessments
      </button>
      <SectionTitle sub={data.description}>{data.title}</SectionTitle>

      {result ? (
        <AssessmentResultPanel result={result} onRetake={restart} onBack={onBack} />
      ) : (
        <>
          <div className="space-y-4">
            {data.questions.map((q, index) => (
              <Card key={q.id} className="p-5">
                <p className="text-sm font-semibold text-[#12141C] mb-3">
                  {index + 1}. {q.text}
                </p>
                <div className="space-y-2">
                  {q.choices.map((c) => (
                    <label
                      key={c.id}
                      className="flex items-center gap-2.5 text-sm text-[#5B5F52] cursor-pointer"
                    >
                      <input
                        type="radio"
                        name={`q-${q.id}`}
                        checked={answers[q.id] === c.id}
                        onChange={() => setAnswers({ ...answers, [q.id]: c.id })}
                        className="accent-[#2049E0]"
                      />
                      {c.text}
                    </label>
                  ))}
                </div>
              </Card>
            ))}
          </div>

          {submitError && (
            <div className="mt-4">
              <ErrorNote message={submitError} />
            </div>
          )}

          <div className="mt-4 flex items-center gap-3">
            <Button
              variant="blue"
              disabled={pending || answeredCount === 0}
              onClick={submit}
            >
              {pending ? 'Checking…' : 'Submit Answers'}
            </Button>
            <span className="text-xs text-[#8B8F82]">
              {answeredCount} of {data.questions.length} answered
            </span>
          </div>
        </>
      )}
    </div>
  );
}

export function AssessmentsView() {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => assessmentsApi.list(), []),
  );
  const [openId, setOpenId] = useState<number | null>(null);

  if (openId !== null) {
    return (
      <TakeAssessment
        assessmentId={openId}
        onBack={() => {
          setOpenId(null);
          reload();
        }}
      />
    );
  }

  const assessments = data?.results ?? [];

  return (
    <div>
      <SectionTitle sub="Check where you stand and get advice on what to study next">
        Skill Assessment
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && assessments.length === 0 && (
        <EmptyNote>No assessments are available yet.</EmptyNote>
      )}

      <div className="grid sm:grid-cols-2 gap-4">
        {assessments.map((a) => (
          <Card key={a.id} className="p-5">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2 text-[#2049E0] mb-1">
                <ClipboardCheck size={16} />
                <p className="font-bold" style={styles.display}>
                  {a.title}
                </p>
              </div>
              {a.best_score !== null && (
                <Badge tone={a.best_score >= 70 ? 'green' : 'amber'}>
                  best {a.best_score}%
                </Badge>
              )}
            </div>
            <p className="text-sm text-[#8B8F82] mb-3">{a.description}</p>
            <p className="text-xs text-[#5B5F52] mb-4" style={styles.mono}>
              {a.skill_area} · {a.question_count} questions
            </p>
            <Button
              variant="blue"
              className="w-full !py-2 text-xs"
              onClick={() => setOpenId(a.id)}
            >
              {a.best_score === null ? 'Start Assessment' : 'Retake'}
            </Button>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ========================= Career assistant ======================== */
/* Answers are held in the interface; there is no assistant API. */

const suggestedQuestions = ['How to write a CV?', 'Interview tips', 'Best job sites'];

const chatAnswers: Record<string, string> = {
  'How to write a CV?':
    "Start by highlighting your soft and technical skills, then list experience with clear, measurable outcomes. Keep it to one page if you're early career.",
  'Interview tips':
    'Research the company, prepare 2-3 questions to ask, and practice explaining your projects out loud before the call.',
  'Best job sites':
    'For Jordan-based roles, check Bayt, Akhtaboot, and LinkedIn — and keep your JOBNSET profile updated for AI matches.',
};

export function ChatAI() {
  const [messages, setMessages] = useState([
    {
      from: 'ai',
      text: 'Ask anything about your career journey — CVs, interviews, or where to look for roles.',
    },
  ]);
  const [input, setInput] = useState('');

  const ask = (q: string) => {
    setMessages((m) => [
      ...m,
      { from: 'user', text: q },
      {
        from: 'ai',
        text:
          chatAnswers[q] ||
          "Here's a tip: keep your JOBNSET profile updated so recommendations stay sharp.",
      },
    ]);
    setInput('');
  };

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Your step-by-step guide, not a search engine">
        Career Assistant
      </SectionTitle>
      <Card className="p-5 flex flex-col h-[480px]">
        <div className="flex-1 overflow-y-auto space-y-3 mb-3 pr-1">
          {messages.map((m, i) => (
            <div
              key={i}
              className={`flex ${m.from === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[80%] px-3.5 py-2.5 rounded-xl text-sm ${
                  m.from === 'user'
                    ? 'bg-[#12141C] text-white'
                    : 'bg-[#F5F6F2] text-[#12141C]'
                }`}
              >
                {m.text}
              </div>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap gap-2 mb-3">
          {suggestedQuestions.map((q) => (
            <button
              key={q}
              onClick={() => ask(q)}
              className="text-xs px-3 py-1.5 rounded-full bg-[#E9EEFD] text-[#2049E0] font-semibold hover:bg-[#DCE5FC]"
            >
              {q}
            </button>
          ))}
        </div>
        <div className="flex gap-2">
          <Field
            className="flex-1"
            placeholder="Write down your question"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && input.trim()) ask(input);
            }}
          />
          <Button variant="blue" className="!px-3" onClick={() => input.trim() && ask(input)}>
            <Send size={15} />
          </Button>
        </div>
      </Card>
    </div>
  );
}

/* ============================= Settings ============================ */

const preferenceFields = [
  { key: 'notify_new_job', labelKey: 'settings.newJob' },
  { key: 'notify_application_update', labelKey: 'settings.applicationUpdate' },
  { key: 'notify_weekly_summary', labelKey: 'settings.weekly' },
] as const;

export function SeekerSettings({ notify }: { notify: (m: string) => void }) {
  const { logout } = useAuth();
  const { t } = useLanguage();
  const { data, loading, error, reload } = useLoad(
    useCallback(() => profileApi.getSeeker(), []),
  );

  const [prefs, setPrefs] = useState({
    notify_new_job: false,
    notify_application_update: true,
    notify_weekly_summary: true,
  });
  const { pending, error: saveError, run } = useAction();

  const [reason, setReason] = useState('');
  const [confirmDelete, setConfirmDelete] = useState(false);
  const deleteAction = useAction();

  useEffect(() => {
    if (data) {
      setPrefs({
        notify_new_job: data.notify_new_job,
        notify_application_update: data.notify_application_update,
        notify_weekly_summary: data.notify_weekly_summary,
      });
    }
  }, [data]);

  const savePrefs = () =>
    run(async () => {
      await profileApi.updateSeeker(prefs);
      notify('Preferences saved');
    });

  const deleteAccount = () =>
    deleteAction.run(async () => {
      await authApi.deleteAccount(reason);
      notify('Account deleted');
      await logout();
    });

  return (
    <div className="max-w-lg space-y-6">
      <div>
        <SectionTitle sub={t('settings.languageSubtitle')}>
          {t('settings.language')}
        </SectionTitle>
        <Card className="p-5">
          <LanguageToggle />
        </Card>
      </div>

      <div>
        <SectionTitle sub={t('settings.notificationsSubtitle')}>
          {t('settings.notifications')}
        </SectionTitle>
        {loading && <Loading />}
        {error && <ErrorNote message={error} onRetry={reload} />}
        {!loading && !error && (
          <Card className="p-5 space-y-3">
            {preferenceFields.map((p) => (
              <label
                key={p.key}
                className="flex items-center gap-2.5 text-sm text-[#12141C]"
              >
                <input
                  type="checkbox"
                  checked={prefs[p.key]}
                  onChange={() => setPrefs({ ...prefs, [p.key]: !prefs[p.key] })}
                  className="accent-[#2049E0]"
                />
                {t(p.labelKey)}
              </label>
            ))}
            {saveError && <ErrorNote message={saveError} />}
            <Button
              variant="blue"
              className="!py-2 text-xs mt-1"
              disabled={pending}
              onClick={savePrefs}
            >
              {pending ? t('action.saving') : t('settings.savePreferences')}
            </Button>
          </Card>
        )}
      </div>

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
          {deleteAction.error && <ErrorNote message={deleteAction.error} />}
          {!confirmDelete ? (
            <Button
              variant="danger"
              className="w-full"
              onClick={() => setConfirmDelete(true)}
            >
              <Trash2 size={14} /> {t('settings.deleteButton')}
            </Button>
          ) : (
            <div className="space-y-2">
              <p className="text-xs text-[#C23A3A]">{t('settings.confirmDelete')}</p>
              <div className="flex gap-2">
                <Button
                  variant="dangerSolid"
                  className="flex-1 !py-2 text-xs"
                  disabled={deleteAction.pending}
                  onClick={deleteAccount}
                >
                  {deleteAction.pending ? t('action.saving') : t('settings.yesDelete')}
                </Button>
                <Button
                  variant="outline"
                  className="flex-1 !py-2 text-xs"
                  onClick={() => setConfirmDelete(false)}
                >
                  {t('action.cancel')}
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
