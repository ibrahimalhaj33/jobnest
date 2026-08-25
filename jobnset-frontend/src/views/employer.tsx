import { useCallback, useEffect, useState } from 'react';
import { FileText, MessageSquare, Send, Star, Trash2, Video } from 'lucide-react';

import {
  applicationsApi,
  authApi,
  interviewsApi,
  jobsApi,
  messagesApi,
} from '../api/services';
import { useAuth } from '../auth';
import { useAction, useLoad } from '../useApi';
import type { Applicant, ApplicationStatus, Job } from '../types';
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
  formatDate,
  styles,
} from '../ui';

/* ============================ Post a job =========================== */

/** Accepts "700" or "600-700" and returns the two bounds. */
function parseSalary(input: string): { min: number | null; max: number | null } {
  const numbers = input.match(/\d+/g);
  if (!numbers || numbers.length === 0) return { min: null, max: null };
  const min = Number(numbers[0]);
  const max = numbers.length > 1 ? Number(numbers[1]) : min;
  return { min, max };
}

export function PostJobView({ notify }: { notify: (m: string) => void }) {
  const { user } = useAuth();
  const company = user?.employer_profile?.company_name ?? '';

  const [form, setForm] = useState({
    title: '',
    location: '',
    salary: '',
    description: '',
  });
  const { pending, error, run } = useAction();

  const post = () =>
    run(async () => {
      const { min, max } = parseSalary(form.salary);
      await jobsApi.create({
        title: form.title,
        description: form.description,
        location: form.location,
        salary_min: min,
        salary_max: max,
      });
      setForm({ title: '', location: '', salary: '', description: '' });
      notify('Job posted — awaiting supervisor review');
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Reach students and graduates on JOBNSET">
        Post a New Job
      </SectionTitle>
      <Card className="p-6 space-y-4">
        <Field
          placeholder="Job title"
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
        />
        {/* The company always comes from the signed-in employer's profile. */}
        <Field placeholder="Company" value={company} disabled readOnly />
        <Field
          placeholder="Location"
          value={form.location}
          onChange={(e) => setForm({ ...form, location: e.target.value })}
        />
        <Field
          placeholder="Salary (e.g. 600-700 JOD/month)"
          value={form.salary}
          onChange={(e) => setForm({ ...form, salary: e.target.value })}
        />
        <TextArea
          rows={3}
          placeholder="Describe responsibilities and requirements"
          value={form.description}
          onChange={(e) => setForm({ ...form, description: e.target.value })}
        />
        {error && <ErrorNote message={error} />}
        <Button variant="blue" className="w-full" disabled={pending} onClick={post}>
          {pending ? 'Posting…' : 'Post Job'}
        </Button>
      </Card>
    </div>
  );
}

/* ========================= Review applicants ======================= */

function SendResponse({
  applicant,
  onDecide,
}: {
  applicant: Applicant;
  onDecide: (status: ApplicationStatus, message: string) => Promise<void>;
}) {
  const [choice, setChoice] = useState<ApplicationStatus | null>(null);
  const [msg, setMsg] = useState('');
  const { pending, error, run } = useAction();

  return (
    <div className="space-y-2">
      <div className="flex gap-4 text-sm">
        <label className="flex items-center gap-1.5">
          <input
            type="radio"
            name={`r-${applicant.id}`}
            checked={choice === 'ACCEPTED'}
            onChange={() => {
              setChoice('ACCEPTED');
              setMsg(`Hi ${applicant.name},\nWe are pleased to inform you...`);
            }}
            className="accent-[#14A866]"
          />{' '}
          Accept
        </label>
        <label className="flex items-center gap-1.5">
          <input
            type="radio"
            name={`r-${applicant.id}`}
            checked={choice === 'REJECTED'}
            onChange={() => {
              setChoice('REJECTED');
              setMsg(`Hi ${applicant.name},\nThank you for applying...`);
            }}
            className="accent-[#D64545]"
          />{' '}
          Reject
        </label>
      </div>
      <TextArea
        rows={3}
        value={msg}
        onChange={(e) => setMsg(e.target.value)}
        placeholder="Hi [Name], We are pleased to inform you..."
        className="!text-xs !py-2"
      />
      {error && <ErrorNote message={error} />}
      <Button
        variant="blue"
        className="!py-2 text-xs"
        disabled={!choice || pending}
        onClick={() => choice && run(() => onDecide(choice, msg))}
      >
        <Send size={13} /> {pending ? 'Sending…' : 'Send Notification'}
      </Button>
    </div>
  );
}

/** Employer's private 1-5 rating of a candidate. */
function CandidateRating({
  applicant,
  onChanged,
}: {
  applicant: Applicant;
  onChanged: () => void;
}) {
  const [rating, setRating] = useState(applicant.employer_rating ?? 0);
  const [notes, setNotes] = useState(applicant.employer_notes);
  const { pending, error, run } = useAction();

  const save = (value: number) =>
    run(async () => {
      setRating(value);
      await applicationsApi.rate(applicant.id, value, notes);
      onChanged();
    });

  return (
    <div>
      <p className="text-xs font-semibold text-[#5B5F52] mb-1.5">
        Your rating (only you can see this)
      </p>
      <div className="flex items-center gap-1 mb-2">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            disabled={pending}
            onClick={() => save(value)}
            title={`${value} out of 5`}
          >
            <Star
              size={18}
              className={
                value <= rating ? 'text-[#F2A93B] fill-[#F2A93B]' : 'text-[#DCDFD6]'
              }
            />
          </button>
        ))}
        {rating > 0 && (
          <span className="text-xs text-[#8B8F82] ml-1" style={styles.mono}>
            {rating}/5
          </span>
        )}
      </div>
      <TextArea
        rows={2}
        className="!text-xs !py-2"
        placeholder="Private notes about this candidate"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
        onBlur={() => rating > 0 && save(rating)}
      />
      {error && <ErrorNote message={error} />}
    </div>
  );
}

