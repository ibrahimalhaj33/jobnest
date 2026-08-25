/* One function per API endpoint the interface uses. */

import { api, downloadFile } from './client';
import type {
  Applicant,
  Application,
  ApplicationStatus,
  Assessment,
  AssessmentAttempt,
  AssessmentDetail,
  AssessmentResult,
  AuthResponse,
  Conversation,
  Course,
  CourseRegistration,
  EmployerProfile,
  GitHubImport,
  Interview,
  InterviewFeedback,
  Job,
  LoginResult,
  Message,
  Notification,
  Paginated,
  PublicCompany,
  Report,
  ReportKind,
  Resume,
  ResumeTemplate,
  Role,
  SavedJob,
  SeekerProfile,
  Stats,
  SupportTicket,
  User,
} from '../types';

/* ------------------------------- auth ------------------------------- */

export const authApi = {
  /** Returns a token, or a two-factor challenge when the account requires one. */
  login: (email: string, password: string) =>
    api.post<LoginResult>('/auth/login/', { email, password }),

  verifyLogin: (challenge: string, code: string) =>
    api.post<AuthResponse>('/auth/login/verify/', { challenge, code }),

  enableTwoFactor: () =>
    api.post<{ challenge: string; sent_to: string; detail: string }>(
      '/auth/2fa/enable/',
    ),

  confirmTwoFactor: (challenge: string, code: string) =>
    api.post<{ detail: string; user: User }>('/auth/2fa/confirm/', {
      challenge,
      code,
    }),

  disableTwoFactor: (password: string) =>
    api.post<{ detail: string; user: User }>('/auth/2fa/disable/', { password }),

  register: (data: {
    full_name: string;
    email: string;
    password: string;
    password_confirm: string;
    role: Role;
    company_name?: string;
  }) => api.post<AuthResponse>('/auth/register/', data),

  logout: () => api.post<void>('/auth/logout/'),

  me: () => api.get<User>('/auth/me/'),

  updateMe: (data: { full_name: string }) => api.patch<User>('/auth/me/', data),

  deleteAccount: (reason: string) => api.delete<void>('/auth/me/', { reason }),

  changePassword: (data: {
    current_password: string;
    new_password: string;
    new_password_confirm: string;
  }) => api.post<{ detail: string; token: string }>('/auth/change-password/', data),

  requestPasswordReset: (email: string) =>
    api.post<{ detail: string }>('/auth/password-reset/', { email }),

  confirmPasswordReset: (uid: string, token: string, newPassword: string) =>
    api.post<{ detail: string }>('/auth/password-reset/confirm/', {
      uid,
      token,
      new_password: newPassword,
    }),
};

/* ------------------------------ profile ----------------------------- */

export const profileApi = {
  getSeeker: () => api.get<SeekerProfile>('/profile/seeker/'),
  updateSeeker: (data: Partial<SeekerProfile>) =>
    api.patch<SeekerProfile>('/profile/seeker/', data),

  getEmployer: () => api.get<EmployerProfile>('/profile/employer/'),
  updateEmployer: (data: Partial<EmployerProfile>) =>
    api.patch<EmployerProfile>('/profile/employer/', data),
};

export const resumeApi = {
  get: () => api.get<Resume>('/resume/'),
  save: (data: Omit<Resume, 'updated_at'>) => api.put<Resume>('/resume/', data),
  templates: () => api.get<ResumeTemplate[]>('/resume/templates/'),
  downloadPdf: (template = 'modern') =>
    downloadFile(`/resume/pdf/?template=${encodeURIComponent(template)}`, 'resume.pdf'),
  importGitHub: (username: string) =>
    api.post<GitHubImport>('/profile/import/github/', { username }),
};

export const companiesApi = {
  get: (employerId: number) => api.get<PublicCompany>(`/companies/${employerId}/`),
};

/* ---------------------------- assessments --------------------------- */

export const assessmentsApi = {
  list: () => api.get<Paginated<Assessment>>('/assessments/'),

  get: (id: number) => api.get<AssessmentDetail>(`/assessments/${id}/`),

  /** answers maps question id to the chosen choice id. */
  submit: (id: number, answers: Record<number, number>) =>
    api.post<AssessmentResult>(`/assessments/${id}/submit/`, { answers }),

  myAttempts: () => api.get<Paginated<AssessmentAttempt>>('/my-attempts/'),
};

/* -------------------------------- jobs ------------------------------ */

