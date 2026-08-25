import { useCallback, useEffect, useRef, useState } from 'react';
import { ArrowLeft, LifeBuoy, Send, Video } from 'lucide-react';

import { interviewsApi, messagesApi, supportApi } from '../api/services';
import { useAuth } from '../auth';
import { useAction, useLoad } from '../useApi';
import type { Message, SupportTicket } from '../types';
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

/* ============================= Messages ============================ */

function Thread({
  conversationId,
  title,
  onBack,
}: {
  conversationId: number;
  title: string;
  onBack: () => void;
}) {
  const load = useCallback(() => messagesApi.messages(conversationId), [conversationId]);
  const { data, loading, error, reload } = useLoad<Message[]>(load);

  const [body, setBody] = useState('');
  const { pending, error: sendError, run } = useAction();
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' });
  }, [data]);

  const send = () =>
    run(async () => {
      await messagesApi.send(conversationId, body);
      setBody('');
      reload();
    });

  const messages = data ?? [];

  return (
    <div className="max-w-lg">
      <button
        onClick={onBack}
        className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
      >
        <ArrowLeft size={13} /> All conversations
      </button>
      <SectionTitle>{title}</SectionTitle>

      <Card className="p-5 flex flex-col h-[480px]">
        <div className="flex-1 overflow-y-auto space-y-3 mb-3 pe-1">
          {loading && <Loading />}
          {error && <ErrorNote message={error} onRetry={reload} />}
          {!loading && messages.length === 0 && (
            <EmptyNote>No messages yet. Say hello.</EmptyNote>
          )}
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.is_mine ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[80%] px-3.5 py-2.5 rounded-xl text-sm ${
                  m.is_mine
                    ? 'bg-[#12141C] text-white'
                    : 'bg-[#F5F6F2] text-[#12141C]'
                }`}
              >
                {m.body}
                <p
                  className={`text-[10px] mt-1 ${
                    m.is_mine ? 'text-white/60' : 'text-[#A6AA9C]'
                  }`}
                  style={styles.mono}
                >
                  {formatDate(m.created_at)}
                </p>
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        {sendError && (
          <div className="mb-2">
            <ErrorNote message={sendError} />
          </div>
        )}
        <div className="flex gap-2">
          <Field
            className="flex-1"
            placeholder="Write a message"
            value={body}
            onChange={(e) => setBody(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && body.trim() && !pending) send();
            }}
          />
          <Button
            variant="blue"
            className="!px-3"
            disabled={pending || !body.trim()}
            onClick={send}
          >
            <Send size={15} />
          </Button>
        </div>
      </Card>
    </div>
  );
}

export function MessagesView() {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => messagesApi.conversations(), []),
  );
  const [open, setOpen] = useState<{ id: number; name: string } | null>(null);

  if (open) {
    return (
      <Thread
        conversationId={open.id}
        title={open.name}
        onBack={() => {
          setOpen(null);
          reload();
        }}
      />
    );
  }

  const conversations = data?.results ?? [];

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Ask a question or follow up on an application">
        Messages
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && conversations.length === 0 && (
        <EmptyNote>
          No conversations yet. Start one from an application or an applicant.
        </EmptyNote>
      )}

      <div className="space-y-3">
        {conversations.map((c) => (
          <Card key={c.id} className="p-4">
            <button
              className="w-full text-start"
              onClick={() => setOpen({ id: c.id, name: c.other_name })}
            >
              <div className="flex items-start justify-between">
                <div className="min-w-0">
                  <p className="font-semibold text-[#12141C] text-sm">
                    {c.other_name}
                  </p>
                  {c.job_title && (
                    <p className="text-xs text-[#8B8F82]">About: {c.job_title}</p>
                  )}
                  <p className="text-xs text-[#5B5F52] mt-1 truncate">
                    {c.last_message}
                  </p>
                </div>
                <div className="flex flex-col items-end gap-1 shrink-0 ps-2">
                  {c.unread_count > 0 && <Badge tone="blue">{c.unread_count} new</Badge>}
                  <span className="text-[10px] text-[#A6AA9C]" style={styles.mono}>
                    {formatDate(c.updated_at)}
                  </span>
                </div>
              </div>
            </button>
          </Card>
        ))}
      </div>
    </div>
  );
}

/* ============================ Interviews =========================== */

export function InterviewsView({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => interviewsApi.list(), []),
  );
  const { pending, run } = useAction();

  const interviews = data?.results ?? [];

  const cancel = (id: number) =>
    run(async () => {
      await interviewsApi.cancel(id);
      notify('Interview cancelled');
      reload();
    });

  return (
    <div className="max-w-lg">
      <SectionTitle sub="Join from the browser — no installation needed">
        Interviews
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && interviews.length === 0 && (
        <EmptyNote>No interviews scheduled.</EmptyNote>
      )}

      <div className="space-y-3">
        {interviews.map((i) => {
          const when = new Date(i.scheduled_for);
          const cancelled = i.status === 'CANCELLED';
          return (
            <Card key={i.id} className="p-5">
              <div className="flex items-start justify-between mb-2">
                <div>
                  <p className="font-bold text-[#12141C]" style={styles.display}>
                    {i.job_title}
                  </p>
                  <p className="text-sm text-[#8B8F82]">
                    {i.company} · {i.candidate_name}
                  </p>
                </div>
                <Badge tone={cancelled ? 'red' : 'green'}>
                  {i.status.toLowerCase()}
                </Badge>
              </div>
              <div className="text-xs text-[#5B5F52] space-y-1" style={styles.mono}>
                <p>
                  {when.toLocaleDateString('en-GB')} at{' '}
                  {when.toLocaleTimeString('en-GB', {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}{' '}
                  · {i.duration_minutes} min
                </p>
              </div>
              {i.notes && <p className="text-sm text-[#5B5F52] mt-2">{i.notes}</p>}
              {!cancelled && (
                <div className="flex gap-2 mt-4">
                  <Button
                    variant="green"
                    className="flex-1 !py-2 text-xs"
                    onClick={() => window.open(i.meeting_url, '_blank', 'noopener')}
                  >
                    <Video size={14} /> Join interview
                  </Button>
                  <Button
                    variant="danger"
                    className="!py-2 text-xs"
                    disabled={pending}
                    onClick={() => cancel(i.id)}
                  >
                    Cancel
                  </Button>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}

/* ============================= Support ============================= */

const categories = [
  { value: 'ACCOUNT', label: 'Account' },
  { value: 'JOBS', label: 'Jobs and applications' },
  { value: 'TECHNICAL', label: 'Technical problem' },
  { value: 'OTHER', label: 'Something else' },
];

/** An administrator answering one request from the queue. */
function RespondToTicket({
  ticket,
  onDone,
  notify,
}: {
  ticket: SupportTicket;
  onDone: () => void;
  notify: (m: string) => void;
}) {
  const [reply, setReply] = useState(ticket.admin_reply);
  const [resolve, setResolve] = useState(true);
  const { pending, error, run } = useAction();

  const send = () =>
    run(async () => {
      await supportApi.respond(ticket.id, reply, resolve);
      notify(`Replied to ${ticket.from_name}`);
      onDone();
    });

  return (
    <div className="mt-3 pt-3 border-t border-[#E4E6DE] space-y-2">
      <TextArea
        rows={3}
        className="!text-xs !py-2"
        placeholder={`Reply to ${ticket.from_name}`}
        value={reply}
        onChange={(e) => setReply(e.target.value)}
      />
      <label className="flex items-center gap-2 text-xs text-[#5B5F52]">
        <input
          type="checkbox"
          checked={resolve}
          onChange={() => setResolve(!resolve)}
          className="accent-[#2049E0]"
        />
        Mark as resolved
      </label>
      {error && <ErrorNote message={error} />}
      <Button
        variant="blue"
        className="!py-2 text-xs"
        disabled={pending || !reply.trim()}
        onClick={send}
      >
        <Send size={13} /> {pending ? 'Sending…' : 'Send Reply'}
      </Button>
    </div>
  );
}

/** The administrator's view: every request, with a reply box on each. */
function SupportQueue({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => supportApi.list(), []),
  );
  const tickets = data?.results ?? [];
  const open = tickets.filter((t) => t.status === 'OPEN').length;

  return (
    <div className="max-w-lg">
      <SectionTitle
        sub={`${open} open of ${tickets.length} request${tickets.length === 1 ? '' : 's'}`}
      >
        Support Requests
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && tickets.length === 0 && (
        <EmptyNote>Nobody has asked for help yet.</EmptyNote>
      )}

      <div className="space-y-3">
        {tickets.map((t) => (
          <Card key={t.id} className="p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-semibold text-[#12141C] text-sm">{t.subject}</p>
                <p className="text-xs text-[#8B8F82]">
                  {t.from_name} · {t.from_email}
                </p>
              </div>
              <Badge tone={t.status === 'RESOLVED' ? 'green' : 'amber'}>
                {t.status.toLowerCase()}
              </Badge>
            </div>
            <p className="text-sm text-[#5B5F52] mt-2">{t.message}</p>
            <p className="text-[10px] text-[#A6AA9C] mt-2" style={styles.mono}>
              {t.category.toLowerCase()} · {formatDate(t.created_at)}
            </p>
            <RespondToTicket ticket={t} onDone={reload} notify={notify} />
          </Card>
        ))}
      </div>
    </div>
  );
}

export function SupportView({ notify }: { notify: (m: string) => void }) {
  const { user } = useAuth();
  const { data, loading, error, reload } = useLoad(
    useCallback(() => supportApi.list(), []),
  );
  const [form, setForm] = useState({ subject: '', category: 'OTHER', message: '' });
  const { pending, error: submitError, run } = useAction();

  const submit = () =>
    run(async () => {
      await supportApi.create(form);
      setForm({ subject: '', category: 'OTHER', message: '' });
      notify('Your request has been sent');
      reload();
    });

  const tickets = data?.results ?? [];

  // Administrators answer the queue rather than writing to themselves.
  if (user?.role === 'ADMIN') return <SupportQueue notify={notify} />;

  return (
    <div className="max-w-lg space-y-6">
      <div>
        <SectionTitle sub="Tell us what went wrong and we will look into it">
          Contact Support
        </SectionTitle>
        <Card className="p-6 space-y-4">
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              Subject
            </label>
            <Field
              placeholder="Short summary of the issue"
              value={form.subject}
              onChange={(e) => setForm({ ...form, subject: e.target.value })}
            />
          </div>
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              Category
            </label>
            <select
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
              className="w-full px-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm text-[#12141C] outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15"
              style={styles.body}
            >
              {categories.map((c) => (
                <option key={c.value} value={c.value}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-[#5B5F52] block mb-1.5">
              Message
            </label>
            <TextArea
              rows={4}
              placeholder="Describe the problem in as much detail as you can"
              value={form.message}
              onChange={(e) => setForm({ ...form, message: e.target.value })}
            />
          </div>
          {submitError && <ErrorNote message={submitError} />}
          <Button
            variant="blue"
            className="w-full"
            disabled={pending || !form.subject.trim() || !form.message.trim()}
            onClick={submit}
          >
            <LifeBuoy size={14} /> {pending ? 'Sending…' : 'Send Request'}
          </Button>
        </Card>
      </div>

      <div>
        <SectionTitle sub="Requests you have already sent">Your Requests</SectionTitle>
        {loading && <Loading />}
        {error && <ErrorNote message={error} onRetry={reload} />}
        {!loading && !error && tickets.length === 0 && (
          <EmptyNote>You have not contacted support yet.</EmptyNote>
        )}
        <div className="space-y-3">
          {tickets.map((t) => (
            <Card key={t.id} className="p-4">
              <div className="flex items-start justify-between">
                <div>
                  <p className="font-semibold text-[#12141C] text-sm">{t.subject}</p>
                  <p className="text-xs text-[#8B8F82] mt-0.5">{t.message}</p>
                </div>
                <Badge tone={t.status === 'RESOLVED' ? 'green' : 'amber'}>
                  {t.status.toLowerCase()}
                </Badge>
              </div>
              {t.admin_reply && (
                <p className="text-xs text-[#5B5F52] mt-3 pt-3 border-t border-[#E4E6DE]">
                  <span className="font-semibold">Reply:</span> {t.admin_reply}
                </p>
              )}
              <p className="text-[10px] text-[#A6AA9C] mt-2" style={styles.mono}>
                {formatDate(t.created_at)}
              </p>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
