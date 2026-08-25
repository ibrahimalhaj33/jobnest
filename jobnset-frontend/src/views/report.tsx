/*
 * Reporting suspicious content, and the administrator's queue for handling it.
 *
 * The button is deliberately quiet — a small flag icon — so it is available
 * everywhere without competing with the actions people actually came to take.
 */

import { useCallback, useState } from 'react';
import { Flag } from 'lucide-react';

import { reportsApi } from '../api/services';
import { useAction, useLoad } from '../useApi';
import type { ReportKind } from '../types';
import {
  Badge,
  Button,
  Card,
  EmptyNote,
  ErrorNote,
  Loading,
  SectionTitle,
  TextArea,
  formatDate,
  styles,
} from '../ui';

const reasons = [
  { value: 'SPAM', label: 'Spam or advertising' },
  { value: 'FAKE', label: 'Fake or misleading' },
  { value: 'SCAM', label: 'Asks for money or personal data' },
  { value: 'OFFENSIVE', label: 'Offensive or inappropriate' },
  { value: 'OTHER', label: 'Something else' },
];

/** A small flag button that opens a reporting form. */
export function ReportButton({
  kind,
  targetId,
  label,
  notify,
}: {
  kind: ReportKind;
  targetId: number;
  label: string;
  notify: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState('FAKE');
  const [details, setDetails] = useState('');
  const { pending, error, run } = useAction();

  const submit = () =>
    run(async () => {
      await reportsApi.create({ kind, target_id: targetId, reason, details });
      setOpen(false);
      setDetails('');
      notify('Reported. An administrator will review it.');
    });

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        title={`Report ${label}`}
        className="text-[#A6AA9C] hover:text-[#D64545] transition p-1"
      >
        <Flag size={13} />
      </button>
    );
  }

  return (
    <>
      <div className="fixed inset-0 bg-black/40 z-50" onClick={() => setOpen(false)} />
      <div className="fixed inset-x-4 top-1/4 z-50 max-w-sm mx-auto">
        <Card className="p-5 space-y-3">
          <p className="font-bold text-[#12141C]" style={styles.display}>
            Report this
          </p>
          <p className="text-xs text-[#8B8F82]">{label}</p>

          <select
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="w-full px-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm outline-none focus:border-[#2049E0]"
            style={styles.body}
          >
            {reasons.map((r) => (
              <option key={r.value} value={r.value}>
                {r.label}
              </option>
            ))}
          </select>

          <TextArea
            rows={3}
            placeholder="What is wrong with it? (optional)"
            value={details}
            onChange={(e) => setDetails(e.target.value)}
          />

          {error && <ErrorNote message={error} />}
          <div className="flex gap-2">
            <Button
              variant="dangerSolid"
              className="flex-1 !py-2 text-xs"
              disabled={pending}
              onClick={submit}
            >
              {pending ? 'Sending…' : 'Send Report'}
            </Button>
            <Button
              variant="outline"
              className="flex-1 !py-2 text-xs"
              onClick={() => setOpen(false)}
            >
              Cancel
            </Button>
          </div>
        </Card>
      </div>
    </>
  );
}

/* --------------------------- administrator queue --------------------------- */

function ReviewReport({
  report,
  onDone,
  notify,
}: {
  report: { id: number; kind: string; target_label: string };
  onDone: () => void;
  notify: (m: string) => void;
}) {
  const [note, setNote] = useState('');
  const [unpublish, setUnpublish] = useState(false);
  const { pending, error, run } = useAction();

  const decide = (status: 'ACTIONED' | 'DISMISSED') =>
    run(async () => {
      await reportsApi.review(report.id, {
        status,
        admin_note: note,
        unpublish_job: unpublish,
      });
      notify(status === 'ACTIONED' ? 'Report actioned' : 'Report dismissed');
      onDone();
    });

  return (
    <div className="mt-3 pt-3 border-t border-[#E4E6DE] space-y-2">
      <TextArea
        rows={2}
        className="!text-xs !py-2"
        placeholder="What did you decide, and why?"
        value={note}
        onChange={(e) => setNote(e.target.value)}
      />
      {report.kind === 'JOB' && (
        <label className="flex items-center gap-2 text-xs text-[#C23A3A]">
          <input
            type="checkbox"
            checked={unpublish}
            onChange={() => setUnpublish(!unpublish)}
            className="accent-[#D64545]"
          />
          Also take this posting down
        </label>
      )}
      {error && <ErrorNote message={error} />}
      <div className="flex gap-2">
        <Button
          variant="dangerSolid"
          className="flex-1 !py-2 text-xs"
          disabled={pending}
          onClick={() => decide('ACTIONED')}
        >
          Take action
        </Button>
        <Button
          variant="outline"
          className="flex-1 !py-2 text-xs"
          disabled={pending}
          onClick={() => decide('DISMISSED')}
        >
          Dismiss
        </Button>
      </div>
    </div>
  );
}

export function ReportsQueueView({ notify }: { notify: (m: string) => void }) {
  const { data, loading, error, reload } = useLoad(
    useCallback(() => reportsApi.list(), []),
  );
  const reports = data?.results ?? [];
  const open = reports.filter((r) => r.status === 'OPEN').length;

  return (
    <div className="max-w-lg">
      <SectionTitle
        sub={`${open} awaiting review of ${reports.length} report${
          reports.length === 1 ? '' : 's'
        }`}
      >
        Reported Content
      </SectionTitle>

      {loading && <Loading />}
      {error && <ErrorNote message={error} onRetry={reload} />}
      {!loading && !error && reports.length === 0 && (
        <EmptyNote>Nothing has been reported.</EmptyNote>
      )}

      <div className="space-y-3">
        {reports.map((r) => (
          <Card key={r.id} className="p-4">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="font-semibold text-[#12141C] text-sm">
                  {r.target_label}
                </p>
                <p className="text-xs text-[#8B8F82]">
                  {r.kind_display} · {r.reason_display}
                </p>
              </div>
              <Badge
                tone={
                  r.status === 'OPEN'
                    ? 'amber'
                    : r.status === 'ACTIONED'
                    ? 'red'
                    : 'slate'
                }
              >
                {r.status.toLowerCase()}
              </Badge>
            </div>
            {r.details && <p className="text-sm text-[#5B5F52] mt-2">{r.details}</p>}
            <p className="text-[10px] text-[#A6AA9C] mt-2" style={styles.mono}>
              reported by {r.reporter_name} · {formatDate(r.created_at)}
            </p>
            {r.admin_note && (
              <p className="text-xs text-[#5B5F52] mt-2 pt-2 border-t border-[#F0F1EC]">
                <span className="font-semibold">Decision:</span> {r.admin_note}
              </p>
            )}
            {r.status === 'OPEN' && (
              <ReviewReport report={r} onDone={reload} notify={notify} />
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