/** Schedule a video interview and send the applicant a joinable link. */
function ScheduleInterview({
  applicant,
  notify,
}: {
  applicant: Applicant;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [when, setWhen] = useState('');
  const [duration, setDuration] = useState(30);
  const [notes, setNotes] = useState('');
  const { pending, error, run } = useAction();

  const schedule = () =>
    run(async () => {
      await interviewsApi.schedule({
        application_id: applicant.id,
        // datetime-local has no timezone, so convert to ISO here.
        scheduled_for: new Date(when).toISOString(),
        duration_minutes: duration,
        notes,
      });
      setOpen(false);
      setWhen('');
      setNotes('');
      notify(`Interview scheduled with ${applicant.name}`);
    });

  if (!open) {
    return (
      <Button
        variant="outline"
        className="!py-2 text-xs w-full"
        onClick={() => setOpen(true)}
      >
        <Video size={13} /> Schedule interview
      </Button>
    );
  }

  return (
    <div className="space-y-2 rounded-lg bg-[#F5F6F2] p-3">
      <p className="text-xs font-semibold text-[#5B5F52]">Schedule an interview</p>
      <input
        type="datetime-local"
        value={when}
        onChange={(e) => setWhen(e.target.value)}
        className="w-full px-3 py-2 rounded-lg border border-[#DCDFD6] bg-white text-xs outline-none focus:border-[#2049E0]"
      />
      <select
        value={duration}
        onChange={(e) => setDuration(Number(e.target.value))}
        className="w-full px-3 py-2 rounded-lg border border-[#DCDFD6] bg-white text-xs outline-none focus:border-[#2049E0]"
      >
        {[15, 30, 45, 60].map((m) => (
          <option key={m} value={m}>
            {m} minutes
          </option>
        ))}
      </select>
      <TextArea
        rows={2}
        className="!text-xs !py-2"
        placeholder="Anything the candidate should prepare"
        value={notes}
        onChange={(e) => setNotes(e.target.value)}
      />
      {error && <ErrorNote message={error} />}
      <div className="flex gap-2">
        <Button
          variant="blue"
          className="flex-1 !py-2 text-xs"
          disabled={pending || !when}
          onClick={schedule}
        >
          {pending ? 'Scheduling…' : 'Send invitation'}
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

/** Open a direct message thread with the applicant. */
function MessageApplicant({
  applicant,
  notify,
}: {
  applicant: Applicant;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [body, setBody] = useState('');
  const { pending, error, run } = useAction();

  const send = () =>
    run(async () => {
      await messagesApi.start(applicant.applicant_id, body);
      setBody('');
      setOpen(false);
      notify(`Message sent to ${applicant.name}`);
    });

  if (!open) {
    return (
      <Button
        variant="outline"
        className="!py-2 text-xs w-full"
        onClick={() => setOpen(true)}
      >
        <MessageSquare size={13} /> Send a message
      </Button>
    );
  }

  return (
    <div className="space-y-2 rounded-lg bg-[#F5F6F2] p-3">
      <TextArea
        rows={3}
        className="!text-xs !py-2"
        placeholder={`Write to ${applicant.name}`}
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

function ApplicantRow({
  applicant,
  onDecide,
  onChanged,
  notify,
}: {
  applicant: Applicant;
  onDecide: (status: ApplicationStatus, message: string) => Promise<void>;
  onChanged: () => void;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const decided = applicant.status === 'ACCEPTED' || applicant.status === 'REJECTED';

  return (
    <Card className="p-4">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-semibold text-[#12141C] text-sm">{applicant.name}</p>
          <p className="text-xs text-[#8B8F82]">{applicant.email}</p>
        </div>
        <div className="flex items-center gap-3">
          {decided && (
            <Badge tone={applicant.status === 'ACCEPTED' ? 'green' : 'red'}>
              {applicant.status.toLowerCase()}
            </Badge>
          )}
          <button
            onClick={() => setOpen(!open)}
            className="text-xs text-[#2049E0] font-semibold flex items-center gap-1"
          >
            <FileText size={13} /> View CV
          </button>
        </div>
      </div>
      {open && (
        <div className="mt-4 pt-4 border-t border-[#E4E6DE] space-y-4">
          <p className="text-xs text-[#8B8F82]" style={styles.mono}>
            {applicant.cv ?? 'No CV file attached'}
          </p>
          {applicant.cover_letter && (
            <p className="text-xs text-[#5B5F52]">{applicant.cover_letter}</p>
          )}

          <CandidateRating applicant={applicant} onChanged={onChanged} />
          <ScheduleInterview applicant={applicant} notify={notify} />
          <MessageApplicant applicant={applicant} notify={notify} />

          {decided ? (
            <p className="text-xs text-[#8B8F82]">
              You already replied: {applicant.decision_message || '(no message)'}
            </p>
          ) : (
            <SendResponse applicant={applicant} onDecide={onDecide} />
          )}
        </div>
      )}
    </Card>
  );
}

export function ReviewApplicantsView({ notify }: { notify: (m: string) => void }) {
  // Applicants belong to a specific posting, so the employer picks one first.
  const jobsState = useLoad(useCallback(() => jobsApi.mine(), []));
  const [jobId, setJobId] = useState<number | null>(null);

  const jobs: Job[] = jobsState.data?.results ?? [];

  useEffect(() => {
    if (jobId === null && jobs.length > 0) setJobId(jobs[0].id);
  }, [jobs, jobId]);

  const loadApplicants = useCallback(
    () => (jobId ? jobsApi.applicants(jobId) : Promise.resolve(null)),
    [jobId],
  );
  const applicantsState = useLoad(loadApplicants);

  const applicants = applicantsState.data?.results ?? [];
  const selected = jobs.find((j) => j.id === jobId);

  const decide = async (
    applicationId: number,
    status: ApplicationStatus,
    message: string,
  ) => {
    await applicationsApi.decide(applicationId, status, message);
    notify(
      `${applicants.find((a) => a.id === applicationId)?.name ?? 'Applicant'} was ` +
        `${status.toLowerCase()} — notification sent`,
    );
    applicantsState.reload();
  };

  return (
    <div className="max-w-lg">
      <SectionTitle
        sub={
          selected
            ? `${selected.title} · ${applicants.length} applicant${
                applicants.length === 1 ? '' : 's'
              }`
            : 'Choose one of your postings'
        }
      >
        Review Applicants
      </SectionTitle>

      {jobsState.loading && <Loading />}
      {jobsState.error && (
        <ErrorNote message={jobsState.error} onRetry={jobsState.reload} />
      )}
      {!jobsState.loading && !jobsState.error && jobs.length === 0 && (
        <EmptyNote>You have not posted any jobs yet.</EmptyNote>
      )}

      {jobs.length > 0 && (
        <div className="mb-4">
          <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
            Job posting
          </label>
          <select
            value={jobId ?? ''}
            onChange={(e) => setJobId(Number(e.target.value))}
            className="w-full px-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm text-[#12141C] outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15"
            style={styles.body}
          >
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title} — {j.status.toLowerCase()} ({j.application_count ?? 0})
              </option>
            ))}
          </select>
        </div>
      )}

      {applicantsState.loading && jobId !== null && <Loading />}
      {applicantsState.error && (
        <ErrorNote message={applicantsState.error} onRetry={applicantsState.reload} />
      )}

      <div className="space-y-3">
        {applicants.map((a) => (
          <ApplicantRow
            key={a.id}
            applicant={a}
            notify={notify}
            onChanged={applicantsState.reload}
            onDecide={(status, message) => decide(a.id, status, message)}
          />
        ))}
        {!applicantsState.loading && jobId !== null && applicants.length === 0 && (
          <EmptyNote>No applicants for this posting yet.</EmptyNote>
        )}
      </div>
    </div>
  );
}

/* ====================== Supervisor review (admin) ================== */

export function SupervisorReviewView({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(useCallback(() => jobsApi.pending(), []));
  const [note, setNote] = useState('');
  const { pending: busy, error: actionError, run } = useAction();

  const jobs = data?.results ?? [];

  const review = (job: Job, approve: boolean) =>
    run(async () => {
      if (approve) {
        await jobsApi.approve(job.id);
        notify('Job approved and published');
      } else {
        await jobsApi.reject(job.id, note);
        notify('Job rejected');
      }
      setNote('');
      reload();
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Approve before it goes live to job seekers">
        Review Job Submission
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && jobs.length === 0 && (
        <EmptyNote>Nothing is waiting for review.</EmptyNote>
      )}
      {actionError && <ErrorNote message={actionError} />}

      <div className="space-y-4">
        {jobs.map((job) => (
          <Card key={job.id} className="p-5">
            <p className="font-bold text-[#12141C]" style={styles.display}>
              {job.title}
            </p>
            <div className="text-sm text-[#5B5F52] space-y-1 mt-2" style={styles.mono}>
              <p>Company: {job.company}</p>
              <p>Location: {job.location}</p>
              <p>Salary: {job.salary}</p>
              <p>Submitted: {formatDate(job.created_at)}</p>
            </div>
            <p className="text-sm text-[#5B5F52] mt-3">{job.description}</p>
            <Field
              className="mt-3"
              placeholder="Reason for rejection (optional)"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <div className="flex gap-2 mt-4">
              <Button
                variant="green"
                className="flex-1"
                disabled={busy}
                onClick={() => review(job, true)}
              >
                Approve
              </Button>
              <Button
                variant="danger"
                className="flex-1"
                disabled={busy}
                onClick={() => review(job, false)}
              >
                Reject
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ============================= Settings ============================ */

export function EmployerSettings({ notify }: { notify: (m: string) => void }) {
  const { logout } = useAuth();
  const [reason, setReason] = useState('');
  const { pending, error, run } = useAction();

  const deleteAccount = () =>
    run(async () => {
      await authApi.deleteAccount(reason);
      notify('Account deleted');
      await logout();
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Manage your employer account">Settings</SectionTitle>
      <Card className="p-5">
        <Field
          className="mb-3"
          placeholder="Reason for leaving (optional)"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
        {error && <ErrorNote message={error} />}
        <Button variant="danger" className="w-full" disabled={pending} onClick={deleteAccount}>
          <Trash2 size={14} /> {pending ? 'Deleting…' : 'Delete My Account'}
        </Button>
      </Card>
    </div>
  );
}
