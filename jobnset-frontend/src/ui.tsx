/* ---------------------------------------------------------
   JOBNSET — design tokens
   ink        #12141C   primary text
   paper      #F5F6F2   base background (warm, not cliché cream)
   line       #DCDFD6   hairline / borders
   brandBlue  #2049E0   "JOBN"
   brandGreen #14A866   "SET"
   amber      #F2A93B   highlight accent, used sparingly
   trail      #C7CEDB   dotted "career trail" connector
   Display type: Sora (geometric, confident)
   Body type:    Inter
   Utility/mono: IBM Plex Mono (salary, dates, status)
   Signature: the "career trail" — a footprint-dot stepper used for
   application status, course registration and the AI journey chat,
   echoing the walking-figure mark in the JOBNSET logo.
--------------------------------------------------------- */

import React from 'react';
import { Check, Footprints, type LucideIcon } from 'lucide-react';

const FONT_LINK =
  'https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500&display=swap';

export function useFonts() {
  React.useEffect(() => {
    if (document.getElementById('jobnset-fonts')) return;
    const l = document.createElement('link');
    l.id = 'jobnset-fonts';
    l.rel = 'stylesheet';
    l.href = FONT_LINK;
    document.head.appendChild(l);
  }, []);
}

export const styles = {
  display: { fontFamily: "'Sora', sans-serif" },
  body: { fontFamily: "'Inter', sans-serif" },
  mono: { fontFamily: "'IBM Plex Mono', monospace" },
} as const;

export function Logo({ size = 'text-2xl' }: { size?: string }) {
  return (
    <div className="flex items-center gap-2">
      <div className="w-8 h-8 rounded-full bg-[#12141C] flex items-center justify-center shrink-0">
        <Footprints size={16} className="text-[#14A866]" />
      </div>
      <span className={`${size} font-bold tracking-tight`} style={styles.display}>
        <span className="text-[#2049E0]">JOBN</span>
        <span className="text-[#14A866]">SET</span>
      </span>
    </div>
  );
}

type FieldProps = React.InputHTMLAttributes<HTMLInputElement> & { icon?: LucideIcon };

export function Field({ icon: Icon, className = '', ...props }: FieldProps) {
  return (
    <div className={`relative ${className}`}>
      {Icon && (
        <Icon
          size={16}
          className="absolute start-3 top-1/2 -translate-y-1/2 text-[#8B8F82]"
        />
      )}
      <input
        {...props}
        className={`w-full ${
          Icon ? 'ps-9' : 'ps-3'
        } pe-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm text-[#12141C] placeholder:text-[#A6AA9C] outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15 transition disabled:bg-[#F5F6F2] disabled:text-[#8B8F82]`}
        style={styles.body}
      />
    </div>
  );
}

export function TextArea({
  className = '',
  ...props
}: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      {...props}
      className={`w-full px-3 py-2.5 rounded-lg border border-[#DCDFD6] bg-white text-sm outline-none focus:border-[#2049E0] focus:ring-2 focus:ring-[#2049E0]/15 ${className}`}
      style={styles.body}
    />
  );
}

const buttonVariants = {
  primary: 'bg-[#12141C] text-white hover:bg-[#2049E0] focus:ring-[#2049E0]/40',
  green: 'bg-[#14A866] text-white hover:bg-[#0F8F56] focus:ring-[#14A866]/40',
  blue: 'bg-[#2049E0] text-white hover:bg-[#1638B5] focus:ring-[#2049E0]/40',
  ghost: 'bg-transparent text-[#12141C] hover:bg-[#EDEEE7]',
  outline: 'bg-white text-[#12141C] border border-[#DCDFD6] hover:border-[#12141C]',
  danger: 'bg-white text-[#D64545] border border-[#F0C6C6] hover:bg-[#FDEEEE]',
  dangerSolid: 'bg-[#D64545] text-white hover:bg-[#B93A3A]',
} as const;

export type ButtonVariant = keyof typeof buttonVariants;

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant;
};

export function Button({
  children,
  variant = 'primary',
  className = '',
  ...props
}: ButtonProps) {
  const base =
    'inline-flex items-center justify-center gap-2 rounded-lg text-sm font-semibold px-4 py-2.5 transition focus:outline-none focus:ring-2 focus:ring-offset-1 disabled:opacity-50 disabled:cursor-not-allowed';
  return (
    <button
      className={`${base} ${buttonVariants[variant]} ${className}`}
      style={styles.body}
      {...props}
    >
      {children}
    </button>
  );
}

const badgeTones = {
  slate: 'bg-[#EDEEE7] text-[#5B5F52]',
  green: 'bg-[#E4F6ED] text-[#0F8F56]',
  blue: 'bg-[#E9EEFD] text-[#2049E0]',
  amber: 'bg-[#FCEFD9] text-[#B4790E]',
  red: 'bg-[#FBE7E7] text-[#C23A3A]',
} as const;