export const jobsApi = {
  recommended: () => api.get<Paginated<Job>>('/jobs/recommended/'),

  search: (term: string) =>
    api.get<Paginated<Job>>(`/jobs/?search=${encodeURIComponent(term)}`),

  mine: () => api.get<Paginated<Job>>('/jobs/mine/'),

  pending: () => api.get<Paginated<Job>>('/jobs/pending/'),

  stats: () => api.get<Stats>('/jobs/stats/'),

  create: (data: {
    title: string;
    description: string;
    location: string;
    salary_min: number | null;
    salary_max: number | null;
  }) => api.post<Job>('/jobs/', data),

  approve: (id: number) => api.post<Job>(`/jobs/${id}/approve/`),

  reject: (id: number, reviewNote: string) =>
    api.post<Job>(`/jobs/${id}/reject/`, { review_note: reviewNote }),

  applicants: (jobId: number) =>
    api.get<Paginated<Applicant>>(`/jobs/${jobId}/applications/`),
};

export const savedJobsApi = {
  list: () => api.get<Paginated<SavedJob>>('/saved-jobs/'),
  save: (jobId: number) => api.post<SavedJob>('/saved-jobs/', { job_id: jobId }),
  /** Takes the SavedJob record's id, not the job's id. */
  remove: (savedJobId: number) => api.delete<void>(`/saved-jobs/${savedJobId}/`),
};

/* ---------------------------- applications -------------------------- */

export const applicationsApi = {
  mine: () => api.get<Paginated<Application>>('/applications/'),

  apply: (jobId: number) => api.post<Application>(`/jobs/${jobId}/apply/`),

  decide: (applicationId: number, status: ApplicationStatus, message: string) =>
    api.post<Application>(`/applications/${applicationId}/decide/`, {
      status,
      message,
    }),

  rate: (applicationId: number, rating: number, notes: string) =>
    api.post<{ employer_rating: number; employer_notes: string }>(
      `/applications/${applicationId}/rate/`,
      { employer_rating: rating, employer_notes: notes },
    ),

  leaveFeedback: (
    applicationId: number,
    data: { rating: number; comment: string; would_recommend: boolean },
  ) => api.post<InterviewFeedback>(`/applications/${applicationId}/feedback/`, data),

  receivedFeedback: () => api.get<Paginated<InterviewFeedback>>('/received-feedback/'),

  withdraw: (applicationId: number) =>
    api.post<Application>(`/applications/${applicationId}/withdraw/`),
};

/* ---------------------------- moderation ---------------------------- */

export const reportsApi = {
  /** Your own reports, or every report when signed in as an administrator. */
  list: () => api.get<Paginated<Report>>('/reports/'),

  create: (data: {
    kind: ReportKind;
    target_id: number;
    reason: string;
    details: string;
  }) => api.post<Report>('/reports/', data),

  review: (
    id: number,
    data: { status: 'ACTIONED' | 'DISMISSED'; admin_note: string; unpublish_job?: boolean },
  ) => api.post<Report>(`/reports/${id}/review/`, data),
};

/* ---------------------------- messaging ----------------------------- */

export const messagesApi = {
  conversations: () => api.get<Paginated<Conversation>>('/conversations/'),

  messages: (conversationId: number) =>
    api.get<Message[]>(`/conversations/${conversationId}/messages/`),

  send: (conversationId: number, body: string) =>
    api.post<Message>(`/conversations/${conversationId}/send/`, { body }),

  start: (recipientId: number, body: string, jobId?: number) =>
    api.post<Conversation>('/conversations/start/', {
      recipient_id: recipientId,
      body,
      job_id: jobId ?? null,
    }),

  unreadCount: () => api.get<{ unread: number }>('/conversations/unread-count/'),
};

/* ---------------------------- interviews ---------------------------- */

export const interviewsApi = {
  list: () => api.get<Paginated<Interview>>('/interviews/'),

  schedule: (data: {
    application_id: number;
    scheduled_for: string;
    duration_minutes: number;
    notes: string;
  }) => api.post<Interview>('/interviews/schedule/', data),

  cancel: (id: number) => api.post<Interview>(`/interviews/${id}/cancel/`),
};

/* ----------------------------- support ------------------------------ */

export const supportApi = {
  /** Your own tickets, or the whole queue when signed in as an administrator. */
  list: () => api.get<Paginated<SupportTicket>>('/support-tickets/'),

  create: (data: { subject: string; category: string; message: string }) =>
    api.post<SupportTicket>('/support-tickets/', data),

  respond: (id: number, adminReply: string, resolve = true) =>
    api.post<SupportTicket>(`/support-tickets/${id}/respond/`, {
      admin_reply: adminReply,
      resolve,
    }),
};

/* ------------------------------ training ---------------------------- */

export const coursesApi = {
  list: () => api.get<Paginated<Course>>('/courses/'),

  register: (courseId: number, fullName: string, email: string) =>
    api.post<CourseRegistration>(`/courses/${courseId}/register/`, {
      full_name: fullName,
      email,
    }),
};

/* --------------------------- notifications -------------------------- */

export const notificationsApi = {
  list: () => api.get<Paginated<Notification>>('/notifications/'),
  unreadCount: () => api.get<{ unread: number }>('/notifications/unread-count/'),
  markAllRead: () => api.post<{ updated: number }>('/notifications/read-all/'),
};
