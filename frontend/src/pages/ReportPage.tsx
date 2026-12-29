import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Compass, Download, FileCheck, Pencil, Printer, ShieldAlert, Trash2 } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import { Avatar, Button, CauseBars, Confirm, Dialog, Failed, FormError, Loading, OutcomeTag, PageHeader, StatusTag, buttonClass } from '../components/ui'
import { api, type Answer, type Assessment, type Cause } from '../lib/api'
import { CAUSE, CONFIDENCE, EXPLORE, UNSURE, formatDate, percent } from '../lib/domain'
import { useAssessment, useTitle } from '../lib/hooks'

/** Marks the phrases that led to the result. Matching ignores case and the kind of apostrophe. */
function Marked({ text, phrases }: { text: string; phrases: string[] }) {
  const flat = text.toLowerCase().replaceAll('’', "'")
  const ranges = phrases
    .map((p) => [flat.indexOf(p.toLowerCase()), p.length])
    .filter(([at]) => at >= 0)
    .sort((a, b) => a[0] - b[0])
  const parts: ReactNode[] = []
  let end = 0
  for (const [at, length] of ranges) {
    if (at < end) continue
    parts.push(text.slice(end, at), <mark key={at} className="rounded bg-[#ffe3a3] px-0.5 text-inherit dark:bg-[#5b4512]">{text.slice(at, at + length)}</mark>)
    end = at + length
  }
  return <>{parts}{text.slice(end)}</>
}

function CorrectDialog({ answer, reportId, onClose }: { answer: Answer; reportId: string; onClose: () => void }) {
  const client = useQueryClient()
  const [text, setText] = useState(answer.transcript)
  const save = useMutation({
    mutationFn: () => api.patch<Assessment>(`/assessments/${reportId}/answers/${answer.question_id}`, { text }),
    onSuccess: (data) => {
      client.setQueryData(['assessments', 'one', reportId], data)
      toast.success('Transcript corrected and result recalculated')
      onClose()
    },
  })
  return (
    <Dialog open onClose={onClose} title="Correct the transcript" description={answer.question_text}>
      <form onSubmit={(e) => { e.preventDefault(); save.mutate() }} className="space-y-4">
        <textarea aria-label="What the child said" className="field voice" rows={4} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} autoFocus />
        <p className="text-sm text-muted">Write what the child said, word for word. The result is recalculated.</p>
        <FormError>{save.error?.message}</FormError>
        <div className="flex justify-end gap-2"><Button onClick={onClose}>Cancel</Button><Button type="submit" variant="primary" disabled={!text.trim()} busy={save.isPending}>Save</Button></div>
      </form>
    </Dialog>
  )
}