export type BadgeTone = keyof typeof badgeTones;

export function Badge({
  children,
  tone = 'slate',
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold ${badgeTones[tone]}`}
      style={styles.mono}
    >
      {children}
    </span>
  );
}

export function Card({
  children,
  className = '',
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={`bg-white rounded-xl border border-[#E4E6DE] shadow-[0_1px_2px_rgba(18,20,28,0.04)] ${className}`}
    >
      {children}
    </div>
  );
}

export function SectionTitle({
  children,
  sub,
}: {
  children: React.ReactNode;
  sub?: string;
}) {
  return (
    <div className="mb-5">
      <h3 className="text-xl font-bold text-[#12141C]" style={styles.display}>
        {children}
      </h3>
      {sub && <p className="text-sm text-[#8B8F82] mt-1">{sub}</p>}
    </div>
  );
}

/* ---------- The "career trail" stepper — signature element ---------- */

export interface TrailStep {
  title: string;
  subtitle?: string;
}

export function Trail({
  steps,
  activeIndex,
}: {
  steps: TrailStep[];
  activeIndex: number;
}) {
  return (
    <div className="relative ps-2">
      <div
        className="absolute start-[15px] top-2 bottom-2 w-px"
        style={{
          backgroundImage:
            'linear-gradient(to bottom, #C7CEDB 0 6px, transparent 6px 12px)',
          backgroundSize: '1px 12px',
        }}
      />
      <div className="flex flex-col gap-6">
        {steps.map((s, i) => {
          const state = i < activeIndex ? 'done' : i === activeIndex ? 'active' : 'todo';
          return (
            <div key={i} className="flex items-start gap-3 relative">
              <div
                className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 z-10 border-2 ${
                  state === 'done'
                    ? 'bg-[#14A866] border-[#14A866]'
                    : state === 'active'
                    ? 'bg-white border-[#2049E0]'
                    : 'bg-white border-[#DCDFD6]'
                }`}
              >
                {state === 'done' ? (
                  <Check size={14} className="text-white" />
                ) : (
                  <Footprints
                    size={13}
                    className={state === 'active' ? 'text-[#2049E0]' : 'text-[#A6AA9C]'}
                  />
                )}
              </div>
              <div className="pt-1">
                <p
                  className={`text-sm font-semibold ${
                    state === 'todo' ? 'text-[#A6AA9C]' : 'text-[#12141C]'
                  }`}
                  style={styles.body}
                >
                  {s.title}
                </p>
                {s.subtitle && (
                  <p className="text-xs text-[#8B8F82] mt-0.5" style={styles.body}>
                    {s.subtitle}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ---------------------- request state helpers ---------------------- */

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <p className="text-sm text-[#8B8F82] py-6" style={styles.body}>
      {label}
    </p>
  );
}

export function ErrorNote({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div
      className="text-sm text-[#C23A3A] bg-[#FBE7E7] border border-[#F0C6C6] rounded-lg px-3 py-2.5 flex items-center justify-between gap-3"
      style={styles.body}
    >
      <span>{message}</span>
      {onRetry && (
        <button onClick={onRetry} className="font-semibold underline shrink-0">
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyNote({ children }: { children: React.ReactNode }) {
  return (
    <p className="text-sm text-[#8B8F82]" style={styles.body}>
      {children}
    </p>
  );
}

/** The API returns ISO timestamps; the interface shows DD/MM/YYYY. */
export function formatDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString('en-GB');
}

/**
 * A short, human relative time: "just now", "2h ago", "yesterday".
 * Falls back to the date once something is more than a week old, because by
 * then the exact day is more useful than the elapsed time.
 */
export function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return iso;

  const seconds = Math.round((Date.now() - then) / 1000);
  if (seconds < 60) return 'just now';

  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;

  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours}h ago`;

  const days = Math.round(hours / 24);
  if (days === 1) return 'yesterday';
  if (days < 7) return `${days}d ago`;

  return formatDate(iso);
}

/** Pull the first URL out of a string, and return the text without it. */
export function extractLink(text: string): { text: string; url: string | null } {
  const match = text.match(/https?:\/\/\S+/);
  if (!match) return { text, url: null };
  return {
    text: text.replace(match[0], '').replace(/[—–-]\s*(join at)?\s*$/i, '').trim(),
    url: match[0],
  };
}

/* ----------------------------- sharing ----------------------------- */

/** Public link to one job posting. */
export function jobUrl(jobId: number): string {
  return `${window.location.origin}/jobs/${jobId}`;
}

export function shareOnWhatsApp(text: string, url: string) {
  window.open(
    `https://wa.me/?text=${encodeURIComponent(`${text} ${url}`)}`,
    '_blank',
    'noopener',
  );
}

export async function copyToClipboard(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
