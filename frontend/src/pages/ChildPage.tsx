import { useMutation } from '@tanstack/react-query'
import { Mic, Pencil, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { toast } from 'sonner'
import { ChildForm } from '../components/ChildForm'
import { AlertTag, Avatar, Button, CauseBars, Confirm, Empty, Failed, Loading, StatusTag } from '../components/ui'
import { api, type AssessmentRow } from '../lib/api'
import { CAUSE, CAUSES, formatDate, plural } from '../lib/domain'
import { useAssessment, useAssessments, useChild, useTitle } from '../lib/hooks'
import { useStartInterview } from './ChildrenPage'

function Compare({ reports }: { reports: AssessmentRow[] }) {
  const [ids, setIds] = useState([reports[1].id, reports[0].id])
  const picked = [
    reports.find((r) => r.id === ids[0]) ?? reports[1],
    reports.find((r) => r.id === ids[1]) ?? reports[0],
  ]
  const first = useAssessment(picked[0].id)
  const second = useAssessment(picked[1].id)
  const sides = [first.data, second.data]
  return (
    <section className="panel p-6">
      <h2 className="text-lg">Compare two reports</h2>
      <p className="mt-1 mb-5 text-muted">Share of the evidence for each cause, on the same scale.</p>
      <div className="grid gap-8 md:grid-cols-2">
        {[0, 1].map((side) => (
          <div key={side}>
            <select aria-label={side ? 'Later report' : 'Earlier report'} className="field mb-5" value={picked[side].id} onChange={(e) => setIds((v) => v.map((id, i) => (i === side ? e.target.value : id)))}>
              {reports.map((r) => <option key={r.id} value={r.id}>{formatDate(r.started_at)}, age {r.age}</option>)}
            </select>
            {sides[side] ? <CauseBars values={sides[side].shares ?? {}} max={1} order={CAUSES} highlight={sides[side].primary_cause} /> : <Loading />}
          </div>
        ))}
      </div>
    </section>
  )
}

export function ChildPage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const child = useChild(id)
  const list = useAssessments({ child_id: id, limit: 100 })
  const start = useStartInterview()
  const [dialog, setDialog] = useState<'edit' | 'delete' | null>(null)
  const remove = useMutation({
    meta: { deletes: true },
    mutationFn: () => api.delete(`/children/${id}`),
    onSuccess: () => {
      toast.success('The child and all reports were deleted')
      navigate('/children', { replace: true })
    },
    onError: (error) => toast.error(error.message),
  })
  useTitle(child.data?.name ?? 'Child')
  if (child.error) return <Failed error={child.error} />
  if (!child.data || !list.data) return <Loading />
  const data = child.data
  const finished = list.data.items.filter((a) => a.status !== 'in_progress')
  return (
    <>
      <header className="hero mb-6 flex flex-wrap items-center gap-x-6 gap-y-4 rounded-[2rem] p-6 sm:p-8">
        <Avatar avatar={data.avatar} name={data.name} className="size-24 text-2xl ring-4 ring-surface" />
        <div className="min-w-48 flex-1">
          <h1 className="text-3xl leading-tight sm:text-4xl">{data.name}</h1>
          <p className="mt-1 text-ink/80">{data.age} years old, questions for ages {data.age_group.replace('-', ' to ')}</p>
        </div>
        <div className="flex flex-wrap gap-2">
            <Button onClick={() => setDialog('edit')}><Pencil size={16} aria-hidden /> Edit</Button>
            <Button variant="primary" busy={start.isPending} onClick={() => start.mutate(id)}><Mic size={17} aria-hidden /> {data.open_assessment_id ? 'Continue interview' : 'Start interview'}</Button>
        </div>
      </header>
      <div className="grid items-start gap-6 lg:grid-cols-[1.6fr_1fr]">
        <div className="space-y-6">
          <section className="panel p-3">
            <h2 className="px-4 pt-3 pb-3 text-lg">Interviews</h2>
            {list.data.items.length === 0 ? <Empty picture title="No interviews yet">The first interview takes about ten minutes.</Empty> : (
              <ul>
                {list.data.items.map((item) => (
                  <li key={item.id}>
                    <Link to={item.status === 'in_progress' ? `/interview/${item.id}` : `/reports/${item.id}`} className="flex flex-wrap items-center gap-x-4 gap-y-1.5 rounded-2xl px-4 py-3.5 hover:bg-sunken">
                      <span className="w-28 text-muted tabular-nums">{formatDate(item.started_at)}</span>
                      <span className="flex-1 font-medium">{item.status === 'in_progress' ? `${plural(item.answered, 'answer')} so far` : CAUSE[item.clinician_cause ?? item.primary_cause ?? 'uncertain'].name}</span>
                      {item.flagged && <AlertTag />}<StatusTag status={item.status} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
          {finished.length > 1 && <Compare reports={finished} />}
        </div>
        <section className="panel p-6">
          <h2 className="mb-4 text-lg">Details</h2>
          <dl className="space-y-4">
            <div><dt className="text-sm text-muted">Date of birth</dt><dd>{formatDate(data.date_of_birth)}</dd></div>
            <div><dt className="text-sm text-muted">Parent or guardian</dt><dd>{data.guardian_name}</dd></div>
            <div><dt className="text-sm text-muted">Consent given on</dt><dd>{formatDate(data.consent_date)}</dd></div>
            {data.background && <div><dt className="text-sm text-muted">Background</dt><dd className="whitespace-pre-line">{data.background}</dd></div>}
          </dl>
          <Button variant="quiet" className="mt-5 -ml-4" onClick={() => setDialog('delete')}><Trash2 size={16} aria-hidden /> Delete child</Button>
        </section>
      </div>
      {dialog === 'edit' && <ChildForm child={data} onClose={() => setDialog(null)} onSaved={() => { setDialog(null); toast.success('Details saved') }} />}
      <Confirm open={dialog === 'delete'} onClose={() => setDialog(null)} onConfirm={() => remove.mutate()} busy={remove.isPending} title={`Delete ${data.name}?`} description={`This permanently deletes the record and ${plural(list.data.total, 'interview')}.`} action="Delete permanently" />
    </>
  )
}
