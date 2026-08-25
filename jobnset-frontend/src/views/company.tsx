import { useCallback } from 'react';
import { ArrowLeft, ExternalLink, MapPin, Wallet } from 'lucide-react';

import { companiesApi } from '../api/services';
import { useLoad } from '../useApi';
import type { PublicCompany } from '../types';
import {
  Badge,
  Card,
  EmptyNote,
  ErrorNote,
  Loading,
  SectionTitle,
  styles,
} from '../ui';

/** A company's public page: who they are, and what they are hiring for. */
export function CompanyView({
  employerId,
  onBack,
}: {
  employerId: number;
  onBack: () => void;
}) {
  const load = useCallback(() => companiesApi.get(employerId), [employerId]);
  const { data, loading, error, reload } = useLoad<PublicCompany>(load);

  if (loading) return <Loading />;
  if (error) return <ErrorNote message={error} onRetry={reload} />;
  if (!data) return null;

  return (
    <div>
      <button
        onClick={onBack}
        className="flex items-center gap-1 text-xs text-[#8B8F82] mb-4"
      >
        <ArrowLeft size={13} /> Back
      </button>

      <SectionTitle sub={data.company_location || undefined}>
        {data.company_name}
      </SectionTitle>

      <Card className="p-5 mb-5">
        {data.about ? (
          <p className="text-sm text-[#5B5F52] whitespace-pre-line">{data.about}</p>
        ) : (
          <EmptyNote>This company has not written a description yet.</EmptyNote>
        )}
        <div className="mt-3 text-xs text-[#8B8F82] space-y-1" style={styles.mono}>
          <p>Contact: {data.contact_name}</p>
          {data.company_website && (
            <button
              className="text-[#2049E0] font-semibold flex items-center gap-1"
              onClick={() => window.open(data.company_website, '_blank', 'noopener')}
            >
              <ExternalLink size={12} /> {data.company_website}
            </button>
          )}
        </div>
      </Card>

      <p className="text-xs font-bold text-[#12141C] mb-2">
        Open positions ({data.open_jobs.length})
      </p>
      {data.open_jobs.length === 0 ? (
        <EmptyNote>No open positions right now.</EmptyNote>
      ) : (
        <div className="grid sm:grid-cols-2 gap-4">
          {data.open_jobs.map((j) => (
            <Card key={j.id} className="p-5">
              <div className="flex items-start justify-between">
                <p className="font-bold text-[#12141C]" style={styles.display}>
                  {j.title}
                </p>
                {j.match !== null && <Badge tone="green">{j.match}% match</Badge>}
              </div>
              <div className="mt-3 space-y-1.5 text-sm text-[#5B5F52]">
                <p className="flex items-center gap-1.5">
                  <MapPin size={13} /> {j.location}
                </p>
                <p className="flex items-center gap-1.5" style={styles.mono}>
                  <Wallet size={13} /> {j.salary}
                </p>
              </div>
              <p className="text-xs text-[#5B5F52] mt-3 line-clamp-3">{j.description}</p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
