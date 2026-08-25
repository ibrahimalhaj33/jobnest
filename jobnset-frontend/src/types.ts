/* Shapes returned by the JobNest API. */

export type Role = 'SEEKER' | 'EMPLOYER' | 'ADMIN';

export interface SeekerProfile {
  headline: string;
  phone: string;
  location: string;
  github_username: string;
  linkedin_url: string;
  notify_new_job: boolean;
  notify_application_update: boolean;
  notify_weekly_summary: boolean;
}

export interface EmployerProfile {
  company_name: string;
  company_location: string;
  company_website: string;
  about: string;
  notify_new_applicant: boolean;
  notify_job_reviewed: boolean;
  notify_weekly_summary: boolean;
}

export interface User {
  id: number;
  full_name: string;
  email: string;
  role: Role;
  two_factor_enabled: boolean;
  date_joined: string;
  seeker_profile: SeekerProfile | null;
  employer_profile: EmployerProfile | null;
}

export interface AuthResponse {
  token: string;
  user: User;
}

/** Returned by login when the account has two-factor authentication on. */
export interface TwoFactorChallenge {
  two_factor_required: true;
  challenge: string;
  /** Partly hidden, e.g. "ma****@example.com". */
  sent_to: string;
  detail: string;
}

export type LoginResult = AuthResponse | TwoFactorChallenge;

export function isTwoFactorChallenge(r: LoginResult): r is TwoFactorChallenge {
  return 'two_factor_required' in r;
}

export type JobStatus = 'PENDING' | 'APPROVED' | 'REJECTED';

export interface Job {
  id: number;
  title: string;
  description: string;
  company: string;
  employer_id: number;
  location: string;
  /** Display string rebuilt by the API, e.g. "600-700 JOD/month". */
  salary: string;
  salary_min: number | null;
  salary_max: number | null;
  currency: string;
  salary_period: string;
  status: JobStatus;
  review_note: string;
  /** Resume match percentage, or null when the seeker has listed no skills. */
  match: number | null;
  /** The resume skills this job mentions, which is what the score is based on. */
  matched_skills: string[];
  /** Present only on the employer's own listing. */
  application_count: number | null;
  created_at: string;
}

export type ApplicationStatus =
  | 'PENDING'
  | 'REVIEWED'
  | 'ACCEPTED'
  | 'REJECTED'
  | 'WITHDRAWN';

export type ReportKind = 'JOB' | 'EMPLOYER' | 'MESSAGE';

export interface Report {
  id: number;
  reporter_name: string;
  reporter_email: string;
  kind: ReportKind;
  kind_display: string;
  target_id: number;
  target_label: string;
  reason: string;
  reason_display: string;
  details: string;
  status: 'OPEN' | 'ACTIONED' | 'DISMISSED';
  admin_note: string;
  created_at: string;
}

/** A seeker's view of their own application. */
export interface Application {
  id: number;
  job_id: number;
  employer_id: number;
  title: string;
  company: string;
  status: ApplicationStatus;
  decision_message: string;
  decided_at: string | null;
  withdrawn_at: string | null;
  has_feedback: boolean;
  /** False once the employer has decided, or once already withdrawn. */
  can_be_withdrawn: boolean;
  created_at: string;
}

/** An employer's view of someone who applied to their posting. */
export interface Applicant {
  id: number;
  applicant_id: number;
  name: string;
  email: string;
  cv: string | null;
  cover_letter: string;
  status: ApplicationStatus;
  decision_message: string;
  employer_rating: number | null;
  employer_notes: string;
  created_at: string;
}

export interface InterviewFeedback {
  id: number;
  application: number;
  job_title: string;
  company: string;
  rating: number;
  comment: string;
  would_recommend: boolean;
  created_at: string;
}

export interface Conversation {
  id: number;
  other_id: number;
  other_name: string;
  job: number | null;
  job_title: string | null;
  last_message: string;
  unread_count: number;
  updated_at: string;
}

export interface Message {
  id: number;
  sender: number;
  sender_name: string;
  is_mine: boolean;
  body: string;
  is_read: boolean;
  created_at: string;
}