function Review({ report }: { report: Assessment }) {
  const client = useQueryClient()
  const [notes, setNotes] = useState(report.notes)
  const [cause, setCause] = useState<Cause | ''>(report.clinician_cause ?? '')
  const [confirming, setConfirming] = useState(false)
  const save = useMutation({
    mutationFn: (signOff: boolean) =>
      api.put<Assessment>(`/assessments/${report.id}/review`, { notes, clinician_cause: cause || null, sign_off: signOff }),
    onSuccess: (data) => {
      client.setQueryData(['assessments', 'one', report.id], data)
      setConfirming(false)
      toast.success(data.status === 'reviewed' ? 'Report signed off' : 'Draft saved')
    },
  })
  if (report.status === 'reviewed') {
    return (
      <section className="panel keep p-6">
        <h2 className="mb-3 text-lg">Clinician's conclusion</h2>
        <p className="font-semibold">{CAUSE[report.clinician_cause ?? report.primary_cause ?? 'uncertain'].name}</p>
        <p className="text-sm text-muted">{report.clinician_cause && report.clinician_cause !== report.primary_cause ? 'Differs from the suggested cause.' : 'Agrees with the suggested cause.'}</p>
        <p className="mt-4 whitespace-pre-line">{report.notes || 'No notes.'}</p>
        <p className="mt-4 flex items-center gap-1.5 text-sm text-accent"><FileCheck size={16} aria-hidden /> Signed off on {formatDate(report.reviewed_at!)}</p>
      </section>
    )
  }
  return (
    <section className="panel p-6">
      <h2 className="mb-4 text-lg">Your conclusion</h2>
      <div className="space-y-4">
        <div>
          <label htmlFor="cause" className="mb-1.5 block text-sm font-semibold">Cause</label>
          <select id="cause" className="field" value={cause} onChange={(e) => setCause(e.target.value as Cause | '')}>
            <option value="">Agree: {CAUSE[report.primary_cause ?? 'uncertain'].name}</option>
            {Object.entries(CAUSE).filter(([key]) => key !== report.primary_cause).map(([key, c]) => <option key={key} value={key}>{c.name}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="notes" className="mb-1.5 block text-sm font-semibold">Notes</label>
          <textarea id="notes" className="field" rows={6} maxLength={8000} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Observations, agreements with the family, next steps" />
        </div>
        <FormError>{save.error?.message}</FormError>
        <div className="no-print flex flex-wrap gap-2">
          <Button variant="primary" onClick={() => setConfirming(true)}><FileCheck size={17} aria-hidden /> Sign off</Button>
          <Button onClick={() => save.mutate(false)} busy={save.isPending && !confirming}>Save draft</Button>
        </div>
      </div>
      <Dialog open={confirming} onClose={() => setConfirming(false)} title="Sign off this report?" description="Your conclusion, the notes and the transcripts can no longer be changed afterwards.">
        <FormError>{save.error?.message}</FormError>
        <div className="mt-2 flex justify-end gap-2"><Button onClick={() => setConfirming(false)}>Cancel</Button><Button variant="primary" busy={save.isPending} onClick={() => save.mutate(true)}>Sign off report</Button></div>
      </Dialog>
    </section>
  )
}

export function ReportPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const { data: report, error } = useAssessment(id)
  const [correcting, setCorrecting] = useState<Answer | null>(null)
  const [deleting, setDeleting] = useState(false)
  const remove = useMutation({
    meta: { deletes: true },
    mutationFn: () => api.delete(`/assessments/${id}`),
    onSuccess: () => {
      toast.success('Report deleted')
      navigate('/reports', { replace: true })
    },
    onError: (e) => toast.error(e.message),
  })
  useTitle(report ? `Report for ${report.child_name}` : 'Report')
  if (error) return <Failed error={error} />
  if (!report) return <Loading />
  if (report.status === 'in_progress') return <Navigate to={`/interview/${id}`} replace />
  const cause = report.primary_cause ?? 'uncertain'
  const alerts = report.responses.filter((r) => r.flags.length)
  return (
    <>
      <PageHeader
        picture={<Avatar avatar={report.child_avatar} name={report.child_name} className="size-18 text-xl" />}
        title={`Report for ${report.child_name}`}
        actions={
          <>
            <a href={`/api/assessments/${id}/export.csv`} className={buttonClass()}><Download size={16} aria-hidden /> CSV</a>
            <Button onClick={() => window.print()}><Printer size={16} aria-hidden /> Print or save PDF</Button>
          </>
        }
      >
        <span className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <span>Interview on {formatDate(report.started_at)}, age {report.age}, consent by {report.guardian_name}</span>
          <StatusTag status={report.status} />
        </span>
      </PageHeader>

      {alerts.length > 0 && (
        <section role="alert" className="keep mb-6 rounded-3xl border border-red/30 bg-red-tint p-6 text-ink">
          <h2 className="flex items-center gap-2 text-lg text-red"><ShieldAlert size={21} aria-hidden /> Check these answers first</h2>
          <ul className="my-3 space-y-2">
            {alerts.map((a) => <li key={a.question_id}><span className="voice">“{a.transcript}”</span> <span className="text-sm">({a.flags.join(', ')})</span></li>)}
          </ul>
          <p className="text-sm">These words matched a safeguarding phrase. Talk to the child yourself and follow your clinic's procedure. Not every disclosure is detected.</p>
        </section>
      )}

      <div className="grid items-start gap-6 lg:grid-cols-[1.6fr_1fr] print:block print:space-y-6">
        <section className="panel keep overflow-hidden">
          <div className="hero p-6 sm:p-8">
          {report.outcome && <OutcomeTag outcome={report.outcome} />}
          <h2 className="mt-4 text-3xl sm:text-4xl">{CAUSE[cause].name}</h2>
          <p className="mt-2 text-ink/80">Suggested cause{report.confidence && cause !== 'uncertain' && `, ${CONFIDENCE[report.confidence].toLowerCase()}`}. {CAUSE[cause].about}</p>
          </div>
          <div className="p-6 sm:p-8">
          <p>{report.rationale}</p>
          {EXPLORE[cause] && <p className="mt-5 flex gap-3 rounded-2xl bg-sunken p-4"><Compass size={20} className="mt-0.5 shrink-0 text-accent" aria-hidden /><span><span className="font-semibold">To explore next.</span> {EXPLORE[cause]}</span></p>}
          <h3 className="mt-8 mb-4 font-semibold">Share of the evidence</h3>
          <CauseBars values={report.shares ?? {}} max={1} highlight={cause} />
          </div>
        </section>
        <Review key={`${report.id}-${report.status}`} report={report} />
      </div>

      <section className="mt-10">
        <h2 className="text-2xl">The conversation</h2>
        <p className="mt-1 mb-4 text-muted">Marked words had the most influence on the result.</p>
        <ol className="space-y-3">
          {report.responses.map((r) => (
            <li key={r.question_id} className="panel keep grid gap-x-8 gap-y-4 p-5 sm:p-6 md:grid-cols-[1.6fr_1fr]">
              <div>
                <p className="font-medium text-muted">{r.position}. {r.question_text}</p>
                <div className="mt-3 flex items-start gap-3"><Avatar avatar={report.child_avatar} name={report.child_name} className="size-9 text-xs" /><p className="voice rounded-2xl rounded-tl-md bg-sunken px-4 py-2.5">“<Marked text={r.transcript} phrases={r.evidence} />”</p></div>
                <p className="mt-2 flex flex-wrap items-center gap-x-3 pl-12 text-sm text-muted">
                  {r.source === 'corrected' && 'Corrected by clinician'}
                  {r.source === 'typed' && 'Typed'}
                  {r.source === 'voice' && r.speech_confidence !== null && (
                    <span className={r.speech_confidence < UNSURE ? 'font-medium text-amber' : ''}>{r.speech_confidence < UNSURE ? 'Hard to hear, please check' : 'Spoken'}, {percent(r.speech_confidence)} recognition certainty</span>
                  )}
                  {report.status === 'completed' && <button type="button" className="no-print inline-flex items-center gap-1 py-1 font-medium text-accent hover:underline" onClick={() => setCorrecting(r)}><Pencil size={13} aria-hidden /> Correct<span className="sr-only"> answer {r.position}</span></button>}
                </p>
              </div>
              <div className="text-sm md:border-l md:border-line md:pl-6">
                <p className="font-semibold">{CAUSE[r.cause].name}</p>
                {r.cause !== 'uncertain' && <p className="text-muted">{CONFIDENCE[r.confidence]}</p>}
                <p className="mt-1.5 text-muted">{r.explanation}</p>
              </div>
            </li>
          ))}
        </ol>
        {report.responses.length < report.questions.length && <p className="mt-3 text-sm text-muted">{report.questions.length - report.responses.length} of {report.questions.length} questions were skipped.</p>}
      </section>

      <p className="mt-8 text-sm text-muted">This report supports a clinical decision and is not a diagnosis. The categories have not been validated with real patients.</p>
      <Button variant="quiet" className="no-print mt-3 -ml-4" onClick={() => setDeleting(true)}><Trash2 size={16} aria-hidden /> Delete report</Button>
      {correcting && <CorrectDialog answer={correcting} reportId={id} onClose={() => setCorrecting(null)} />}
      <Confirm open={deleting} onClose={() => setDeleting(false)} onConfirm={() => remove.mutate()} busy={remove.isPending} title="Delete this report?" description="All answers of this interview are permanently deleted." action="Delete report" />
    </>
  )
}
