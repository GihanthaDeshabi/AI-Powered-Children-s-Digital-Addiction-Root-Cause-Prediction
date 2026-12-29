export type Cause =
  | 'normal' | 'attention' | 'loneliness' | 'boredom' | 'peer' | 'stress' | 'avoidance' | 'uncertain'
export type Confidence = 'high' | 'medium' | 'low'
export type Status = 'in_progress' | 'completed' | 'reviewed'
export type Outcome = 'typical' | 'explore' | 'mixed' | 'inconclusive'

export interface Clinician { id: string; email: string; name: string; job_title: string }
export interface ChildInput {
  name: string; date_of_birth: string; guardian_name: string; consent_date: string; background: string; avatar: string
}
export interface Child extends ChildInput {
  id: string; age: number; age_group: string; created_at: string; assessment_count: number
  open_assessment_id: string | null; last_assessment_at: string | null; last_cause: Cause | null
}
export interface Question { id: string; position: number; topic: string; text: string }
export interface Answer {
  question_id: string; position: number; question_text: string; topic: string; transcript: string
  source: 'voice' | 'typed' | 'corrected'; speech_confidence: number | null; cause: Cause; confidence: Confidence
  evidence: string[]; explanation: string; flags: string[]
}
export interface AssessmentRow {
  id: string; child_id: string; child_name: string; child_avatar: string; age: number; age_group: string; status: Status
  started_at: string; completed_at: string | null; primary_cause: Cause | null; clinician_cause: Cause | null
  confidence: Confidence | null; outcome: Outcome | null; answered: number; flagged: boolean
}
export interface Assessment extends AssessmentRow {
  guardian_name: string; reviewed_at: string | null; shares: Record<string, number> | null
  rationale: string | null; model_version: string | null; notes: string; questions: Question[]; responses: Answer[]
}
export interface SavedAnswer { question_id: string; transcript: string; speech_confidence: number | null }
export interface Overview {
  children: number; in_progress: number; awaiting_review: number; reviewed: number; flagged: number
  causes: Partial<Record<Cause, number>>
  activity: { month: string; interviews: number }[]
}
interface Score { accuracy: number; macro_f1: number }
export interface Metrics {
  trained_at: string; embedding_model: string; training_rows: number; training_templates: number
  evaluation_rows: number
  cross_validation: Record<string, Score>
  evaluation: Record<string, Score>
  per_label: Record<Cause, { precision: number; recall: number; f1: number; answers: number }>
  confidence_bands: Record<Confidence, { answers: number; correct: number }>
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message)
  }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const form = body instanceof FormData
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body && !form ? { 'Content-Type': 'application/json' } : undefined,
      body: form ? body : body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError('The server cannot be reached. Check that the app is still running.', 0)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && path !== '/auth/login' && path !== '/auth/me') {
      window.dispatchEvent(new Event('signed-out'))
    }
    const detail = data?.detail
    throw new ApiError(typeof detail === 'string' ? detail : 'Something went wrong. Please try again.', response.status)
  }
  return data as T
}

export const api = {
  get: <T,>(path: string) => request<T>('GET', path),
  post: <T,>(path: string, body?: unknown) => request<T>('POST', path, body),
  put: <T,>(path: string, body: unknown) => request<T>('PUT', path, body),
  patch: <T,>(path: string, body: unknown) => request<T>('PATCH', path, body),
  delete: (path: string) => request<void>('DELETE', path),
}
