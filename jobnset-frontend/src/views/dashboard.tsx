import { useCallback } from 'react';

import { jobsApi } from '../api/services';
import { useLoad } from '../useApi';
import type { Stats } from '../types';
import { Badge, Card, EmptyNote, ErrorNote, Loading, SectionTitle, styles } from '../ui';

function StatTile({
  label,
  value,
  tone = 'ink',
}: {
  label: string;
  value: number;
  tone?: 'ink' | 'green' | 'amber' | 'red' | 'blue';
}) {
  const colours = {
    ink: 'text-[#12141C]',
    green: 'text-[#0F8F56]',
    amber: 'text-[#B4790E]',
    red: 'text-[#C23A3A]',
    blue: 'text-[#2049E0]',
  };
  return (
    <Card className="p-4">
      <p className={`text-2xl font-bold ${colours[tone]}`} style={styles.display}>
        {value}
      </p>
      <p className="text-xs text-[#8B8F82] mt-0.5">{label}</p>
    </Card>
  );
}

/** Simple proportional bar, so the numbers are comparable at a glance. */
function BarRow({ label, value, max, hint }: { label: string; value: number; max: number; hint?: string }) {
  const width = max > 0 ? Math.round((value / max) * 100) : 0;
  return (
    <div className="mb-3">
      <div className="flex items-center justify-between text-xs mb-1">
        <span className="text-[#12141C] font-medium truncate pe-2">{label}</span>
        <span className="text-[#8B8F82] shrink-0" style={styles.mono}>
          {value}
          {hint ? ` · ${hint}` : ''}
        </span>
      </div>
      <div className="h-2 rounded-full bg-[#EDEEE7] overflow-hidden">
        <div
          className="h-full rounded-full bg-[#2049E0]"
          style={{ width: `${Math.max(width, value > 0 ? 6 : 0)}%` }}
        />
      </div>
    </div>
  );
}

export function DashboardView() {
  const { data, loading, error, reload } = useLoad<Stats>(
    useCallback(() => jobsApi.stats(), []),
  );

  if (loading) return <Loading />;
  if (error) return <ErrorNote message={error} onRetry={reload} />;
  if (!data) return null;

  const isAdmin = data.scope === 'admin';
  const maxApplications = Math.max(1, ...data.top_jobs.map((j) => j.total));

  return (
    <div>
      <SectionTitle
        sub={
          isAdmin
            ? 'Platform-wide activity across all accounts'
            : 'Your postings and the applications they attracted'
        }
      >
        {isAdmin ? 'Platform Analytics' : 'Dashboard'}
      </SectionTitle>

      {isAdmin && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-4">
          <StatTile label="Active users" value={data.users_total ?? 0} tone="blue" />
          <StatTile label="Job seekers" value={data.seekers ?? 0} />
          <StatTile label="Employers" value={data.employers ?? 0} />
          <StatTile label="Courses" value={data.courses_total ?? 0} />
        </div>
      )}

      <p className="text-xs font-bold text-[#12141C] mb-2">Job postings</p>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
        <StatTile label="Total" value={data.jobs_total} />
        <StatTile label="Approved" value={data.jobs_approved} tone="green" />
        <StatTile label="Awaiting review" value={data.jobs_pending} tone="amber" />
        <StatTile label="Rejected" value={data.jobs_rejected} tone="red" />
      </div>

      <p className="text-xs font-bold text-[#12141C] mb-2">Applications</p>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-5">
        <StatTile label="Total received" value={data.applications_total} />
        {!isAdmin && (
          <>
            <StatTile label="Pending" value={data.applications_pending ?? 0} tone="amber" />
            <StatTile label="Accepted" value={data.applications_accepted ?? 0} tone="green" />
            <StatTile label="Rejected" value={data.applications_rejected ?? 0} tone="red" />
          </>
        )}
        {isAdmin && (
          <StatTile label="Course registrations" value={data.course_registrations ?? 0} tone="blue" />
        )}
      </div>

      <Card className="p-5">
        <p className="text-xs font-bold text-[#12141C] mb-3">
          Most applied-to postings
        </p>
        {data.top_jobs.length === 0 ? (
          <EmptyNote>No postings yet.</EmptyNote>
        ) : (
          data.top_jobs.map((j) => (
            <BarRow
              key={j.id}
              label={j.title}
              value={j.total}
              max={maxApplications}
              hint={j.status.toLowerCase()}
            />
          ))
        )}
      </Card>

      {!isAdmin && data.jobs_pending > 0 && (
        <div className="mt-4">
          <Badge tone="amber">
            {data.jobs_pending} posting{data.jobs_pending === 1 ? '' : 's'} awaiting
            supervisor review
          </Badge>
        </div>
      )}
    </div>
  );
}