export interface Interview {
  id: number;
  application: number;
  candidate_name: string;
  job_title: string;
  company: string;
  scheduled_for: string;
  duration_minutes: number;
  meeting_url: string;
  notes: string;
  status: 'SCHEDULED' | 'COMPLETED' | 'CANCELLED';
  created_at: string;
}

export interface SupportTicket {
  id: number;
  /** Who raised it. Useful to an administrator reviewing the queue. */
  from_name: string;
  from_email: string;
  subject: string;
  category: 'ACCOUNT' | 'JOBS' | 'TECHNICAL' | 'OTHER';
  message: string;
  status: 'OPEN' | 'RESOLVED';
  admin_reply: string;
  created_at: string;
}

export interface SavedJob {
  id: number;
  job: Job;
  created_at: string;
}

export interface Course {
  id: number;
  title: string;
  provider: string;
  location: string;
  duration: string;
  start_date: string;
  description: string;
  /** EXTERNAL courses link out instead of registering in the platform. */
  source: 'JOBNEST' | 'EXTERNAL';
  external_url: string;
  is_registered: boolean;
}

export interface ResumeTemplate {
  value: string;
  label: string;
  description: string;
}

export interface GitHubRepo {
  name: string;
  description: string;
  language: string;
  stars: number;
  url: string;
}

export interface GitHubImport {
  profile: {
    username: string;
    name: string;
    bio: string;
    location: string;
    public_repos: number;
    profile_url: string;
    languages: string[];
    top_repos: GitHubRepo[];
  };
  suggested: {
    job_title: string;
    skills: string;
    experience: string;
  };
}

export interface PublicCompany {
  employer_id: number;
  company_name: string;
  company_location: string;
  company_website: string;
  about: string;
  contact_name: string;
  open_jobs: Job[];
}

export interface CourseRegistration {
  id: number;
  course: number;
  course_title: string;
  full_name: string;
  email: string;
  status: 'PENDING' | 'CONFIRMED';
  created_at: string;
}

export interface Resume {
  full_name: string;
  job_title: string;
  experience: string;
  education: string;
  skills: string;
  training: string;
  projects: string;
  languages: string;
  interests: string;
  updated_at: string;
}

export interface TopJob {
  id: number;
  title: string;
  status: JobStatus;
  total: number;
}

/** Dashboard counts. Employers get their own; administrators get the platform. */
export interface Stats {
  scope: 'employer' | 'admin';
  jobs_total: number;
  jobs_approved: number;
  jobs_pending: number;
  jobs_rejected: number;
  applications_total: number;
  top_jobs: TopJob[];
  // Employer scope only.
  applications_pending?: number;
  applications_accepted?: number;
  applications_rejected?: number;
  // Admin scope only.
  users_total?: number;
  seekers?: number;
  employers?: number;
  courses_total?: number;
  course_registrations?: number;
}

export interface Assessment {
  id: number;
  title: string;
  skill_area: string;
  description: string;
  question_count: number;
  /** Highest score so far, or null if never attempted. */
  best_score: number | null;
}

export interface AssessmentChoice {
  id: number;
  text: string;
}

export interface AssessmentQuestion {
  id: number;
  text: string;
  choices: AssessmentChoice[];
}

export interface AssessmentDetail extends Assessment {
  questions: AssessmentQuestion[];
}

export interface AssessmentAttempt {
  id: number;
  assessment: number;
  assessment_title: string;
  skill_area: string;
  score: number;
  correct_count: number;
  total_questions: number;
  passed: boolean;
  created_at: string;
}

export interface AssessmentQuestionResult {
  question_id: number;
  question: string;
  your_answer: string | null;
  correct_answer: string | null;
  is_correct: boolean;
  explanation: string;
}

export interface AssessmentResult {
  attempt: AssessmentAttempt;
  score: number;
  correct_count: number;
  total_questions: number;
  passed: boolean;
  results: AssessmentQuestionResult[];
  suggestions: {
    messages: string[];
    recommended_courses: { id: number; title: string; provider: string }[];
  };
}

export interface Notification {
  id: number;
  kind: 'APPLICATION_UPDATE' | 'NEW_APPLICANT' | 'JOB_REVIEWED' | 'SYSTEM';
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

/** Envelope used by every paginated list endpoint. */
export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
